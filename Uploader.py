# meta developer: @kmodules
# requires: aiohttp

import asyncio
import json
import mimetypes
import re
import secrets
import tempfile
from pathlib import Path
from urllib.parse import quote, urlsplit

import aiohttp

from .. import loader, utils

__version__ = (2, 0, 0)


class UploadError(Exception):
    """A localized error key for the user."""


@loader.tds
class UploaderMod(loader.Module):
    """Upload a replied-to file or text to the selected public host."""

    strings = {
        "name": "K:Uploader",
        "uploading": "⚡ <b>Uploading to {}…</b>",
        "reply_to_file": "❌ <b>Reply to a file, photo or text message.</b>",
        "uploaded": "✅ <b>{}</b>\n<code>{}</code>",
        "error": "❌ <b>{}</b> · {}",
        "invalid": "The host did not return a valid link.",
        "empty": "The file is empty or could not be downloaded.",
        "timeout": "Connection timed out.",
        "network": "Could not connect to the host.",
        "failed": "Could not process the file.",
        "text_only": "Paste.rs accepts text messages only.",
        "duration": "Use .litterbox 1h, 12h, 24h or 72h.",
        "large": "The file exceeds the host's size limit.",
        "busy": "Too many uploads. Please try later.",
    }
    strings_ru = {
        "name": "K:Uploader",
        "uploading": "⚡ <b>Загружаю на {}…</b>",
        "reply_to_file": "❌ <b>Ответь на файл, фото или текстовое сообщение.</b>",
        "uploaded": "✅ <b>{}</b>\n<code>{}</code>",
        "error": "❌ <b>{}</b> · {}",
        "invalid": "Сервис не вернул корректную ссылку.",
        "empty": "Файл пуст или его не удалось скачать.",
        "timeout": "Истекло время ожидания ответа.",
        "network": "Не удалось подключиться к сервису.",
        "failed": "Не удалось обработать файл.",
        "text_only": "Для Paste.rs ответь на текстовое сообщение.",
        "duration": "Укажи срок хранения .litterbox 1h, 12h, 24h или 72h.",
        "large": "Файл превышает лимит сервиса.",
        "busy": "Слишком много загрузок. Попробуй позже.",
    }

    _hosts = {
        "catbox": "catbox.moe",
        "litterbox": "litterbox.catbox.moe",
        "pomf": "pomf.lain.la",
        "tmpfiles": "tmpfiles.org",
        "tempsh": "temp.sh",
        "filebin": "filebin.net",
        "gofile": "gofile.io",
        "pasters": "paste.rs",
    }
    _forms = {
        "catbox": ("https://catbox.moe/user/api.php", "fileToUpload"),
        "litterbox": ("https://litterbox.catbox.moe/resources/internals/api.php", "fileToUpload"),
        "pomf": ("https://pomf.lain.la/upload.php", "files[]"),
        "tmpfiles": ("https://tmpfiles.org/api/v1/upload", "file"),
        "tempsh": ("https://temp.sh/upload", "file"),
        "gofile": ("https://upload.gofile.io/uploadfile", "file"),
    }

    @staticmethod
    def _link(service, body, endpoint):
        try:
            if service == "pomf":
                link = json.loads(body)["files"][0]["url"]
            elif service == "tmpfiles":
                link = json.loads(body)["data"]["url"]
            elif service == "gofile":
                link = json.loads(body)["data"]["downloadPage"]
            elif service == "filebin":
                result = json.loads(body)
                if not result["file"]["filename"]:
                    raise UploadError("invalid")
                link = endpoint
            else:
                link = body.strip()
            parts = urlsplit(link)
            domain = UploaderMod._hosts[service]
            if service == "litterbox":
                domain = "litter.catbox.moe"
            elif service == "pomf":
                domain = "lain.la"
            host = parts.hostname or ""
            if (
                parts.scheme != "https"
                or not (host == domain or host.endswith("." + domain))
                or not parts.path.strip("/")
                or parts.username is not None
                or re.search(r'[\s<>"\\]', link)
            ):
                raise UploadError("invalid")
            return link
        except (ValueError, TypeError, KeyError, IndexError, AttributeError):
            raise UploadError("invalid") from None

    async def _send(self, service, path, filename, duration):
        timeout = aiohttp.ClientTimeout(total=900, connect=20, sock_read=120)
        headers = {"User-Agent": "LidFax-Uploader/2.0"}
        async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
            with path.open("rb") as source:
                if service == "filebin":
                    endpoint = f"https://filebin.net/{secrets.token_hex(16)}/{quote(filename, safe='')}"
                    data = source
                elif service == "pasters":
                    endpoint = "https://paste.rs"
                    data = source
                else:
                    endpoint, field = self._forms[service]
                    data = aiohttp.FormData(quote_fields=False)
                    if service in ("catbox", "litterbox"):
                        data.add_field("reqtype", "fileupload")
                    if service == "litterbox":
                        data.add_field("time", duration)
                    data.add_field(
                        field, source, filename=filename,
                        content_type=mimetypes.guess_type(filename)[0] or "application/octet-stream",
                    )
                async with session.post(endpoint, data=data, allow_redirects=False) as response:
                    if response.status == 413:
                        raise UploadError("large")
                    if response.status == 429:
                        raise UploadError("busy")
                    if not 200 <= response.status < 300:
                        raise UploadError(f"HTTP {response.status}")
                    body = await response.text(errors="replace")
                    return self._link(service, body, endpoint)

    async def _upload(self, message, service):
        reply = await message.get_reply_message()
        file = None if getattr(reply, "web_preview", None) else getattr(reply, "file", None)
        text = getattr(reply, "raw_text", None)
        if not file and not text:
            return await utils.answer(message, self.strings("reply_to_file"))

        host = self._hosts[service]
        status = message
        try:
            duration = None
            if service == "litterbox":
                duration = utils.get_args_raw(message).strip().lower() or "1h"
                if duration not in {"1h", "12h", "24h", "72h"}:
                    raise UploadError("duration")
                host += f" · {duration}"
            if service == "pasters" and file:
                raise UploadError("text_only")

            status = await utils.answer(message, self.strings("uploading").format(host))
            with tempfile.TemporaryDirectory(prefix="lidfax-upload-") as folder:
                path = Path(folder) / "payload.bin"
                if file:
                    filename = file.name or f"file_{reply.id}{file.ext or '.bin'}"
                    filename = re.sub(r'[\x00-\x1f"\\/]', "_", filename)
                    if filename.strip(". ") == "":
                        filename = f"file_{reply.id}.bin"
                    with path.open("wb") as target:
                        await self._client.download_media(reply, file=target)
                else:
                    filename = "text.txt"
                    path.write_bytes(text.encode("utf-8"))
                if not path.stat().st_size:
                    raise UploadError("empty")
                link = await self._send(service, path, filename, duration)
        except UploadError as exc:
            key = str(exc)
            reason = key if key.startswith("HTTP ") else self.strings(key)
        except asyncio.TimeoutError:
            reason = self.strings("timeout")
        except aiohttp.ClientError:
            reason = self.strings("network")
        except Exception:
            reason = self.strings("failed")
        else:
            return await utils.answer(
                status, self.strings("uploaded").format(host, utils.escape_html(link))
            )
        await utils.answer(status, self.strings("error").format(host, reason))

    async def catboxcmd(self, message):
        """Загрузить на Catbox."""
        await self._upload(message, "catbox")

    async def litterboxcmd(self, message):
        """[1h/12h/24h/72h] Временная ссылка Litterbox. По умолчанию 1h."""
        await self._upload(message, "litterbox")

    async def pomfcmd(self, message):
        """Загрузить на Pomf."""
        await self._upload(message, "pomf")

    async def tmpfilescmd(self, message):
        """Страница скачивания Tmpfiles."""
        await self._upload(message, "tmpfiles")

    async def tempshcmd(self, message):
        """Временная ссылка Temp.sh."""
        await self._upload(message, "tempsh")

    async def filebincmd(self, message):
        """Создать отдельную ссылку Filebin."""
        await self._upload(message, "filebin")

    async def gofilecmd(self, message):
        """Страница скачивания GoFile."""
        await self._upload(message, "gofile")

    async def pasterscmd(self, message):
        """Загрузить текст на Paste.rs."""
        await self._upload(message, "pasters")
