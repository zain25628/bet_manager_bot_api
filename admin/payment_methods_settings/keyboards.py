from telegram import InlineKeyboardButton
from enum import Enum


def build_payemnt_methods_settings_keyboard():
    return [
        [
            InlineKeyboardButton(
                text="إضافة ➕",
                callback_data="add_payemnt_method",
            ),
        ],
        [
            InlineKeyboardButton(
                text="عرض 👁️",
                callback_data="show_payemnt_methods",
            ),
        ],
        [
            InlineKeyboardButton(
                text="تعديل 🔄",
                callback_data="update_payemnt_method",
            ),
        ],
    ]


def build_edit_fields_keyboard(is_active: bool):
    return [
        [
            InlineKeyboardButton(
                "إلغاء تفعيل" if is_active else "تفعيل",
                callback_data=f"edit_status_{is_active}",
            )
        ],
        [
            InlineKeyboardButton(
                "الاسم",
                callback_data="edit_name",
            ),
            InlineKeyboardButton(
                "التفاصيل",
                callback_data="edit_details",
            ),
        ],
        [
            InlineKeyboardButton(
                "النوع",
                callback_data="edit_type",
            ),
            InlineKeyboardButton(
                "النمط",
                callback_data="edit_mode",
            ),
        ],
        [
            InlineKeyboardButton(
                "الدولة",
                callback_data="edit_country",
            )
        ],
        [
            InlineKeyboardButton(
                "حفظ التعديلات ✅",
                callback_data="confirm_update",
            )
        ],
        [
            InlineKeyboardButton(
                "حذف الوسيلة ❌",
                callback_data="delete_method",
            )
        ],
    ]


def build_selection_keyboard(pref: str, enm: Enum):
    keyboard = [
        [
            InlineKeyboardButton(
                text=e.value,
                callback_data=f"{pref}_{e.name}",
            ),
        ]
        for e in enm
    ]
    return keyboard
