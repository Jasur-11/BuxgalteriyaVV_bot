import asyncio
import logging
import os
import threading
import time
import urllib.request

from aiogram import Dispatcher
from flask import Flask

from app.bot_instance import bot
from app.database.base import init_db
from app.handlers import admin as admin_handlers
from app.handlers import drugs as drugs_handlers
from app.handlers import fallback as fallback_handlers
from app.handlers import register as register_handlers
from app.handlers import shartnoma as shartnoma_handlers
from app.handlers import spetsifikatsiya as spets_handlers
from app.handlers import start as start_handlers
from app.middlewares.auth import AuthMiddleware
from app.middlewares.menu_guard import MenuGuardMiddleware

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# --- Aiogram sozlamalari ---
dp = Dispatcher()
# Menyu tugmalari va eskirgan FSM state'lari birinchi navbatda tozalanadi
dp.message.middleware(MenuGuardMiddleware())
dp.message.middleware(AuthMiddleware())
dp.callback_query.middleware(AuthMiddleware())

dp.include_router(start_handlers.router)
dp.include_router(register_handlers.router)
dp.include_router(admin_handlers.router)
dp.include_router(shartnoma_handlers.router)
dp.include_router(spets_handlers.router)
dp.include_router(drugs_handlers.router)
# Oxirda: tanilmagan/eski callback'larga ham javob beradi (qotib qolmaydi)
dp.include_router(fallback_handlers.router)


# --- Flask (Render uchun "health check") ---
web_app = Flask(__name__)


@web_app.route("/")
@web_app.route("/health")
def health():
    return "Bot is running", 200


def run_bot():
    """Telegram botni alohida oqimda ishga tushirish.

    Ulanish uzilsa yoki polling xatolik bersa, bot o'z-o'zidan qayta
    ishga tushiriladi. Uxlab turgan paytda kelgan xabarlar o'chirilmaydi.
    """
    async def poll_once():
        await asyncio.sleep(3)  # Render eski konteynerni o'chirishini kutish
        await init_db()
        # Pending updatelar o'chirilmaydi: foydalanuvchi uxlab turgan
        # paytda bosgan menyu tugmasi ham yetib kelishi kerak.
        await bot.delete_webhook(drop_pending_updates=False)
        logger.info("Telegram bot polling boshlandi...")
        await dp.start_polling(
            bot,
            drop_pending_updates=False,
            handle_signals=False,
        )

    async def main():
        delay = 5
        while True:
            started = time.monotonic()
            try:
                await poll_once()
            except asyncio.CancelledError:
                raise
            except Exception as e:
                logger.error(f"Bot ishida xato: {e}", exc_info=True)

            # Uzoq vaqt muvaffaqiyatli ishlab, keyin uzilgan bo'lsa,
            # kutish vaqtini qayta tiklaymiz.
            if time.monotonic() - started > 60:
                delay = 5

            logger.warning(f"Bot {delay} soniyadan keyin qayta ishga tushiriladi...")
            await asyncio.sleep(delay)
            delay = min(delay * 2, 60)

    asyncio.run(main())


def keep_alive_ping():
    """Render bepul xizmatini uxlab qolishdan saqlash uchun o'z-o'zini ping qilish."""
    url = os.environ.get("RENDER_EXTERNAL_URL")
    if not url:
        logger.warning("RENDER_EXTERNAL_URL topilmadi. Ping ishlamaydi.")
        return

    logger.info(f"Keep-alive ping yoqildi: {url}/health")

    while True:
        try:
            # O'zining /health sahifasiga so'rov yuboradi
            req = urllib.request.Request(f"{url}/health", method="HEAD")
            with urllib.request.urlopen(req, timeout=10) as response:
                if response.status == 200:
                    logger.info("Keep-alive: 200 OK")
        except Exception as e:
            logger.error(f"Keep-alive xatosi: {e}")

        # Har 10 daqiqada (600 soniya) qayta urinadi (Render 15 daqiqada uxlaydi)
        import time
        time.sleep(600)


if __name__ == "__main__":
    # 1. Botni orqa fonda ishga tushirish
    bot_thread = threading.Thread(target=run_bot, daemon=True)
    bot_thread.start()

    # 2. Uyg'otib turuvchi pingni orqa fonda ishga tushirish
    ping_thread = threading.Thread(target=keep_alive_ping, daemon=True)
    ping_thread.start()

    # 3. Flask serverni Render bergan PORT'da ishga tushirish (asosiy oqim)
    port = int(os.environ.get("PORT", 8080))
    logger.info(f"Flask server {port}-portda ishga tushmoqda...")
    web_app.run(host="0.0.0.0", port=port)
