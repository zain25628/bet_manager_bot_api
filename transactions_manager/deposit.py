from telegram import Update
from telegram.ext import ContextTypes, MessageHandler, filters
from telethon import Button, events
from TeleClientSingleton import TeleClientSingleton
from TeleBotSingleton import TeleBotSingleton
from OpenAISingleton import OpenAISingleton
from transactions_manager.functions import (
    extract_text_from_photo,
    init_session_data,
    format_data,
    now_iso,
)
from transactions_manager.lang_dicts import *
from transactions_manager.custom_filters import UserSession
import utils.mobi_cash as mobi
import sqlalchemy as sa
import models
import logging
import json

log = logging.getLogger(__name__)


async def get_receipt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    gid = update.effective_chat.id
    uid = update.effective_sender.id
    with models.session_scope() as s:
        user_session = s.query(models.UserSession).filter_by(group_id=gid).first()
        if user_session and uid == user_session.user_id:
            st = user_session.session_type
            lang = user_session.country_community_platform.country_community.lang
            if st != "deposit":
                await TeleBotSingleton().send_message(
                    entity=gid,
                    message=TEXTS[lang]["receipt_in_withdraw_session"],
                )
                return

            await TeleBotSingleton().send_message(
                entity=gid,
                message=TEXTS[lang]["extracting_text_from_photo"],
                parse_mode="html",
            )
            extracted, parsed_details = await extract_text_from_photo(
                photo=update.message.photo[-1],
                payment_methods=list(
                    map(
                        str,
                        models.PaymentMethod.get_payment_methods(
                            session=s,
                            is_active=True,
                            type=st,
                            country=user_session.country_community_platform.country_community.country.name,
                        ),
                    )
                ),
            )
            if extracted:
                init_session_data(context, st)
                if "receipt_id" in parsed_details:
                    receipt_id = parsed_details["receipt_id"]
                    duplicate = s.get(models.Receipt, receipt_id)
                    if duplicate and duplicate.transaction_id:
                        # TODO fraud
                        return

                missing = []
                for k in context.bot_data["required_deposit_fields"]:
                    if k not in parsed_details or not parsed_details[k]:
                        missing.append(TRANSACTION_TYPES[lang][k])
                    else:
                        context.user_data["deposit_session_data"][k] = parsed_details[k]

                if missing:
                    message = TEXTS[lang]["text_extracted_from_photo"].format(
                        format_data(
                            data=context.user_data["deposit_session_data"],
                            lang=lang,
                            s=s,
                        ),
                        ", ".join(missing),
                    )
                    buttons = None
                else:
                    message = TEXTS[lang]["receipt_verified_success"].format(
                        format_data(
                            data=context.user_data["deposit_session_data"],
                            lang=lang,
                            s=s,
                        ),
                    )
                    buttons = Button.inline(
                        text="OK", data="send_transaction_to_process"
                    )

                await TeleBotSingleton().send_message(
                    entity=gid,
                    message=message,
                    parse_mode="html",
                    buttons=buttons,
                )


get_receipt_handler = MessageHandler(
    filters=UserSession() & filters.PHOTO,
    callback=get_receipt,
)


async def paste_receipte(event: events.NewMessage.Event):
    if not event.raw_text:
        return

    message_text = event.raw_text.strip()
    with models.session_scope() as s:
        payment_methods = list(
            map(
                str,
                models.PaymentMethod.get_payment_methods(
                    session=s, is_active=True, type="deposit", mode="auto"
                ),
            )
        )
        prompt = (
            f"We have the following payment methods: {payment_methods}\n"
            "Extract the following fields as JSON matching the Receipt table schema:\n"
            """
                {
                    "receipt_id": ...,
                    "payment_method_id": ...,
                    "amount": ...
                }
            """
            "Return only valid JSON and nothing else.\n\n"
            "Message to parse:\n"
            f"{message_text}"
        )

        content = await OpenAISingleton.send_message(
            messages=[
                {
                    "role": "system",
                    "content": "You are an assistant for financial operations.",
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
        )
        try:
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            parsed_receipt = json.loads(content)

            # check for missed required data
            missing = []
            for k, v in parsed_receipt.items():
                if not v:
                    missing.append(k)
            if missing:
                await event.reply(f"Missing Fields {", ".join(missing)}.")
                return

            # check for receipt id uniqueness
            existing_receipt = s.get(models.Receipt, parsed_receipt["receipt_id"])
            if existing_receipt:
                await event.reply("Duplicate ❗️")
                return

            amount = float(parsed_receipt["amount"])
            new_receipt = models.Receipt(
                id=parsed_receipt["receipt_id"],
                payment_method_id=parsed_receipt["payment_method_id"],
                amount=amount,
            )
            transaction = (
                s.query(models.Transaction)
                .filter_by(receipt_id=parsed_receipt["receipt_id"], status="pending")
                .first()
            )
            if transaction:
                new_receipt.transaction_id = transaction.id
                transaction.amount = amount
                player_account = (
                    s.query(models.PlayerAccount)
                    .filter_by(account_number=transaction.account_number)
                    .first()
                )
                res = await mobi.deposit(
                    user_id=transaction.account_number,
                    amount=amount,
                    country=player_account.country_community_platform.country_community.country.name,
                )
                if res["Success"]:
                    transaction.status = "approved"
                    transaction.mobi_operation_id = res["OperationId"]
                    transaction.completed_at = now_iso()
                    s.commit()
                    message = TEXTS[transaction.user.lang]["deposit_done"]
                else:
                    transaction.status = "failed"
                    transaction.fail_reason = res["Message"]
                    if "Deposit limit exceeded" in res["Message"]:
                        message = TEXTS[transaction.user.lang]["deposit_limit_exceeded"]
                    else:
                        message = TEXTS[transaction.user.lang]["deposit_failed"]
                await TeleClientSingleton().send_message(
                    entity=transaction.user_id,
                    message=message,
                    parse_mode="html",
                )
            s.add(new_receipt)
            s.commit()
            await event.reply("Done ✅")
        except json.decoder.JSONDecodeError:
            await event.reply("Error ❌")
        except Exception as e:
            await event.reply(f"Unknown Error ❌: {e}")

    raise events.StopPropagation
