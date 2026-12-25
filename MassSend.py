# -*- coding: utf-8 -*-
# meta developer: @DC_24V
# Original author: @ExclusiveFurry

import asyncio
from html import escape

from telethon import types
from telethon.errors import FloodWaitError, PeerFloodError
from .. import loader, utils


@loader.tds
class МассоваяРассылкаПоЧатамМод(loader.Module):
    """Объявления для групп, которыми вы управляете. Сначала показывает предпросмотр."""

    strings = {"name": "Массовая рассылка по чатам"}

    def __init__(self):
        self._sending = False
        self._stop = asyncio.Event()

    @staticmethod
    def _managed_group(entity):
        group = isinstance(entity, types.Chat) or (
            isinstance(entity, types.Channel) and entity.megagroup
        )
        return (
            group and not getattr(entity, "left", False)
            and not getattr(entity, "deactivated", False)
            and not getattr(entity, "migrated_to", None)
            and (getattr(entity, "creator", False) or getattr(entity, "admin_rights", None))
        )

    @loader.owner
    async def mymsgcmd(self, message):
        """[--confirm] <текст> — предпросмотр объявления. --stop останавливает рассылку."""
        args = utils.get_args_raw(message).strip()
        if args == "--stop":
            self._stop.set()
            return await utils.answer(message, "⏹ Останавливаю…" if self._sending else "Рассылка не запущена.")
        if self._sending:
            return await utils.answer(message, "Уже идёт рассылка. Остановка: <code>.mymsg --stop</code>.")
        parts = args.split(maxsplit=1)
        confirm = parts[:1] == ["--confirm"]
        if not args or (confirm and len(parts) == 1):
            return await utils.answer(message, "Укажи текст объявления.")
        text = parts[1] if confirm else args
        self._sending = True
        self._stop.clear()
        try:
            dialogs = await message.client.get_dialogs()
            groups = [d.entity for d in dialogs if self._managed_group(d.entity)]
            if not groups:
                return await utils.answer(message, "Нет доступных групп, где вы администратор.")
            if not confirm:
                return await utils.answer(
                    message, f"📢 Предпросмотр для групп под вашим управлением ({len(groups)}).\n"
                    f"<blockquote>{escape(text[:500])}</blockquote>\n"
                    "Для отправки повторите команду с <code>--confirm</code> перед текстом."
                )

            status = await utils.answer(message, f"📢 Групп: {len(groups)}. Остановка: <code>.mymsg --stop</code>.")
            success = errors = 0
            reason = "Завершено"
            for index, group in enumerate(groups):
                if self._stop.is_set():
                    reason = "Остановлено"
                    break
                try:
                    await message.client.send_message(group, text)
                except (FloodWaitError, PeerFloodError):
                    reason = "Остановлено из-за ограничения Telegram"
                    errors += 1
                    break
                except Exception:
                    errors += 1
                else:
                    success += 1
                if index + 1 < len(groups):
                    try:
                        await asyncio.wait_for(self._stop.wait(), timeout=8)
                    except asyncio.TimeoutError:
                        pass
            await utils.answer(
                status, f"📢 {reason}. Отправлено: {success} из {len(groups)}. "
                f"Ошибок: {errors}. Пропущено: {len(groups) - success - errors}."
            )
        finally:
            self._sending = False

    async def on_unload(self):
        self._stop.set()
