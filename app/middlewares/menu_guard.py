from datetime import datetime, timedelta, timezone
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

# Foydalanuvchi 30 daqiqadan ko'proq vaqt davomida biror bosqichda qolsa,
# u eskirgan deb hisoblanadi. 1-2 soatdan keyin menyu tugmasi bosilsa,
# eski state xabarni "yutib yubormaydi".
STATE_TTL = timedelta(minutes=30)
_TS_KEY = "_fsm_updated_at"

# Bu tugmalar bosilganda har qanday oqim boshidan boshlanadi.
MENU_TEXTS = {
    "/menu",
    "/cancel",
    "🏠 Menu",
    "🏠 Меню",
    "📄 Shartnoma yaratish",
    "📄 Создать договор",
    "📊 Spetsifikatsiya yaratish",
    "📊 Создать спецификацию",
    "💊 Dorilar",
    "💊 Товары",
}


class MenuGuardMiddleware(BaseMiddleware):
    """Eski FSM holatini tozalab, menyu buyruqlarining javobsiz qolishini oldini oladi."""

    async def __call__(
        self,
        handler: Callable[[Message, dict[str, Any]], Awaitable[Any]],
        event: Message,
        data: dict[str, Any],
    ) -> Any:
        state: FSMContext | None = data.get("state")
        if state is not None and isinstance(event, Message):
            text = (event.text or "").strip()

            if text in MENU_TEXTS or text.startswith("/cancel"):
                await state.clear()
            else:
                await self._clear_if_expired(state)

        return await handler(event, data)

    @staticmethod
    async def _clear_if_expired(state: FSMContext) -> None:
        if await state.get_state() is None:
            return

        now = datetime.now(timezone.utc)
        state_data = await state.get_data()
        raw_ts = state_data.get(_TS_KEY)

        if raw_ts:
            try:
                updated = datetime.fromisoformat(str(raw_ts))
                if updated.tzinfo is None:
                    updated = updated.replace(tzinfo=timezone.utc)
                if now - updated > STATE_TTL:
                    await state.clear()
                    return
            except (ValueError, TypeError):
                await state.clear()
                return

        await state.update_data({_TS_KEY: now.isoformat()})
