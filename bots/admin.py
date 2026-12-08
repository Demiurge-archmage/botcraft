from django.contrib import admin

from .models import BlockButton, Bot, BotBlock, Broadcast, Subscriber


class BlockButtonInline(admin.StackedInline):
    model = BlockButton
    fk_name = "block"
    extra = 0


class BotBlockInline(admin.StackedInline):
    model = BotBlock
    extra = 0


@admin.register(Bot)
class BotAdmin(admin.ModelAdmin):
    list_display = ("name", "owner", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("name", "owner__username")
    inlines = (BotBlockInline,)


@admin.register(BotBlock)
class BotBlockAdmin(admin.ModelAdmin):
    list_display = ("trigger", "bot", "trigger_type", "order")
    inlines = (BlockButtonInline,)


@admin.register(Subscriber)
class SubscriberAdmin(admin.ModelAdmin):
    list_display = ("telegram_id", "first_name", "bot", "last_seen_at")
    search_fields = ("username", "first_name")


@admin.register(Broadcast)
class BroadcastAdmin(admin.ModelAdmin):
    list_display = ("bot", "status", "sent_count", "failed_count", "created_at")
    list_filter = ("status",)
