# meta developer: @DC_24V
# scope: hikka_only
# scope: hikka_min 1.6.2

import asyncio
import logging

from .. import loader, utils


@loader.tds
class CheeseModule(loader.Module):
    """Модуль для отправки сыра 🧀"""

    strings = {
        "name": "CheeseSender",
        "already_cheesing": "Уже сыримся! 🧀",
        "start_cheesing": "Начинаю сырить каждые 10 секунд! 🧀",
        "not_cheesing": "Мы и так не сырим! 🧀",
        "stop_cheesing": "Стоп! Сырок закончился. 🧀❌",
    }

    strings_ru = {
        "already_cheesing": "Уже сыримся! 🧀",
        "start_cheesing": "Начинаю сырить каждые 10 секунд! 🧀",
        "not_cheesing": "Мы и так не сырим! 🧀",
        "stop_cheesing": "Стоп! Сырок закончился. 🧀❌",
    }

    def __init__(self):
        self.tasks = {}

    async def client_ready(self, client, db):
        self._client = client

    async def send_cheese(self, chat_id: int):
        try:
            while True:
                await self._client.send_message(chat_id, "🧀")
                await asyncio.sleep(10)
        except Exception as exc:
            logging.getLogger(__name__).warning("CheeseSender остановлен: %s", type(exc).__name__)
        finally:
            if self.tasks.get(chat_id) is asyncio.current_task():
                self.tasks.pop(chat_id, None)

    @loader.command(ru_doc="Начать сырить каждые 10 секунд")
    async def сырcmd(self, message):
        """Начать отправлять сыр"""
        chat_id = message.chat_id

        if chat_id in self.tasks:
            await utils.answer(message, self.strings("already_cheesing"))
            return

        self.tasks[chat_id] = asyncio.create_task(self.send_cheese(chat_id))
        await utils.answer(message, self.strings("start_cheesing"))

    @loader.command(ru_doc="Остановить сыр")
    async def стопсырcmd(self, message):
        """Остановить отправку сыра"""
        chat_id = message.chat_id

        task = self.tasks.pop(chat_id, None)
        if not task:
            await utils.answer(message, self.strings("not_cheesing"))
            return

        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        await utils.answer(message, self.strings("stop_cheesing"))

    async def on_unload(self):
        tasks = list(self.tasks.values())
        self.tasks.clear()
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
