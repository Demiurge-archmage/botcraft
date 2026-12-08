"""Рантайм-исполнитель ботов: читает конфигурацию из БД и отвечает в Telegram.

Запускается отдельным процессом: `python manage.py run_bots`.
Периодически перечитывает активных ботов из базы и поднимает/останавливает
polling-задачи под изменения (активация/остановка из админки). Заодно
обрабатывает очередь рассылок.
"""
import asyncio
import logging

from aiogram import Bot as TgBot, Dispatcher, F
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import CommandStart
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder
from asgiref.sync import sync_to_async
from django.utils import timezone

from .models import BlockButton, Bot, BotBlock, Broadcast, Subscriber

logger = logging.getLogger(__name__)

RELOAD_INTERVAL = 15  # секунд между перечитыванием списка активных ботов
MAX_MESSAGE_LEN = 4000  # лимит Telegram — 4096 символов
CALLBACK_PREFIX = "blk:"  # callback_data кнопки, ведущей на другой блок


def render_text(template: str, user) -> str:
    """Подставляет переменные {first_name} и {username} в текст блока."""
    return (
        (template or "")
        .replace("{first_name}", user.first_name or "")
        .replace("{username}", f"@{user.username}" if user.username else "")
    )


def build_keyboard(buttons) -> InlineKeyboardMarkup | None:
    if not buttons:
        return None
    builder = InlineKeyboardBuilder()
    for button in buttons:
        if button.url:
            builder.row(InlineKeyboardButton(text=button.label, url=button.url))
        elif button.next_block_id:
            builder.row(
                InlineKeyboardButton(
                    text=button.label,
                    callback_data=f"{CALLBACK_PREFIX}{button.next_block_id}",
                )
            )
    return builder.as_markup() if builder.buttons else None


async def send_block(tg_bot: TgBot, chat_id: int, block: BotBlock, user):
    """Отправляет ответ блока: задержка, переменные, фото, кнопки."""
    if block.delay_seconds:
        await asyncio.sleep(min(block.delay_seconds, 60))
    text = render_text(block.reply_text, user).strip()[:MAX_MESSAGE_LEN]
    if not text:
        return
    keyboard = build_keyboard(list(block.buttons.all()))
    try:
        if block.photo_url:
            await tg_bot.send_photo(
                chat_id, block.photo_url, caption=text, reply_markup=keyboard
            )
        else:
            await tg_bot.send_message(chat_id, text, reply_markup=keyboard)
    except TelegramAPIError:
        logger.exception("Не удалось отправить блок %s пользователю %s", block.pk, chat_id)


async def touch_subscriber(db_bot: Bot, tg_user) -> Subscriber:
    """Регистрирует/обновляет подписчика по любому входящему сообщению."""
    subscriber, _ = await sync_to_async(Subscriber.objects.get_or_create)(
        bot=db_bot,
        telegram_id=tg_user.id,
        defaults={"username": tg_user.username or "", "first_name": tg_user.first_name or ""},
    )
    return subscriber


def build_dispatcher(db_bot: Bot) -> Dispatcher:
    """Собирает диспетчер aiogram из блоков конкретного бота."""
    dp = Dispatcher()

    async def find_block(trigger_text: str) -> BotBlock | None:
        blocks = await sync_to_async(list)(
            db_bot.blocks.prefetch_related("buttons")
        )
        for block in blocks:
            trigger = block.trigger.strip().lower()
            if block.trigger_type == BotBlock.TriggerType.COMMAND:
                if trigger_text.split("@")[0] == trigger:
                    return block
            elif trigger in trigger_text:
                return block
        return None

    @dp.message(CommandStart())
    async def start_handler(message: Message):
        await touch_subscriber(db_bot, message.from_user)
        block = await find_block("/start")
        if block:
            await send_block(message.bot, message.chat.id, block, message.from_user)
        else:
            text = render_text(
                db_bot.welcome_text or "Привет! Я работаю.", message.from_user
            )
            await message.answer(text.strip()[:MAX_MESSAGE_LEN])

    @dp.message(F.text)
    async def blocks_handler(message: Message):
        await touch_subscriber(db_bot, message.from_user)
        block = await find_block((message.text or "").strip().lower())
        if block:
            await send_block(message.bot, message.chat.id, block, message.from_user)

    @dp.callback_query(F.data.startswith(CALLBACK_PREFIX))
    async def button_handler(callback: CallbackQuery):
        await callback.answer()
        await touch_subscriber(db_bot, callback.from_user)
        try:
            block_id = int(callback.data.removeprefix(CALLBACK_PREFIX))
        except ValueError:
            return
        block = await sync_to_async(
            lambda: BotBlock.objects.prefetch_related("buttons")
            .filter(pk=block_id, bot=db_bot)
            .first()
        )()
        if block:
            await send_block(
                callback.message.bot, callback.message.chat.id, block, callback.from_user
            )

    return dp


async def run_bot_loop(db_bot: Bot, stop_event: asyncio.Event):
    tg_bot = TgBot(token=db_bot.token)
    dp = build_dispatcher(db_bot)
    polling = asyncio.create_task(dp.start_polling(tg_bot, handle_signals=False))
    polling.add_done_callback(
        lambda t: None if t.cancelled() else logger.error(
            "Бот %s: polling завершился с ошибкой: %s", db_bot.name, t.exception()
        )
    )
    logger.info("Бот %s (id=%s) запущен", db_bot.name, db_bot.pk)
    try:
        await stop_event.wait()
    finally:
        await dp.stop_polling()
        polling.cancel()
        await tg_bot.session.close()
        logger.info("Бот %s (id=%s) остановлен", db_bot.name, db_bot.pk)


async def process_broadcast(broadcast: Broadcast):
    """Отправляет рассылку всем подписчикам бота."""
    tg_bot = TgBot(token=broadcast.bot.token)
    sent = failed = 0
    try:
        subscribers = await sync_to_async(list)(broadcast.bot.subscribers.all())
        for subscriber in subscribers:
            text = (
                broadcast.text
                .replace("{first_name}", subscriber.first_name or "")
                .replace(
                    "{username}",
                    f"@{subscriber.username}" if subscriber.username else "",
                )
                .strip()[:MAX_MESSAGE_LEN]
            )
            try:
                await tg_bot.send_message(subscriber.telegram_id, text)
                sent += 1
            except TelegramAPIError:
                failed += 1
                logger.warning(
                    "Рассылка #%s: не доставлено %s", broadcast.pk, subscriber.telegram_id
                )
            await asyncio.sleep(0.05)  # бережём rate limit Telegram
    finally:
        await tg_bot.session.close()
    broadcast.sent_count = sent
    broadcast.failed_count = failed
    broadcast.status = (
        Broadcast.Status.DONE if failed == 0 else Broadcast.Status.FAILED
    )
    broadcast.finished_at = timezone.now()
    await sync_to_async(broadcast.save)()
    logger.info(
        "Рассылка #%s завершена: %s доставлено, %s ошибок", broadcast.pk, sent, failed
    )


async def broadcast_loop(stop_event: asyncio.Event):
    """Забирает рассылки из очереди и отправляет их."""
    while not stop_event.is_set():
        pending = await sync_to_async(list)(
            Broadcast.objects.filter(
                status=Broadcast.Status.PENDING, bot__status=Bot.Status.ACTIVE
            ).select_related("bot")
        )
        for broadcast in pending:
            broadcast.status = Broadcast.Status.SENDING
            await sync_to_async(broadcast.save)(update_fields=("status",))
            await process_broadcast(broadcast)
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=RELOAD_INTERVAL)
        except asyncio.TimeoutError:
            pass


async def supervisor():
    """Держит запущенными polling-задачи для всех активных ботов из БД."""
    tasks: dict[int, tuple[asyncio.Task, asyncio.Event]] = {}
    broadcast_stop = asyncio.Event()
    broadcast_task = asyncio.create_task(broadcast_loop(broadcast_stop))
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
        broadcast_stop.set()
        for _, (task, stop) in tasks.items():
            stop.set()
        await asyncio.gather(
            broadcast_task, *(t for t, _ in tasks.values()), return_exceptions=True
        )


def run():
    logging.basicConfig(level=logging.INFO)
    asyncio.run(supervisor())
