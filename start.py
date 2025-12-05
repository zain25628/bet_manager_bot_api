from telegram import Update, Chat, BotCommandScopeChat, Bot
from telegram.ext import (
    CommandHandler,
    ContextTypes,
    Application,
    ConversationHandler,
)
import models
from custom_filters import Admin
from common.decorators import check_if_user_banned_dec, add_new_user_dec
from common.keyboards import build_user_keyboard, build_admin_keyboard
from common.common import check_hidden_keyboard
from common.lang_dicts import *
from Config import Config
from transactions_manager.withdraw_deposit_listener.functions import (
    resume_timers_on_startup,
)


async def inits(app: Application):
    bot: Bot = app.bot
    tg_owner = await bot.get_chat(chat_id=Config.OWNER_ID)
    with models.session_scope() as s:
        owner = s.get(models.User, tg_owner.id)
        if not owner:
            s.add(
                models.User(
                    user_id=tg_owner.id,
                    username=tg_owner.username if tg_owner.username else "",
                    name=tg_owner.full_name,
                    is_admin=True,
                )
            )
    if not app.bot_data.get("required_deposit_fields", None):
        app.bot_data["required_deposit_fields"] = [
            "payment_method_id",
            "account_number",
            "receipt_id",
            "amount",
            "currency",
        ]
    if not app.bot_data.get("required_withdraw_fields", None):
        app.bot_data["required_withdraw_fields"] = [
            "payment_method_id",
            "account_number",
            "withdrawal_code",
            "payment_info",
        ]

    await resume_timers_on_startup()


async def set_commands(update: Update, context: ContextTypes.DEFAULT_TYPE):
    st_cmd = ("start", "start command")
    commands = [st_cmd]
    if Admin().filter(update):
        commands.append(("admin", "admin command"))
    await context.bot.set_my_commands(
        commands=commands, scope=BotCommandScopeChat(chat_id=update.effective_chat.id)
    )


@add_new_user_dec
@check_if_user_banned_dec
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE:
        await set_commands(update, context)
        lang = get_lang(update.effective_user.id)
        await update.message.reply_text(
            text=TEXTS[lang]["welcome_msg"],
            reply_markup=build_user_keyboard(lang),
        )
        return ConversationHandler.END


async def admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        await set_commands(update, context)
        await update.message.reply_text(
            text="أهلاً بك...",
            reply_markup=check_hidden_keyboard(context),
        )

        await update.message.reply_text(
            text="تعمل الآن كآدمن 🕹",
            reply_markup=build_admin_keyboard(),
        )
        return ConversationHandler.END


start_command = CommandHandler(command="start", callback=start)
admin_command = CommandHandler(command="admin", callback=admin)
