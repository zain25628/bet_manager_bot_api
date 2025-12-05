import logging
from typing import Optional
from openai import AsyncOpenAI
from Config import Config

log = logging.getLogger(__name__)


class OpenAISingleton:
    _client: Optional[AsyncOpenAI] = None

    def __new__(cls, *args, **kwargs):
        if cls._client is not None:
            return cls._client
        cls._client = AsyncOpenAI(api_key=Config.OPENAI_API_KEY)
        return cls._client

    @classmethod
    async def send_message(cls, messages: list[dict]):
        resp = await OpenAISingleton().chat.completions.create(
            model="gpt-4o",
            messages=messages,
            temperature=0.7,
        )
        return resp.choices[0].message.content.strip()
