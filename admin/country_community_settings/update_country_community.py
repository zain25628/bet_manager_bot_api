from telegram import (
    Chat,
    Update,
    KeyboardButtonRequestChat,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
    KeyboardButton,
)
from telegram.ext import (
    ContextTypes,
    ConversationHandler,
    CallbackQueryHandler,
    MessageHandler,
    CommandHandler,
    filters,
)
from common.back_to_home_page import back_to_admin_home_page_handler
from common.keyboards import build_back_button, build_back_to_home_page_button
from admin.country_community_settings.country_community_settings import (
    country_community_settings_handler,
)
from admin.country_community_settings.keyboards import (
    build_update_country_community_keyboard,
)
from custom_filters import Admin
from start import admin_command
import models

(
    COMMUNITY,
    SHOW_DETAILS,
    UPDATE_GROUP_ID,
    UPDATE_COUNTRY,
    UPDATE_LANG,
    UPDATE_CURRENCY,
    UPDATE_PLATFORMS,
) = range(7)


async def update_country_community(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        with models.session_scope() as s:
            country_communities = s.query(models.CountryCommunity).all()
            if not country_communities:
                await update.callback_query.answer(
                    text="لا توجد مجتمعات بعد!",
                    show_alert=True,
                )
                return ConversationHandler.END
            keyboard = [
                *[
                    [
                        InlineKeyboardButton(
                            text=c.country.value,
                            callback_data=f"country_community_{c.id}",
                        )
                    ]
                    for c in country_communities
                ],
                build_back_button("back_to_country_community_settings"),
                build_back_to_home_page_button()[0],
            ]
        await update.callback_query.edit_message_text(
            text="اختر المجتمع:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return COMMUNITY



async def choose_country_community(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        if update.callback_query and update.callback_query.data.startswith(
            "country_community"
        ):
            country_community_id = int(update.callback_query.data.split("_")[-1])
            context.user_data["country_community_id"] = country_community_id
        else:
            country_community_id = context.user_data["country_community_id"]
        with models.session_scope() as s:
            country_community = s.get(models.CountryCommunity, country_community_id)
            keyboard = [
                *build_update_country_community_keyboard(),
                build_back_button("back_to_select_country_community"),
                build_back_to_home_page_button()[0],
            ]
            if update.callback_query:
                await update.callback_query.edit_message_text(
                    text=str(country_community),
                    reply_markup=InlineKeyboardMarkup(keyboard),
                )
            else:
                if update.message.text == "/back":
                    await update.message.reply_text(
                        text="تم الرجوع",
                        reply_markup=ReplyKeyboardRemove(),
                    )
                await update.message.reply_text(
                    text=str(country_community),
                    reply_markup=InlineKeyboardMarkup(keyboard),
                )
            return SHOW_DETAILS


back_to_select_country_community = update_country_community


async def ask_update_group_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        await update.callback_query.edit_message_text(
            text="اضغط على الزر أدناه لاختيار المجموعة أو /back للعودة.",
            reply_markup=ReplyKeyboardMarkup.from_button(
                KeyboardButton(
                    text="اختيار المجموعة 👥",
                    request_chat=KeyboardButtonRequestChat(
                        request_id=7, chat_is_channel=False
                    ),
                ),
                one_time_keyboard=True,
            ),
        )
        return UPDATE_GROUP_ID


async def save_update_group_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        if update.message.chat_shared:
            new_group_id = update.message.chat_shared.chat_id
        else:
            new_group_id = update.message.text.strip()
        try:
            chat = await context.bot.get_chat(chat_id=new_group_id)
            if not chat.is_forum:
                await update.message.reply_text(
                    text="يجب أن يكون المجمتع يدعم المواضيع"
                )
                return
            new_country_community_name = chat.title
        except Exception as e:
            await update.message.reply_text(
                text="لا يمكنني العثور على هذه المجموعة أو ليس لدي صلاحية لرؤيتها. تأكد أن البوت عضو في المجموعة."
            )
            return
        with models.session_scope() as s:
            country_community = s.get(
                models.CountryCommunity, context.user_data["country_community_id"]
            )
            country_community.id = new_group_id
            country_community.name = new_country_community_name
        await update.message.reply_text(
            text="تم تحديث ID المجموعة بنجاح ✅",
            reply_markup=ReplyKeyboardRemove(),
        )
        return await choose_country_community(update, context)


async def ask_update_country(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        keyboard = [
            *[
                [
                    InlineKeyboardButton(
                        text=c.value,
                        callback_data=f"update_country_community_country_{c.name}",
                    )
                ]
                for c in models.Country
            ],
            build_back_button("back_to_details"),
            build_back_to_home_page_button()[0],
        ]
        await update.callback_query.edit_message_text(
            text="اختر الدولة الجديدة:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return UPDATE_COUNTRY


async def save_update_country(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        new_country = update.callback_query.data.split("_")[-1]
        with models.session_scope() as s:
            country_community = s.get(
                models.CountryCommunity, context.user_data["country_community_id"]
            )
            country_community.country = new_country
        await update.callback_query.answer(
            text="تم تحديث الدولة بنجاح ✅",
            show_alert=True,
        )
        return await choose_country_community(update, context)


async def ask_update_lang(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        keyboard = [
            *[
                [
                    InlineKeyboardButton(
                        lang.value,
                        callback_data=f"update_country_community_lang_{lang.name}",
                    )
                ]
                for lang in models.Language
            ],
            build_back_button("back_to_details"),
            build_back_to_home_page_button()[0],
        ]
        await update.callback_query.edit_message_text(
            text="اختر اللغة الجديدة:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return UPDATE_LANG


async def save_update_lang(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        new_lang = update.callback_query.data.split("_")[-1]
        with models.session_scope() as s:
            country_community = s.get(
                models.CountryCommunity, context.user_data["country_community_id"]
            )
            country_community.lang = new_lang
        await update.callback_query.answer(
            text="تم تحديث اللغة بنجاح ✅",
            show_alert=True,
        )
        return await choose_country_community(update, context)


async def ask_update_currency(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        keyboard = [
            *[
                [
                    InlineKeyboardButton(
                        currency.value,
                        callback_data=f"update_country_community_currency_{currency.name}",
                    )
                ]
                for currency in models.Currency
            ],
            build_back_button("back_to_details"),
            build_back_to_home_page_button()[0],
        ]
        await update.callback_query.edit_message_text(
            text="اختر العملة:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return UPDATE_LANG


async def save_update_currency(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        new_currency = update.callback_query.data.split("_")[-1]
        with models.session_scope() as s:
            country_community = s.get(
                models.CountryCommunity, context.user_data["country_community_id"]
            )
            country_community.currency = new_currency
        await update.callback_query.answer(
            text="تم تحديث العملة بنجاح ✅",
            show_alert=True,
        )
        return await choose_country_community(update, context)


async def ask_update_country_community_platforms(
    update: Update, context: ContextTypes.DEFAULT_TYPE
):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        with models.session_scope() as s:
            country_community_platforms = (
                s.query(models.CountryCommunityPlatform)
                .filter_by(
                    country_community_id=context.user_data["country_community_id"]
                )
                .all()
            )
            country_community_platforms = [
                c.platform.name for c in country_community_platforms
            ]
            platforms = s.query(models.Platform).all()
            keyboard = [
                *[
                    [
                        InlineKeyboardButton(
                            f"{p.name} {'🟢' if p.name in country_community_platforms else '🔴'}",
                            callback_data=f"update_country_community_platform_{p.id}",
                        )
                    ]
                    for p in platforms
                ],
                build_back_button("back_to_details"),
                build_back_to_home_page_button()[0],
            ]
        await update.callback_query.edit_message_text(
            text="اختر المنصة:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return UPDATE_PLATFORMS


async def update_country_community_platforms(
    update: Update, context: ContextTypes.DEFAULT_TYPE
):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        platform_id = int(
            update.callback_query.data.replace("update_country_community_platform_", "")
        )
        with models.session_scope() as s:
            platform = s.get(models.Platform, platform_id)
            country_community_platform = (
                s.query(models.CountryCommunityPlatform)
                .filter_by(
                    country_community_id=context.user_data["country_community_id"],
                    platform_id=platform_id,
                )
                .first()
            )
            if not country_community_platform:
                topic = await context.bot.create_forum_topic(
                    chat_id=context.user_data["country_community_id"],
                    name=platform.name,
                )
                country_community_platform = models.CountryCommunityPlatform(
                    country_community_id=context.user_data["country_community_id"],
                    platform_id=platform.id,
                    topic_id=topic.message_thread_id,
                )
                s.add(country_community_platform)
            else:
                await context.bot.delete_forum_topic(
                    chat_id=context.user_data["country_community_id"],
                    message_thread_id=country_community_platform.topic_id,
                )
                s.delete(country_community_platform)
        await update.callback_query.answer(
            text="تم تحديث المنصات بنجاح ✅",
            show_alert=True,
        )
        return await choose_country_community(update, context)


back_to_details = choose_country_community

update_country_community_handler = ConversationHandler(
    entry_points=[
        CallbackQueryHandler(
            update_country_community,
            r"^update_country_community$",
        )
    ],
    states={
        COMMUNITY: [
            CallbackQueryHandler(
                choose_country_community,
                r"^country_community_",
            ),
        ],
        SHOW_DETAILS: [
            CallbackQueryHandler(
                ask_update_group_id,
                r"^update_group_id$",
            ),
            CallbackQueryHandler(
                ask_update_country,
                r"^update_country$",
            ),
            CallbackQueryHandler(
                ask_update_lang,
                r"^update_lang$",
            ),
            CallbackQueryHandler(
                ask_update_country_community_platforms,
                r"^update_country_community_platforms$",
            ),
        ],
        UPDATE_GROUP_ID: [
            MessageHandler(
                filters=filters.Regex(r"^-?[0-9]+$"),
                callback=save_update_group_id,
            ),
            MessageHandler(
                filters=filters.ChatType.PRIVATE & filters.StatusUpdate.CHAT_SHARED,
                callback=save_update_group_id,
            ),
        ],
        UPDATE_COUNTRY: [
            CallbackQueryHandler(
                save_update_country,
                r"^update_community_country_",
            ),
        ],
        UPDATE_LANG: [
            CallbackQueryHandler(
                save_update_lang,
                r"^update_community_lang_",
            ),
        ],
        UPDATE_CURRENCY: [
            CallbackQueryHandler(
                save_update_currency,
                r"^update_community_currency_",
            ),
        ],
        UPDATE_PLATFORMS: [
            CallbackQueryHandler(
                update_country_community_platforms,
                r"^update_country_community_platform_",
            )
        ],
    },
    fallbacks=[
        country_community_settings_handler,
        admin_command,
        back_to_admin_home_page_handler,
        CallbackQueryHandler(back_to_details, r"^back_to_details$"),
        CallbackQueryHandler(back_to_select_country_community, r"^back_to_select_country_community$"),
        CommandHandler("back", back_to_details),
    ],
)
