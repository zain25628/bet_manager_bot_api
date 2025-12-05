from telegram import Update
from telegram.ext import ContextTypes, MessageHandler, filters
from TeleClientSingleton import TeleClientSingleton
from accounts_manager.lang_dicts import *
from common.common import create_or_update_user_with_community_lang
import models
import logging

log = logging.getLogger(__name__)


async def create_account(update: Update, context: ContextTypes.DEFAULT_TYPE):
    community_id = update.effective_chat.id
    uid = update.effective_sender.id

    permissions = await TeleClientSingleton().get_permissions(
        entity=community_id, user=uid
    )
    if permissions.is_admin:
        return

    with models.session_scope() as s:
        country_community_platform = (
            s.query(models.CountryCommunityPlatform)
            .filter_by(
                country_community_id=update.effective_chat.id,
                topic_id=update.message.message_thread_id,
            )
            .first()
        )
        lang = country_community_platform.country_community.lang
        await create_or_update_user_with_community_lang(
            s=s,
            uid=uid,
            username=update.effective_sender.username,
            name=update.effective_sender.full_name,
            lang=lang,
        )

        if (
            country_community_platform.platform.create_account_policy
            == models.Policy.excel
        ):
            try:
                await TeleClientSingleton().send_file(
                    entity=uid,
                    file=country_community_platform.create_account_meta_data.pic,
                    caption=(
                        TEXTS[lang]["create_account_group_reply"].format(
                            update.effective_sender.full_name,
                            country_community_platform.create_account_meta_data.wlcm.format(
                                -uid, -uid
                            ),
                            country_community_platform.create_account_meta_data.apk.format(
                                -uid, -uid
                            ),
                            country_community_platform.create_account_meta_data.reg.format(
                                -uid, -uid
                            ),
                        )
                        + TEXTS[lang]["create_account_important_note"]
                    ),
                    link_preview=False,
                    parse_mode="html",
                )
            except Exception as e:
                await TeleClientSingleton().send_message(
                    entity=community_id,
                    message=TEXTS[lang]["start_chat_first"],
                )
                return
            await TeleClientSingleton().send_message(
                entity=community_id,
                message=TEXTS[lang]["link_sent_in_private"],
            )
        else:
            # TODO
            pass


create_account_handler = MessageHandler(
    filters=(
        (filters.ChatType.GROUP | filters.ChatType.SUPERGROUP)
        & filters.Regex(
            r".*?([اإ]نشاء\s+حساب|حساب|[aA]ccount|[cC]reate\s+[aA]ccount|[Pp]oints?|نقاط)"
        )
    )
)
