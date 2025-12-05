from telegram import InlineKeyboardButton


def build_country_community_settings_keyboard():
    keyboard = [
        [
            InlineKeyboardButton(
                text="إضافة مجتمع ➕",
                callback_data="add_country_community",
            ),
            InlineKeyboardButton(
                text="تحديث مجتمع ✏️",
                callback_data="update_country_community",
            ),
            InlineKeyboardButton(
                text="حذف مجتمع ❖",
                callback_data="remove_country_community",
            ),
        ],
    ]
    return keyboard


def build_update_country_community_keyboard():
    keyboard = [
        [
            InlineKeyboardButton(
                "تحديث ID المجموعة",
                callback_data="update_group_id",
            ),
            InlineKeyboardButton(
                "تحديث الدولة",
                callback_data="update_country",
            ),
            InlineKeyboardButton(
                "تحديث اللغة",
                callback_data="update_lang",
            ),
        ],
        [
            InlineKeyboardButton(
                "تحديث المنصات",
                callback_data="update_country_community_platforms",
            ),
        ],
    ]
    return keyboard
