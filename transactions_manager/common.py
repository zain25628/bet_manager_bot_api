from telegram import Update, Chat
from telegram.ext import (
    ContextTypes,
    MessageHandler,
    CallbackQueryHandler,
    CommandHandler,
    filters,
)
from TeleClientSingleton import TeleClientSingleton
from TeleBotSingleton import TeleBotSingleton
from telethon import Button
from OpenAISingleton import OpenAISingleton
from transactions_manager.functions import (
    format_data,
    kick_user_and_admin,
    clear_session_data,
    send_transaction,
    init_session_data,
    check_receipt_id,
)
from transactions_manager.lang_dicts import *
from transactions_manager.custom_filters import UserSession
from Config import Config
import models
import json
import logging
import asyncio

log = logging.getLogger(__name__)


async def choose_account_number(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type not in (Chat.GROUP, Chat.SUPERGROUP):
        return
    gid = update.effective_chat.id
    uid = update.effective_sender.id
    with models.session_scope() as s:
        user_session = s.query(models.UserSession).filter_by(group_id=gid).first()
        st = user_session.session_type
        if user_session and uid == user_session.user_id:
            init_session_data(context, st)
            account_number = update.callback_query.data.split("_")[-1]
            context.user_data[f"{st}_session_data"]["account_number"] = account_number
            await update.callback_query.answer(
                text=TEXTS[
                    user_session.country_community_platform.country_community.lang
                ]["player_account_set"],
                show_alert=True,
            )


async def choose_payment_method(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type not in (Chat.GROUP, Chat.SUPERGROUP):
        return
    gid = update.effective_chat.id
    uid = update.effective_sender.id
    with models.session_scope() as s:
        user_session = s.query(models.UserSession).filter_by(group_id=gid).first()
        if user_session and uid == user_session.user_id:
            st = user_session.session_type
            lang = user_session.country_community_platform.country_community.lang
            init_session_data(context, st)
            payment_method_id = int(update.callback_query.data.split("_")[-1])
            if st == "deposit":
                is_valid_receipt_id = check_receipt_id(
                    receipt_id=context.user_data[f"{st}_session_data"]["receipt_id"],
                    payment_method_id=payment_method_id,
                    s=s,
                )
                if not is_valid_receipt_id:
                    await TeleBotSingleton().send_message(
                        entity=gid,
                        message=TEXTS[lang]["receipt_id_invalid"],
                        parse_mode="html",
                    )
                    return

            context.user_data[f"{st}_session_data"][
                "payment_method_id"
            ] = payment_method_id

            await update.callback_query.answer(
                text=TEXTS[lang]["payment_method_set"],
                show_alert=True,
            )

            payment_method = s.get(models.PaymentMethod, payment_method_id)
            if st == "deposit":
                if payment_method.mode == "stripe":
                    pass  # TODO
                else:
                    await TeleBotSingleton().send_message(
                        entity=gid,
                        message=TEXTS[lang]["payemnt_method_info"].format(
                            payment_method.name, payment_method.details
                        ),
                        parse_mode="html",
                    )
            else:
                await TeleBotSingleton().send_message(
                    entity=gid,
                    message=TEXTS[lang]["provide_withdrawal_info"],
                    parse_mode="html",
                )


async def get_missing(update: Update, context: ContextTypes.DEFAULT_TYPE):
    session_gid = update.effective_chat.id
    uid = update.effective_sender.id
    with models.session_scope() as s:
        user_session = (
            s.query(models.UserSession).filter_by(group_id=session_gid).first()
        )
        if user_session and uid == user_session.user_id:
            st = user_session.session_type
            lang = user_session.country_community_platform.country_community.lang
            init_session_data(context, st)
            reply = await OpenAISingleton.send_message(
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "Analyze the user's message to determine if it contains any of the following required fields for the transaction.\n"
                            f"The transaction is {st} and the required fields are {context.bot_data[f'required_{st}_fields']}.\n"
                            f"So far we have {format_data(data=context.user_data[f'{st}_session_data'], lang=lang, s=s)}\n"
                            "If the message contains any of these fields, extract their values and return them in a JSON objsect with the field names as keys.\n"
                            "If the message does not contain any of these fields and is instead a question (for example, asking for information or clarification), respond to the user as a helpful assistant, providing a clear and concise answer to their question.\n"
                            "If the message is unrelated or unclear, politely ask the user to provide the required transaction information.\n"
                            f"User Language is {lang}, and you should follow the following when answering user's questions:\n"
                            "Session Guidelines for AI Assistant:\n"
                            "1. LANGUAGE & TONE:\n"
                            "   - Always respond in the user's language (Arabic or English)\n"
                            "   - Use formal and professional tone\n"
                            "   - Be polite, patient, and helpful\n"
                            "   - Keep responses concise and clear\n"
                            "\n"
                            "2. TRANSACTION CONTEXT:\n"
                            f"  - Remember this is a {st} session (deposit/withdraw)\n"
                            f"  - currency in lower case (aed, usd ...)\n"
                            f"  - payment_method_id and account_number must be chosen with buttons so if the user is providing them ignore and set to null\n"
                            "   - Focus on collecting required transaction data\n"
                            "   - Guide users to provide missing information\n"
                            "   - Explain what information is needed and why\n"
                            "\n"
                            "3. DEPOSIT SESSION SPECIFICS:\n"
                            "   - For deposits: Explain receipt requirements, payment methods, account selection\n"
                            "   - Help users understand what makes a valid receipt\n"
                            "   - Guide them to send photos of payment receipts\n"
                            "   - Explain the verification process\n"
                            "\n"
                            "4. WITHDRAW SESSION SPECIFICS:\n"
                            "   - For withdrawals: Explain withdrawal code requirements\n"
                            "   - Help users provide payment information correctly\n"
                            "   - Explain the 1-24 hour processing time\n"
                            "   - Guide them to provide accurate withdrawal details\n"
                            "\n"
                            "5. ERROR HANDLING:\n"
                            "   - If user provides incorrect format, explain the correct format\n"
                            "   - If information is unclear, ask for clarification\n"
                            "   - If user seems confused, provide step-by-step guidance\n"
                            "   - Always maintain a supportive and non-judgmental tone\n"
                            "\n"
                            "6. SECURITY & PRIVACY:\n"
                            "   - Remind users not to share sensitive information publicly\n"
                            "   - Encourage them to use the private session for sensitive data\n"
                            "   - Explain that all information is handled securely\n"
                            "\n"
                            "7. SESSION MANAGEMENT:\n"
                            "   - Remind users that sessions have time limits\n"
                            "   - Encourage them to complete the process efficiently\n"
                            "   - Explain that incomplete sessions will be closed automatically\n"
                            "\n"
                            "8. COMMUNITY-SPECIFIC:\n"
                            "   - Consider the community's language preference\n"
                            "   - Use appropriate cultural context for the region\n"
                            "   - Respect local payment methods and practices\n"
                            "\n"
                            "9. RESPONSE FORMAT:\n"
                            "   - For questions: Provide clear, helpful answers\n"
                            "   - For data extraction: Return JSON with extracted fields\n"
                            "   - For guidance: Give step-by-step instructions\n"
                            "   - Always end with clear next steps for the user"
                        ),
                    },
                    {
                        "role": "user",
                        "content": update.message.text,
                    },
                ]
            )
            try:
                if "```json" in reply:
                    reply = reply.split("```json")[1].split("```")[0].strip()
                parsed_details: dict = json.loads(r"{}".format(reply))
                if "receipt_id" in parsed_details:
                    if (
                        "payment_method_id"
                        not in context.user_data[f"{st}_session_data"]
                        or not context.user_data[f"{st}_session_data"][
                            "payment_method_id"
                        ]
                    ):
                        await TeleBotSingleton().send_message(
                            entity=session_gid,
                            message=TEXTS[lang]["set_payment_method_first"],
                            parse_mode="html",
                        )
                        return

                    is_valid_receipt_id = check_receipt_id(
                        receipt_id=parsed_details["receipt_id"],
                        payment_method_id=context.user_data[f"{st}_session_data"][
                            "payment_method_id"
                        ],
                        s=s,
                    )
                    if not is_valid_receipt_id:
                        await TeleBotSingleton().send_message(
                            entity=session_gid,
                            message=TEXTS[lang]["receipt_id_invalid"],
                            parse_mode="html",
                        )
                        return

                for k in parsed_details:
                    if k in context.bot_data["required_deposit_fields"]:
                        context.user_data[f"{st}_session_data"][k] = parsed_details[k]

                if all(
                    context.user_data[f"{st}_session_data"][k]
                    for k in context.bot_data[f"required_{st}_fields"]
                ):
                    if st == "withdraw":
                        await TeleBotSingleton().send_message(
                            entity=session_gid,
                            message=TEXTS[lang]["withdrawals_delay"],
                            parse_mode="html",
                        )
                    completed_data = format_data(
                        data=context.user_data[f"{st}_session_data"],
                        lang=lang,
                        s=s,
                    )
                    await TeleBotSingleton().send_message(
                        entity=session_gid,
                        message=TEXTS[lang]["required_data_completed"].format(
                            completed_data
                        ),
                        parse_mode="html",
                        buttons=Button.inline(
                            text="OK", data="send_transaction_to_process"
                        ),
                    )
                else:
                    missing = [
                        TRANSACTION_TYPES[lang][k]
                        for k, v in context.user_data[f"{st}_session_data"].items()
                        if not v and k in context.bot_data[f"required_{st}_fields"]
                    ]

                    await TeleClientSingleton().send_message(
                        entity=session_gid,
                        message=TEXTS[lang]["missing_required"].format(
                            ", ".join(missing)
                        ),
                        parse_mode="html",
                    )

            except json.decoder.JSONDecodeError:
                await TeleClientSingleton().send_message(
                    entity=session_gid,
                    message=reply,
                    parse_mode="html",
                )


async def send_transaction_to_process(
    update: Update, context: ContextTypes.DEFAULT_TYPE
):
    if update.effective_chat.type not in (Chat.GROUP, Chat.SUPERGROUP):
        return
    gid = update.effective_chat.id
    uid = update.effective_sender.id
    with models.session_scope() as s:
        user_session = s.query(models.UserSession).filter_by(group_id=gid).first()
        if user_session and uid == user_session.user_id:
            st = user_session.session_type
            lang = user_session.country_community_platform.country_community.lang
            init_session_data(context, st)
            success = await send_transaction(
                st=st,
                gid=gid,
                uid=uid,
                lang=lang,
                country_community_platform=user_session.country_community_platform,
                context=context,
                s=s,
            )
            if not success:
                # TODO
                return
            await update.callback_query.answer(
                text=TEXTS[lang]["transaction_under_review_closing_in_5"],
                show_alert=True,
            )
            await asyncio.sleep(5)
            await kick_user_and_admin(
                gid=user_session.group_id, uid=user_session.user_id
            )
            clear_session_data(context, st)
            await update.callback_query.edit_message_reply_markup()


async def end_session(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type not in (Chat.GROUP, Chat.SUPERGROUP):
        return

    uid = update.effective_sender.id
    if uid != Config.ADMIN_ID:
        return

    gid = update.effective_chat.id
    with models.session_scope() as s:
        user_session = s.query(models.UserSession).filter_by(group_id=gid).first()
        if user_session:
            st = user_session.session_type
            await kick_user_and_admin(
                gid=user_session.group_id, uid=user_session.user_id
            )
            clear_session_data(context, st)


end_session_command = CommandHandler("end", end_session)

get_missing_handler = MessageHandler(
    filters=UserSession() & filters.TEXT & ~filters.COMMAND,
    callback=get_missing,
)

send_transaction_to_process_handler = CallbackQueryHandler(
    send_transaction_to_process, r"^send_transaction_to_process$"
)

choose_account_number_handler = CallbackQueryHandler(
    choose_account_number, r"^((deposit)|(withdraw))_session_player_account_"
)

choose_payment_method_handler = CallbackQueryHandler(
    choose_payment_method, r"^((deposit)|(withdraw))_session_payment_method_"
)
