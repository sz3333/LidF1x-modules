# ВСЕ ПРАВА ПРИНАДЛЕЖАТ ИХ АВТОРАМ, Я ПРОСТО СДЕЛАЛ ФОРК НА ПРОЕКТ И НЕ ВЫДАЮ СЕБЯ ЗА АВТОРА
# meta developer: @mwmodules & forked by DC_24V.t.me
# meta desc: 🚀 Extended Upload Speed Test — long duration test with large data volumes for accurate measurement
# by @mwmodules & forked by DC_24V.t.me
# 🔒 Licensed under the GNU AGPLv3
# 🌐 https://www.gnu.org/licenses/agpl-3.0.html

import asyncio
import aiohttp
import time
from datetime import datetime
from html import escape
from .. import loader, utils

@loader.tds
class ExtendedSpeedTestMod(loader.Module):
    """🚀 Extended Upload Speed Test (twin-safe edition)
    🐾 Accurate upload measurement with smart message editing."""

    strings = {
        "name": "ExtendedSpeedTest",

        "testing_en": "🔄 <b>Running extended upload test...</b>\n<i>📊 Transferring large data volumes for accurate measurement...</i>",
        "testing_ru": "🔄 <b>Запуск расширенного теста отдачи...</b>\n<i>📊 Передача больших объемов данных для точного измерения...</i>",
        "testing_uk": "🔄 <b>Запуск розширеного тесту віддачі...</b>\n<i>📊 Передача великих обсягів даних для точного вимірювання...</i>",

        "progress_en": "🔄 <b>Extended upload test in progress...</b>\n<i>📊 Chunk {}/{} • {} transferred • {:.1f}s elapsed</i>",
        "progress_ru": "🔄 <b>Расширенный тест отдачи в процессе...</b>\n<i>📊 Блок {}/{} • {} передано • {:.1f}с прошло</i>",
        "progress_uk": "🔄 <b>Розширений тест віддачі в процесі...</b>\n<i>📊 Блок {}/{} • {} передано • {:.1f}с минуло</i>",

        "error_en": "❌ <b>Test error:</b>\n<code>{}</code>",
        "error_ru": "❌ <b>Ошибка при тестировании:</b>\n<code>{}</code>",
        "error_uk": "❌ <b>Помилка тестування:</b>\n<code>{}</code>"
    }

    def __init__(self):
        self._running = False
        self.config = loader.ModuleConfig(
            loader.ConfigValue("language", "en", "Module language",
                               validator=loader.validators.Choice(["en", "ru", "uk"])),
            loader.ConfigValue("chunk_size_mb", 25, "Upload chunk size (MiB)",
                               validator=loader.validators.Integer(minimum=1, maximum=64)),
            loader.ConfigValue("total_chunks", 8, "Number of chunks including warmup",
                               validator=loader.validators.Integer(minimum=1, maximum=64)),
            loader.ConfigValue("warmup_chunks", 2, "Warmup chunks excluded from measurement",
                               validator=loader.validators.Integer(minimum=0, maximum=63)),
            loader.ConfigValue("show_provider", False, "Request location and provider from ipinfo.io",
                               validator=loader.validators.Boolean()),
        )

    @staticmethod
    def format_speed(bytes_per_sec):
        mbits = bytes_per_sec * 8 / 1_000_000
        return f"{mbits:.1f} Mbps" if mbits >= 1 else f"{mbits * 1000:.1f} Kbps"

    @staticmethod
    def format_size(size):
        return f"{size / 1024**2:.1f} MiB"

    @staticmethod
    async def upload_chunk(session, data):
        start = time.perf_counter()
        async with session.post("https://speed.cloudflare.com/__up", data=data,
                                allow_redirects=False) as response:
            if not 200 <= response.status < 300:
                raise ValueError(f"HTTP {response.status}")
            await response.read()
        return time.perf_counter() - start

    @staticmethod
    async def measure_ping(session):
        try:
            samples = []
            for _ in range(3):
                start = time.perf_counter()
                async with session.get("https://speed.cloudflare.com/__down?bytes=0", timeout=5) as response:
                    response.raise_for_status()
                    await response.read()
                samples.append(time.perf_counter() - start)
            return f"{sorted(samples)[1] * 1000:.0f} ms"
        except (aiohttp.ClientError, asyncio.TimeoutError):
            return "N/A"

    async def get_network_info(self, session):
        if self.config["show_provider"]:
            try:
                async with session.get("https://ipinfo.io/json", timeout=5) as response:
                    response.raise_for_status()
                    data = await response.json()
                    return {
                        "location": escape(f"{data.get('city', 'N/A')}, {data.get('country', 'N/A')}"),
                        "org": escape(str(data.get("org", "N/A"))),
                    }
            except (aiohttp.ClientError, asyncio.TimeoutError, ValueError, AttributeError):
                pass
        return {"location": "—", "org": "—"}

    @loader.command(
        ru_doc="Тест отдачи. По умолчанию расходует 200 МиБ трафика.",
        uk_doc="Тест віддачі. Типово витрачає 200 МіБ трафіку.",
    )
    async def extspeedtest(self, message):
        """Measure upload speed. Transfers 200 MiB by default."""
        lang = self.config["language"]
        if lang not in ("en", "ru", "uk"):
            lang = "en"
        if self._running:
            return await utils.answer(message, {
                "en": "Test already running.", "ru": "Тест уже идёт.", "uk": "Тест уже триває."
            }[lang])
        size, total, warmup = (self.config[key] for key in ("chunk_size_mb", "total_chunks", "warmup_chunks"))
        if not (all(type(n) is int for n in (size, total, warmup))
                and 1 <= size <= 64 and 0 <= warmup < total <= 64):
            return await utils.answer(message, self.strings[f"error_{lang}"].format(
                "1 ≤ chunk_size_mb ≤ 64, 0 ≤ warmup_chunks &lt; total_chunks ≤ 64"
            ))
        self._running = True
        try:
            await self._test(message, lang, size * 1024**2, total, warmup)
        finally:
            self._running = False

    async def _test(self, message, lang, chunk_size, total_chunks, warmup_chunks):
        msg = await utils.answer(message, self.strings[f"testing_{lang}"])
        start_time = time.perf_counter()
        timeout = aiohttp.ClientTimeout(total=120, connect=15)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            try:
                network_info = await self.get_network_info(session)
                ping = await self.measure_ping(session)
                chunk_data = bytes(chunk_size)
                measurement_duration = 0.0
                last_edit = start_time
                for index in range(total_chunks):
                    elapsed = await self.upload_chunk(session, chunk_data)
                    if index >= warmup_chunks:
                        measurement_duration += elapsed
                    now = time.perf_counter()
                    if now - last_edit >= 3 and index + 1 < total_chunks:
                        await utils.answer(msg, self.strings[f"progress_{lang}"].format(
                            index + 1, total_chunks, self.format_size((index + 1) * chunk_size),
                            now - start_time,
                        ))
                        last_edit = now

                total_duration = time.perf_counter() - start_time
                total_bytes = total_chunks * chunk_size
                measured = total_chunks - warmup_chunks
                if measurement_duration <= 0:
                    raise ValueError("Invalid measurement duration")
                final_speed = measured * chunk_size / measurement_duration

                result = {
                    "en": """<b>🚀 Extended Upload Speed Test Results:</b>

<b>📤 Upload Speed:</b> <code>{}</code>
<b>🕒 HTTP latency:</b> <code>{}</code>

<b>📊 Test Details:</b>
• <code>{}</code> total transferred
• <code>{}</code> measurement chunks
• <code>{:.1f}s</code> measurement time
• <code>{:.1f}s</code> total test time

<b>🌐 Location:</b> <code>{}</code>
<b>📡 Provider:</b> <code>{}</code>
<b>📅 Time:</b> <code>{}</code>""",
                    "ru": """<b>🚀 Результаты расширенного теста отдачи:</b>

<b>📤 Скорость отдачи:</b> <code>{}</code>
<b>🕒 Задержка HTTP:</b> <code>{}</code>

<b>📊 Детали теста:</b>
• <code>{}</code> всего передано
• <code>{}</code> блоков измерения
• <code>{:.1f}с</code> время измерения
• <code>{:.1f}с</code> общее время теста

<b>🌐 Регион:</b> <code>{}</code>
<b>📡 Провайдер:</b> <code>{}</code>
<b>📅 Время:</b> <code>{}</code>""",
                    "uk": """<b>🚀 Результати розширеного тесту віддачі:</b>

<b>📤 Швидкість віддачі:</b> <code>{}</code>
<b>🕒 Затримка HTTP:</b> <code>{}</code>

<b>📊 Деталі тесту:</b>
• <code>{}</code> всього передано
• <code>{}</code> блоків вимірювання
• <code>{:.1f}с</code> час вимірювання
• <code>{:.1f}с</code> загальний час тесту

<b>🌐 Регіон:</b> <code>{}</code>
<b>📡 Провайдер:</b> <code>{}</code>
<b>📅 Час:</b> <code>{}</code>"""
                }[lang]

                await utils.answer(msg, result.format(
                    self.format_speed(final_speed),
                    ping,
                    self.format_size(total_bytes),
                    measured,
                    measurement_duration,
                    total_duration,
                    network_info["location"],
                    network_info["org"],
                    datetime.now().strftime("%d.%m.%Y %H:%M:%S")
                ))

            except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as exc:
                detail = str(exc) if isinstance(exc, ValueError) else type(exc).__name__
                await utils.answer(msg, self.strings[f"error_{lang}"].format(escape(detail)))
