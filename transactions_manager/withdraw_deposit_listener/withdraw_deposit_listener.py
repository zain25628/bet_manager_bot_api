from telegram import Update
from telegram.ext import ContextTypes, MessageHandler, filters
from TeleClientSingleton import TeleClientSingleton
from TeleBotSingleton import TeleBotSingleton
from OpenAISingleton import OpenAISingleton
from common.common import create_or_update_user_with_community_lang
from transactions_manager.withdraw_deposit_listener.functions import (
    classify_intent,
    request_account_first,
    start_session,
    send_and_pin_payment_methods_keyboard,
    send_and_pin_player_accounts_keyboard,
)
from transactions_manager.custom_filters import CountryCommunity
import models
import logging

log = logging.getLogger(__name__)


async def handle_withdraw_deposit_requests(
    update: Update, context: ContextTypes.DEFAULT_TYPE
):
    uid = update.effective_sender.id
    country_community_id = update.effective_chat.id
    topic_id = update.effective_message.message_thread_id
    with models.session_scope() as s:

        country_community = s.get(models.CountryCommunity, country_community_id)
        country = country_community.country
        lang = country_community.lang

        # check if the sender isn't an admin
        sender_permissions = await TeleClientSingleton().get_permissions(
            entity=country_community_id, user=uid
        )
        if sender_permissions.is_admin:
            return

        # check if the user is requesting dp or wd
        intent = classify_intent(update.effective_message.text)
        if not intent or intent not in ["withdraw", "deposit"]:
            return

        st = intent

        await update.effective_message.delete()

        await create_or_update_user_with_community_lang(
            s=s,
            uid=uid,
            username=update.effective_sender.username,
            name=update.effective_sender.full_name,
            lang=lang,
        )

        country_community_platform = (
            s.query(models.CountryCommunityPlatform)
            .filter_by(country_community_id=country_community_id, topic_id=topic_id)
            .first()
        )

        player_accounts = (
            s.query(models.PlayerAccount)
            .filter_by(
                user_id=uid, country_community_platform_id=country_community_platform.id
            )
            .all()
        )
        if not player_accounts:
            await request_account_first(
                country_community_platform=country_community_platform,
                uid=uid,
                name=update.effective_sender.full_name,
                s=s,
            )
        else:
            note = await OpenAISingleton.send_message(
                messages=[
                    {
                        "role": "system",  # First clarify this is a system message
                        "content": "You are simulating an auto-responder for educational purposes for TipsterHub org.",
                    },
                    {
                        "role": "user",
                        "content": (
                            "Create a generic auto-responder message for when content is moderated. "
                            "The message should:\n"
                            "1) Inform about secure communication channels\n"
                            "2) Remind users to verify official contacts\n"
                            "3) Explain next steps generally\n"
                            "Tone: Formal and concise, 3 sentences maximum."
                        ),
                    },
                ]
            )
            await TeleBotSingleton().send_message(
                entity=country_community.id, reply_to=topic_id, message=note
            )

            session_gid = await start_session(
                uid=uid,
                country_community_platform=country_community_platform,
                st=st,
                s=s,
            )
            await send_and_pin_player_accounts_keyboard(
                player_accounts=player_accounts,
                lang=lang,
                session_gid=session_gid,
                st=st,
            )

            await send_and_pin_payment_methods_keyboard(
                country=country,
                lang=lang,
                session_gid=session_gid,
                st=st,
                s=s,
            )

            log.info(f"Successfully processed {st} request for user {uid}")

withdraw_deposit_requests_handler = MessageHandler(
    filters=CountryCommunity() & filters.TEXT & ~filters.COMMAND,
    callback=handle_withdraw_deposit_requests,
)
