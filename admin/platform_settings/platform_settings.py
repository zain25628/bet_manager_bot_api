from telegram import Chat, Update, InlineKeyboardMarkup
from telegram.ext import ContextTypes, CallbackQueryHandler, ConversationHandler
from admin.platform_settings.keyboards import build_platform_settings_keyboard
from common.keyboards import build_back_to_home_page_button
from custom_filters import Admin


async def platform_settings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        keyboard = build_platform_settings_keyboard()
        keyboard.append(build_back_to_home_page_button()[0])
        await update.callback_query.edit_message_text(
            text="إعدادات المنصات 🪄",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return ConversationHandler.END


platform_settings_handler = CallbackQueryHandler(
    platform_settings,
    "^platform_settings$|^back_to_platform_settings$",
)
