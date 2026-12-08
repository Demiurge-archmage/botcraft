from django import forms

from .models import Bot, BotBlock


class BotForm(forms.ModelForm):
    class Meta:
        model = Bot
        fields = ("name", "token", "welcome_text")
        widgets = {"welcome_text": forms.Textarea(attrs={"rows": 3})}


class BlockForm(forms.ModelForm):
    class Meta:
        model = BotBlock
        fields = ("trigger", "trigger_type", "reply_text", "order")
        widgets = {"reply_text": forms.Textarea(attrs={"rows": 2})}
