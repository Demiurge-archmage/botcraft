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
    reply_text = models.TextField("Ответ бота")
    order = models.PositiveIntegerField("Порядок", default=0)

    class Meta:
        ordering = ("order", "id")
        unique_together = ("bot", "trigger")

    def __str__(self):
        return f"{self.trigger} → {self.bot.name}"
