from TeleClientSingleton import TeleClientSingleton
from TeleBotSingleton import TeleBotSingleton
from telethon.tl.functions.channels import (
    CreateChannelRequest,
    InviteToChannelRequest,
    EditTitleRequest,
    EditBannedRequest,
    EditAdminRequest,
)
from telethon import Button, errors
from telethon.tl.functions.messages import ExportChatInviteRequest
from telethon.tl.types import ChatBannedRights, ChatAdminRights
from transactions_manager.constants import DEPOSIT_KEYWORDS, WITHDRAW_KEYWORDS
from transactions_manager.functions import kick_user_and_admin
from transactions_manager.lang_dicts import *
from common.common import now_iso
from sqlalchemy.orm import Session
import sqlalchemy as sa
import time
import asyncio
import models
import logging

log = logging.getLogger(__name__)


def classify_intent(text: str):
    t = (text or "").lower()
    if any(k in t for k in DEPOSIT_KEYWORDS):
        return "deposit"
    if any(k in t for k in WITHDRAW_KEYWORDS):
        return "withdraw"
    return None


async def request_account_first(
    country_community_platform: models.CountryCommunityPlatform,
    uid: int,
    name: str,
    s: Session,
):
    lang = country_community_platform.country_community.lang
    await TeleClientSingleton().send_message(
        entity=country_community_platform.country_community_id,
        reply_to=country_community_platform.topic_id,
        message=(
            TEXTS[lang]["you_dont_have_an_account"]
            + "\n\n"
            + TEXTS[lang]["link_sent_in_private"]
        ),
    )
    create_account_meta_data = s.get(
        models.CreateAccountMetaData, country_community_platform.id
    )
    await TeleClientSingleton().send_file(
        entity=uid,
        file=create_account_meta_data.pic,
        caption=TEXTS[lang]["create_account_group_reply"].format(
            name,
            create_account_meta_data.wlcm,
            create_account_meta_data.apk,
            create_account_meta_data.reg,
        ),
        parse_mode="html",
    )


async def start_session(
    uid: int,
    country_community_platform: models.CountryCommunityPlatform,
    st: str,
    s: Session,
):
    tg_user = await TeleClientSingleton().get_entity(entity=uid)
    bot = await TeleBotSingleton().get_me()
    gid, is_new = await get_or_create_session(
        uid=uid,
        country_community_platform_id=country_community_platform.id,
        st=st,
        s=s,
    )
    group = await TeleClientSingleton().get_entity(entity=gid)
    try:
        await TeleClientSingleton()(
            EditBannedRequest(
                channel=group,
                participant=tg_user,
                banned_rights=ChatBannedRights(until_date=0, view_messages=False),
            )
        )
    except Exception as e:
        log.error(f"Error editing permissions: {e}")
    await TeleClientSingleton()(
        InviteToChannelRequest(
            channel=group,
            users=[
                tg_user,
                await TeleClientSingleton().get_me(),
                await TeleClientSingleton().get_entity(entity=bot.id),
            ],
        )
    )
    await TeleClientSingleton()(
        EditAdminRequest(
            channel=group,
            user_id=bot.id,
            admin_rights=ChatAdminRights(
                post_messages=True,
                add_admins=False,
                invite_users=True,
                change_info=False,
                ban_users=True,
                delete_messages=True,
                pin_messages=True,
                edit_messages=True,
            ),
            rank="Bot Admin",
        )
    )
    if is_new:
        end_cmd = await TeleClientSingleton().send_message(entity=group, message="/end")
        await TeleClientSingleton().pin_message(
            entity=group, message=end_cmd, notify=False
        )
    inv = await TeleClientSingleton()(
        ExportChatInviteRequest(
            peer=group,
            expire_date=int(time.time()) + 3600,
            usage_limit=1,
        )
    )
    country_community = s.get(
        models.CountryCommunity, country_community_platform.country_community_id
    )
    await TeleClientSingleton().send_message(
        entity=uid,
        message=TEXTS[country_community.lang]["session_link"].format(st, inv.link),
    )
    if st == "deposit":
        asyncio.create_task(session_timer(gid, uid))
    else:
        s.query(models.SessionTimer).filter_by(uid=uid, gid=gid).delete()
    return gid


async def get_or_create_session(
    uid: int, country_community_platform_id: int, st: str, s: Session
):
    user_session = s.get(models.UserSession, uid)
    if user_session:
        try:
            if user_session.session_type != st:
                user: models.User = user_session.user
                name = user.username if user.username else user.name
                try:
                    await TeleClientSingleton()(
                        EditTitleRequest(
                            channel=user_session.group_id,
                            title=f"{st} - {name}",
                        )
                    )
                except errors.rpcerrorlist.ChatNotModifiedError:
                    log.error(
                        f"The session group {user_session.group_id} for user {name} wasn't modified (title, invites, username, admins, etc. are the same) (caused by EditTitleRequest)"
                    )
                user_session.session_type = st
            user_session.last_active = now_iso()
            s.commit()
            return user_session.group_id, False
        except ValueError as e:
            log.warning(f"UserSession Invalid, Creating New One...")
            s.query(models.UserSession).filter_by(user_id=uid).delete()
            s.commit()

    user = s.get(models.User, uid)
    name = user.username if user.username else user.name
    res = await TeleClientSingleton()(
        CreateChannelRequest(
            title=f"{st} - {name}",
            about=f"جلسة {st} للمستخدم {uid}",
            megagroup=True,
        )
    )
    chat = res.chats[0]
    gid = int("-100" + str(chat.id))
    with models.session_scope() as s:
        s.add(
            models.UserSession(
                user_id=uid,
                country_community_platform_id=country_community_platform_id,
                group_id=gid,
                session_type=st,
                last_active=now_iso(),
                created_at=now_iso(),
            )
        )
        s.commit()
    return gid, True


async def send_and_pin_player_accounts_keyboard(
    player_accounts: list[models.PlayerAccount],
    session_gid: int,
    lang: models.Language,
    st: str,
):
    player_accounts_keyboard_msg = await TeleBotSingleton().send_message(
        entity=session_gid,
        message=TEXTS[lang]["choose_account_number"],
        buttons=[
            [
                Button.inline(
                    text=p.account_number,
                    data=f"{st}_session_player_account_{p.account_number}",
                )
            ]
            for p in player_accounts
        ],
    )
    await TeleClientSingleton().pin_message(
        entity=session_gid,
        message=player_accounts_keyboard_msg,
        notify=False,
    )


async def send_and_pin_payment_methods_keyboard(
    session_gid: int,
    country: str,
    lang: models.Language,
    st: str,
    s: Session,
):
    payment_methods = (
        s.query(models.PaymentMethod)
        .filter(
            sa.and_(
                models.PaymentMethod.type.in_([st, "both"]),
                models.PaymentMethod.is_active == True,
                models.PaymentMethod.country == country.name,
            )
        )
        .all()
    )
    payment_methods_keyboard_msg = await TeleBotSingleton().send_message(
        entity=session_gid,
        message=TEXTS[lang]["choose_payment_method"],
        buttons=[
            [
                Button.inline(
                    text=p.name,
                    data=f"{st}_session_payment_method_{p.id}",
                )
            ]
            for p in payment_methods
        ],
    )
    await TeleClientSingleton().pin_message(
        entity=session_gid,
        message=payment_methods_keyboard_msg,
        notify=False,
    )


async def session_timer(gid: int, uid: int, duration: int = 900):
    timer = models.SessionTimer(uid=uid, gid=gid, end_time=int(time.time()) + duration)
    with models.session_scope() as s:
        s.merge(timer)
        s.commit()
    await asyncio.sleep(duration)
    await kick_user_and_admin(gid, uid)
    with models.session_scope() as s:
        s.query(models.SessionTimer).filter_by(uid=uid, gid=gid).delete()
        s.commit()


async def resume_timers_on_startup():
    with models.session_scope() as s:
        timers = s.query(models.SessionTimer).all()
        for timer in timers:
            remaining_time = timer.end_time - int(time.time())
            if remaining_time > 0:
                asyncio.create_task(session_timer(timer.gid, timer.uid, remaining_time))
                log.info(f"session timer {timer} resumed.")
            else:
                await kick_user_and_admin(timer.gid, timer.uid)
                s.query(models.SessionTimer).filter_by(
                    uid=timer.uid, gid=timer.gid
                ).delete()
                s.commit()
                log.info(f"session timer {timer} triggered.")
