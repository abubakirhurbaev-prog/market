import asyncio
import json
import os
from datetime import datetime, timedelta
from typing import Dict, Any

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.types import (
    Message,
    CallbackQuery,
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    WebAppInfo,
)

# ================= SOZLAMALAR =================
BOT_TOKEN = "9230909688:AAEHR3JLMoDZdq1kmHL54D4qX91fPZm9axA"
WEBAPP_URL = "https://abubakirhurbaev-prog.github.io/nihao-/"

# O'zingizning Telegram ID raqamingizni yozing (masalan: {123456789})
ADMIN_IDS: set[int] = {8707797093}

# Eski parol bilan ham vaqtincha admin huquqini ochish mumkin (ixtiyoriy)
ADMIN_PASSCODE = "1234izaz"

DATA_FILE = "bot_data.json"
# ==============================================

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


def load_data() -> Dict[str, Any]:
    if not os.path.exists(DATA_FILE):
        return {
            "users": {},         # user_id -> {"phone": ..., "name": ..., "is_admin": bool}
            "orders": {},        # order_id -> order dict
            "delivery_days": 2,  # standart topshirish muddati (kun)
            "next_order_id": 1,
        }
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(data: Dict[str, Any]) -> None:
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def is_admin(user_id: int, data: Dict[str, Any]) -> bool:
    uid_str = str(user_id)
    if user_id in ADMIN_IDS:
        return True
    user_rec = data.get("users", {}).get(uid_str, {})
    return bool(user_rec.get("is_admin"))


def main_menu_kb(user_id: int, data: Dict[str, Any]) -> ReplyKeyboardMarkup:
    rows = [
        [
            KeyboardButton(
                text="🛍 Nihao Dokon (Mini App)",
                web_app=WebAppInfo(url=WEBAPP_URL),
            )
        ],
        [
            KeyboardButton(text="📞 Raqamni yuborish", request_contact=True),
            KeyboardButton(text="📦 Mening buyurtmalarim"),
        ],
    ]
    if is_admin(user_id, data):
        rows.append([KeyboardButton(text="🛠 Admin Panel")])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)


def admin_panel_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📋 Barcha zakazlar", callback_data="adm_orders")],
            [InlineKeyboardButton(text="⏳ Topshirish muddatini sozlash", callback_data="adm_days")],
            [InlineKeyboardButton(text="📊 Statistika", callback_data="adm_stats")],
        ]
    )


def order_manage_kb(order_id: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"st_{order_id}_Tasdiqlandi"),
                InlineKeyboardButton(text="🚚 Yo'lda", callback_data=f"st_{order_id}_Yetkazilmoqda"),
            ],
            [
                InlineKeyboardButton(text="📦 Topshirildi", callback_data=f"st_{order_id}_Topshirildi"),
                InlineKeyboardButton(text="❌ Bekor qilish", callback_data=f"st_{order_id}_Bekor qilindi"),
            ],
            [
                InlineKeyboardButton(text="🕒 Muddatni +1 kun", callback_data=f"add1_{order_id}"),
                InlineKeyboardButton(text="🕒 Muddatni +2 kun", callback_data=f"add2_{order_id}"),
            ],
        ]
    )


@dp.message(CommandStart())
async def cmd_start(message: Message):
    data = load_data()
    uid = message.from_user.id
    uid_str = str(uid)

    if uid_str not in data["users"]:
        data["users"][uid_str] = {
            "name": message.from_user.full_name or "Mijoz",
            "phone": None,
            "is_admin": uid in ADMIN_IDS,
        }
        save_data(data)

    phone = data["users"][uid_str].get("phone")
    if not phone:
        contact_kb = ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text="📞 Telefon raqamni ulashish", request_contact=True)],
                [
                    KeyboardButton(
                        text="🛍 Nihao Dokon (Mini App)",
                        web_app=WebAppInfo(url=WEBAPP_URL),
                    )
                ],
            ],
            resize_keyboard=True,
        )
        await message.answer(
            "Assalomu alaykum! <b>Nihao Dokon</b> botiga xush kelibsiz.\n\n"
            "Buyurtmalar sizga aniq yetib borishi va aloqa uchun pastdagi tugma orqali "
            "<b>telefon raqamingizni</b> yuboring yoki do'konni oching:",
            parse_mode="HTML",
            reply_markup=contact_kb,
        )
    else:
        await message.answer(
            f"Assalomu alaykum, <b>{message.from_user.full_name}</b>!\n"
            f"Raqamingiz: <code>{phone}</code>\n"
            f"Taxminiy topshirish muddati: <b>{data['delivery_days']} kun</b>.",
            parse_mode="HTML",
            reply_markup=main_menu_kb(uid, data),
        )


@dp.message(F.contact)
async def handle_contact(message: Message):
    data = load_data()
    uid = message.from_user.id
    uid_str = str(uid)
    phone = message.contact.phone_number

    if uid_str not in data["users"]:
        data["users"][uid_str] = {"is_admin": uid in ADMIN_IDS}

    data["users"][uid_str]["phone"] = phone
    data["users"][uid_str]["name"] = message.from_user.full_name or "Mijoz"
    save_data(data)

    await message.answer(
        f"✅ Raqamingiz saqlandi: <code>{phone}</code>\n"
        f"Endi <b>Nihao Dokon</b> Mini App orqali xarid qilishingiz mumkin!",
        parse_mode="HTML",
        reply_markup=main_menu_kb(uid, data),
    )


@dp.message(Command("admin"))
async def cmd_admin_login(message: Message):
    data = load_data()
    uid = message.from_user.id
    parts = (message.text or "").strip().split(maxsplit=1)

    if is_admin(uid, data):
        await message.answer(
            "🛠 <b>Admin Panel</b>\nKerakli bo'limni tanlang:",
            parse_mode="HTML",
            reply_markup=admin_panel_kb(),
        )
        return

    if len(parts) == 2 and parts[1] == ADMIN_PASSCODE:
        data["users"].setdefault(str(uid), {})
        data["users"][str(uid)]["is_admin"] = True
        data["users"][str(uid)]["name"] = message.from_user.full_name or "Admin"
        save_data(data)
        await message.answer(
            "✅ Admin huquqi yoqildi! Endi pastdagi tugma orqali <b>Admin Panel</b>ga kira olasiz.",
            parse_mode="HTML",
            reply_markup=main_menu_kb(uid, data),
        )
    else:
        await message.answer(
            "🔒 Admin kirish uchun: <code>/admin PAROL</code> yuboring.",
            parse_mode="HTML",
        )


@dp.message(F.text == "🛠 Admin Panel")
async def btn_admin_panel(message: Message):
    data = load_data()
    if not is_admin(message.from_user.id, data):
        await message.answer("Sizda admin huquqi yo'q. Kirish uchun <code>/admin PAROL</code> yuboring.", parse_mode="HTML")
        return
    await message.answer(
        "🛠 <b>Nihao Dokon — Admin Panel</b>\nZakazlar va topshirish vaqtini boshqaring:",
        parse_mode="HTML",
        reply_markup=admin_panel_kb(),
    )


@dp.message(F.text == "📦 Mening buyurtmalarim")
async def my_orders(message: Message):
    data = load_data()
    uid = message.from_user.id
    user_orders = [o for o in data["orders"].values() if o.get("user_id") == uid]

    if not user_orders:
        await message.answer("Sizda hali buyurtmalar yo'q. Mini App orqali xarid qilishingiz mumkin.")
        return

    lines = ["📦 <b>Sizning buyurtmalaringiz:</b>\n"]
    for o in reversed(user_orders[-10:]):
        lines.append(
            f"• <b>Zakaz #{o['id']}</b> — <b>{o['status']}</b>\n"
            f"  Mahsulot: {o['items_text']}\n"
            f"  Summa: {o['total_text']}\n"
            f"  🕒 Topshirilish vaqti: <b>{o['eta_text']}</b>\n"
        )
    await message.answer("\n".join(lines), parse_mode="HTML")


# Mini App ichidan sendData() orqali kelgan zakazni qabul qilish
@dp.message(F.web_app_data)
async def handle_webapp_data(message: Message):
    data = load_data()
    uid = message.from_user.id
    uid_str = str(uid)
    user_rec = data["users"].get(uid_str, {})
    phone = user_rec.get("phone") or "Raqam kiritilmagan"

    raw = message.web_app_data.data
    try:
        payload = json.loads(raw)
        items_text = payload.get("items") or "Nihao Dokon mahsuloti"
        total_text = payload.get("total") or "Ko'rsatilmagan"
        note_text = payload.get("note") or "-"
    except Exception:
        items_text = raw
        total_text = "Aniqlanmagan"
        note_text = "-"

    order_id = str(data["next_order_id"])
    data["next_order_id"] += 1

    days = int(data.get("delivery_days", 2))
    eta_dt = datetime.now() + timedelta(days=days)
    eta_text = f"{days} kun ichida (taxminan {eta_dt.strftime('%d.%m.%Y %H:%M')})"

    order_obj = {
        "id": order_id,
        "user_id": uid,
        "user_name": message.from_user.full_name or "Mijoz",
        "phone": phone,
        "items_text": items_text,
        "total_text": total_text,
        "note_text": note_text,
        "status": "Yangi zakaz",
        "eta_text": eta_text,
        "created_at": datetime.now().strftime("%d.%m.%Y %H:%M"),
    }
    data["orders"][order_id] = order_obj
    save_data(data)

    # Mijozga javob (qachon topshirilishi aniq ko'rsatiladi)
    await message.answer(
        f"✅ <b>Zakazingiz qabul qilindi!</b>\n"
        f"🆔 Zakaz raqami: <b>#{order_id}</b>\n"
        f"📞 Raqamingiz: <code>{phone}</code>\n"
        f"🛍 Mahsulotlar: {items_text}\n"
        f"💰 Jami: <b>{total_text}</b>\n"
        f"🕒 <b>Qachon topshiriladi:</b> {eta_text}\n"
        f"📌 Holat: <b>{order_obj['status']}</b>",
        parse_mode="HTML",
        reply_markup=main_menu_kb(uid, data),
    )

    # Adminlarga xabar yuborish
    admin_targets = set(ADMIN_IDS)
    for k, v in data["users"].items():
        if v.get("is_admin") and k.isdigit():
            admin_targets.add(int(k))

    admin_msg = (
        f"🆕 <b>Yangi zakaz #{order_id}!</b>\n"
        f"👤 Mijoz: {order_obj['user_name']} (ID: <code>{uid}</code>)\n"
        f"📞 Telefon: <code>{phone}</code>\n"
        f"🛍 Tovarlar: {items_text}\n"
        f"💰 Summa: <b>{total_text}</b>\n"
        f"📝 Izoh: {note_text}\n"
        f"🕒 Topshirilish vaqti: <b>{eta_text}</b>"
    )
    for aid in admin_targets:
        try:
            await bot.send_message(aid, admin_msg, parse_mode="HTML", reply_markup=order_manage_kb(order_id))
        except Exception:
            pass


@dp.callback_query(F.data == "adm_stats")
async def cb_stats(call: CallbackQuery):
    data = load_data()
    if not is_admin(call.from_user.id, data):
        await call.answer("Ruxsat yo'q", show_alert=True)
        return
    total_users = len(data["users"])
    total_orders = len(data["orders"])
    await call.message.answer(
        f"📊 <b>Statistika</b>\n"
        f"• Foydalanuvchilar soni: <b>{total_users}</b>\n"
        f"• Jami zakazlar: <b>{total_orders}</b>\n"
        f"• Standart topshirish muddati: <b>{data['delivery_days']} kun</b>",
        parse_mode="HTML",
    )
    await call.answer()


@dp.callback_query(F.data == "adm_days")
async def cb_days_menu(call: CallbackQuery):
    data = load_data()
    if not is_admin(call.from_user.id, data):
        await call.answer("Ruxsat yo'q", show_alert=True)
        return
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="1 kun", callback_data="setdays_1"),
                InlineKeyboardButton(text="2 kun", callback_data="setdays_2"),
                InlineKeyboardButton(text="3 kun", callback_data="setdays_3"),
                InlineKeyboardButton(text="5 kun", callback_data="setdays_5"),
            ]
        ]
    )
    await call.message.answer(
        f"⏳ Hozirgi standart topshirish muddati: <b>{data['delivery_days']} kun</b>.\nYangi muddatni tanlang:",
        parse_mode="HTML",
        reply_markup=kb,
    )
    await call.answer()


@dp.callback_query(F.data.startswith("setdays_"))
async def cb_set_days(call: CallbackQuery):
    data = load_data()
    if not is_admin(call.from_user.id, data):
        await call.answer("Ruxsat yo'q", show_alert=True)
        return
    days = int(call.data.split("_")[1])
    data["delivery_days"] = days
    save_data(data)
    await call.message.edit_text(f"✅ Standart topshirish muddati <b>{days} kun</b> qilib o'zgartirildi.", parse_mode="HTML")
    await call.answer("Saqlandi")


@dp.callback_query(F.data == "adm_orders")
async def cb_adm_orders(call: CallbackQuery):
    data = load_data()
    if not is_admin(call.from_user.id, data):
        await call.answer("Ruxsat yo'q", show_alert=True)
        return
    if not data["orders"]:
        await call.message.answer("Hozircha zakazlar yo'q.")
        await call.answer()
        return

    for o in list(data["orders"].values())[-5:]:
        txt = (
            f"📦 <b>Zakaz #{o['id']}</b> — <b>{o['status']}</b>\n"
            f"👤 {o['user_name']} | 📞 <code>{o['phone']}</code>\n"
            f"🛍 {o['items_text']} ({o['total_text']})\n"
            f"🕒 Topshirilish: <b>{o['eta_text']}</b>"
        )
        await call.message.answer(txt, parse_mode="HTML", reply_markup=order_manage_kb(o["id"]))
    await call.answer()


@dp.callback_query(F.data.startswith("st_"))
async def cb_change_status(call: CallbackQuery):
    data = load_data()
    if not is_admin(call.from_user.id, data):
        await call.answer("Ruxsat yo'q", show_alert=True)
        return
    _, order_id, new_status = call.data.split("_", 2)
    order = data["orders"].get(order_id)
    if not order:
        await call.answer("Zakaz topilmadi", show_alert=True)
        return

    order["status"] = new_status
    save_data(data)

    try:
        await bot.send_message(
            order["user_id"],
            f"🔔 <b>Zakaz #{order_id} holati yangilandi:</b> <b>{new_status}</b>\n"
            f"🕒 Topshirilish vaqti: <b>{order['eta_text']}</b>",
            parse_mode="HTML",
        )
    except Exception:
        pass

    await call.answer(f"Holat: {new_status}")


@dp.callback_query(F.data.startswith("add1_") | F.data.startswith("add2_"))
async def cb_extend_eta(call: CallbackQuery):
    data = load_data()
    if not is_admin(call.from_user.id, data):
        await call.answer("Ruxsat yo'q", show_alert=True)
        return
    prefix, order_id = call.data.split("_", 1)
    add_days = 1 if prefix == "add1" else 2
    order = data["orders"].get(order_id)
    if not order:
        await call.answer("Zakaz topilmadi", show_alert=True)
        return

    order["eta_text"] = f"{order['eta_text']} (+{add_days} kun uzaytirildi)"
    save_data(data)

    try:
        await bot.send_message(
            order["user_id"],
            f"🕒 <b>Zakaz #{order_id} topshirish vaqti yangilandi:</b>\n"
            f"<b>{order['eta_text']}</b>",
            parse_mode="HTML",
        )
    except Exception:
        pass

    await call.answer(f"+{add_days} kun qo'shildi")


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
