import os
import json
import asyncio
import logging
from aiogram import Bot, Dispatcher, F, types
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder
from aiogram.exceptions import TelegramBadRequest
from aiogram.client.default import DefaultBotProperties
from buttons import get_main_menu, get_payment_menu, get_cancel_menu, get_admin_menu, get_skip_video_menu
from utils import gen_code, gen_temp_id, create_ad_text

# ----- Xavfsizlik va Konfiguratsiya -----
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID"))
# Boshqa ID lar ham shu tarzda olinadi
ERKAK_KANAL_ID = int(os.getenv("ERKAK_KANAL_ID"))
AYOL_KANAL_ID = int(os.getenv("AYOL_KANAL_ID"))
YASHIRIN_KANAL = int(os.getenv("YASHIRIN_KANAL"))

# Logging sozlamalari
logging.basicConfig(level=logging.INFO)

# ----- MA'LUMOTLARNI SAQLASH -----
DATA_FILE = "approved_ads.json"

# Vaqtinchalik va tasdiqlangan e'lonlar uchun
pending_elons = {}
approved_ads = {}


def load_approved_ads():
    global approved_ads
    try:
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            approved_ads = json.load(f)
    except FileNotFoundError:
        approved_ads = {}


def save_approved_ad(data):
    approved_ads[data['code']] = data
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(approved_ads, f, ensure_ascii=False, indent=4)


# ----- STATE lar -----
class Form(StatesGroup):
    # Foydalanuvchi formasi holatlari
    hudud = State()
    jinsi = State()
    fish = State()
    yoshi = State()
    mahorat = State()
    masuliyat = State()
    vaqt = State()
    bosh_vaqt = State()
    qosimcha = State()
    maosh = State()
    tel = State()
    video = State()
    payment = State()
    admin_wait = State()  # Foydalanuvchi admin javobini kutadi


# Admin uchun yangi holatlar guruhi
class AdminForm(StatesGroup):
    editing_field = State()  # Admin qaysi maydonni tahrirlashni tanladi
    editing_value = State()  # Admin yangi qiymatni kiritadi
    adding_photo = State()  # Admin rasm qo'shadi
    searching_ad = State()   # Admin e'lonni kod orqali qidiradi


# ----- Bot va Dispatcher -----
bot = Bot(
    TOKEN,
    default=DefaultBotProperties(
        parse_mode=ParseMode.HTML
    )
)
dp = Dispatcher(storage=MemoryStorage())


# =================== FOYDALANUVCHI HANDLERLARI ===================

@dp.message(CommandStart())
async def start_handler(msg: types.Message):
    await msg.answer("Assalomu alaykum! E’lon berish uchun menyudan foydalaning.", reply_markup=get_main_menu())


@dp.message(F.text == "📝 E’lon berish")
async def elon_start_handler(msg: types.Message, state: FSMContext):
    logging.info(f"User {msg.from_user.id} started ad creation.")
    await msg.answer("📍 Hududni kiriting:", reply_markup=get_cancel_menu())
    await state.set_state(Form.hudud)


@dp.callback_query(F.data == "cancel_form")
async def cancel_handler(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("E'lon berish jarayoni bekor qilindi.")
    await callback.message.answer("Bosh menyudasiz.", reply_markup=get_main_menu())
    await callback.answer()


@dp.message(Form.hudud)
async def process_hudud(msg: types.Message, state: FSMContext):
    await state.update_data(hudud=msg.text)
    await msg.answer("Jinsi (Erkak / Ayol) ni kiriting:", reply_markup=get_cancel_menu())
    await state.set_state(Form.jinsi)


@dp.message(Form.jinsi)
async def process_jinsi(msg: types.Message, state: FSMContext):
    await state.update_data(jinsi=msg.text)
    await msg.answer("I. Sh. (Ism sharifni) kiriting:", reply_markup=get_cancel_menu())
    await state.set_state(Form.fish)


@dp.message(Form.fish)
async def process_fish(msg: types.Message, state: FSMContext):
    await state.update_data(fish=msg.text)
    await msg.answer("Yoshni kiriting:", reply_markup=get_cancel_menu())
    await state.set_state(Form.yoshi)


@dp.message(Form.yoshi)
async def process_yoshi(msg: types.Message, state: FSMContext):
    await state.update_data(yoshi=msg.text)
    await msg.answer("Kasbiy mahoratni kiriting:", reply_markup=get_cancel_menu())
    await state.set_state(Form.mahorat)


@dp.message(Form.mahorat)
async def process_mahorat(msg: types.Message, state: FSMContext):
    await state.update_data(mahorat=msg.text)
    await msg.answer("Mas’uliyat matnini kiriting:", reply_markup=get_cancel_menu())
    await state.set_state(Form.masuliyat)


@dp.message(Form.masuliyat)
async def process_masuliyat(msg: types.Message, state: FSMContext):
    await state.update_data(masuliyat=msg.text)
    await msg.answer("Ish tanlov vaqti:", reply_markup=get_cancel_menu())
    await state.set_state(Form.vaqt)


@dp.message(Form.vaqt)
async def process_vaqt(msg: types.Message, state: FSMContext):
    await state.update_data(vaqt=msg.text)
    await msg.answer("Bo‘sh vaqtlar:", reply_markup=get_cancel_menu())
    await state.set_state(Form.bosh_vaqt)


@dp.message(Form.bosh_vaqt)
async def process_bosh_vaqt(msg: types.Message, state: FSMContext):
    await state.update_data(bosh_vaqt=msg.text)
    await msg.answer("Qo‘shimcha kasb:", reply_markup=get_cancel_menu())
    await state.set_state(Form.qosimcha)


@dp.message(Form.qosimcha)
async def process_qosimcha(msg: types.Message, state: FSMContext):
    await state.update_data(qosimcha=msg.text)
    await msg.answer("Maosh:", reply_markup=get_cancel_menu())
    await state.set_state(Form.maosh)


@dp.message(Form.maosh)
async def process_maosh(msg: types.Message, state: FSMContext):
    await state.update_data(maosh=msg.text)
    await msg.answer("Telefon raqamini kiriting:", reply_markup=get_cancel_menu())
    await state.set_state(Form.tel)


@dp.message(Form.tel)
async def process_tel(msg: types.Message, state: FSMContext):
    await state.update_data(tel=msg.text)
    await msg.answer(
        "Iltimos, ishingiz aks etgan qisqa videoni yuboring. Agar video bo'lmasa, 'O'tkazib yuborish' tugmasini bosing.",
        reply_markup=get_skip_video_menu()
    )
    await state.set_state(Form.video)


@dp.message(Form.video, F.video | (F.text == "➡️ Videoni o'tkazib yuborish"))
async def process_video(msg: types.Message, state: FSMContext):
    if msg.video:
        await state.update_data(video_id=msg.video.file_id)

    await msg.answer(
        "Reklama narxi: 20 000 so‘m\nTo‘lov kartasi: 8600 XXXX XXXX XXXX\n\nTo‘lov chekini yuboring:",
        reply_markup=get_payment_menu()
    )
    await state.set_state(Form.payment)


@dp.message(Form.payment, F.photo | F.document)
async def payment_received_handler(msg: types.Message, state: FSMContext):
    user_data = await state.get_data()
    user_id = msg.from_user.id
    video_id = user_data.get('video_id')

    temp_id = gen_temp_id()

    # Ma'lumotlarni vaqtinchalik saqlash
    pending_elons[temp_id] = {
        "data": user_data,
        "user_id": user_id,
    }
    if video_id:
        pending_elons[temp_id]['video_id'] = video_id

    admin_keyboard = InlineKeyboardBuilder()
    admin_keyboard.button(text="✏️ Tahrirlash", callback_data=f"edit_{temp_id}")
    admin_keyboard.button(text="🖼 Rasm biriktirish", callback_data=f"attach_photo_{temp_id}")
    admin_keyboard.button(text="✔ Tasdiqlash", callback_data=f"approve_{temp_id}")
    admin_keyboard.button(text="❌ Rad etish", callback_data=f"reject_{temp_id}")
    admin_keyboard.adjust(2)

    admin_text = (
        f"🆕 <b>Yangi e’lon (tasdiqlash kutilmoqda)</b>\n\n"
        f"{create_ad_text(user_data)}\n\n"
        f"<b>To'lov cheki:</b>"
    )

    if video_id:
        await bot.send_video(ADMIN_ID, video_id, caption="Foydalanuvchi tomonidan yuborilgan video.")

    if msg.photo:
        admin_message = await bot.send_photo(ADMIN_ID, msg.photo[0].file_id, caption=admin_text,
                                             reply_markup=admin_keyboard.as_markup())
    elif msg.document:
        admin_message = await bot.send_document(ADMIN_ID, msg.document.file_id, caption=admin_text,
                                                reply_markup=admin_keyboard.as_markup())
    else:
        admin_message = await bot.send_message(ADMIN_ID, admin_text, reply_markup=admin_keyboard.as_markup())

    # Admin xabari ID sini saqlab qo'yamiz, keyin uni tahrirlash uchun
    pending_elons[temp_id]['admin_message_id'] = admin_message.message_id

    await msg.answer("E'loningiz adminga yuborildi. Tekshirib bo'lgach, sizga xabar beramiz.")
    await state.set_state(Form.admin_wait)


# =================== ADMIN HANDLERLARI ===================

@dp.message(Command("admin"), F.from_user.id == ADMIN_ID)
async def admin_panel_handler(msg: types.Message):
    await msg.answer("Salom, Admin paneldasiz.", reply_markup=get_admin_menu())


@dp.message(F.text == "🔎 Kod orqali qidirish", F.from_user.id == ADMIN_ID)
async def admin_search_start(msg: types.Message, state: FSMContext):
    await msg.answer("Iltimos, qidirish uchun e'lon kodini yuboring (masalan, E-12345).")
    await state.set_state(AdminForm.searching_ad)


@dp.message(AdminForm.searching_ad, F.from_user.id == ADMIN_ID)
async def admin_process_search(msg: types.Message, state: FSMContext):
    code = msg.text.strip()
    ad_data = approved_ads.get(code)

    if ad_data:
        ad_text = (
            f"<b>✅ E'lon topildi (Kod: {code})</b>\n\n"
            f"{create_ad_text(ad_data)}\n"
            f"📞 Tel: {ad_data.get('tel', 'N/A')}"
        )
        await msg.answer(ad_text)
    else:
        await msg.answer(f"❌ '{code}' kodli e'lon topilmadi.")

    await state.clear()


@dp.callback_query(F.data.startswith("edit_"), F.from_user.id == ADMIN_ID)
async def admin_start_edit(callback: types.CallbackQuery, state: FSMContext):
    temp_id = callback.data.split("_")[1]
    if temp_id not in pending_elons:
        await callback.answer("Xatolik: E'lon topilmadi.", show_alert=True)
        return

    await state.update_data(temp_id=temp_id)
    await callback.message.answer(
        "Qaysi maydonni tahrirlamoqchisiz? (masalan: fish, yoshi, maosh, hudud)",
        reply_markup=types.ForceReply(selective=True)
    )
    await state.set_state(AdminForm.editing_field)
    await callback.answer()


@dp.message(AdminForm.editing_field, F.from_user.id == ADMIN_ID, F.reply_to_message)
async def admin_process_edit_field(msg: types.Message, state: FSMContext):
    field_name = msg.text.lower().strip()
    state_data = await state.get_data()
    temp_id = state_data.get('temp_id')

    if not temp_id or temp_id not in pending_elons:
        await msg.answer("Xatolik: E'lon ma'lumotlari topilmadi. Jarayon qaytadan boshlang.")
        await state.clear()
        return

    valid_fields = ['hudud', 'jinsi', 'fish', 'yoshi', 'mahorat', 'masuliyat', 'vaqt', 'bosh_vaqt', 'qosimcha', 'maosh',
                    'tel']
    if field_name not in valid_fields:
        await msg.answer(f"Noto'g'ri maydon. Iltimos, quyidagilardan birini tanlang: {', '.join(valid_fields)}")
        return

    await state.update_data(field_name=field_name)
    await msg.answer(
        f"Endi '{field_name}' maydoni uchun yangi qiymatni kiriting:",
        reply_markup=types.ForceReply(selective=True)
    )
    await state.set_state(AdminForm.editing_value)


@dp.message(AdminForm.editing_value, F.from_user.id == ADMIN_ID, F.reply_to_message)
async def admin_process_edit_value(msg: types.Message, state: FSMContext):
    state_data = await state.get_data()
    temp_id = state_data.get('temp_id')
    field_name = state_data.get('field_name')
    new_value = msg.text

    if not temp_id or temp_id not in pending_elons:
        await msg.answer("Xatolik: E'lon ma'lumotlari topilmadi. Jarayon qaytadan boshlang.")
        await state.clear()
        return

    pending_elons[temp_id]['data'][field_name] = new_value
    updated_data = pending_elons[temp_id]['data']

    await msg.answer(f"✅ '{field_name}' maydoni muvaffaqiyatli yangilandi.")
    await state.clear()

    admin_keyboard = InlineKeyboardBuilder()
    admin_keyboard.button(text="✏️ Tahrirlash", callback_data=f"edit_{temp_id}")
    admin_keyboard.button(text="🖼 Rasm biriktirish", callback_data=f"attach_photo_{temp_id}")
    admin_keyboard.button(text="✔ Tasdiqlash", callback_data=f"approve_{temp_id}")
    admin_keyboard.button(text="❌ Rad etish", callback_data=f"reject_{temp_id}")
    admin_keyboard.adjust(2)

    updated_text = f"<b>✏️ E'lon yangilandi</b>\n\n{create_ad_text(updated_data)}"

    try:
        await bot.edit_message_text(
            chat_id=ADMIN_ID,
            message_id=pending_elons[temp_id]['admin_message_id'],
            text=updated_text,
            reply_markup=admin_keyboard.as_markup()
        )
    except TelegramBadRequest as e:
        logging.error(f"Could not edit message: {e}")
        await bot.send_message(ADMIN_ID, "Xabarni tahrirlab bo'lmadi, yangi xabar yuborilyapti.",
                               reply_markup=admin_keyboard.as_markup())
        await bot.send_message(ADMIN_ID, updated_text, reply_markup=admin_keyboard.as_markup())


@dp.callback_query(F.data.startswith("attach_photo_"), F.from_user.id == ADMIN_ID)
async def admin_attach_photo_start(callback: types.CallbackQuery, state: FSMContext):
    temp_id = callback.data.split("_")[2]
    if temp_id not in pending_elons:
        await callback.answer("Xatolik: E'lon topilmadi.", show_alert=True)
        return

    await state.update_data(temp_id=temp_id)
    await callback.message.answer("Iltimos, e'longa biriktiriladigan rasmni yuboring.")
    await state.set_state(AdminForm.adding_photo)
    await callback.answer()


@dp.message(AdminForm.adding_photo, F.from_user.id == ADMIN_ID, F.photo)
async def admin_process_photo(msg: types.Message, state: FSMContext):
    state_data = await state.get_data()
    temp_id = state_data.get('temp_id')

    if not temp_id or temp_id not in pending_elons:
        await msg.answer("Xatolik: E'lon ma'lumotlari topilmadi. Jarayon qaytadan boshlang.")
        await state.clear()
        return

    photo_id = msg.photo[-1].file_id
    pending_elons[temp_id]['photo_id'] = photo_id

    await msg.answer("✅ Rasm biriktirildi. Endi e'lonni tasdiqlashingiz mumkin.")
    await state.clear()


@dp.callback_query(F.data.startswith("approve_"), F.from_user.id == ADMIN_ID)
async def admin_approve(callback: types.CallbackQuery, state: FSMContext):
    temp_id = callback.data.split("_")[1]
    if temp_id not in pending_elons:
        await callback.answer("Xatolik: E'lon topilmadi.", show_alert=True)
        return

    elon_info = pending_elons.pop(temp_id)
    data = elon_info['data']
    user_id = elon_info['user_id']
    photo_id = elon_info.get('photo_id')
    video_id = elon_info.get('video_id')

    code = gen_code()
    data['code'] = code

    ad_text = create_ad_text(data, include_code=True)

    if photo_id:
        if "erkak" in data['jinsi'].lower():
            await bot.send_photo(ERKAK_KANAL_ID, photo=photo_id, caption=ad_text)
        else:
            await bot.send_photo(AYOL_KANAL_ID, photo=photo_id, caption=ad_text)
    elif video_id:
        if "erkak" in data['jinsi'].lower():
            await bot.send_video(ERKAK_KANAL_ID, video=video_id, caption=ad_text)
        else:
            await bot.send_video(AYOL_KANAL_ID, video=video_id, caption=ad_text)
    else:
        if "erkak" in data['jinsi'].lower():
            await bot.send_message(ERKAK_KANAL_ID, ad_text)
        else:
            await bot.send_message(AYOL_KANAL_ID, ad_text)

    await bot.send_message(YASHIRIN_KANAL, f"🔐 Kod: {code}\n\nIsmi: {data['fish']}\nTel: {data['tel']}")

    # E'lonni ma'lumotlar bazasiga saqlash
    save_approved_ad(data)

    await bot.send_message(user_id,
                           f"Tabriklaymiz! Sizning e'loningiz tasdiqlandi va kanallarga joylandi.\n\nE'lon kodingiz: <b>{code}</b>")

    await callback.message.edit_text("✅ E'lon tasdiqlandi va kanalga yuborildi.", reply_markup=None)
    await callback.answer("Tasdiqlandi!")


@dp.callback_query(F.data.startswith("reject_"), F.from_user.id == ADMIN_ID)
async def admin_reject(callback: types.CallbackQuery):
    temp_id = callback.data.split("_")[1]
    if temp_id not in pending_elons:
        await callback.answer("Xatolik: E'lon topilmadi.", show_alert=True)
        return

    elon_info = pending_elons.pop(temp_id)
    user_id = elon_info['user_id']

    await bot.send_message(user_id,
                           "Afsuski, sizning e'loningiz moderator tomonidan rad etildi. Iltimos, ma'lumotlarni tekshirib, qayta urinib ko'ring.")

    await callback.message.edit_text("❌ E'lon rad etildi.", reply_markup=None)
    await callback.answer("Rad etildi!")


# ----- ASOSIY ISHGA TUSHIRISH FUNKSIYASI -----
async def main():
    load_approved_ads()
    print("Bot ishga tushirilmoqda...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    if not TOKEN or not ADMIN_ID:
        print("Xatolik: .env faylida BOT_TOKEN yoki ADMIN_ID topilmadi.")
    else:
        try:
            asyncio.run(main())
        except KeyboardInterrupt:
            print("Bot to'xtatildi.")
