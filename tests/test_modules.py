"""Offline command tests. No Telegram session or API keys required."""
import asyncio
import html
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import ModuleType, SimpleNamespace as NS
from unittest.mock import AsyncMock, MagicMock, patch
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]


class Module:
    tg_id = 42

    def get(self, key, default=None):
        return self.__dict__.get(key, default)

    def set(self, key, value):
        setattr(self, key, value)

    def get_prefix(self):
        return "!"


class Strings(dict):
    __call__ = dict.__getitem__


def load(name):
    spec = importlib.util.spec_from_file_location("bot.modules." + name, ROOT / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    loader = NS(Module=Module, ModuleConfig=lambda *args: dict(args),
                ConfigValue=lambda key, default, *a, **kw: (key, default),
                validators=MagicMock(), owner=lambda f: f, tds=lambda f: f)
    loader.command = loader.watcher = loader.callback_handler = lambda **kw: lambda f: f
    utils = NS(answer=AsyncMock(side_effect=lambda msg, *a, **kw: msg),
               get_args_raw=lambda msg: msg.args, get_chat_id=lambda msg: msg.chat_id,
               escape_html=html.escape)
    mocks = {"bot": NS(loader=loader, utils=utils)}
    for path in ("telethon", "telethon.tl.types", "telethon.errors", "telethon.errors.rpcerrorlist",
                 "telethon.utils", "bot.inline.types", "markdown_it"):
        mocks[path] = MagicMock()
    for name_ in ("ChannelInvalidError", "ChannelPrivateError", "UsernameInvalidError",
                  "UsernameNotOccupiedError", "FloodWaitError"):
        setattr(mocks["telethon.errors"], name_, type(name_, (Exception,), {}))
    mocks["telethon.tl.types"].User = type("User", (), {})
    with patch.dict(sys.modules, mocks):
        spec.loader.exec_module(module)
    cls, = [c for c in vars(module).values() if isinstance(c, type) and issubclass(c, Module)]
    bot = cls()
    bot.strings = Strings(bot.strings)
    return module, bot


class Tests(unittest.IsolatedAsyncioTestCase):
    def test_all_load(self):
        for path in ROOT.glob("*.py"):
            with self.subTest(module=path.name):
                module, bot = load(path.stem)
                self.assertTrue(bot.strings["name"])

    async def test_format(self):
        _, bot = load("AutoFormatting")
        bot.enabled = True
        msg = NS(raw_text="!help", out=True, edit=AsyncMock())
        await bot.message_watcher(msg)
        msg.edit.assert_not_awaited()
        msg.raw_text = "<code>&"
        await bot.message_watcher(msg)
        self.assertIn("&lt;code&gt;&amp;", msg.edit.await_args.args[0])

    async def test_batch(self):
        _, bot = load("MessageDeleter")

        async def history(chat, **kwargs):
            self.assertEqual(kwargs["offset_id"], 200)
            self.assertEqual(kwargs["from_user"], "me")
            for i in range(200, 98, -1):
                yield NS(id=i, out=True)

        client = NS(iter_messages=history, delete_messages=AsyncMock())
        await bot.delmsgcmd(NS(client=client, id=200, chat_id=-1, args="101"))
        batches = [call.args[1] for call in client.delete_messages.await_args_list]
        self.assertEqual([len(x) for x in batches], [100, 1])
        self.assertNotIn(200, batches[0])

    def test_word(self):
        m, _ = load("DelByWord")
        q, lemma, limit = m._parse_query('"Два слова" 25')
        self.assertEqual(limit, 25)
        self.assertFalse(m._msg_matches("два", q, lemma))
        self.assertTrue(m._msg_matches("ДВА СЛОВА!", q, lemma))
        for raw in ("", "abc 0", "abc -1", "abc wrong"):
            with self.assertRaises(ValueError):
                m._parse_query(raw)

    async def test_empty(self):
        m, bot = load("DelCounter")
        await bot.delpmcmd(NS(client=NS(get_dialogs=AsyncMock(return_value=[]))))
        self.assertIn("0.0%", m.utils.answer.await_args.args[1])

    async def test_task_cleanup(self):
        _, bot = load("Cheese")
        task = asyncio.create_task(asyncio.sleep(100))
        bot.tasks[1] = task
        await bot.on_unload()
        self.assertTrue(task.done())
        self.assertFalse(bot.tasks)

    async def test_media_private(self):
        for name, command in [("FurryFemboyNSFW", "furrcmd"), ("femboyporn", "fpcmd")]:
            m, bot = load(name)
            await getattr(bot, command)(NS(chat_id=-1))
            self.assertIn("Избранном", m.utils.answer.await_args.args[1])

    async def test_files(self):
        _, bot = load("FileManager")
        with tempfile.TemporaryDirectory() as root:
            base = Path(root)
            for name in ("..", "/outside", "a/b", "a\\b"):
                with self.assertRaises(ValueError):
                    bot._child_path(root, name)
            dest = base / "dest"
            dest.mkdir()
            bot.current_dirs[42] = str(dest)
            files = [base / name for name in ("one", "two")]
            for file in files:
                file.write_text("new")
            (dest / "one").write_text("old")
            bot.selection[42] = list(map(str, files))
            bot._show_file_manager = AsyncMock()
            call = AsyncMock()
            await bot.batch_cut(call, 42)
            await bot.paste_file(call, 42)
            self.assertEqual((dest / "one").read_text(), "old")
            self.assertEqual((dest / "two").read_text(), "new")
            self.assertEqual(bot.clipboard[42]["paths"], [str(files[0])])
            bot.trash_path = str(base / "trash")
            Path(bot.trash_path).mkdir()
            await bot._remove_item(42, str(files[0]))
            await bot.restore_from_trash(call, 42, bot.trash_bin[42][0]["trash_path"])
            self.assertEqual(files[0].read_text(), "new")

    async def test_memory(self):
        _, bot = load("Grok")
        bot.db = MagicMock()
        bot._update_history(1, "question", "answer")
        self.assertEqual(len(bot._build_openai_messages(1, "")), 2)
        await bot.gkmemoff(NS(chat_id=1))
        self.assertEqual(bot._build_openai_messages(1, "sys"), [{"role": "system", "content": "sys"}])
        bot._update_history(1, "ignored", "ignored")
        self.assertEqual(len(bot.conversations["1"]), 2)
        self.assertEqual(bot.get("memory_disabled"), ["1"])
        self.assertLessEqual(max(map(len, bot._paginate_text("a" * 8000, 3000))), 3000)

    async def test_speed(self):
        m, bot = load("Speedtest")
        bot.config.update(total_chunks=3, warmup_chunks=1, chunk_size_mb=1)
        bot.measure_ping = AsyncMock(return_value="N/A")
        bot.upload_chunk = AsyncMock(side_effect=[10, 1, 3])
        await bot.extspeedtest(NS())
        self.assertIn("4.2 Mbps", m.utils.answer.await_args.args[1])
        self.assertFalse(bot._running)

    def test_reports(self):
        _, bot = load("superneofetch")
        data = {"test": {"name": "<name>&"}}
        for fmt in ("csv", "json", "html", "xml", "txt"):
            file = bot._report_file(data, fmt)
            self.assertTrue(file.getvalue())
            if fmt == "json":
                self.assertEqual(json.loads(file.getvalue()), data)
            if fmt == "html":
                self.assertIn(b"&lt;name&gt;", file.getvalue())
            if fmt == "xml":
                ElementTree.fromstring(file.getvalue())

    def test_webshot(self):
        m, _ = load("webshot")
        self.assertEqual(m._parse_request("0 example.com"), (0, "https://example.com"))
        for raw in ("61 example.com", "file:///a", "https://x:y@example.com", "bad host"):
            with self.assertRaises(ValueError):
                m._parse_request(raw)

    async def test_announcement_preview(self):
        m, bot = load("MassSend")
        bot._managed_group = lambda entity: True
        client = NS(get_dialogs=AsyncMock(return_value=[NS(entity=1)]), send_message=AsyncMock())
        await bot.mymsgcmd(NS(args="text", client=client))
        client.send_message.assert_not_awaited()
        self.assertIn("--confirm", m.utils.answer.await_args.args[1])

    async def test_invite_preview(self):
        m, bot = load("membersstealer")
        m.Chat = type("Chat", (), {"creator": False, "admin_rights": None})
        m.Channel = type("Channel", (), {})
        source, target = m.Chat(), m.Chat()
        source.id, target.id = 1, 2
        client = NS(get_entity=AsyncMock(return_value=source))
        await bot.stealcmd(NS(args="1", is_private=False, client=client,
                              get_chat=AsyncMock(return_value=target)))
        self.assertIn("--confirm", m.utils.answer.await_args.args[1])

        async def participants(chat):
            if chat is source:
                yield NS(id=3, deleted=False, is_self=False)

        client.iter_participants = participants
        bot._invite = AsyncMock()
        with patch.object(m.asyncio, "sleep", new_callable=AsyncMock):
            await bot.stealcmd(NS(args="1 --confirm", is_private=False, client=client,
                                  get_chat=AsyncMock(return_value=target)))
        bot._invite.assert_awaited_once_with(client, target, unittest.mock.ANY)

    async def test_kisik_stop(self):
        _, bot = load("KisikAuto")
        bot.running = True
        task = bot.task = asyncio.create_task(asyncio.sleep(100))
        await bot.on_unload()
        self.assertTrue(task.done())
        self.assertFalse(bot.running)

    async def test_instant_delete(self):
        m, bot = load("Deltool")
        msg = NS(args="<text>", delete=AsyncMock())
        await bot.sd(msg)
        msg.delete.assert_awaited_once()
        self.assertEqual(m.utils.answer.await_args.args[1], "&lt;text&gt;")

    def test_system(self):
        m, bot = load("EnhancedServerInfo")
        with patch.object(m.subprocess, "run", side_effect=FileNotFoundError):
            data = bot._collect_info()
        self.assertEqual(data["ping"], "N/A")
        self.assertIn("CPU", bot.strings["servinfo"].format(**data))

    async def test_gallery_legacy_config(self):
        m, bot = load("FurryFemboyNSFW")
        bot.config["channels"] = ["@missing, empty, @valid", "VALID", " "]
        bot.client = NS(get_messages=AsyncMock(side_effect=[
            ValueError("unknown"), NS(total=0), NS(total=1), NS(total=1)
        ]))
        bot.inline = NS(gallery=AsyncMock())
        m.utils.ascii_face = lambda: ""
        with patch.object(m.random, "shuffle", lambda items: None):
            await bot.furrcmd(NS(chat_id=42))
            callback = bot.inline.gallery.await_args.kwargs["next_handler"]
            self.assertEqual(await callback(), "https://t.me/valid/1")
            self.assertEqual(await callback(), "https://t.me/valid/1")
        calls = bot.client.get_messages.await_args_list
        self.assertEqual([c.args[0] for c in calls], ["missing", "empty", "valid", "valid"])
        self.assertEqual(bot.config["channels"][0], "@missing, empty, @valid")

    async def test_gallery_all_unavailable(self):
        m, bot = load("FurryFemboyNSFW")
        bot.config["channels"] = "missing, @missing"
        bot.client = NS(get_messages=AsyncMock(side_effect=ValueError()))
        bot.inline = NS(gallery=AsyncMock())
        await bot.furrcmd(NS(chat_id=42))
        bot.client.get_messages.assert_awaited_once()
        bot.inline.gallery.assert_not_awaited()
        self.assertEqual(m.utils.answer.await_args.args[1], bot.strings["channel_error"])
