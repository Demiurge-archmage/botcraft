from django.core.management.base import BaseCommand

from bots.runner import run


class Command(BaseCommand):
    help = "Запускает рантайм активных Telegram-ботов (long polling)"

    def handle(self, *args, **options):
        self.stdout.write("Рантайм ботов запущен. Ctrl+C — остановка.")
        run()
