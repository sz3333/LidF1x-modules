__version__ = (0, 1, 0)

# This Source Code Form is subject to the terms of the Mozilla Public License, v. 2.0.
# If a copy of the MPL was not distributed with this file, You can obtain one at https://mozilla.org/MPL/2.0/

# meta developer: DC_24V.t.me
# scope: inline
# scope: hikka_only
# scope: hikka_min 1.3.0

from .. import loader, utils
from telethon.tl.types import Message
import random, asyncio, aiohttp

@loader.tds
class YiffScrollerMod(loader.Module):
    """Няшный Furry мод с кэшем 🐾 + галерея + арты e621"""

    strings = {
        "name": "YiffScroller",
        "fetching": "Мяу~ тяну из хранилища арт 🐾",
        "fetching_remote": "Мурр~ загружаю сообщения с канала… потерпи котейку~",
        "no_media": "Ничего не нашёл, даже хвостик не видно :(",
        "no_cache": "Кеш пуст! Сначала загрузи медиа командой .furrload",
        "error": "Упс... что-то поломалось 🧨",
        "cleared": "Кеш очищен! Чисто как в ванной после тебя 🛁",
        "info": "📦 В кеше: <b>{}</b> медиа\n🔁 Запросов: <b>{}</b>",
        "channel_error": "Все каналы недоступны 😿 Попробуй добавить свой канал командой .furrset <канал>",
        "channel_set": "✅ Канал установлен: <b>{}</b>",
    }

    def __init__(self):
        self._task = None
        self.config = loader.ModuleConfig(
            loader.ConfigValue(
                "channels",
                [],
                "Список каналов для загрузки",
                validator=loader.validators.Series()
            ),
            loader.ConfigValue(
                "max_messages",
                2000,
                "Максимум сообщений для загрузки",
                validator=loader.validators.Integer()
            )
        )

    async def send_furry(self):
        """Фурри? фурри"""
        channel = random.choice(self.config['channels'])
        msgs = (await self.client.get_messages(channel, limit=0)).total
        return f"https://t.me/{channel[1:]}/{random.randint(1, msgs)}"

    @loader.command(ru_doc="Открыть скроллер пикч🐾")
    async def furrcmd(self, message: Message):
        """Open furry scroller"""
        if message.chat_id != self.tg_id:
            return await utils.answer(message, "🔒 Только в Избранном.")
        if not self.config["channels"]:
            return await utils.answer(message, "Медиатека пуста.")
        await message.delete()
        await self.inline.gallery(
            message=message,
            next_handler=self.send_furry,
            caption=f"<i>🐾 YiffScroller {utils.ascii_face()}</i>",
        )

    async def furrsetcmd(self, message: Message):
        """Добавляет новый канал в список: .furrset @channel"""
        if message.chat_id != self.tg_id:
            return await utils.answer(message, "🔒 Только в Избранном.")
        args = utils.get_args_raw(message)
        if not args:
            await utils.answer(message, "Использование: .furrset @channel_name")
            return
        ch = args.strip()
        try:
            await message.client.get_entity(ch)
            channels = self.config["channels"]
            if isinstance(channels, str):
                channels = [c.strip() for c in channels.split(",")]
            if ch not in channels:
                channels.append(ch)
                self.config["channels"] = channels
            await utils.answer(message, self.strings("channel_set").format(utils.escape_html(ch)))
        except Exception:
            await utils.answer(message, "❌ Канал недоступен")

    async def e6cmd(self, message):
        """.e6 тег;тег;тег количество"""
        if message.chat_id != self.tg_id:
            return await utils.answer(message, "🔒 Только в Избранном.")
        args = utils.get_args_raw(message).split()
        if len(args) < 2:
            await utils.answer(message, "❌ Используй: `.e6 femboy;catboy 5`")
            return
        tags = args[0].split(";")
        try:
            count = int(args[1])
        except ValueError:
            await utils.answer(message, "❌ Количество должно быть числом")
            return
        if not 1 <= count <= 10:
            return await utils.answer(message, "Количество должно быть от 1 до 10.")
        if self._task and not self._task.done():
            return await utils.answer(message, "Уже запущено.")
        self._task = asyncio.create_task(self._send_e6(message, tags, count))
        await utils.answer(message, "Запрос запущен.")

    async def _send_e6(self, message, tags, count):
        try:
            await self._send_batch(message, tags, count)
        except Exception:
            await utils.answer(message, "⚠️ Отправка прервана.")
        finally:
            if self._task is asyncio.current_task():
                self._task = None

    async def _send_batch(self, message, tags, count):
        headers = {"User-Agent": "HikkaBot/1.0 by Lidik"}
        sent = 0
        tag_query = "+".join(tags)
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15)) as session:
            for _ in range(count):
                url = f"https://e621.net/posts.json?tags={tag_query}+order:random&limit=1"
                try:
                    async with session.get(url, headers=headers) as resp:
                        if resp.status != 200:
                            break
                        data = await resp.json()
                        posts = data.get("posts", [])
                        if not posts:
                            break
                        for post in posts[:1]:
                            if post.get("rating") != "s":
                                continue
                            file_url = post.get("file", {}).get("url")
                            if not file_url:
                                continue
                            try:
                                await message.client.send_file(
                                    message.chat_id,
                                    file_url,
                                    caption="Медиатека"
                                )
                                sent += 1
                            except Exception:
                                continue
                            await asyncio.sleep(random.randint(5, 10))
                except Exception:
                    break
        await message.respond(f"Отправлено: {sent} из {count}.")

    async def stop_e6cmd(self, message):
        """Остановить e621"""
        await self.on_unload()
        await utils.answer(message, "🛑 Остановлено.")

    async def on_unload(self):
        task, self._task = self._task, None
        if task:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
