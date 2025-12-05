from telegram import Chat, Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import (
    ContextTypes,
    ConversationHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
)
from custom_filters import Admin
from admin.payment_methods_settings.keyboards import (
    build_payemnt_methods_settings_keyboard,
    build_selection_keyboard,
    build_edit_fields_keyboard,
)
from common.back_to_home_page import back_to_admin_home_page_handler
from start import admin_command
from common.keyboards import (
    build_back_button,
    build_back_to_home_page_button,
    build_admin_keyboard,
)
import sqlalchemy as sa
import models


NAME, COUNTRY, DETAILS, TYPE, MODE = range(5)


async def open_settings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        keyboard = build_payemnt_methods_settings_keyboard()
        keyboard.append(build_back_to_home_page_button()[0])
        await update.callback_query.edit_message_text(
            text="إعدادات وسائل الدفع",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return ConversationHandler.END


async def add_payment_method(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        back_buttons = [
            build_back_button(data="back_to_payment_method_settings"),
            build_back_to_home_page_button()[0],
        ]
        await update.callback_query.edit_message_text(
            text="أرسل اسم وسيلة الدفع",
            reply_markup=InlineKeyboardMarkup(back_buttons),
        )
        return NAME


back_to_payment_method_settings = open_settings


async def get_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        keyboard = [
            *build_selection_keyboard(pref="country", enm=models.Country),
            build_back_button(data="back_to_get_name"),
            build_back_to_home_page_button()[0],
        ]
        if update.message:
            name = update.message.text
            with models.session_scope() as s:

                payment_method = (
                    s.query(models.PaymentMethod).filter_by(name=name.lower()).first()
                )

                if payment_method:
                    await update.message.reply_text(
                        text=f"<b>{name}</b> مضافة بالفعل ❗️"
                    )
                    return
            context.user_data["payment_method_name"] = name
            await update.message.reply_text(
                text="اختر الدولة الخاصة بوسيلة الدفع",
                reply_markup=InlineKeyboardMarkup(keyboard),
            )
        else:
            await update.callback_query.edit_message_text(
                text="اختر الدولة الخاصة بوسيلة الدفع",
                reply_markup=InlineKeyboardMarkup(keyboard),
            )
        return COUNTRY


back_to_get_name = add_payment_method


async def choose_country(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        if not update.callback_query.data.startswith("back"):
            country = update.callback_query.data.replace("country_", "")
            context.user_data["payment_method_country"] = country
        back_buttons = [
            build_back_button(data="back_to_get_country"),
            build_back_to_home_page_button()[0],
        ]
        await update.callback_query.edit_message_text(
            text="أرسل تفاصيل وسيلة الدفع مثل رقم الحساب البنكي و رقم IBAN",
            reply_markup=InlineKeyboardMarkup(back_buttons),
        )
        return DETAILS


back_to_get_country = get_name


async def get_details(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        keyboard = [
            *build_selection_keyboard(pref="type", enm=models.PaymentMethodType),
            build_back_button(data="back_to_get_details"),
            build_back_to_home_page_button()[0],
        ]
        if update.message:
            details = update.message.text
            context.user_data["payment_method_details"] = details
            await update.message.reply_text(
                text="اختر نوع هذه الوسيلة", reply_markup=InlineKeyboardMarkup(keyboard)
            )
        else:
            await update.callback_query.edit_message_text(
                text="اختر نوع هذه الوسيلة", reply_markup=InlineKeyboardMarkup(keyboard)
            )
        return TYPE


back_to_get_details = choose_country


async def choose_type(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        keyboard = [
            *build_selection_keyboard(pref="mode", enm=models.PaymentMethodMode),
            build_back_button(data="back_to_choose_type"),
            build_back_to_home_page_button()[0],
        ]
        if not update.callback_query.data.startswith("start"):
            t = update.callback_query.data.replace("type_", "")
            context.user_data["payment_method_type"] = t

        await update.callback_query.edit_message_text(
            text="اختر نمط معالجة الإيداع",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )

        return MODE


back_to_choose_type = get_details


async def choose_mode(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        mode = update.callback_query.data.replace("mode_", "")
        with models.session_scope() as s:
            payment_method = models.PaymentMethod(
                name=context.user_data["payment_method_name"],
                details=context.user_data["payment_method_details"],
                type=context.user_data["payment_method_type"],
                mode=mode,
                country=context.user_data.get("payment_method_country", "uae"),
            )
            s.add(payment_method)
            s.commit()
        await update.callback_query.edit_message_text(
            text="تمت إضافة وسيلة الدفع بنجاح ✅",
            reply_markup=build_admin_keyboard(),
        )
        return ConversationHandler.END


payment_method_settings_handler = CallbackQueryHandler(
    open_settings,
    r"^payment_methods_settings$",
)


add_payment_method_handler = ConversationHandler(
    entry_points=[
        CallbackQueryHandler(
            add_payment_method,
            r"^add_payemnt_method$",
        ),
    ],
    states={
        NAME: [
            MessageHandler(
                filters=filters.TEXT & ~filters.COMMAND,
                callback=get_name,
            ),
        ],
        COUNTRY: [
            CallbackQueryHandler(
                choose_country,
                r"^country_",
            ),
        ],
        DETAILS: [
            MessageHandler(
                filters=filters.TEXT & ~filters.COMMAND,
                callback=get_details,
            ),
        ],
        TYPE: [
            CallbackQueryHandler(
                choose_type,
                r"^type_",
            ),
        ],
        MODE: [
            CallbackQueryHandler(
                choose_mode,
                r"^mode_",
            )
        ],
    },
    fallbacks=[
        admin_command,
        back_to_admin_home_page_handler,
        payment_method_settings_handler,
        CallbackQueryHandler(
            back_to_payment_method_settings, r"^$back_to_payment_method_settings"
        ),
        CallbackQueryHandler(back_to_get_name, r"^back_to_get_name$"),
        CallbackQueryHandler(back_to_get_country, r"^back_to_get_country$"),
        CallbackQueryHandler(back_to_get_details, r"^back_to_get_details$"),
        CallbackQueryHandler(back_to_choose_type, r"^back_to_choose_type$"),
    ],
)


(
    SELECT_COUNTRY,
    SELECT_METHOD,
    CHOOSE_FIELD,
    EDIT_NAME,
    EDIT_DETAILS,
    EDIT_TYPE,
    EDIT_MODE,
    EDIT_COUNTRY,
    CONFIRM_UPDATE,
) = range(9)


async def start_update_payment_method(
    update: Update, context: ContextTypes.DEFAULT_TYPE
):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        keyboard = [
            *build_selection_keyboard(pref="country", enm=models.Country),
            build_back_button(data="back_to_payment_method_settings"),
            build_back_to_home_page_button()[0],
        ]
        await update.callback_query.edit_message_text(
            text="اختر الدولة لتعديل وسائل الدفع",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return SELECT_COUNTRY


async def select_country(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        if not update.callback_query.data.startswith("back"):
            country = update.callback_query.data.replace("country_", "")
            context.user_data["update_country"] = country
        else:
            country = context.user_data["update_country"]
        with models.session_scope() as s:
            methods = s.query(models.PaymentMethod).filter_by(country=country).all()
            if not methods:
                await update.callback_query.answer(
                    text=f"لا توجد وسائل دفع مضافة لهذه الدولة ({country})",
                    show_alert=True,
                )
                return
            method_buttons = [
                [
                    InlineKeyboardButton(
                        text=m.name,
                        callback_data=f"update_method_{m.id}",
                    )
                ]
                for m in methods
            ]
            back_buttons = [
                build_back_button(data="back_to_select_method"),
                build_back_to_home_page_button()[0],
            ]
            keyboard = method_buttons + back_buttons
            await update.callback_query.edit_message_text(
                text="اختر وسيلة الدفع لتعديلها:",
                reply_markup=InlineKeyboardMarkup(keyboard),
            )
        return SELECT_METHOD


back_to_select_method = start_update_payment_method


async def select_method(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        if update.callback_query and update.callback_query.data.startswith(
            "update_method_"
        ):
            method_id = int(update.callback_query.data.replace("update_method_", ""))
            context.user_data["update_method_id"] = method_id
        else:
            method_id = context.user_data["update_method_id"]
        with models.session_scope() as s:
            method = s.get(models.PaymentMethod, method_id)
            changes = (
                "\n\n"
                "التغييرات:\n"
                f"الاسم: {context.user_data.get('edit_name', '')}\n"
                f"التفاصيل: {context.user_data.get('edit_details', '')}\n"
                f"النوع: {context.user_data.get('edit_type', '')}\n"
                f"النمط: {context.user_data.get('edit_mode', '')}\n"
                f"الدولة: {context.user_data.get('edit_country', '')}"
            )
            keyboard = [
                *build_edit_fields_keyboard(is_active=method.is_active),
                build_back_button(data="back_to_choose_field"),
                build_back_to_home_page_button()[0],
            ]
            if update.message:
                await update.message.reply_text(
                    text=f"<b>تعديل وسيلة الدفع:</b>\n\n" + str(method) + changes,
                    reply_markup=InlineKeyboardMarkup(keyboard),
                )
            else:
                await update.callback_query.edit_message_text(
                    text=f"<b>تعديل وسيلة الدفع:</b>\n\n" + str(method) + changes,
                    reply_markup=InlineKeyboardMarkup(keyboard),
                )
        return CHOOSE_FIELD


back_to_choose_field = select_country


async def edit_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        back_buttons = [
            build_back_button(data="back_to_edit_field"),
            build_back_to_home_page_button()[0],
        ]
        await update.callback_query.edit_message_text(
            text="أرسل الاسم الجديد:",
            reply_markup=InlineKeyboardMarkup(back_buttons),
        )
        return EDIT_NAME


async def save_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        context.user_data["edit_name"] = update.message.text
        await select_method(update, context)
        return CHOOSE_FIELD


async def edit_details(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        back_buttons = [
            build_back_button(data="back_to_edit_field"),
            build_back_to_home_page_button()[0],
        ]
        await update.callback_query.edit_message_text(
            text="أرسل التفاصيل الجديدة:",
            reply_markup=InlineKeyboardMarkup(back_buttons),
        )
        return EDIT_DETAILS


async def save_details(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        context.user_data["edit_details"] = update.message.text
        await select_method(update, context)
        return CHOOSE_FIELD


async def edit_type(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        keyboard = [
            *build_selection_keyboard(pref="type", enm=models.PaymentMethodType),
            build_back_button(data="back_to_edit_field"),
            build_back_to_home_page_button()[0],
        ]
        await update.callback_query.edit_message_text(
            text="اختر النوع الجديد:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return EDIT_TYPE


async def save_type(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        t = update.callback_query.data.replace("type_", "")
        context.user_data["edit_type"] = t
        await select_method(update, context)
        return CHOOSE_FIELD


async def edit_mode(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        keyboard = [
            *build_selection_keyboard(pref="mode", enm=models.PaymentMethodMode),
            build_back_button(data="back_to_edit_field"),
            build_back_to_home_page_button()[0],
        ]
        await update.callback_query.edit_message_text(
            text="اختر النمط الجديد:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return EDIT_MODE


async def save_mode(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        m = update.callback_query.data.replace("mode_", "")
        context.user_data["edit_mode"] = m
        await select_method(update, context)
        return CHOOSE_FIELD


async def edit_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        st = bool(int(update.callback_query.data.replace("edit_status_", "")))
        context.user_data["edit_status"] = st
        keyboard = [
            *build_edit_fields_keyboard(is_active=not st),
            build_back_button(data="back_to_choose_field"),
            build_back_to_home_page_button()[0],
        ]
        await update.callback_query.answer(
            text="تمت إضافة الحالة الجديدة إلى قائمة التعديلات",
            show_alert=True,
        )
        await update.callback_query.edit_message_reply_markup(
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return CHOOSE_FIELD


async def edit_country(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        keyboard = [
            *build_selection_keyboard(pref="country", enm=models.Country),
            build_back_button(data="back_to_edit_field"),
            build_back_to_home_page_button()[0],
        ]
        await update.callback_query.edit_message_text(
            text="اختر الدولة الجديدة:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return EDIT_COUNTRY


back_to_edit_field = select_method


async def save_country(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        c = update.callback_query.data.replace("country_", "")
        context.user_data["edit_country"] = c
        await select_method(update, context)
        return CHOOSE_FIELD


async def delete_method(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        method_id = context.user_data["update_method_id"]
        country = context.user_data["update_country"]
        with models.session_scope() as s:
            s.query(models.PaymentMethod).filter_by(id=method_id).delete()
            s.commit()
            await update.callback_query.answer(
                text="تم حذف وسيلة الدفع بنجاح",
                show_alert=True,
            )
            methods = s.query(models.PaymentMethod).filter_by(country=country).all()
            if not methods:
                return await start_update_payment_method(update, context)
            method_buttons = [
                [
                    InlineKeyboardButton(
                        text=m.name,
                        callback_data=f"update_method_{m.id}",
                    )
                ]
                for m in methods
            ]
            back_buttons = [
                build_back_button(data="back_to_select_method"),
                build_back_to_home_page_button()[0],
            ]
            keyboard = method_buttons + back_buttons
            await update.callback_query.edit_message_text(
                text="اختر وسيلة الدفع لتعديلها:",
                reply_markup=InlineKeyboardMarkup(keyboard),
            )
        return SELECT_METHOD


async def confirm_update(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        method_id = context.user_data["update_method_id"]
        with models.session_scope() as s:
            method = s.get(models.PaymentMethod, method_id)
            if context.user_data.get("edit_name", None):
                method.name = context.user_data["edit_name"]
                context.user_data.pop("edit_name")
            if context.user_data.get("edit_details", None):
                method.details = context.user_data["edit_details"]
                context.user_data.pop("edit_details")
            if context.user_data.get("edit_type", None):
                method.type = context.user_data["edit_type"]
                context.user_data.pop("edit_type")
            if context.user_data.get("edit_mode", None):
                method.mode = context.user_data["edit_mode"]
                context.user_data.pop("edit_mode")
            if context.user_data.get("edit_country", None):
                method.country = context.user_data["edit_country"]
                context.user_data.pop("edit_country")
            if context.user_data.get("edit_status", None):
                method.is_active = context.user_data["edit_status"]
                context.user_data.pop("edit_status")
            s.commit()
        await update.callback_query.edit_message_text(
            text=(
                f"تم تحديث وسيلة الدفع بنجاح:\n\n"
                + str(method)
                + "\n\n"
                + "اضغط /admin للمتابعة"
            )
        )
        return ConversationHandler.END


update_payment_method_handler = ConversationHandler(
    entry_points=[
        CallbackQueryHandler(
            start_update_payment_method,
            r"^update_payemnt_method$",
        )
    ],
    states={
        SELECT_COUNTRY: [
            CallbackQueryHandler(
                select_country,
                r"^country_",
            )
        ],
        SELECT_METHOD: [
            CallbackQueryHandler(
                select_method,
                r"^update_method_\d+$",
            )
        ],
        CHOOSE_FIELD: [
            CallbackQueryHandler(
                edit_name,
                r"^edit_name$",
            ),
            CallbackQueryHandler(
                edit_details,
                r"^edit_details$",
            ),
            CallbackQueryHandler(
                edit_type,
                r"^edit_type$",
            ),
            CallbackQueryHandler(
                edit_mode,
                r"^edit_mode$",
            ),
            CallbackQueryHandler(
                edit_country,
                r"^edit_country$",
            ),
            CallbackQueryHandler(
                edit_status,
                r"^edit_status_\d$",
            ),
            CallbackQueryHandler(
                confirm_update,
                r"^confirm_update$",
            ),
            CallbackQueryHandler(
                delete_method,
                r"^delete_method$",
            ),
        ],
        EDIT_NAME: [
            MessageHandler(
                filters.TEXT & ~filters.COMMAND,
                save_name,
            )
        ],
        EDIT_DETAILS: [
            MessageHandler(
                filters.TEXT & ~filters.COMMAND,
                save_details,
            )
        ],
        EDIT_TYPE: [
            CallbackQueryHandler(
                save_type,
                r"^type_",
            )
        ],
        EDIT_MODE: [
            CallbackQueryHandler(
                save_mode,
                r"^mode_",
            )
        ],
        EDIT_COUNTRY: [
            CallbackQueryHandler(
                save_country,
                r"^country_",
            )
        ],
    },
    fallbacks=[
        admin_command,
        back_to_admin_home_page_handler,
        payment_method_settings_handler,
        CallbackQueryHandler(back_to_edit_field, r"^back_to_edit_field$"),
        CallbackQueryHandler(back_to_select_method, r"^back_to_select_method$"),
        CallbackQueryHandler(back_to_choose_field, r"^back_to_choose_field$"),
    ],
)


SHOW_COUNTRY = range(1)


async def show_payment_methods(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        keyboard = [
            *build_selection_keyboard(pref="country", enm=models.Country),
            build_back_button(data="back_to_payment_method_settings"),
            build_back_to_home_page_button()[0],
        ]
        await update.callback_query.edit_message_text(
            text="اختر الدولة لعرض وسائل الدفع",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return SHOW_COUNTRY


async def show_methods_for_country(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type == Chat.PRIVATE and Admin().filter(update):
        country = update.callback_query.data.replace("country_", "")
        with models.session_scope() as s:
            methods = s.query(models.PaymentMethod).filter_by(country=country).all()
            if not methods:
                await update.callback_query.answer(
                    text=f"لا توجد وسائل دفع مضافة لهذه الدولة ({country})",
                    show_alert=True,
                )
                return
            msg = "\n\n".join(str(m) for m in methods)
            await update.callback_query.edit_message_text(
                text=(
                    f"وسائل الدفع ({country}):\n\n"
                    + msg
                    + "\n\n"
                    + "اضغط /admin للمتابعة"
                )
            )
        return ConversationHandler.END


show_payment_methods_handler = ConversationHandler(
    entry_points=[
        CallbackQueryHandler(
            show_payment_methods,
            r"^show_payemnt_methods$",
        )
    ],
    states={
        SHOW_COUNTRY: [
            CallbackQueryHandler(
                show_methods_for_country,
                r"^country_",
            )
        ],
    },
    fallbacks=[
        admin_command,
        back_to_admin_home_page_handler,
        payment_method_settings_handler,
    ],
)
