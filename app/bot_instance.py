from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramBadRequest

from app.config import settings


class ParseModeFallbackSession(AiohttpSession):
    """Agar HTML parse xatosi bo'lsa, xabarni formatsiz qayta yuboradi.

    Firma nomi yoki dori nomida `<`, `>` yoki `&` bo'lsa Telegram
    "can't parse entities" xatosi qaytaradi va foydalanuvchi javob olmaydi.
    Bu session bunday holatda xabarni yana bir bor, parse_mode'siz yuboradi.
    """

    async def make_request(self, bot, method, request_timeout=None):
        try:
            return await super().make_request(bot, method, request_timeout)
        except TelegramBadRequest as exc:
            if "parse entities" not in str(exc).lower():
                raise
            if getattr(method, "parse_mode", None) is None:
                raise
            method.parse_mode = None
            return await super().make_request(bot, method, request_timeout)


bot = Bot(
    token=settings.bot_token,
    session=ParseModeFallbackSession(),
    default=DefaultBotProperties(parse_mode=ParseMode.HTML),
)
