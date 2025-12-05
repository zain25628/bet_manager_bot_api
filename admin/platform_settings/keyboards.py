from telegram import InlineKeyboardButton


def build_platform_settings_keyboard():
    keyboard = [
        [
            InlineKeyboardButton(
                text="إضافة منصة ➕",
                callback_data="add_platform",
            ),
            InlineKeyboardButton(
                text="تحديث منصة ✏️",
                callback_data="update_platform",
            ),
            InlineKeyboardButton(
                text="حذف منصة ✖️",
                callback_data="remove_platform",
            ),
        ],
    ]
    return keyboard


def build_update_platform_keyboard():
    keyboard = [
        [
            InlineKeyboardButton(
                "تحديث الاسم",
                callback_data="update_name",
            ),
            InlineKeyboardButton(
                "تعديل مجتمعات",
                callback_data="update_country_community_platforms",
            ),
        ],
        [
            InlineKeyboardButton(
                "تعديل سياسة انشاء الحسابات",
                callback_data="update_create_account_policy",
            ),
        ],
        [
            InlineKeyboardButton(
                "تعديل نسبة المنشورات",
                callback_data="update_posts_percentage",
            ),
        ],
        [
            InlineKeyboardButton(
                "تعديل باقة المنشورات",
                callback_data="update_posts_quota",
            ),
        ],
        [
            InlineKeyboardButton(
                "تعديل عدد المنشورات اليومية",
                callback_data="update_daily_quota",
            ),
        ],
    ]
    return keyboard
