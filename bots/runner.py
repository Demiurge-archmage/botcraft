"""Рантайм-исполнитель ботов: читает конфигурацию из БД и отвечает в Telegram.

Запускается отдельным процессом: `python manage.py run_bots`.
Периодически перечитывает активных ботов из базы и поднимает/останавливает
polling-задачи под изменения (активация/остановка из админки).
"""
import asyncio
import logging

from aiogram import Bot as TgBot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message
from asgiref.sync import sync_to_async

from .models import Bot, BotBlock

logger = logging.getLogger(__name__)

RELOAD_INTERVAL = 15  # секунд между перечитыванием списка активных ботов


def build_dispatcher(db_bot: Bot) -> Dispatcher:
    """Собирает диспетчер aiogram из блоков конкретного бота."""
    dp = Dispatcher()

    @dp.message(CommandStart())
    async def start_handler(message: Message):
        await message.answer(db_bot.welcome_text or "Привет! Я работаю.")

    @dp.message(F.text)
    async def blocks_handler(message: Message):
        text = (message.text or "").strip().lower()
        blocks = await sync_to_async(list)(db_bot.blocks.all())
        for block in blocks:
            trigger = block.trigger.strip().lower()
            if block.trigger_type == BotBlock.TriggerType.COMMAND:
                matched = text.split("@")[0] == trigger  # /start или /start@bot
            else:
                matched = trigger in text
            if matched:
                await message.answer(block.reply_text)
                return

    return dp


async def run_bot_loop(db_bot: Bot, stop_event: asyncio.Event):
    tg_bot = TgBot(token=db_bot.token)
    dp = build_dispatcher(db_bot)
    polling = asyncio.create_task(dp.start_polling(tg_bot, handle_signals=False))
    logger.info("Бот %s (id=%s) запущен", db_bot.name, db_bot.pk)
    try:
        await stop_event.wait()
    finally:
        await dp.stop_polling()
        polling.cancel()
        await tg_bot.session.close()
        logger.info("Бот %s (id=%s) остановлен", db_bot.name, db_bot.pk)


async def supervisor():
    """Держит запущенными polling-задачи для всех активных ботов из БД."""
    tasks: dict[int, tuple[asyncio.Task, asyncio.Event]] = {}
    try:
        while True:
            active = await sync_to_async(list)(
                Bot.objects.filter(status=Bot.Status.ACTIVE).prefetch_related("blocks")
            )
            active_ids = {b.pk for b in active}

            for pk, (task, stop) in list(tasks.items()):
                if pk not in active_ids:
                    stop.set()
                    tasks.pop(pk)

            for db_bot in active:
                if db_bot.pk not in tasks:
                    stop = asyncio.Event()
                    task = asyncio.create_task(run_bot_loop(db_bot, stop))
                    tasks[db_bot.pk] = (task, stop)

            await asyncio.sleep(RELOAD_INTERVAL)
    finally:
        for _, (task, stop) in tasks.items():
            stop.set()
        await asyncio.gather(*(t for t, _ in tasks.values()), return_exceptions=True)


def run():
    logging.basicConfig(level=logging.INFO)
    asyncio.run(supervisor())
