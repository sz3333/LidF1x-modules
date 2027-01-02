# LidFax / lidfax-tl 0.9.5
import asyncio
import secrets

from lidfaxtl import functions, types
from .. import loader, utils


class FolderMismatch(Exception):
    """Only local, non-sensitive diagnostic text."""


@loader.tds
class FixDialogsMod(loader.Module):
    """Проверка загрузки личных чатов через временную папку."""
    strings = {"name": "FixDialogs"}

    async def client_ready(self, client, db):
        self.api = client
        self.me = (await client.get_me()).id
        self.differences = 0
        self.lock = asyncio.Lock()
        self.cancel = asyncio.Event()
        self.progress = "Ожидание"

    async def on_unload(self):
        self.cancel.set()

    async def _folders(self):
        result = await self.api(functions.messages.GetDialogFiltersRequest())
        return {f.id: f for f in result.filters if hasattr(f, "id")}

    async def _sync(self, peers=None):
        old = None
        state = self.get("sync", None)
        if not state and peers is None:
            return
        folders = await self._folders()
        if state:
            fid, name = state["id"], state["name"]
            old = folders.get(fid)
            if old is None:
                self.set("sync", None)
                if peers is None:
                    return
                raise ValueError("Папка исчезла. Прогон остановлен.")
            if getattr(old, "CONSTRUCTOR_ID", None) != types.DialogFilter.CONSTRUCTOR_ID:
                raise FolderMismatch("другой тип папки")
            if getattr(old.title, "text", old.title) != name:
                raise FolderMismatch("не совпадает название")
            flags = [k for k in (
                "pinned_peers", "exclude_peers", "contacts", "non_contacts",
                "groups", "broadcasts", "bots", "exclude_muted", "exclude_read",
                "exclude_archived"
            ) if getattr(old, k, None)]
            if flags:
                raise FolderMismatch("другие настройки: " + ", ".join(flags))
            # Telegram can return fewer peers or add presentation metadata.
            # Never accept a peer outside a single batch we actually submitted.
            actual = {getattr(p, "user_id", None) for p in old.include_peers}
            allowed = [{int(uid) for uid in batch} for batch in state["allowed"]]
            if None in actual or not any(actual <= batch for batch in allowed):
                raise FolderMismatch(
                    f"посторонние или неизвестные чаты (получено {len(actual)}, "
                    f"ожидалось {len(allowed[-1]) if allowed else 0})"
                )
            if actual != allowed[-1]:
                self.differences += 1
        else:
            fid = next((i for i in range(2, 256) if i not in folders), None)
            if fid is None:
                raise ValueError("Нет свободного ID папки.")
            name = "Sync " + secrets.token_hex(3)
            state = {"id": fid, "name": name, "allowed": []}

        item = None
        if peers is not None:
            ids = sorted(p.user_id for p in peers)
            item = types.DialogFilter(id=fid, title=types.TextWithEntities(name, []),
                                      pinned_peers=[], include_peers=peers, exclude_peers=[])
            if old is not None:
                for attr in ("color", "emoticon", "title_noanimate"):
                    setattr(item, attr, getattr(old, attr, None))
            # Allow either server state if the connection breaks during an update.
            self.set("sync", dict(state, allowed=state["allowed"][-1:] + [ids]))
        ok = await self.api(functions.messages.UpdateDialogFilterRequest(id=fid, filter=item))
        if not ok:
            raise ValueError("Telegram не подтвердил изменение папки.")
        self.set("sync", dict(state, allowed=[ids]) if item else None)
        return name

    async def _scan(self):
        found = {}
        skipped = 0
        for folder in (0, 1):
            async for d in self.api.iter_dialogs(folder=folder):
                if self.cancel.is_set():
                    return {}, 0
                u = d.entity
                if not isinstance(u, types.User) or u.bot or u.id in (self.me, 777000):
                    continue
                if u.deleted or not isinstance(d.input_entity, types.InputPeerUser):
                    skipped += 1
                    continue
                found[u.id] = (d.input_entity, (u.username or "").lower(), folder)
        return found, skipped

    @loader.command()
    @loader.owner
    async def fixdialogs(self, message):
        """scan | test @ник или ID | start | status | stop — только в Избранном"""
        if not message.out or message.chat_id != self.me:
            return
        args = utils.get_args_raw(message).lower().split()
        action = args[0] if args else ""
        if action == "status":
            state = self.get("sync", None)
            return await message.edit(self.progress + " · " + (state["name"] if state else "без папки"))
        if action == "stop":
            self.cancel.set()
        elif self.lock.locked():
            return await message.edit("Уже выполняется. Используй status или stop.")
        async with self.lock:
            self.cancel.clear()
            try:
                if action == "stop":
                    await self._sync()
                    return await message.edit("Остановлено. Активной папки модуля нет.")
                if action not in ("scan", "start", "test") or (action == "test" and len(args) != 2):
                    return await message.edit("Используй #fixdialogs scan, test @ник, test ID, start, status или stop.")
                if action != "scan" and self.get("sync", None):
                    return await message.edit("Сначала заверши предыдущую проверку через #fixdialogs stop")
                self.progress = "Читаю список чатов и архив…"
                await message.edit(self.progress)
                data, skipped = await self._scan()
                if self.cancel.is_set():
                    return await message.edit("Сканирование остановлено.")
                archive = sum(row[2] for row in data.values())
                if action == "scan" or not data:
                    return await message.edit(
                        f"Доступно ЛС: {len(data)} · из них в архиве: {archive}. "
                        f"Удалённых или недоступных пропущено: {skipped}. "
                        "Боты, Избранное и 777000 исключены. Полнота списка не гарантирована.")
                if action == "test":
                    key = args[1].lstrip("@")
                    matches = [p for uid, (p, user, _) in data.items()
                               if key and key in (str(uid), user)]
                    if len(matches) != 1:
                        return await message.edit("Нет однозначного совпадения среди ЛС LidFax. Проверь ID или основной @ник.")
                    name = await self._sync(matches)
                    return await message.edit(
                        f"Открой папку {name} на Android. Не ищи собеседника вручную. "
                        "Выполни #fixdialogs stop и проверь, остался ли чат в общем списке или архиве.")
                peers = [v[0] for v in data.values()]
                self.differences = 0
                count = (len(peers) + 49) // 50
                done = 0
                conflict = False
                try:
                    for i in range(0, len(peers), 50):
                        if self.cancel.is_set():
                            break
                        batch = peers[i:i + 50]
                        name = await self._sync(batch)
                        self.progress = f"{name} · партия {i//50+1}/{count} · держи Telegram открытым"
                        await message.edit(self.progress)
                        try:
                            await asyncio.wait_for(self.cancel.wait(), timeout=30)
                            break
                        except asyncio.TimeoutError:
                            done += len(batch)
                except FolderMismatch:
                    conflict = True
                    raise
                finally:
                    if not conflict:
                        await self._sync()
                await message.edit(f"Временная папка удалена. Отправлено в полных партиях {done}/{len(peers)} ЛС. "
                                   f"Расхождений в составе партий: {self.differences}. Проверь результат на телефоне.")
            except FolderMismatch as exc:
                await message.edit(f"Проверка Sync остановлена: {exc}. "
                                   "Папку не трогаю. Проверь её в настройках папок.")
            except Exception as exc:
                reason = str(exc) if type(exc) is ValueError and str(exc).startswith(
                    ("Папка ", "Нет свободного", "Telegram не подтвердил")) else type(exc).__name__
                delay = getattr(exc, "seconds", 0)
                if delay:
                    reason += f" · подожди {delay} с"
                await message.edit(f"Ошибка: {reason}. Проверь папку Sync и выполни #fixdialogs stop.")
            finally:
                self.progress = "Ожидание"
