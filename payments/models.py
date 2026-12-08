from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils import timezone


class Plan(models.Model):
    """Тарифный план. max_blocks=0 — блоки без ограничений."""

    name = models.CharField("Название", max_length=64)
    slug = models.SlugField(unique=True)
    price = models.DecimalField("Цена, ₽", max_digits=10, decimal_places=2, default=0)
    max_bots = models.PositiveIntegerField("Лимит ботов", default=1)
    max_blocks = models.PositiveIntegerField("Лимит блоков на бота", default=3)
    allows_broadcasts = models.BooleanField("Рассылки", default=False)
    is_active = models.BooleanField("Доступен для покупки", default=True)

    class Meta:
        ordering = ("price",)

    def __str__(self):
        return self.name


class Subscription(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="subscriptions"
    )
    plan = models.ForeignKey(Plan, on_delete=models.PROTECT, related_name="subscriptions")
    is_active = models.BooleanField(default=True)
    starts_at = models.DateTimeField(default=timezone.now)
    ends_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.user} — {self.plan}"


class Payment(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Ожидает оплаты"
        SUCCEEDED = "succeeded", "Оплачен"
        FAILED = "failed", "Ошибка"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="payments"
    )
    plan = models.ForeignKey(Plan, on_delete=models.PROTECT, related_name="payments")
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0"))
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.PENDING
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user} — {self.plan} ({self.get_status_display()})"
