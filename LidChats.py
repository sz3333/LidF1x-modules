"""LidFax: private dialog directory with native MTProto mentions."""
import asyncio
import secrets
import unicodedata

from lidfaxtl import types
from .. import loader, utils


def _size(text):
    return len(text.encode("utf-16-le")) // 2


def _name(user):
    raw = " ".join((user.first_name or "", user.last_name or ""))
    clean = "".join(c for c in raw if unicodedata.category(c) not in ("Cf", "Cc"))
    return " ".join(clean.split())[:36] or user.username or "Без имени"


@loader.tds
class LidChatsMod(loader.Module):
    """Личные чаты и архив. Только в Избранном."""
    strings = {"name": "LidChats"}
    PAGE = 10

    async def client_ready(self, client, db):
        self.api = client
        self.me = (await client.get_me()).id
        self.guard = asyncio.Lock()
        self.session = None

    async def _collect(self, query):
        rows = {}
        for folder in (0, 1):
            async for dialog in self.api.iter_dialogs(folder=folder):
                u = dialog.entity
                if not isinstance(u, types.User) or u.bot or u.deleted or u.id in (self.me, 777000):
                    continue
                name = _name(u)
                nick = u.username or next((n.username for n in (getattr(u, "usernames", None) or [])
                                            if n.active), "")
                if query not in f"{name} {nick} {u.id}".casefold():
                    continue
                peer = dialog.input_entity
                key = getattr(peer, "access_hash", None)
                if key is None:
                    key = u.access_hash
                stamp = dialog.date.timestamp() if dialog.date else 0
                rows[u.id] = (stamp, name, nick, u.id, key, folder)
        return sorted(rows.values(), key=lambda row: row[0], reverse=True)

    async def _show(self, s, page):
        start = page * self.PAGE
        text = f"💬 Личные чаты · {len(s['rows'])}   |   {page+1}/{s['pages']}\n"
        entities = [types.MessageEntityBold(0, _size(text.rstrip()))]
        for index, (_, name, nick, uid, key, archive) in enumerate(
                s["rows"][start:start+self.PAGE], start+1):
            text += f"\n{index}. " + ("📦 " if archive else "")
            label = name + (" · @" + nick if nick else " · " + str(uid))
            pos = (_size(text), _size(label))
            if nick:
                entities.append(types.MessageEntityTextUrl(*pos, url="https://t.me/" + nick))
            elif key is not None:
                entities.append(types.InputMessageEntityMentionName(
                    *pos, user_id=types.InputUser(uid, key)))
            else:
                entities.append(types.MessageEntityTextUrl(*pos, url=f"tg://openmessage?user_id={uid}"))
            text += label
        if any(row[-1] for row in s["rows"][start:start+self.PAGE]):
            text += "\n\n📦 В архиве"
        try:
            await self.api.edit_message(self.me, s["id"], text, formatting_entities=entities,
                                        link_preview=False)
        except Exception as exc:
            if type(exc).__name__ not in ("UserIdInvalidError", "EntityMentionUserInvalidError",
                                          "PeerIdInvalidError", "InputUserDeactivatedError"):
                raise
            # Android fallback if Telegram rejects an inaccessible mention.
            entities = [types.MessageEntityTextUrl(e.offset, e.length,
                        f"tg://openmessage?user_id={e.user_id.user_id}")
                        if isinstance(e, types.InputMessageEntityMentionName) else e for e in entities]
            await self.api.edit_message(self.me, s["id"], text, formatting_entities=entities,
                                        link_preview=False)
        s["page"] = page

    async def _turn(self, call, token, step):
        if call.from_user.id != self.me:
            return await call.answer("Только для владельца")
        if self.guard.locked():
            return await call.answer("Загрузка…")
        async with self.guard:
            s = self.session
            if not s or token != s["token"]:
                return await call.answer("Список устарел. Открой новый через lidchats.")
            if step == 0:
                self.session = None
                await call.answer()
                await call.delete()
                return
            page = max(0, min(s["page"] + step, s["pages"] - 1))
            if page == s["page"]:
                return await call.answer("Первая страница" if step < 0 else "Последняя страница")
            try:
                await self._show(s, page)
            except Exception as exc:
                return await call.answer(f"Ошибка: {type(exc).__name__}", show_alert=True)
            await call.answer()

    @loader.command()
    @loader.owner
    async def lidchats(self, message):
        """[имя, @ник или ID] — список ЛС в Избранном, включая архив."""
        if not message.out:
            return
        if message.chat_id != self.me:
            return await message.edit("Открой команду lidchats в Избранном.")
        if self.guard.locked():
            return await message.edit("Уже загружаю список.")
        async with self.guard:
            query = (utils.get_args_raw(message) or "").strip().lstrip("@").casefold()
            await message.edit("Собираю личные чаты и архив…")
            try:
                rows = await self._collect(query)
                if not rows:
                    return await message.edit("Подходящих личных чатов не найдено.")
                token = secrets.token_hex(8)
                pages = (len(rows) + self.PAGE - 1) // self.PAGE
                s = dict(rows=rows, token=token, pages=pages, id=message.id)
                await self._show(s, 0)
            except Exception as exc:
                return await message.edit(f"Ошибка загрузки ЛС: {type(exc).__name__}")
            if pages == 1:
                return

            def button(text, step):
                return {"text": text, "callback": self._turn, "args": (token, step),
                        "force_me": True}

            keys = [[button("‹ Назад", -1), button("Вперёд ›", 1)]]
            if pages > 10:
                keys.append([button("−10", -10), button("+10", 10)])
            keys.append([button("Закрыть меню", 0)])
            try:
                menu = await self.inline.form(text="📖 Листать список выше", message=self.me,
                                              force_me=True, reply_markup=keys, ttl=3600)
                if not menu:
                    raise RuntimeError("Inline unavailable")
            except Exception as exc:
                await self.api.send_message(self.me, f"Меню недоступно ({type(exc).__name__}). "
                                            "Проверь инлайн-бота LidFax. Можно искать через lidchats имя.")
                return
            self.session = s
