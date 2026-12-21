import asyncio

from aiogram import Bot, Dispatcher
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from crm.bot.booking import router as booking_router
from crm.bot.handlers import router


class Command(BaseCommand):
    help = "Запускает Telegram-бота"

    def handle(self, *args, **options):
        if not settings.TELEGRAM_BOT_TOKEN:
            raise CommandError("Не задан TELEGRAM_BOT_TOKEN")
        asyncio.run(self.main())

    async def main(self):
        bot = Bot(settings.TELEGRAM_BOT_TOKEN)
        dp = Dispatcher()
        dp.include_router(booking_router)
        dp.include_router(router)
        self.stdout.write("Бот запущен")
        await dp.start_polling(bot)
