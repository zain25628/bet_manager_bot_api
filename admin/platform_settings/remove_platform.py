from telegram import Chat, Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, CallbackQueryHandler, ConversationHandler
from admin.platform_settings.platform_settings import platform_settings_handler
from admin.platform_settings.keyboards import build_platform_settings_keyboard
from common.keyboards import build_back_button, build_back_to_home_page_button
from common.back_to_home_page import back_to_admin_home_page_handler
from custom_filters import Admin
from start import admin_command
import models

CHOOSE_PLATFORM_ID_TO_REMOVE = 0


async def remove_platform(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        with models.session_scope() as s:
            if update.callback_query.data != "remove_platform":
                platform_id = int(update.callback_query.data.split("_")[-1])
                platform = s.get(models.Platform, platform_id)
                if platform:
                    country_community_platforms = (
                        s.query(models.CountryCommunityPlatform)
                        .filter_by(platform_id=platform_id)
                        .all()
                    )
                    for country_community_platform in country_community_platforms:
                        await context.bot.delete_forum_topic(
                            chat_id=country_community_platform.country_community_id,
                            message_thread_id=country_community_platform.topic_id,
                        )
                    s.delete(platform)
                    s.commit()
                    await update.callback_query.answer(
                        text="تمت إزالة المنصة بنجاح ✅",
                        show_alert=True,
                    )
            platforms = s.query(models.Platform).all()
            if not platforms:
                if update.callback_query.data != "remove_platform":
                    keyboard = build_platform_settings_keyboard()
                    keyboard.append(build_back_to_home_page_button()[0])
                    await update.callback_query.edit_message_text(
                        text="إعدادات المنصات 🪄",
                        reply_markup=InlineKeyboardMarkup(keyboard),
                    )
                else:
                    await update.callback_query.answer(
                        "لا توجد منصات لإزالتها.",
                        show_alert=True,
                    )
                return ConversationHandler.END
            platform_ids_keyboard = [
                [
                    InlineKeyboardButton(
                        text=platform.name,
                        callback_data=f"platform_{platform.id}",
                    ),
                ]
                for platform in platforms
            ]
        platform_ids_keyboard.append(build_back_button("back_to_platform_settings"))
        platform_ids_keyboard.append(build_back_to_home_page_button()[0])
        await update.callback_query.edit_message_text(
            text="اختر من القائمة أدناه المنصة التي تريد إزالتها.",
            reply_markup=InlineKeyboardMarkup(platform_ids_keyboard),
        )
        return CHOOSE_PLATFORM_ID_TO_REMOVE


remove_platform_handler = ConversationHandler(
    entry_points=[
        CallbackQueryHandler(
            callback=remove_platform,
            pattern="^remove_platform$",
        ),
    ],
    states={
        CHOOSE_PLATFORM_ID_TO_REMOVE: [
            CallbackQueryHandler(
                remove_platform,
                "^platform_",
            ),
        ]
    },
    fallbacks=[
        platform_settings_handler,
        admin_command,
        back_to_admin_home_page_handler,
    ],
)
