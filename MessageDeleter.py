# coding: utf-8
# Module by ChatGPT
from .. import loader, utils


@loader.tds
class MessageDeleterMod(loader.Module):
    """Удаляет последние собственные сообщения до команды."""

    strings = {
        "name": "MessageDeleter",
        "deleted": "🗑 Удалено сообщений: {}.",
        "invalid_arg": "🚫 Укажите положительное целое число. Пример: <code>.delmsg 5</code>.",
    }

    @loader.owner
    async def delmsgcmd(self, message):
        """<количество> — удалить свои предыдущие сообщения в этом чате."""
        args = utils.get_args_raw(message).strip()
        if not args.isdecimal() or len(args) > 9 or int(args) < 1:
            return await utils.answer(message, self.strings("invalid_arg"))

        count = int(args)
        deleted = 0
        batch = []
        try:
            async for msg in message.client.iter_messages(
                message.chat_id, from_user="me", offset_id=message.id, limit=count
            ):
                if msg.id >= message.id or not msg.out:
                    continue
                batch.append(msg.id)
                if len(batch) == 100:
                    await message.client.delete_messages(message.chat_id, batch)
                    deleted += len(batch)
                    batch = []
            if batch:
                await message.client.delete_messages(message.chat_id, batch)
                deleted += len(batch)
        except Exception as exc:
            return await utils.answer(
                message, f"⚠️ Остановлено. Удалено {deleted} из {count}. "
                f"Причина: <code>{type(exc).__name__}</code>."
            )
        await utils.answer(message, self.strings("deleted").format(deleted))
