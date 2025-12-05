from telegram import Update
from telethon import events
from start import start_command, admin_command
from common.common import create_folders
from OpenAISingleton import OpenAISingleton
from TeleBotSingleton import TeleBotSingleton
from TeleClientSingleton import TeleClientSingleton
from Config import Config
from common.back_to_home_page import (
    back_to_admin_home_page_handler,
    back_to_user_home_page_handler,
)
from common.error_handler import error_handler

from user.user_calls import *
from user.user_settings import *

from admin.admin_calls import *
from admin.admin_settings import *
from admin.broadcast import *
from admin.ban import *
from admin.platform_settings import *
from admin.country_community_settings import *
from admin.payment_methods_settings import *

from transactions_manager import *

from models import init_db

from MyApp import MyApp


def setup_and_run():
    create_folders()
    init_db()
    OpenAISingleton()

    app = MyApp.build_app()

    app.add_handler(withdraw_deposit_requests_handler, group=1)
    app.add_handler(get_receipt_handler, group=1)
    app.add_handler(send_transaction_to_process_handler, group=1)
    app.add_handler(choose_account_number_handler, group=1)
    app.add_handler(choose_payment_method_handler, group=1)
    app.add_handler(end_session_command, group=1)
    app.add_handler(get_missing_handler, group=1)

    # PROCESS TRANSACTION (MANUALLY)
    app.add_handler(approve_transaction_handler, group=2)
    app.add_handler(confirm_approve_handler, group=2)
    app.add_handler(get_proof_handler, group=2)
    app.add_handler(edit_amount_handler, group=2)
    app.add_handler(get_new_amount_handler, group=2)
    app.add_handler(decline_transaction_handler, group=2)
    app.add_handler(get_decline_reason_handler, group=2)
    app.add_handler(back_to_edit_amount_handler, group=2)
    app.add_handler(back_to_handle_transaction_handler, group=2)

    app.add_handler(user_settings_handler)
    app.add_handler(change_lang_handler)

    # PAYMENT METHODS SETTINGS
    app.add_handler(add_payment_method_handler)
    app.add_handler(show_payment_methods_handler)
    app.add_handler(update_payment_method_handler)
    app.add_handler(payment_method_settings_handler)

    # ADMIN SETTINGS
    app.add_handler(show_admins_handler)
    app.add_handler(add_admin_handler)
    app.add_handler(remove_admin_handler)
    app.add_handler(admin_settings_handler)

    # PLATFORM SETTINGS
    app.add_handler(add_platform_handler)
    app.add_handler(update_platform_handler)
    app.add_handler(remove_platform_handler)
    app.add_handler(platform_settings_handler)

    # COUNTRY COMMUNITY SETTINGS
    app.add_handler(update_country_community_handler)
    app.add_handler(remove_country_community_handler)
    app.add_handler(add_country_community_handler)
    app.add_handler(country_community_settings_handler)

    app.add_handler(broadcast_message_handler)

    app.add_handler(ban_unban_user_handler)

    app.add_handler(admin_command)
    app.add_handler(start_command)
    app.add_handler(find_id_handler)
    app.add_handler(hide_ids_keyboard_handler)
    app.add_handler(back_to_user_home_page_handler)
    app.add_handler(back_to_admin_home_page_handler)

    app.add_error_handler(error_handler)

    tele_client = TeleClientSingleton()

    tele_client.add_event_handler(
        callback=paste_receipte,
        event=events.NewMessage(incoming=True, chats=Config.RECEIPTS_GROUP_ID),
    )

    tele_bot = TeleBotSingleton()

    app.run_polling(allowed_updates=Update.ALL_TYPES, close_loop=False)

    tele_client.disconnect()
    tele_bot.disconnect()
