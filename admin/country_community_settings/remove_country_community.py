from telegram import Chat, Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, CallbackQueryHandler, ConversationHandler
from admin.country_community_settings.country_community_settings import (
    country_community_settings_handler,
    country_community_settings,
)
from start import admin_command
import models
from common.keyboards import build_back_button, build_back_to_home_page_button
from common.back_to_home_page import back_to_admin_home_page_handler
from custom_filters import Admin

PLATFORM, COMMUNITY = range(2)


async def remove_country_community(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        with models.session_scope() as s:
            communities = s.query(models.CountryCommunity).filter_by().all()
            if not communities:
                await update.callback_query.answer(
                    text="لا توجد مجتمعات لإزالتها.",
                    show_alert=True,
                )
                return ConversationHandler.END
            keyboard = [
                *[
                    [
                        InlineKeyboardButton(
                            text=c.country.value,
                            callback_data=f"country_community_{c.id}",
                        ),
                    ]
                    for c in communities
                ],
                build_back_button("back_to_country_community_settings"),
                build_back_to_home_page_button()[0],
            ]
        await update.callback_query.edit_message_text(
            text="اختر من القائمة أدناه المجتمع الذي تريد إزالته.",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return COMMUNITY


async def choose_country_community(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        with models.session_scope() as s:
            country_community_id = int(update.callback_query.data.split("_")[-1])
            country_community = s.get(models.CountryCommunity, country_community_id)
            if country_community:
                s.delete(country_community)
                s.commit()
                await update.callback_query.answer(
                    text="تمت إزالة المجتمع بنجاح ✅",
                    show_alert=True,
                )
            country_communities = s.query(models.CountryCommunity).all()
            if not country_communities:
                return await country_community_settings(update, context)
            keyboard = [
                *[
                    [
                        InlineKeyboardButton(
                            text=c.country.value,
                            callback_data=f"country_community_{c.id}",
                        ),
                    ]
                    for c in country_communities
                ],
                build_back_button("back_to_country_community_settings"),
                build_back_to_home_page_button()[0],
            ]
        await update.callback_query.edit_message_text(
            text="اختر من القائمة أدناه المجتمع الذي تريد إزالته.",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return COMMUNITY


remove_country_community_handler = ConversationHandler(
    entry_points=[
        CallbackQueryHandler(
            callback=remove_country_community,
            pattern=r"^remove_country_community$",
        ),
    ],
    states={
        COMMUNITY: [
            CallbackQueryHandler(
                choose_country_community,
                r"^country_community_",
            ),
        ],
    },
    fallbacks=[
        country_community_settings_handler,
        back_to_admin_home_page_handler,
        admin_command,
    ],
)
