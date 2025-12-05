from telegram import Update
from telegram.ext import ContextTypes, MessageHandler, filters
from TeleClientSingleton import TeleClientSingleton
from OpenAISingleton import OpenAISingleton
import pandas as pd
from common.lang_dicts import *
from common.common import now_iso
from datetime import datetime
import io
import logging
import json
import models
import re

log = logging.getLogger(__name__)


async def paste_account(update: Update, context: ContextTypes.DEFAULT_TYPE):
    with models.session_scope() as s:
        group = (
            s.query(models.PasteAccountGroup)
            .filter_by(group_id=update.effective_chat.id)
            .first()
        )
        if not group:
            return
        elif group and not re.match(r"[0-9]+\n.+", update.message.text):
            await update.message.reply_text(
                text=(
                    "تنسيق خاطئ الرجاء الالتزام بالقالب التالي:\n\n"
                    "رقم الحساب\n"
                    "كلمة المرور\n\n"
                    "مثال:\n"
                    "12345\n"
                    "abcd123"
                )
            )
            return

        account = update.message.text.split("\n")
        existing_account = (
            s.query(models.PlayerAccount).filter_by(account_number=account[0]).first()
        )

        if existing_account:
            await update.effective_message.reply_text(
                text="هذا الحساب مسجل لدينا مسبقاً ❗️"
            )
            return
        player_account = models.PlayerAccount(
            account_number=account[0],
            password=account[1],
            country_community_platform_id=group.country_community_platform_id,
            registration_date=now_iso(),
        )
        s.add(player_account)

    await update.message.reply_text(text="تم ✅")


paste_account_handler = MessageHandler(
    filters=filters.TEXT & ~filters.COMMAND,
    callback=paste_account,
)


async def handle_excel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    file = await update.message.document.get_file()

    excel_data = io.BytesIO()
    await file.download_to_memory(out=excel_data)
    excel_data.seek(0)

    try:
        df = pd.read_excel(excel_data)
        data_str = df.to_csv(index=False)
        data = await OpenAISingleton.send_message(
            messages=[
                {
                    "role": "system",
                    "content": "You are a helpful data analyst.",
                },
                {
                    "role": "user",
                    "content": (
                        f"Analyze this data:\n"
                        f"{data_str}\n"
                        "And respond ONLY with a JSON I can deal with\n"
                        "the JSON format I want:\n\n"
                        """
                        {
                            "metadata": {
                                "time_interval": {
                                    "start": "...",  // in ISO format
                                    "end": "..."     // in ISO format
                                },
                                "currency": "...",
                                "website_id": "...",
                                "campaign": "...",
                                "media_id": "...",
                                "affiliate_id": ..., // int
                                "new_players_only": ..., // bool
                                "non_depositing_players_only": ..., // bool
                                "generation_date": "..."  // in ISO format
                            },
                            "players": [
                                {
                                    "number": ..., // int
                                    "website_id": ..., // int
                                    "website": "...",
                                    "media_id": ..., // int
                                    "subid": ..., // int
                                    "click_id": ..., // int
                                    "player_id": ..., // int
                                    "registration_date": "...",  // in ISO format
                                    "country": "...", // either syr or uae
                                    "sum_of_all_deposits": ..., // int
                                    "total_bet_amount": ..., // int
                                    "bonus_amount": ..., // int
                                    "company_profit": ..., // int
                                    "rs": ..., // int
                                    "cpa": ..., // int
                                    "commission_amount": ..., // int
                                    "hold_time": ..., // int
                                    "blocked": ... // bool
                                }
                                ...
                            ],
                            "summary": {
                                "total_players": ..., // int
                                "total_deposits": ..., // int
                                "total_bets": ..., // int
                                "total_bonuses": ..., // int
                                "total_profit": ... // int
                            }
                        }
                        """
                    ),
                },
            ],
        )
        if "```json" in data:
            data = data.split("```json")[1].split("```")[0]
        parsed_data = json.loads(data)
        with models.session_scope() as s:
            for player in parsed_data["players"]:
                if isinstance(player["subid"], int) and isinstance(
                    player["player_id"], int
                ):
                    existing_account = s.get(models.PlayerAccount, player["player_id"])
                    if not existing_account:
                        player["subid"] = abs(player["subid"])
                        user = s.get(models.User, player["subid"])
                        user_accounts = (
                            s.query(models.PlayerAccount)
                            .filter_by(user_id=player["subid"])
                            .all()
                        )
                        if len(user_accounts) == 0:
                            group = (
                                s.query(models.PasteAccountGroup)
                                .filter_by(group_id=update.effective_chat.id)
                                .first()
                            )
                            player_account = models.PlayerAccount(
                                user_id=player["subid"],
                                account_number=player["player_id"],
                                registration_date=datetime.fromisoformat(
                                    player["registration_date"]
                                ),
                                country_community_platform_id=group.country_community_platform_id,
                            )
                            s.add(player_account)
                            s.commit()
                            try:
                                await TeleClientSingleton().send_message(
                                    entity=player["subid"],
                                    message=TEXTS[user.lang][
                                        "account_link_success"
                                    ].format(player["player_id"]),
                                    parse_mode="html",
                                )
                            except ValueError:
                                await update.message.reply_text(
                                    text=f"خطأ في أرسال رسالة ربط الحساب {player['player_id']} إلى المستخدم <code>{player['subid']}</code>"
                                )
        await update.message.reply_text(text="تم ✅")
    except Exception as e:
        log.error(f"Error processing Excel: {e}")


handle_excel_handler = MessageHandler(
    filters=(
        filters.Document.FileExtension("xlsx")
        | filters.Document.FileExtension("xls")
        | filters.Document.FileExtension("xlsm")
    ),
    callback=handle_excel,
)
