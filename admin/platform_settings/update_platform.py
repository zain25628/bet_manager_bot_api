from telegram import Update, Chat, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import (
    ContextTypes,
    ConversationHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
)
from common.keyboards import (
    build_back_button,
    build_back_to_home_page_button,
    build_keyboard,
)
from common.back_to_home_page import back_to_admin_home_page_handler
from admin.platform_settings.platform_settings import platform_settings_handler
from admin.platform_settings.keyboards import build_update_platform_keyboard
from custom_filters import Admin
from start import admin_command
import models

(
    PLATFORM,
    SHOW_DETAILS,
    UPDATE_NAME,
    UPDATE_POLICY,
    UPDATE_POSTS_PERCENTAGE,
    UPDATE_POSTS_QUOTA,
    UPDATE_DAILY_QUOTA,
    OPEN_COUNTRY_COMMUNITY_PLATFORM_TOPIC,
) = range(8)


async def update_platform(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        with models.session_scope() as s:
            platforms = s.query(models.Platform).all()
            if not platforms:
                await update.callback_query.answer(
                    "لا توجد منصات لتحديثها.", show_alert=True
                )
                return ConversationHandler.END
            buttons = [
                [InlineKeyboardButton(p.name, callback_data=f"platform_{p.id}")]
                for p in platforms
            ]
        buttons.append(build_back_button("back_to_platform_settings"))
        buttons.append(build_back_to_home_page_button()[0])
        await update.callback_query.edit_message_text(
            text="اختر المنصة:",
            reply_markup=InlineKeyboardMarkup(buttons),
        )
        return PLATFORM


async def choose_platform(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        if update.callback_query and update.callback_query.data.startswith("platform"):
            platform_id = int(update.callback_query.data.split("_")[-1])
            context.user_data["platform_id"] = platform_id
        else:
            platform_id = context.user_data["platform_id"]
        with models.session_scope() as s:
            platform = s.get(models.Platform, platform_id)
            keyboard = [
                *build_update_platform_keyboard(),
                build_back_button("back_to_select_platform"),
                build_back_to_home_page_button()[0],
            ]
            if update.callback_query:
                await update.callback_query.edit_message_text(
                    text=str(platform),
                    reply_markup=InlineKeyboardMarkup(keyboard),
                )
            else:
                await update.message.reply_text(
                    text=str(platform),
                    reply_markup=InlineKeyboardMarkup(keyboard),
                )
            return SHOW_DETAILS


back_to_select_platform = update_platform


async def ask_update_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        await update.callback_query.edit_message_text(
            text="أدخل الاسم الجديد:",
            reply_markup=InlineKeyboardMarkup(
                [
                    build_back_button("back_to_details"),
                    build_back_to_home_page_button()[0],
                ]
            ),
        )
        return UPDATE_NAME


async def save_update_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        new_name = update.message.text.strip()
        platform_id = context.user_data["platform_id"]
        with models.session_scope() as s:
            country_community_platforms = (
                s.query(models.CountryCommunityPlatform)
                .filter_by(platform_id=platform_id)
                .all()
            )
            platform = s.get(models.Platform, platform_id)
            platform.name = new_name
            for country_community_platform in country_community_platforms:
                await context.bot.edit_forum_topic(
                    chat_id=country_community_platform.country_community_id,
                    message_thread_id=country_community_platform.topic_id,
                    name=new_name,
                )
        await update.message.reply_text(text="تم تحديث الاسم بنجاح ✅")
        return await choose_platform(update, context)


async def ask_update_policy(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        keyboard = [
            *[
                [
                    InlineKeyboardButton(
                        p.value,
                        callback_data=f"update_platform_create_account_policy_{p.name}",
                    )
                ]
                for p in models.Policy
            ],
            build_back_button("back_to_details"),
            build_back_to_home_page_button()[0],
        ]
        await update.callback_query.edit_message_text(
            text="اختر سياسة انشاء الحسابات",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return UPDATE_POLICY


async def save_update_policy(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        platform_id = context.user_data["platform_id"]
        new_policy = update.callback_query.data.replace(
            "update_platform_create_account_policy_", ""
        )
        with models.session_scope() as s:
            platform = s.get(models.Platform, platform_id)
            platform.create_account_policy = new_policy
        await update.callback_query.edit_message_text(
            text="تم تحديث سياسة انشاء الحسابات بنجاح ✅"
        )
        return await choose_platform(update, context)


async def ask_update_posts_percentage(
    update: Update, context: ContextTypes.DEFAULT_TYPE
):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        await update.callback_query.edit_message_text(
            text="أرسل النسبة الجديدة",
            reply_markup=InlineKeyboardMarkup(
                [
                    build_back_button("back_to_details"),
                    build_back_to_home_page_button()[0],
                ]
            ),
        )
        return UPDATE_POSTS_PERCENTAGE


async def save_update_posts_percentage(
    update: Update, context: ContextTypes.DEFAULT_TYPE
):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        new_percentage = float(update.message.text)
        platform_id = context.user_data["platform_id"]
        with models.session_scope() as s:
            platform = s.get(models.Platform, platform_id)
            platform.posts_percentage = new_percentage
            if new_percentage == 0:
                platform.is_sponsor = False
        await update.message.reply_text(text="تم تحديث نسبة المنشورات بنجاح ✅")
        return await choose_platform(update, context)


async def ask_update_posts_quota(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        platform_id = context.user_data["platform_id"]
        with models.session_scope() as s:
            platform = s.get(models.Platform, platform_id)
            if platform.is_sponsor:
                await update.callback_query.answer(
                    text="هذه الشركة راعية وتملك نسبة من المنشورات، لا يمكنك تخصيص عدد محدد من المنشورات لها ❗️",
                    show_alert=True,
                )
                return
        await update.callback_query.edit_message_text(
            text="أرسل عدد المنشورات",
            reply_markup=InlineKeyboardMarkup(
                [
                    build_back_button("back_to_details"),
                    build_back_to_home_page_button()[0],
                ]
            ),
        )
        return UPDATE_POSTS_QUOTA


async def save_update_posts_quota(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        new_quota = int(update.message.text)
        platform_id = context.user_data["platform_id"]
        with models.session_scope() as s:
            platform = s.get(models.Platform, platform_id)
            platform.posts_quota = new_quota
            if new_quota == 0:
                platform.daily_quota = 0
        await update.message.reply_text(text="تم تحديث باقة المنشورات بنجاح ✅")
        return await choose_platform(update, context)


async def ask_update_daily_quota(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        platform_id = context.user_data["platform_id"]
        with models.session_scope() as s:
            platform = s.get(models.Platform, platform_id)
            if platform.is_sponsor:
                await update.callback_query.answer(
                    text="هذه الشركة راعية وتملك نسبة من المنشورات، لا يمكنك تخصيص عدد محدد من المنشورات لها ❗️",
                    show_alert=True,
                )
                return
            elif not platform.posts_quota:
                await update.callback_query.answer(
                    text="لا تملك هذه الشركة باقة منشورات ❗️",
                    show_alert=True,
                )
                return

        await update.callback_query.edit_message_text(
            text="أرسل عدد المنشورات اليومية",
            reply_markup=InlineKeyboardMarkup(
                [
                    build_back_button("back_to_details"),
                    build_back_to_home_page_button()[0],
                ]
            ),
        )
        return UPDATE_DAILY_QUOTA


async def save_update_daily_quota(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        new_quota = int(update.message.text)
        platform_id = context.user_data["platform_id"]
        with models.session_scope() as s:
            platform = s.get(models.Platform, platform_id)
            platform.daily_quota = new_quota
        await update.message.reply_text(text="تم تحديث عدد المنشورات اليومية بنجاح ✅")
        return await choose_platform(update, context)


async def ask_open_country_community_platform_topic(
    update: Update, context: ContextTypes.DEFAULT_TYPE
):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        platform_id = context.user_data["platform_id"]
        with models.session_scope() as s:
            country_communities = s.query(models.CountryCommunity).all()
            country_community_platforms = (
                s.query(models.CountryCommunityPlatform)
                .filter_by(platform_id=platform_id)
                .all()
            )
            keyboard = build_keyboard(
                columns=1,
                texts=[
                    f"{c.name} {'🟢' if c.id in [cp.country_community_id for cp in country_community_platforms] else '🔴'}"
                    for c in country_communities
                ],
                buttons_data=[
                    f"country_community_platform_{c.id}" for c in country_communities
                ],
            )
            keyboard.append(build_back_button("back_to_details"))
            keyboard.append(build_back_to_home_page_button()[0])
        await update.callback_query.edit_message_text(
            text="اختر المجتمع 👥",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return OPEN_COUNTRY_COMMUNITY_PLATFORM_TOPIC


async def open_country_community_platform_topic(
    update: Update, context: ContextTypes.DEFAULT_TYPE
):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        platform_id = context.user_data["platform_id"]
        country_community_id = int(update.callback_query.data.split("_")[-1])
        with models.session_scope() as s:
            platform = s.get(models.Platform, platform_id)
            country_community_platform = (
                s.query(models.CountryCommunityPlatform)
                .filter_by(
                    platform_id=platform_id, country_community_id=country_community_id
                )
                .first()
            )
            if not country_community_platform:
                topic = await context.bot.create_forum_topic(
                    chat_id=country_community_id, name=platform.name
                )
                country_community_platform = models.CountryCommunityPlatform(
                    country_community_id=country_community_id,
                    platform_id=platform.id,
                    topic_id=topic.message_thread_id,
                )
                s.add(country_community_platform)
            else:
                await context.bot.delete_forum_topic(
                    chat_id=country_community_id,
                    message_thread_id=country_community_platform.topic_id,
                )
                s.delete(country_community_platform)

        await update.callback_query.edit_message_text(text="تم تحديث مجتمعات المنصة ✅")
        return await choose_platform(update, context)


back_to_details = choose_platform

update_platform_handler = ConversationHandler(
    entry_points=[
        CallbackQueryHandler(
            update_platform,
            "^update_platform$",
        )
    ],
    states={
        PLATFORM: [
            CallbackQueryHandler(
                choose_platform,
                r"^platform_[0-9]+$",
            )
        ],
        SHOW_DETAILS: [
            CallbackQueryHandler(
                ask_update_name,
                r"^update_name$",
            ),
            CallbackQueryHandler(
                ask_update_name,
                r"^update_create_account_policy$",
            ),
            CallbackQueryHandler(
                ask_open_country_community_platform_topic,
                r"^update_country_community_platforms$",
            ),
            CallbackQueryHandler(
                ask_update_posts_percentage,
                r"^update_posts_percentage$",
            ),
            CallbackQueryHandler(
                ask_update_posts_quota,
                r"^update_posts_quota$",
            ),
            CallbackQueryHandler(
                ask_update_daily_quota,
                r"^update_daily_quota$",
            ),
        ],
        UPDATE_NAME: [
            MessageHandler(
                filters=filters.TEXT & ~filters.COMMAND,
                callback=save_update_name,
            ),
        ],
        UPDATE_POLICY: [
            CallbackQueryHandler(
                save_update_policy,
                r"update_platform_create_account_policy_",
            )
        ],
        UPDATE_POSTS_PERCENTAGE: [
            MessageHandler(
                filters=filters.Regex(r"^[0-9]+$"),
                callback=save_update_posts_percentage,
            ),
        ],
        UPDATE_POSTS_QUOTA: [
            MessageHandler(
                filters=filters.Regex(r"^[0-9]+$"),
                callback=save_update_posts_quota,
            ),
        ],
        UPDATE_DAILY_QUOTA: [
            MessageHandler(
                filters=filters.Regex(r"^[0-9]+$"),
                callback=save_update_daily_quota,
            ),
        ],
        OPEN_COUNTRY_COMMUNITY_PLATFORM_TOPIC: [
            CallbackQueryHandler(
                open_country_community_platform_topic,
                r"^country_community_platform_",
            )
        ],
    },
    fallbacks=[
        platform_settings_handler,
        back_to_admin_home_page_handler,
        admin_command,
        CallbackQueryHandler(back_to_details, r"^back_to_details$"),
        CallbackQueryHandler(back_to_select_platform, r"^back_to_select_platform$"),
    ],
)
