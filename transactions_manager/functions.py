from TeleClientSingleton import TeleClientSingleton
from TeleBotSingleton import TeleBotSingleton
from OpenAISingleton import OpenAISingleton
from telegram import InlineKeyboardMarkup
from telegram.ext import ContextTypes
from telethon.tl.functions.channels import EditBannedRequest, LeaveChannelRequest
from telethon.tl.types import ChatBannedRights
from transactions_manager.lang_dicts import *
from transactions_manager.keyboards import *
from common.common import now_iso
from Config import Config
import logging
import models
import utils.mobi_cash as mobi
from sqlalchemy.orm import Session
import sqlalchemy as sa
from google.cloud import vision
from PIL import Image, ImageEnhance, ImageFilter
from telegram import PhotoSize
import re
import json
import os

log = logging.getLogger(__name__)


def init_session_data(context: ContextTypes.DEFAULT_TYPE, st: str):
    if not context.user_data.get(f"{st}_session_data", None):
        if st == "withdraw":
            context.user_data["withdraw_session_data"] = {
                "payment_metod_id": None,
                "account_number": None,
                "withdrawal_code": None,
                "payment_info": None,
            }
        else:
            context.user_data["deposit_session_data"] = {
                "payment_method_id": None,
                "account_number": None,
                "receipt_id": None,
                "amount": None,
                "currency": None,
            }


def clear_session_data(context: ContextTypes.DEFAULT_TYPE, st: str):
    del context.user_data[f"{st}_session_data"]


def format_data(data: dict, lang: models.Language, s: Session):
    data_format = ""
    for k in data:
        val = data[k]
        if k == "payment_method_id":
            payment_method = (
                s.query(models.PaymentMethod)
                .filter_by(payment_method_id=data["payment_method_id"])
                .first()
            )
            val = payment_method.name
        data_format += f"{TRANSACTION_DATA[lang][k]}: {val}\n"
    return data_format


async def extract_text_from_photo(
    photo: PhotoSize, payment_methods
) -> tuple[str, dict]:
    path = None
    photo_name = "photo.jpg"

    # تحميل الصورة من تيليجرام
    file = await photo.get_file()
    path = await file.download_to_drive(custom_path=photo_name)

    # (اختياري) معالجة الصورة للتوضيح، إذا أردت
    img = Image.open(path).convert("L")
    img = img.filter(ImageFilter.SHARPEN)
    enhancer = ImageEnhance.Contrast(img)
    img = enhancer.enhance(2.5)
    img.save(photo_name)
    img_path_to_send = photo_name

    try:
        # إنشاء عميل Google Vision
        client = vision.ImageAnnotatorClient()
        with open(img_path_to_send, "rb") as image_file:
            content = image_file.read()

        image = vision.Image(content=content)
        response = client.text_detection(image=image)
        texts = response.text_annotations

        if not texts:
            log.warning("No Text Extracted")
            return None, None

        text = texts[0].description.strip()
        cleaned_text = re.sub(
            r"[^\w\s\d.:/-إأآابتثجحخدذرزسشصضطظعغفقكلمنهويةى]", "", text
        )
        log.info(f"Extracted text: {cleaned_text}")
    except Exception as e:
        log.error(f"Error in Google Vision (OCR): {e}")
        return None, None
    finally:
        if path and os.path.exists(path):
            os.remove(path)
    try:
        content = await OpenAISingleton.send_message(
            messages=[
                {
                    "role": "user",
                    "content": (
                        f"You are a professional financial assistant.\n\n"
                        "Given the following payment or bank receipt text, analyze and extract all relevant fields.\n"
                        "Return your full response as a single JSON object with these fields:\n"
                        "- receipt_id (string)\n"
                        "- amount (string/float)\n"
                        "- currency (string)\n"
                        f"- payment_method_id from our list of payment methods {payment_methods}\n"
                        "- date (in iso format)\n"
                        "If a field is missing, set its value to null.\n"
                        "Output ONLY a valid JSON object, without any extra explanation or text.\n\n"
                        "Receipt OCR text:\n\n"
                        f"{cleaned_text}\n\n"
                        "Pre-parsed fields (for reference, use or correct them as needed)"
                    ),
                }
            ],
        )
        if "```json" in content:
            json_part = content.split("```json")[1].split("```")[0].strip()
        parsed_details = json.loads(r"{}".format(json_part))
        return cleaned_text, parsed_details
    except Exception as e:
        log.error(f"Error while sending to ChatGPT: {e}")
        return None, None


async def kick_user_and_admin(gid: int, uid: int):
    try:
        peer = await TeleClientSingleton().get_entity(gid)
        await TeleClientSingleton()(
            EditBannedRequest(
                channel=peer,
                participant=await TeleClientSingleton().get_entity(uid),
                banned_rights=ChatBannedRights(until_date=None, view_messages=True),
            )
        )
        await TeleClientSingleton()(LeaveChannelRequest(channel=peer))

        log.info(f"User and Admin were kicked successfully")
    except Exception as e:
        log.error(f"Error while kicking user and admin: {e}")


async def send_deposit_transaction(
    uid: int,
    gid: int,
    lang: str,
    country_community_platform: models.CountryCommunityPlatform,
    context: ContextTypes.DEFAULT_TYPE,
    s: Session,
):
    data = context.user_data["deposit_session_data"]
    account_number = data["account_number"]
    payment_method = s.get(models.PaymentMethod, data["payment_method_id"])
    player_account = s.get(models.PlayerAccount, account_number)
    if payment_method.mode == "auto":
        receipt = (
            s.query(models.Receipt)
            .filter_by(
                id=data["receipt_id"], payment_method_id=data["payment_method_id"]
            )
            .first()
        )
        if not receipt:
            transaction = models.Transaction(
                user_id=uid,
                payment_method_id=data["payment_method_id"],
                account_number=account_number,
                type="deposit",
                amount=receipt.amount,
                currency=data["currency"],
                receipt_id=receipt.id,
                deposit_date=data.get("deposit_date", None),
            )
            s.add(transaction)
            s.commit()
            await TeleBotSingleton().send_message(
                entity=Config.ADMIN_ID,
                message=str(transaction),
                parse_mode="html",
            )
            return True
        elif receipt.transaction_id:
            await TeleBotSingleton().send_message(
                entity=gid,
                message=TEXTS[lang]["duplicate_receipt_id"],
            )
            return False
        elif not receipt.transaction_id:
            transaction = models.Transaction(
                user_id=uid,
                payment_method_id=data["payment_method_id"],
                account_number=account_number,
                type="deposit",
                amount=receipt.amount,
                currency=data["currency"],
                receipt_id=receipt.id,
                deposit_date=data.get("deposit_date", None),
            )
            s.add(transaction)
            s.commit()
            receipt.transaction_id = transaction.id

            res = await mobi.deposit(
                user_id=account_number,
                amount=receipt.amount,
                platform_id=country_community_platform.platform_id,
                country=player_account.country_community_platform.country_community.country.name,
            )
            if res["Success"]:
                transaction.status = "approved"
                transaction.mobi_operation_id = res["OperationId"]
                transaction.completed_at = now_iso()
                s.commit()
                await TeleBotSingleton().send_message(
                    entity=Config.ADMIN_ID,
                    message=str(transaction),
                    parse_mode="html",
                )
                return True
            else:
                transaction.status = "failed"
                transaction.fail_reason = res["Message"]
                if "Deposit limit exceeded" in res["Message"]:
                    await TeleBotSingleton().send_message(
                        entity=gid,
                        message=TEXTS[lang]["deposit_limit_exceeded"],
                    )
                await TeleBotSingleton().send_message(
                    entity=gid,
                    message=res["Message"],
                )
                return False
    else:
        transaction = models.Transaction(
            user_id=uid,
            payment_method_id=data["payment_method_id"],
            account_number=account_number,
            type="deposit",
            amount=data["amount"],
            currency=data["currency"],
            receipt_id=data["receipt_id"],
            deposit_date=data.get("deposit_date", None),
        )
        s.add(transaction)
        s.commit()
        keyboard = build_process_transaction_keyboard(
            st="deposit", transaction_id=transaction.id
        )
        await context.bot.send_message(
            chat_id=Config.ADMIN_ID,
            text=str(transaction),
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return True


async def send_withdraw_transaction(
    gid: int,
    uid: int,
    lang: str,
    country_community_platform: models.CountryCommunityPlatform,
    context: ContextTypes.DEFAULT_TYPE,
    s: Session,
):
    data = context.user_data["withdraw_session_data"]
    account_number = data["account_number"]
    existing_transaction = (
        s.query(models.Transaction)
        .filter_by(withdrawal_code=data["withdrawal_code"])
        .first()
    )
    if existing_transaction:
        await TeleBotSingleton().send_message(
            entity=gid,
            message=TEXTS[lang]["duplicate_withdrawal_code"],
        )
        return
    player_account = s.get(models.PlayerAccount, account_number)
    res = await mobi.withdraw(
        user_id=account_number,
        code=data["withdrawal_code"],
        platform_id=country_community_platform.platform_id,
        country=player_account.country_community_platform.country_community.country.name,
    )
    transaction = models.Transaction(
        user_id=uid,
        payment_method_id=data["payment_method_id"],
        account_number=data["account_number"],
        type="withdraw",
        amount=res["Summa"],
        currency=player_account.country_community_platform.country_community.currency.name,
        withdrawal_code=data["withdrawal_code"],
        mobi_operation_id=res["OperationId"],
        payment_info=data["payment_info"],
    )
    s.add(transaction)
    s.commit()
    if res["Success"]:
        transaction.status = "approved"
        keyboard = build_process_transaction_keyboard(
            st="withdraw", transaction_id=transaction.id
        )
        await context.bot.send_message(
            chat_id=Config.ADMIN_ID,
            text=str(transaction),
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return True
    transaction.status = "failed"
    transaction.fail_reason = res["Message"]
    s.commit()
    await TeleBotSingleton().send_message(
        entity=gid,
        message=res["Message"],
    )
    return False


async def send_transaction(
    st: str,
    gid: int,
    uid: int,
    lang: int,
    country_community_platform: models.CountryCommunityPlatform,
    context: ContextTypes.DEFAULT_TYPE,
    s: Session,
):
    if st == "deposit":
        success = await send_deposit_transaction(
            gid=gid,
            uid=uid,
            lang=lang,
            country_community_platform=country_community_platform,
            context=context,
            s=s,
        )
    else:
        success = await send_withdraw_transaction(
            gid=gid,
            uid=uid,
            lang=lang,
            country_community_platform=country_community_platform,
            context=context,
            s=s,
        )
    return success


def check_receipt_id(receipt_id: str, payment_method_id: int, s: Session):
    existing_transaction = (
        s.query(models.Transaction)
        .filter(
            sa.and_(
                models.Transaction.receipt_id == receipt_id,
                models.Transaction.status.in_(["pending", "approved"]),
                models.Transaction.payment_method_id == payment_method_id,
            )
        )
        .first()
    )
    if existing_transaction:
        return False
    return True
