from telegram import (
    Chat,
    Update,
    ReplyKeyboardRemove,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    KeyboardButtonRequestChat,
    ReplyKeyboardMarkup,
)
from telegram.ext import (
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    CallbackQueryHandler,
    CommandHandler,
    filters,
)
from common.keyboards import (
    build_admin_keyboard,
    build_back_button,
    build_back_to_home_page_button,
)
from common.back_to_home_page import back_to_admin_home_page_handler
from admin.country_community_settings.country_community_settings import (
    country_community_settings_handler,
)
from admin.country_community_settings.keyboards import (
    build_country_community_settings_keyboard,
)
from start import admin_command
import models
from custom_filters import Admin

GROUP_ID, COUNTRY, LANG, CURRENCY, PLATFORMS = range(5)


async def add_country_community(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        await update.callback_query.delete_message()
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="اضغط على الزر أدناه لاختيار المجموعة أو /back للعودة إلى الخطوة السابقة.",
            reply_markup=ReplyKeyboardMarkup.from_button(
                KeyboardButton(
                    text="اختيار المجموعة 👥",
                    request_chat=KeyboardButtonRequestChat(
                        request_id=6, chat_is_channel=False
                    ),
                ),
                one_time_keyboard=True,
                resize_keyboard=True,
            ),
        )
        return GROUP_ID


async def back_to_country_community_settings_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        keyboard = build_country_community_settings_keyboard()
        keyboard.append(build_back_to_home_page_button()[0])
        await update.message.reply_text(
            text="تم الرجوع",
            reply_markup=ReplyKeyboardRemove(),
        )
        await update.message.reply_text(
            text="إعدادات المجتمعات 🪄",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return ConversationHandler.END


async def get_group_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        if not update.callback_query:
            if update.message.chat_shared:
                group_id = update.message.chat_shared.chat_id
            else:
                group_id = int(update.message.text)
            try:
                chat = await context.bot.get_chat(chat_id=group_id)
                if not chat.is_forum:
                    await update.message.reply_text(
                        text="يجب أن يكون المجمتع يدعم المواضيع"
                    )
                    return

                with models.session_scope() as s:
                    country_community = (
                        s.query(models.CountryCommunity).filter_by(id=group_id).first()
                    )
                    if country_community:
                        await update.message.reply_text(
                            text="هذا المجتمع موجود بالفعل ❗️"
                        )
                        return

                context.user_data["country_community_name"] = chat.title
                context.user_data["group_id"] = group_id
            except Exception as e:
                await update.message.reply_text(
                    text="لا يمكنني العثور على هذه المجموعة أو ليس لدي صلاحية لرؤيتها. تأكد أن البوت عضو في المجموعة."
                )
                return
            await update.message.reply_text(
                text="تم التعرف على المجموعة",
                reply_markup=ReplyKeyboardRemove(),
            )
        keyboard = [
            *[
                [
                    InlineKeyboardButton(
                        text=c.value,
                        callback_data=f"country_community_country_{c.name}",
                    )
                ]
                for c in models.Country
            ],
            build_back_button("back_to_get_group_id"),
            build_back_to_home_page_button()[0],
        ]
        await update.message.reply_text(
            text="اختر الدولة",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return COUNTRY


back_to_get_group_id = add_country_community


async def select_country(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        if not update.callback_query.data.startswith("back"):
            context.user_data["country"] = update.callback_query.data.split("_")[-1]
        keyboard = [
            *[
                [
                    InlineKeyboardButton(
                        lang.value,
                        callback_data=f"country_community_lang_{lang.name}",
                    )
                ]
                for lang in models.Language
            ],
            build_back_button("back_to_get_country"),
            build_back_to_home_page_button()[0],
        ]
        await update.callback_query.edit_message_text(
            text="اختر اللغة:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return LANG


back_to_get_country = get_group_id


async def select_lang(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        if not update.callback_query.data.startswith("back"):
            context.user_data["lang"] = update.callback_query.data.replace(
                "country_community_lang_", ""
            )
        keyboard = [
            *[
                [
                    InlineKeyboardButton(
                        currency.value,
                        callback_data=f"country_community_currency_{currency.name}",
                    )
                ]
                for currency in models.Currency
            ],
            build_back_button("back_to_get_lang"),
            build_back_to_home_page_button()[0],
        ]
        await update.callback_query.edit_message_text(
            text="اختر العملة:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return CURRENCY


back_to_get_lang = select_country


async def select_currency(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        if not update.callback_query.data.startswith("back"):
            currency = update.callback_query.data.replace(
                "country_community_currency_", ""
            )
            context.user_data["currency"] = currency
            context.user_data["platforms"] = []
        with models.session_scope() as s:
            platforms = s.query(models.Platform).all()
            if not platforms:
                country_community = models.CountryCommunity(
                    id=context.user_data["group_id"],
                    name=context.user_data["country_community_name"],
                    country=context.user_data["country"],
                    currency=context.user_data["currency"],
                    lang=models.Language[context.user_data["lang"]],
                )
                s.add(country_community)
                s.commit()
                await update.callback_query.edit_message_text(
                    text="تمت إضافة المجتمع بنجاح ✅",
                    reply_markup=build_admin_keyboard(),
                )
                return ConversationHandler.END
            keyboard = [
                [
                    InlineKeyboardButton(
                        text=f"{p.name} {'🟢' if p.id in context.user_data['platforms'] else '🔴'}",
                        callback_data=f"country_community_platform_{p.id}",
                    )
                ]
                for p in platforms
            ]
            keyboard.append(build_back_button("back_to_select_currency"))
            keyboard.append(build_back_to_home_page_button()[0])
        await update.callback_query.edit_message_text(
            text="اختر المنصات التي تريد فتح مواضيع لها في هذا المجتمع",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return PLATFORMS


back_to_select_currency = select_lang


async def toggle_platform(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        platform_id = int(
            update.callback_query.data.replace("country_community_platform_", "")
        )
        if platform_id in context.user_data["platforms"]:
            context.user_data["platforms"].remove(platform_id)
        else:
            context.user_data["platforms"].append(platform_id)

        with models.session_scope() as s:
            platforms = s.query(models.Platform).all()
            keyboard = [
                [
                    InlineKeyboardButton(
                        text=f"{p.name} {'🟢' if p.id in context.user_data['platforms'] else '🔴'}",
                        callback_data=f"country_community_platform_{p.id}",
                    )
                ]
                for p in platforms
            ]
            keyboard.append(
                [
                    InlineKeyboardButton(
                        text="تم ✅",
                        callback_data="done_choosing_platforms",
                    )
                ]
            )
            keyboard.append(build_back_button())
            keyboard.append(build_back_to_home_page_button()[0])
        await update.callback_query.edit_message_text(
            text="اختر المنصات التي تريد فتح مواضيع لها في هذا المجتمع",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return PLATFORMS


async def done_choosing_platforms(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):

        with models.session_scope() as s:
            country_community = models.CountryCommunity(
                id=context.user_data["group_id"],
                name=context.user_data["country_community_name"],
                country=context.user_data["country"],
                currency=context.user_data["currency"],
                lang=models.Language[context.user_data["lang"]],
            )
            s.add(country_community)
            s.commit()
            for p in context.user_data["platforms"]:
                topic = await context.bot.create_forum_topic(
                    chat_id=country_community.id, name=p.name
                )
                country_community_platform = models.CountryCommunityPlatform(
                    country_community_id=country_community.id,
                    platform_id=p.id,
                    topic_id=topic.message_thread_id,
                )
                s.add(country_community_platform)
        await update.callback_query.edit_message_text(
            text="تمت إضافة المجتمع بنجاح ✅",
            reply_markup=build_admin_keyboard(),
        )
        return ConversationHandler.END


add_country_community_handler = ConversationHandler(
    entry_points=[
        CallbackQueryHandler(
            add_country_community,
            r"^add_country_community$",
        )
    ],
    states={
        GROUP_ID: [
            MessageHandler(
                filters=filters.Regex(r"^-?[0-9]+$"),
                callback=get_group_id,
            ),
            MessageHandler(
                filters=filters.ChatType.PRIVATE & filters.StatusUpdate.CHAT_SHARED,
                callback=get_group_id,
            ),
        ],
        COUNTRY: [
            CallbackQueryHandler(
                select_country,
                r"^country_community_country_",
            )
        ],
        LANG: [
            CallbackQueryHandler(
                select_lang,
                r"^country_community_lang_",
            )
        ],
        CURRENCY: [
            CallbackQueryHandler(
                select_currency,
                r"country_community_currency_",
            )
        ],
        PLATFORMS: [
            CallbackQueryHandler(
                toggle_platform,
                r"^country_community_platform_",
            ),
            CallbackQueryHandler(
                done_choosing_platforms,
                r"^done_choosing_platforms$",
            ),
        ],
    },
    fallbacks=[
        admin_command,
        back_to_admin_home_page_handler,
        CallbackQueryHandler(back_to_get_country, r"^back_to_get_country$"),
        CallbackQueryHandler(back_to_get_group_id, r"^back_to_get_group_id$"),
        CallbackQueryHandler(back_to_get_lang, r"^back_to_get_lang$"),
        CallbackQueryHandler(back_to_select_currency, r"^back_to_select_currency$"),
        CommandHandler("back", back_to_country_community_settings_command),
    ],
)
