from telegram import ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import ContextTypes
from common.keyboards import build_request_buttons
import os
import uuid
from datetime import datetime, timezone
import models
from sqlalchemy.orm import Session


async def create_or_update_user_with_community_lang(
    s: Session,
    uid: int,
    username: str,
    name: str,
    lang: models.Language,
):
    user = s.get(models.User, uid)
    if not user:
        user = models.User(
            user_id=uid,
            username=username or "N/A",
            name=name,
            lang=lang,
        )
        s.add(user)
        s.commit()
    return user


def check_hidden_keyboard(context: ContextTypes.DEFAULT_TYPE):
    if (
        not context.user_data.get("request_keyboard_hidden", None)
        or not context.user_data["request_keyboard_hidden"]
    ):
        context.user_data["request_keyboard_hidden"] = False
        request_buttons = build_request_buttons()
        reply_markup = ReplyKeyboardMarkup(request_buttons, resize_keyboard=True)
    else:
        reply_markup = ReplyKeyboardRemove()
    return reply_markup


def now_iso(tz=None) -> datetime:
    if not tz:
        return datetime.now(timezone.utc)
    return datetime.now(tz)


def format_float(f: float):
    return f"{float(f):,.2f}".rstrip("0").rstrip(".")


def format_datetime(dt: datetime):
    return dt.strftime("%Y-%m-%d %I:%M %p").lower()


def uuid_generator():
    return uuid.uuid4().hex


def create_folders():
    os.makedirs("data", exist_ok=True)
