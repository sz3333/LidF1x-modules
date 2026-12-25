# meta developer: LidF1x.

import asyncio
import re
import time
from functools import lru_cache
from html import escape

from .. import loader, utils

try:
    import pymorphy3

    _morph = pymorphy3.MorphAnalyzer()
except (ImportError, OSError):
    _morph = None

_WORD = re.compile(r"[^\W\d_]+")
_BATCH = 100


@lru_cache(maxsize=4096)
def _lemma(word):
    if _morph is None:
        return word
    parsed = _morph.parse(word)
    return parsed[0].normal_form if parsed else word


def _parse_query(raw):
    """Фразу берём в кавычки, чтобы опечатка в лимите не расширяла поиск."""
    match = re.fullmatch(r'(?:"([^"]+)"|([^"\s]+))(?:\s+([0-9]{1,9}))?', raw.strip())
    if not match:
        raise ValueError
    phrase, word, number = match.groups()
    query = (phrase or word).strip().casefold()
    limit = int(number) if number else None
    if not query or limit == 0:
        raise ValueError
    lemma = _lemma(query) if _morph and word and _WORD.fullmatch(word) else None
    return query, lemma, limit


def _msg_matches(text, query, lemma):
    text = text.casefold()
    if query in text:
        return True
    return lemma is not None and any(_lemma(w) == lemma for w in _WORD.findall(text))


@loader.tds
class WordScanner(loader.Module):
    """Поиск по подстроке или фразе. Для одиночного слова доступна морфология."""

    strings = {
        "name": "WordScanner",
        "usage": 'Укажи слово или фразу в кавычках и необязательный лимит больше нуля. '
                 'Пример: <code>.findbw "два слова" 500</code>.',
    }

    async def _scan(self, message, delete):
        try:
            query, lemma, limit = _parse_query(utils.get_args_raw(message))
        except ValueError:
            return await utils.answer(message, self.strings("usage"))

        hint = f"Формы слова <code>{escape(lemma)}</code> и подстрока" if lemma else "По подстроке"
        chat, before = message.chat_id, message.id
        status = await utils.answer(message, f"🔍 Сканирую… {hint}")
        checked = 0
        ids = []
        updated = time.monotonic()
        try:
            async for msg in message.client.iter_messages(chat, offset_id=before, limit=limit):
                if msg.id >= before:
                    continue
                checked += 1
                text = getattr(msg, "raw_text", None) or getattr(msg, "message", None)
                if text and _msg_matches(text, query, lemma):
                    ids.append(msg.id)
                if checked % 200 == 0 and time.monotonic() - updated >= 3:
                    await utils.answer(status, f"🔍 Проверено {checked}, найдено {len(ids)}. {hint}")
                    updated = time.monotonic()
        except Exception as exc:
            return await utils.answer(
                status, f"⚠️ Сканирование прервано ({type(exc).__name__}). Удаление не начато."
            )

        if not delete or not ids:
            return await utils.answer(
                status, f"🔍 Найдено <b>{len(ids)}</b> из <b>{checked}</b> сообщений. {hint}."
            )

        await utils.answer(status, f"🔥 Удаляю <b>{len(ids)}</b> сообщений…")
        deleted = 0
        for index in range(0, len(ids), _BATCH):
            chunk = ids[index:index + _BATCH]
            try:
                await message.client.delete_messages(chat, chunk)
            except Exception as exc:
                return await utils.answer(
                    status, f"⚠️ Остановлено ({type(exc).__name__}). Удалено {deleted} из {len(ids)}."
                )
            deleted += len(chunk)
            if deleted < len(ids):
                await asyncio.sleep(0.1)
        await utils.answer(status, f"🗑 Удалено <b>{deleted}</b> из <b>{len(ids)}</b> найденных.")

    async def findbwcmd(self, message):
        """<слово или "фраза"> [лимит] — проверить число совпадений."""
        await self._scan(message, delete=False)

    @loader.owner
    async def delbwcmd(self, message):
        """<слово или "фраза"> [лимит] — удалить совпадения. Предпросмотр через .findbw."""
        await self._scan(message, delete=True)
