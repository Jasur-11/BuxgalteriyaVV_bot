"""Oxirgi xavfsizlik qatlami: hech bir inline tugma javobsiz qolmasin.

Aiogram routerlari ketma-ket ishlaydi. Agar biror xabar eski bo‘lsa yoki
yangi versiyada callback nomi o‘zgargan bo‘lsa, u hech qaysi handler'ga
tushmaydi va Telegramda "yuklanmoqda" aylanmasi qotib qoladi. Bu router
barcha qolgan callback'larni ushlab, aniq javob qaytaradi.
"""

from aiogram import Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery

from app.keyboards.main_menu import get_main_menu

router = Router()


@router.callback_query()
async def unhandled_callback(call: CallbackQuery, state: FSMContext):
    data = call.data or ""
    is_cancel = "cancel" in data.lower() or data.endswith(":back")
    lang = (await state.get_data()).get("lang", "uz")

    # Bekor qilish yoki eski "Orqaga" tugmasi — holatni butunlay tugatamiz.
    await state.clear()

    try:
        await call.message.edit_reply_markup(reply_markup=None)
    except Exception:
        pass

    if is_cancel:
        try:
            await call.message.answer("❌ Bekor qilindi.", reply_markup=get_main_menu(lang))
        except Exception:
            pass
        await call.answer("Bekor qilindi")
        return

    await call.answer(
        "Bu tugma eskirgan. Iltimos, /menu buyrug‘i bilan qaytadan boshlang.",
        show_alert=True,
    )
