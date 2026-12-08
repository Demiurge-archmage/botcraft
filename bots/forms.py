from django import forms

from .models import BlockButton, Bot, BotBlock, Broadcast


class BotForm(forms.ModelForm):
    class Meta:
        model = Bot
        fields = ("name", "token", "welcome_text")
        widgets = {"welcome_text": forms.Textarea(attrs={"rows": 3})}


class BlockForm(forms.ModelForm):
    class Meta:
        model = BotBlock
        fields = ("trigger", "trigger_type", "reply_text", "photo_url", "delay_seconds", "order")
        widgets = {"reply_text": forms.Textarea(attrs={"rows": 2})}


class ButtonForm(forms.ModelForm):
    class Meta:
        model = BlockButton
        fields = ("label", "url", "next_block", "order")

    def __init__(self, *args, bot=None, **kwargs):
        super().__init__(*args, **kwargs)
        if bot is not None:
            self.fields["next_block"].queryset = bot.blocks.all()

    def clean(self):
        cleaned = super().clean()
        if not cleaned.get("url") and not cleaned.get("next_block"):
            raise forms.ValidationError(
                "Укажите либо ссылку, либо следующий блок — иначе кнопка никуда не ведёт."
            )
        return cleaned


class BroadcastForm(forms.ModelForm):
    class Meta:
        model = Broadcast
        fields = ("text",)
        widgets = {"text": forms.Textarea(attrs={"rows": 4})}
