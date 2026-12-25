__version__ = (1, 2, 0)
# meta developer: @DC_24V
from telethon.tl.types import Message
from .. import loader, utils
import asyncio
import logging
import random

logger = logging.getLogger(__name__)

@loader.tds
class KisikAutoMod(loader.Module):
    """Автоматически ухаживает за котиком в @Kisik_Kotik_Bot"""

    strings = {
        "name": "KisikAuto",
        "started": "🐱 <b>Автоуход за котиком запущен!</b>\nБот: @Kisik_Kotik_Bot\nИнтервал: ~5 минут",
        "stopped": "🛑 <b>Автоуход за котиком остановлен</b>",
        "not_started": "❌ <b>Автоуход не запущен</b>",
        "bot_not_found": "❌ <b>Бот @Kisik_Kotik_Bot не найден в диалогах</b>",
        "error": "❌ <b>Ошибка:</b> {error}",
        "status_running": "🟢 <b>Автоуход активен</b>\nИнтервал между циклами: 5 минут",
        "status_stopped": "🔴 <b>Автоуход остановлен</b>"
    }

    def __init__(self):
        self.running = False
        self.task = None
        self._lock = asyncio.Lock()
        self.bot_username = "Kisik_Kotik_Bot"

    async def client_ready(self, client, db):
        self.client = client

    async def find_bot(self):
        try:
            async for dialog in self.client.iter_dialogs():
                if (getattr(dialog.entity, "username", None) or "").casefold() == self.bot_username.casefold():
                    return dialog.entity
            return None
        except Exception:
            logger.exception("Error finding bot")
            return None

    async def click_button_and_handle_response(self, bot_entity, button_text):
        try:
            sent = await self.client.send_message(bot_entity, button_text)
            await asyncio.sleep(random.uniform(1.5, 3.5))

            messages = await self.client.get_messages(bot_entity, limit=10, min_id=sent.id)

            for msg in messages:
                if msg.out or msg.id <= sent.id:
                    continue
                if msg.reply_markup and hasattr(msg.reply_markup, 'rows'):
                    buttons = []
                    for row in msg.reply_markup.rows:
                        for button in row.buttons:
                            if hasattr(button, 'data'):
                                buttons.append(button)

                    if buttons:
                        # небольшая пауза перед кликом, будто человек читает кнопки
                        await asyncio.sleep(random.uniform(0.4, 1.8))
                        random_button = random.choice(buttons)
                        await msg.click(data=random_button.data)
                        logger.info(f"Clicked inline button after {button_text}")
                        return True

            return False

        except Exception:
            logger.exception(f"Error in click_button_and_handle_response for {button_text}")
            return False

    async def care_cycle(self, bot_entity):
        actions = [
            "Clothes 🧢",
            "Check the kitty",
            "Go for a walk 🧭",
            "Feed",
            "Care",
            "Play"
        ]

        for action in actions:
            await self.click_button_and_handle_response(bot_entity, action)
            await asyncio.sleep(3)

    async def auto_care_loop(self, bot_entity):
        try:
            while self.running:
                try:
                    await self.care_cycle(bot_entity)
                except Exception:
                    logger.exception("Care cycle failed")
                await asyncio.sleep(300)
        finally:
            if self.task is asyncio.current_task():
                self.running = False
                self.task = None

    async def on_unload(self):
        async with self._lock:
            await self._stop()

    async def _stop(self):
        self.running = False
        task, self.task = self.task, None
        if task:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    @loader.command(ru_doc="Запустить автоуход за котиком")
    async def kisikstart(self, message: Message):
        """Запустить автоуход за котиком."""
        async with self._lock:
            if not self.running:
                bot_entity = await self.find_bot()
                if not bot_entity:
                    return await utils.answer(message, self.strings("bot_not_found"))
                self.running = True
                self.task = asyncio.create_task(self.auto_care_loop(bot_entity))
        await utils.answer(message, self.strings("started"))

    @loader.command(ru_doc="Остановить автоуход за котиком")
    async def kisikstop(self, message: Message):
        """Остановить автоуход за котиком."""
        async with self._lock:
            was_running = self.running
            await self._stop()
        await utils.answer(message, self.strings("stopped" if was_running else "not_started"))

    @loader.command(ru_doc="Проверить статус автоухода")
    async def kisikstatus(self, message: Message):
        if self.running:
            await utils.answer(message, self.strings("status_running"))
        else:
            await utils.answer(message, self.strings("status_stopped"))
