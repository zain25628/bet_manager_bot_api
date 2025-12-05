from telegram import Update
from telegram.ext.filters import UpdateFilter
import models


class NewAmount(UpdateFilter):
    def filter(self, update: Update):
        try:
            return update.message.reply_to_message.reply_markup.inline_keyboard[0][
                0
            ].callback_data.startswith("back_to_edit_amount_")
        except:
            return False


class Proof(UpdateFilter):
    def filter(self, update: Update):
        try:
            return update.message.reply_to_message.reply_markup.inline_keyboard[0][
                0
            ].callback_data.startswith("back_to_handle_withdraw_")
        except:
            return False


class DeclineReason(UpdateFilter):
    def filter(self, update: Update):
        try:
            return update.message.reply_to_message.reply_markup.inline_keyboard[0][
                0
            ].callback_data.startswith("back_to_handle_")
        except:
            return False


class UserSession(UpdateFilter):
    def filter(self, update: Update):
        try:
            gid = update.effective_chat.id
            uid = update.effective_sender.id
            with models.session_scope() as s:
                user_session = (
                    s.query(models.UserSession).filter_by(group_id=gid).first()
                )
                return user_session and uid == user_session.user_id
        except:
            return False


class CountryCommunity(UpdateFilter):
    def filter(self, update: Update):
        try:
            country_community_id = update.effective_chat.id
            with models.session_scope() as s:
                # check if it's a community
                community = s.get(models.CountryCommunity, country_community_id)
                return community
        except:
            return False
