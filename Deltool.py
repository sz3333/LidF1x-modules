# meta developer: LidF1x.

from html import escape

from .. import loader, utils


@loader.tds
class InstantDeleteMod(loader.Module):
    """Отправляет и мгновенно удаляет сообщение."""

    strings = {"name": "InstantDelete"}

    @loader.command()
    async def sd(self, message):
        """<текст> — отправить и удалить сразу"""
        text = utils.get_args_raw(message)
        if not text or not text.strip():
            return await utils.answer(message, "❌ Нет текста")
        sent = await utils.answer(message, escape(text, quote=False), parse_mode="html")
        try:
            await sent.delete()
        except Exception:
            await utils.answer(message, "⚠️ Не удалось удалить сообщение. Проверьте чат.")
