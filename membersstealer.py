# meta developer: @xdesai && LidF1x
# Команда steal вынесена из ChatModule в отдельный модуль

__version__ = (0, 1, 0)

import asyncio

from telethon import functions
from telethon.tl.types import Channel, Chat
from telethon.errors import (
    FloodWaitError,
    PeerFloodError,
    UsersTooMuchError,
    ChatAdminRequiredError,
    UserPrivacyRestrictedError,
    UserNotMutualContactError,
    UserChannelsTooMuchError,
)

from .. import loader, utils


@loader.tds
class MembersStealer(loader.Module):
    """Переносит участников из одного чата в другой.
    Команду пишешь в чате, КУДА добавлять, а ID указываешь того чата, ОТКУДА брать."""

    strings = {
        "name": "MembersStealer",
        "invalid_args": "❌ <b>Неверные аргументы.</b>\nПример: <code>.steal -1001234567890</code> или <code>.steal -1001234567890 nobot</code>",
        "not_a_chat": "❌ <b>Команду нужно писать в группе/канале, куда добавлять участников.</b>",
        "chat_unavailable": "❌ <b>Чат-источник недоступен или приватный.</b>",
        "no_rights": "❌ <b>Нужны права администратора в обеих группах и право приглашения в целевой чат.</b>",
        "start": "⏳ <b>Начинаю добавление.</b> К добавлению: <code>{count}</code>",
        "flood_wait": "⏳ <b>FloodWait.</b> Telegram просит подождать <code>{seconds}</code> сек. Остановлено.\nДобавлено: <code>{added}</code> | Не удалось: <code>{failed}</code>",
        "nothing": "🤷 <b>Некого добавлять — все уже здесь.</b>",
        "users_too_much": "⚠️ <b>Достигнут лимит участников в чате.</b>",
        "peer_flood": "⚠️ <b>Telegram ограничил приглашения (PeerFlood). Остановлено.</b>",
        "done": "✅ <b>Готово.</b>\nДобавлено: <code>{added}</code>\nНе удалось: <code>{failed}</code>",
    }

    strings_ru = {
        "_cls_doc": "Переносит участников из одного чата в другой. Команду пишешь в чате, КУДА добавлять, а ID указываешь того чата, ОТКУДА брать.",
    }

    def __init__(self):
        self._busy = False
        self._stopped = False

    async def on_unload(self):
        self._stopped = True

    @staticmethod
    def _managed_chat(entity):
        return isinstance(entity, (Chat, Channel)) and (
            getattr(entity, "creator", False) or getattr(entity, "admin_rights", None)
        )

    @staticmethod
    async def _invite(client, target, user):
        if isinstance(target, Channel):
            await client(functions.channels.InviteToChannelRequest(channel=target, users=[user]))
        else:
            await client(functions.messages.AddChatUserRequest(
                chat_id=target.id, user_id=user, fwd_limit=0,
            ))

    @loader.owner
    async def stealcmd(self, message):
        """<источник> [nobot] [--confirm] — сначала проверить. Для остановки — .steal --stop."""
        if utils.get_args_raw(message).strip() == "--stop":
            self._stopped = True
            return await utils.answer(message, "Останавливаю…" if self._busy else "Перенос не запущен.")
        if self._busy:
            return await utils.answer(message, "Перенос уже запущен. Остановка: <code>.steal --stop</code>.")
        self._busy = True
        self._stopped = False
        try:
            await self._run(message)
        finally:
            self._busy = False

    async def _run(self, message):
        if message.is_private:
            await utils.answer(message, self.strings("not_a_chat"))
            return

        args = utils.get_args_raw(message).split()
        flags = [x.lower() for x in args[1:]]
        if not args or not set(flags) <= {"nobot", "--confirm"} or len(flags) != len(set(flags)):
            await utils.answer(message, self.strings("invalid_args"))
            return

        raw = args[0]
        nobot = "nobot" in flags

        client = message.client
        target = await message.get_chat()

        try:
            source_ref = int(raw) if raw.lstrip("-").isdigit() else raw
            source = await client.get_entity(source_ref)
        except Exception:
            await utils.answer(message, self.strings("chat_unavailable"))
            return

        if not self._managed_chat(source) or not self._managed_chat(target):
            return await utils.answer(message, self.strings("no_rights"))
        if type(source) is type(target) and source.id == target.id:
            return await utils.answer(message, "Источник и получатель совпадают.")
        if not target.creator and not getattr(target.admin_rights, "invite_users", False):
            return await utils.answer(message, self.strings("no_rights"))
        if "--confirm" not in flags:
            return await utils.answer(
                message, "Права проверены. Приглашения не отправлены. "
                "Убедитесь, что участники согласились на перенос. "
                "Для запуска добавьте <code>--confirm</code> в конец команды."
            )

        try:
            existing = {u.id async for u in client.iter_participants(target)}
            users = [
                u async for u in client.iter_participants(source)
                if not u.deleted
                and not u.is_self
                and u.id not in existing
                and not (nobot and u.bot)
            ]
        except ChatAdminRequiredError:
            await utils.answer(message, self.strings("no_rights"))
            return
        except Exception:
            await utils.answer(message, self.strings("chat_unavailable"))
            return

        if not users:
            await utils.answer(message, self.strings("nothing"))
            return

        status = await utils.answer(message, self.strings("start").format(count=len(users)))

        added = failed = 0
        for u in users:
            if self._stopped:
                return await utils.answer(status, f"Остановлено. Добавлено: {added}, ошибок: {failed}.")
            try:
                await self._invite(client, target, u)
                added += 1
            except FloodWaitError as exc:
                return await utils.answer(status, self.strings("flood_wait").format(
                    seconds=exc.seconds, added=added, failed=failed
                ))
            except UsersTooMuchError:
                await utils.answer(status, self.strings("users_too_much"))
                return
            except PeerFloodError:
                await utils.answer(status, self.strings("peer_flood"))
                return
            except ChatAdminRequiredError:
                await utils.answer(status, self.strings("no_rights"))
                return
            except (UserPrivacyRestrictedError, UserNotMutualContactError, UserChannelsTooMuchError):
                failed += 1
            except Exception as exc:
                return await utils.answer(status, f"Остановлено ({type(exc).__name__}). Добавлено: {added}.")
            await asyncio.sleep(2)

        await utils.answer(status, self.strings("done").format(added=added, failed=failed))
