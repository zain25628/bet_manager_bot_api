from telegram import InlineKeyboardButton


def build_process_deposit_options_keyboard(transaction_id: int):
    return [
        [
            InlineKeyboardButton(
                text="تأكيد ✅",
                callback_data=f"confirm_approve_deposit_{transaction_id}",
            ),
            InlineKeyboardButton(
                text="تعديل المبلغ ✏️",
                callback_data=f"edit_amount_deposit_{transaction_id}",
            ),
        ]
    ]


def build_process_transaction_keyboard(st: str, transaction_id: int):
    return [
        [
            InlineKeyboardButton(
                text="موافقة ✅",
                callback_data=f"approve_{st}_{transaction_id}",
            ),
            InlineKeyboardButton(
                text="رفض ❌",
                callback_data=f"decline_{st}_{transaction_id}",
            ),
        ]
    ]
