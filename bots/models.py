from django.conf import settings
from django.db import models


class Bot(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Черновик"
        ACTIVE = "active", "Активен"
        STOPPED = "stopped", "Остановлен"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="bots",
    )
    name = models.CharField("Название", max_length=120)
    token = models.CharField("Токен Telegram", max_length=64, unique=True)
    welcome_text = models.TextField("Приветственное сообщение", blank=True)
    status = models.CharField(
        "Статус", max_length=16, choices=Status.choices, default=Status.DRAFT
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return self.name


class BotBlock(models.Model):
    """Шаг-ответ конструктора: на команду/текст бот отвечает reply_text."""

    class TriggerType(models.TextChoices):
        COMMAND = "command", "Команда"
        KEYWORD = "keyword", "Ключевое слово"

    bot = models.ForeignKey(Bot, on_delete=models.CASCADE, related_name="blocks")
    trigger = models.CharField("Команда или слово", max_length=64)
    trigger_type = models.CharField(
        "Тип триггера", max_length=16, choices=TriggerType.choices,
        default=TriggerType.COMMAND,
    )
    reply_text = models.TextField(
        "Ответ бота",
        help_text="Поддерживаются переменные: {first_name}, {username}",
    )
    photo_url = models.URLField("Фото (URL)", blank=True)
    delay_seconds = models.PositiveIntegerField("Задержка перед ответом, сек", default=0)
    order = models.PositiveIntegerField("Порядок", default=0)

    class Meta:
        ordering = ("order", "id")
        unique_together = ("bot", "trigger")

    def __str__(self):
        return f"{self.trigger} → {self.bot.name}"


class BlockButton(models.Model):
    """Inline-кнопка под ответом блока. Ведёт на другой блок или на URL."""

    block = models.ForeignKey(BotBlock, on_delete=models.CASCADE, related_name="buttons")
    label = models.CharField("Текст кнопки", max_length=64)
    url = models.URLField("Ссылка (если внешняя)", blank=True)
    next_block = models.ForeignKey(
        BotBlock,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="incoming_buttons",
        verbose_name="Следующий блок",
    )
    order = models.PositiveIntegerField("Порядок", default=0)

    class Meta:
        ordering = ("order", "id")

    def __str__(self):
        return self.label


class Subscriber(models.Model):
    """Пользователь Telegram, который писал боту."""

    bot = models.ForeignKey(Bot, on_delete=models.CASCADE, related_name="subscribers")
    telegram_id = models.BigIntegerField("Telegram ID")
    username = models.CharField(max_length=64, blank=True)
    first_name = models.CharField(max_length=128, blank=True)
    first_seen_at = models.DateTimeField(auto_now_add=True)
    last_seen_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("bot", "telegram_id")

    def __str__(self):
        return f"{self.first_name or self.username or self.telegram_id} @ {self.bot.name}"


class Broadcast(models.Model):
    """Рассылка подписчикам бота."""

    class Status(models.TextChoices):
        PENDING = "pending", "В очереди"
        SENDING = "sending", "Отправляется"
        DONE = "done", "Завершена"
        FAILED = "failed", "Ошибка"

    bot = models.ForeignKey(Bot, on_delete=models.CASCADE, related_name="broadcasts")
    text = models.TextField("Текст рассылки")
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.PENDING
    )
    sent_count = models.PositiveIntegerField("Отправлено", default=0)
    failed_count = models.PositiveIntegerField("Ошибок", default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return f"Рассылка #{self.pk} — {self.bot.name}"
