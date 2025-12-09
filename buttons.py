from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder


def get_main_menu():
    builder = ReplyKeyboardBuilder()
    builder.button(text="📝 E’lon berish")
    return builder.as_markup(resize_keyboard=True)


def get_payment_menu():
    builder = ReplyKeyboardBuilder()
    builder.button(text="📤 Chekni yuborish")
    return builder.as_markup(resize_keyboard=True)


def get_cancel_menu():
    builder = InlineKeyboardBuilder()
    builder.button(text="❌ Bekor qilish", callback_data="cancel_form")
    return builder.as_markup()


def get_admin_menu():
    builder = ReplyKeyboardBuilder()
    builder.button(text="🔎 Kod orqali qidirish")
    return builder.as_markup(resize_keyboard=True)


def get_skip_video_menu():
    builder = ReplyKeyboardBuilder()
    builder.button(text="➡️ Videoni o'tkazib yuborish")
    return builder.as_markup(resize_keyboard=True)
