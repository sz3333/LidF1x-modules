# meta developer: @DC_24V
# requires: playwright

import asyncio
import io
from contextlib import suppress
from html import escape
from urllib.parse import urlsplit

from .. import loader, utils


def _parse_request(raw):
    parts = raw.strip().split(maxsplit=1)
    wait = 10
    if len(parts) == 2 and parts[0].isdecimal() and len(parts[0]) <= 2:
        wait, url = int(parts[0]), parts[1]
    elif len(parts) == 1 and not parts[0].isdecimal():
        url = parts[0]
    else:
        raise ValueError
    if wait > 60 or any(ch.isspace() or ord(ch) < 32 for ch in url) or "\\" in url:
        raise ValueError
    if "://" not in url:
        url = "https://" + url
    parsed = urlsplit(url)
    if (parsed.scheme not in ("http", "https") or not parsed.hostname
            or parsed.username is not None or parsed.port == 0):
        raise ValueError
    return wait, url


@loader.tds
class WebShotMod(loader.Module):
    """Скриншот страницы в PNG без сжатия Telegram."""

    strings = {"name": "WebShot"}

    @staticmethod
    async def _capture(playwright, url, wait):
        browser = await playwright.chromium.launch(headless=True, timeout=30000)
        try:
            page = await browser.new_page(
                viewport={"width": 1366, "height": 2000},
                locale="ru-RU",
                device_scale_factor=1,
                accept_downloads=False,
            )
            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
            await page.wait_for_timeout(wait * 1000)
            await page.evaluate("() => window.scrollTo(0, document.documentElement.scrollHeight / 3)")
            await page.wait_for_timeout(400)
            await page.evaluate("() => window.scrollTo(0, 0)")
            await page.wait_for_timeout(600)
            return await page.screenshot(full_page=True, scale="css", timeout=30000)
        finally:
            await browser.close()

    @loader.owner
    async def webshotcmd(self, message):
        """[ожидание 0–60 секунд] <URL> — сделать скриншот сайта."""
        try:
            wait, url = _parse_request(utils.get_args_raw(message))
        except ValueError:
            return await utils.answer(
                message, "Укажи HTTP(S)-адрес и необязательную задержку от 0 до 60 с.\n"
                "<code>.webshot 5 https://example.com</code>"
            )
        try:
            from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeout
        except ImportError:
            return await utils.answer(
                message, "Установи <code>pip install playwright</code> и "
                "<code>playwright install chromium</code>."
            )

        host = escape(urlsplit(url).hostname)
        status = await utils.answer(message, f"🌐 Открываю <code>{host}</code>…")
        try:
            async with async_playwright() as pw:
                png = await asyncio.wait_for(self._capture(pw, url, wait), timeout=wait + 100)
            if not png:
                return await utils.answer(status, "❌ Скриншот пустой.")
            with io.BytesIO(png) as file:
                file.name = f"webshot_{wait}s.png"
                await message.client.send_file(
                    message.chat_id, file=file, force_document=True,
                    caption=f"🌐 <b>WebShot</b> · <code>{host}</code> · {wait} с",
                    parse_mode="html", reply_to=message.reply_to_msg_id,
                )
        except (PlaywrightTimeout, asyncio.TimeoutError):
            return await utils.answer(status, "⌛ Страница не ответила вовремя.")
        except Exception as exc:
            return await utils.answer(status, f"❌ Не удалось сделать или отправить снимок ({type(exc).__name__}).")

        with suppress(Exception):
            await status.delete()
