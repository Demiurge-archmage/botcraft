from django.contrib import admin

from .models import Bot, BotBlock


class BotBlockInline(admin.StackedInline):
    model = BotBlock
    extra = 0


@admin.register(Bot)
class BotAdmin(admin.ModelAdmin):
    list_display = ("name", "owner", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("name", "owner__username")
    inlines = (BotBlockInline,)
