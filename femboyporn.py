# found by @DC_24V, made by some good Unknown person

from .. import loader, utils
import random


class FemboyPickerMod(loader.Module):
    """Личная медиатека. Отправка только в Избранное."""
    strings = {"name": " FemboyPorn"}

    def __init__(self):
        self.config = loader.ModuleConfig(
            loader.ConfigValue("channels", [], "Источники личной медиатеки",
                               validator=loader.validators.Series())
        )

    @loader.owner
    async def fpcmd(self, message):
        """[photo|video] — личная медиатека в Избранном."""
        if message.chat_id != self.tg_id:
            return await utils.answer(message, "🔒 Только в Избранном.")
        channels = self.config["channels"]
        if not channels:
            return await utils.answer(message, "Медиатека пуста.")
        args = utils.get_args_raw(message)
        media_types = ["photo", "video"]
        if args and args.lower() not in media_types:
            return await utils.answer(message, "Неизвестный формат медиа.")
        media_filter = args.lower() or None

        selected_channel = random.choice(channels)

        try:
            messages = []
            async for msg in self.client.iter_messages(selected_channel, limit=300):
                if media_filter == "photo" and msg.photo:
                    messages.append(msg)
                elif media_filter == "video" and msg.video:
                    messages.append(msg)
                elif not media_filter and (msg.photo or msg.video):
                    messages.append(msg)

            if not messages:
                await message.edit("❌ Нет подходящих медиа.")
                return

            random_msg = random.choice(messages)

            await self.client.send_file(
                message.chat_id,
                file=random_msg.media,
                reply_to=message.reply_to_msg_id if message.is_reply else None,
            )
            await message.delete()

        except Exception:
            await utils.answer(message, "❌ Не удалось получить медиа.")
