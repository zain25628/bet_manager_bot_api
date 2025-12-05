from common.common import now_iso
import hashlib
import models
import aiohttp
import logging

log = logging.getLogger(__name__)


def sha256(text: str):
    return hashlib.sha256(text.encode()).hexdigest()


def md5(text: str):
    return hashlib.md5(text.encode()).hexdigest()


def get_confirm(val: str, hash_val: str):
    return md5(f"{val}:{hash_val}")


async def deposit(user_id: int, amount: float, platform_id: int, country: str):
    id = None
    hash = None
    password = None
    with models.session_scope() as s:
        mobicash_account = (
            s.query(models.MobiCashAccount)
            .filter_by(platform_id=platform_id, country=country)
            .first()
        )
        id = mobicash_account.id
        hash = mobicash_account.hash
        password = mobicash_account.password
    step2 = md5(f"summa={amount}&cashierpass={password}&cashdeskid={id}")
    step1 = sha256(f"hash={hash}&lng=en&userid={user_id}")
    sign = sha256(step1 + step2)
    confirm = get_confirm(user_id, hash)
    headers = {"sign": sign}
    url = f"https://partners.servcul.com/CashdeskBotAPI/Deposit/{user_id}/Add"
    j = {
        "cashdeskid": id,
        "lng": "en",
        "summa": float(amount),
        "confirm": confirm,
    }
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=j, headers=headers) as response:
                data = await response.json()
                return data

    except Exception as e:
        log.error(f"Error in {__name__}.deposit: {e}")
        return False


async def withdraw(user_id: int, code: str, platform_id: int, country: str):
    id = None
    hash = None
    password = None
    with models.session_scope() as s:
        mobicash_account = (
            s.query(models.MobiCashAccount)
            .filter_by(platform_id=platform_id, country=country)
            .first()
        )
        id = mobicash_account.id
        hash = mobicash_account.hash
        password = mobicash_account.password
    step1 = sha256(f"hash={hash}&lng=en&userid={user_id}")
    step2 = md5(f"code={code}&cashierpass={password}&cashdeskid={id}")
    sign = sha256(step1 + step2)
    confirm = get_confirm(user_id, hash)
    headers = {"sign": sign}
    url = f"https://partners.servcul.com/CashdeskBotAPI/Deposit/{user_id}/Payout"
    j = {
        "cashdeskid": id,
        "lng": "en",
        "code": code,
        "confirm": confirm,
    }
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=j, headers=headers) as response:
                data = await response.json()
                return data

    except Exception as e:
        log.error(f"Error in {__name__}.deposit: {e}")
        return False


async def get_balance(platform_id: int, country: str):
    id = None
    hash = None
    password = None
    with models.session_scope() as s:
        mobicash_account = (
            s.query(models.MobiCashAccount)
            .filter_by(platform_id=platform_id, country=country)
            .first()
        )
        id = mobicash_account.id
        hash = mobicash_account.hash
        password = mobicash_account.password
    dt = now_iso().strftime("%Y.%m.%d %H:%M:%S")
    step1 = sha256(f"hash={hash}&cashdeskid={id}&dt={dt}")
    step2 = md5(f"dt={dt}&cashierpass={password}&cashdeskid={id}")
    sign = sha256(step1 + step2)
    confirm = md5(f"{id}:{hash}")
    headers = {"sign": sign}
    url = f"https://partners.servcul.com/CashdeskBotAPI/Cashdesk/{id}/Balance"
    params = {"confirm": confirm, "dt": dt}
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, params=params, headers=headers) as response:
                data = await response.json()
                return data

    except Exception as e:
        log.error(f"Error in {__name__}.deposit: {e}")
        return False


async def search_user(user_id: int, platform_id: int, country: str):
    id = None
    hash = None
    password = None
    with models.session_scope() as s:
        mobicash_account = (
            s.query(models.MobiCashAccount)
            .filter_by(platform_id=platform_id, country=country)
            .first()
        )
        id = mobicash_account.id
        hash = mobicash_account.hash
        password = mobicash_account.password
    step1 = sha256(f"hash={hash}&userid={user_id}&cashdeskid={id}")
    step2 = md5(f"userid={user_id}&cashierpass={password}&hash={hash}")
    sign = sha256(step1 + step2)
    confirm = get_confirm(user_id, hash)
    headers = {"sign": sign}
    url = f"https://partners.servcul.com/CashdeskBotAPI/Users/{user_id}"
    params = {"confirm": confirm, "cashdeskid": id}
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, params=params, headers=headers) as response:
                data = await response.json()
                return data

    except Exception as e:
        log.error(f"Error in {__name__}.deposit: {e}")
        return False
