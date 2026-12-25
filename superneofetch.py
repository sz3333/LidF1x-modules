# meta developer: Zeris
# requires: psutil

import csv
import io
import logging
import re
import shlex
import uuid
from html import escape
import subprocess
import os
import sys
import platform
import psutil
import time
import json
import asyncio
from datetime import datetime
from telethon.tl.types import Message
from .. import loader, utils

@loader.tds
class SuperNeofetchMod(loader.Module):
    """Супер улучшенный neofetch с множеством функций"""

    strings = {
        "name": "SuperNeofetch",
        "err": "⚠️ <b>Ошибка при выполнении neofetch...</b>\n\n<pre><code class='language-stderr'>{error}</code></pre>",
        "no_neofetch": "🤔 <b>Neofetch не установлен в системе.</b>",
        "info_generated": "📊 <b>Информация о системе сгенерирована</b>",
        "benchmark_started": "🏃 <b>Бенчмарк запущен...</b>",
        "benchmark_complete": "✅ <b>Бенчмарк завершен за {time}s</b>",
        "monitoring_started": "📊 <b>Мониторинг запущен</b>",
        "monitoring_stopped": "⏹️ <b>Мониторинг остановлен</b>",
        "report_generated": "📄 <b>Отчет сгенерирован</b>",
        "theme_changed": "🎨 <b>Тема изменена на: {theme}</b>",
        "config_saved": "💾 <b>Конфигурация сохранена</b>",
        "config_loaded": "📂 <b>Конфигурация загружена</b>",
        "export_complete": "📤 <b>Экспорт завершен</b>",
        "comparison_ready": "🔍 <b>Сравнение готово</b>",
        "alert_configured": "🚨 <b>Алерт настроен</b>",
        "notification_sent": "📢 <b>Уведомление отправлено</b>",
        "optimization_complete": "⚡ <b>Оптимизация завершена</b>",
        "security_scan_done": "🔐 <b>Сканирование безопасности завершено</b>",
        "network_info_updated": "🌐 <b>Информация о сети обновлена</b>",
        "hardware_detected": "🔧 <b>Оборудование обнаружено</b>",
        "gpu_info_loaded": "🎮 <b>Информация о GPU загружена</b>",
        "disk_analysis_done": "💿 <b>Анализ дисков завершен</b>",
        "process_analysis_done": "⚙️ <b>Анализ процессов завершен</b>",
        "log_cleared": "🗑️ <b>Логи очищены</b>",
        "backup_created": "💾 <b>Бэкап создан</b>",
        "update_available": "🔄 <b>Доступно обновление</b>",
        "custom_ascii_loaded": "🎨 <b>Пользовательский ASCII загружен</b>",
        "plugin_loaded": "🔌 <b>Плагин загружен</b>",
        "api_connected": "🔗 <b>API подключен</b>",
        "dashboard_ready": "📊 <b>Дашборд готов</b>",
        "_cfg_args": "Аргументы для neofetch",
        "_cfg_theme": "Тема оформления",
        "_cfg_auto_update": "Автоматическое обновление",
        "_cfg_monitoring": "Включить мониторинг",
        "_cfg_notifications": "Уведомления",
        "_cfg_export_format": "Формат экспорта",
        "_cfg_custom_ascii": "Пользовательский ASCII",
        "_cfg_show_temps": "Показывать температуры",
        "_cfg_show_network": "Показывать сеть",
        "_cfg_show_processes": "Показывать процессы",
        "_cfg_refresh_rate": "Частота обновления (сек)",
        "_cfg_log_level": "Уровень логирования",
    }

    strings_ru = {
        "err": "⚠️ <b>Ошибка при выполнении neofetch...</b>\n\n<pre><code class='language-stderr'>{error}</code></pre>",
        "no_neofetch": "🤔 <b>Neofetch не установлен в системе.</b>",
        "info_generated": "📊 <b>Информация о системе сгенерирована</b>",
        "benchmark_started": "🏃 <b>Бенчмарк запущен...</b>",
        "benchmark_complete": "✅ <b>Бенчмарк завершен за {time}s</b>",
        "monitoring_started": "📊 <b>Мониторинг запущен</b>",
        "monitoring_stopped": "⏹️ <b>Мониторинг остановлен</b>",
        "report_generated": "📄 <b>Отчет сгенерирован</b>",
        "theme_changed": "🎨 <b>Тема изменена на: {theme}</b>",
        "config_saved": "💾 <b>Конфигурация сохранена</b>",
        "config_loaded": "📂 <b>Конфигурация загружена</b>",
        "export_complete": "📤 <b>Экспорт завершен</b>",
        "comparison_ready": "🔍 <b>Сравнение готово</b>",
        "alert_configured": "🚨 <b>Алерт настроен</b>",
        "notification_sent": "📢 <b>Уведомление отправлено</b>",
        "optimization_complete": "⚡ <b>Оптимизация завершена</b>",
        "security_scan_done": "🔐 <b>Сканирование безопасности завершено</b>",
        "network_info_updated": "🌐 <b>Информация о сети обновлена</b>",
        "hardware_detected": "🔧 <b>Оборудование обнаружено</b>",
        "gpu_info_loaded": "🎮 <b>Информация о GPU загружена</b>",
        "disk_analysis_done": "💿 <b>Анализ дисков завершен</b>",
        "process_analysis_done": "⚙️ <b>Анализ процессов завершен</b>",
        "log_cleared": "🗑️ <b>Логи очищены</b>",
        "backup_created": "💾 <b>Бэкап создан</b>",
        "update_available": "🔄 <b>Доступно обновление</b>",
        "custom_ascii_loaded": "🎨 <b>Пользовательский ASCII загружен</b>",
        "plugin_loaded": "🔌 <b>Плагин загружен</b>",
        "api_connected": "🔗 <b>API подключен</b>",
        "dashboard_ready": "📊 <b>Дашборд готов</b>",
    }

    def __init__(self):
        self.config = loader.ModuleConfig(
            loader.ConfigValue(
                "args",
                "--ascii_distro auto",
                lambda: self.strings("_cfg_args"),
                validator=loader.validators.Union(
                    loader.validators.String(),
                    loader.validators.NoneType(),
                )
            ),
            loader.ConfigValue(
                "theme",
                "default",
                lambda: self.strings("_cfg_theme"),
                validator=loader.validators.Choice(["default", "minimal", "detailed", "colorful", "dark", "light"])
            ),
            loader.ConfigValue(
                "auto_update",
                True,
                lambda: self.strings("_cfg_auto_update"),
                validator=loader.validators.Boolean()
            ),
            loader.ConfigValue(
                "monitoring",
                False,
                lambda: self.strings("_cfg_monitoring"),
                validator=loader.validators.Boolean()
            ),
            loader.ConfigValue(
                "notifications",
                True,
                lambda: self.strings("_cfg_notifications"),
                validator=loader.validators.Boolean()
            ),
            loader.ConfigValue(
                "export_format",
                "json",
                lambda: self.strings("_cfg_export_format"),
                validator=loader.validators.Choice(["json", "xml", "csv", "html", "txt"])
            ),
            loader.ConfigValue(
                "custom_ascii",
                "",
                lambda: self.strings("_cfg_custom_ascii"),
                validator=loader.validators.String()
            ),
            loader.ConfigValue(
                "show_temps",
                True,
                lambda: self.strings("_cfg_show_temps"),
                validator=loader.validators.Boolean()
            ),
            loader.ConfigValue(
                "show_network",
                True,
                lambda: self.strings("_cfg_show_network"),
                validator=loader.validators.Boolean()
            ),
            loader.ConfigValue(
                "show_processes",
                False,
                lambda: self.strings("_cfg_show_processes"),
                validator=loader.validators.Boolean()
            ),
            loader.ConfigValue(
                "refresh_rate",
                5,
                lambda: self.strings("_cfg_refresh_rate"),
                validator=loader.validators.Integer(minimum=1, maximum=60)
            ),
            loader.ConfigValue(
                "log_level",
                "info",
                lambda: self.strings("_cfg_log_level"),
                validator=loader.validators.Choice(["debug", "info", "warning", "error"])
            )
        )

        self.monitoring_active = False
        self.monitoring_task = None
        self.system_history = []
        self._active_alerts = set()
        self.themes = self._load_themes()
        self.reports = {}

    def _load_themes(self):
        """Загрузить темы оформления"""
        return {
            "default": {"colors": ["white", "cyan", "green"], "style": "normal"},
            "minimal": {"colors": ["white"], "style": "minimal"},
            "detailed": {"colors": ["blue", "yellow", "red", "green"], "style": "detailed"},
            "colorful": {"colors": ["red", "orange", "yellow", "green", "blue", "purple"], "style": "rainbow"},
            "dark": {"colors": ["gray", "white"], "style": "dark"},
            "light": {"colors": ["black", "darkblue"], "style": "light"}
        }

    async def client_ready(self, client, db):
        self._client = client
        self._db = db

        if self.config["monitoring"]:
            await self._start_monitoring()

    @loader.command(ru_doc=" - Запустить neofetch с улучшениями")
    async def neofetch(self, message: Message):
        """Запустить neofetch с улучшениями"""
        await self._run_neofetch(message)

    @loader.command(ru_doc=" - Показать подробную информацию о системе")
    async def sysinfo(self, message: Message):
        """Показать подробную информацию о системе"""
        info = await asyncio.to_thread(self._get_detailed_system_info)
        await utils.answer(message, info, reply_markup=self._system_buttons())

    def _system_buttons(self):
        return [
            [
                {"text": "🔄 Обновить", "callback": self.refresh_sysinfo, "args": ()},
                {"text": "📊 Мониторинг", "callback": self.toggle_monitoring, "args": ()},
                {"text": "🎨 Тема", "callback": self.change_theme, "args": ()}
            ],
            [
                {"text": "📤 Экспорт", "callback": self.export_info, "args": ()},
                {"text": "🏃 Бенчмарк", "callback": self.run_benchmark, "args": ()},
                {"text": "📄 Отчет", "callback": self.generate_report, "args": ()}
            ],
            [
                {"text": "⚙️ Настройки", "callback": self.show_settings, "args": ()},
                {"text": "🔧 Инструменты", "callback": self.show_tools, "args": ()},
                {"text": "📊 Графики", "callback": self.show_charts, "args": ()}
            ]
        ]

    @loader.command(ru_doc=" - Запустить мониторинг системы")
    async def startmon(self, message: Message):
        """Запустить мониторинг системы"""
        if not self.monitoring_active:
            await self._start_monitoring()
            await utils.answer(message, self.strings("monitoring_started"))
        else:
            await utils.answer(message, "📊 <b>Мониторинг уже запущен</b>")

    @loader.command(ru_doc=" - Остановить мониторинг системы")
    async def stopmon(self, message: Message):
        """Остановить мониторинг системы"""
        if self.monitoring_active:
            await self._stop_monitoring()
            await utils.answer(message, self.strings("monitoring_stopped"))
        else:
            await utils.answer(message, "⏹️ <b>Мониторинг не запущен</b>")

    @loader.command(ru_doc=" - Запустить бенчмарк системы")
    async def benchmark(self, message: Message):
        """Запустить бенчмарк системы"""
        await utils.answer(message, self.strings("benchmark_started"))

        await utils.answer(message, await asyncio.to_thread(self._run_benchmark))

    @loader.command(ru_doc=" - Показать информацию о GPU")
    async def gpuinfo(self, message: Message):
        """Показать информацию о GPU"""
        gpu_info = await asyncio.to_thread(self._get_gpu_info)
        await utils.answer(message, gpu_info)

    @loader.command(ru_doc=" - Анализ дисков")
    async def diskinfo(self, message: Message):
        """Анализ дисков"""
        disk_info = await asyncio.to_thread(self._get_disk_info)
        await utils.answer(message, disk_info)

    @loader.command(ru_doc=" - Информация о сети")
    async def netinfo(self, message: Message):
        """Информация о сети"""
        net_info = await asyncio.to_thread(self._get_network_info, message.chat_id == self.tg_id)
        await utils.answer(message, net_info)

    @loader.command(ru_doc=" - Топ процессов")
    async def topproc(self, message: Message):
        """Топ процессов"""
        proc_info = await asyncio.to_thread(self._get_top_processes)
        await utils.answer(message, proc_info)

    @loader.command(ru_doc=" - Температуры компонентов")
    async def temps(self, message: Message):
        """Температуры компонентов"""
        temp_info = await asyncio.to_thread(self._get_temperatures)
        await utils.answer(message, temp_info)

    @loader.command(ru_doc=" - Оптимизация системы")
    async def optimize(self, message: Message):
        """Оптимизация системы"""
        await utils.answer(message, "⚡ <b>Запуск оптимизации...</b>")

        optimization_results = await asyncio.to_thread(self._run_optimization)

        result_text = "⚡ <b>Результаты оптимизации:</b>\n\n"
        for key, value in optimization_results.items():
            result_text += f"• {key}: {value}\n"

        await utils.answer(message, result_text)

    @loader.command(ru_doc=" - Сканирование безопасности")
    async def secscan(self, message: Message):
        """Сканирование безопасности"""
        await utils.answer(message, "🔐 <b>Запуск сканирования безопасности...</b>")

        security_results = await asyncio.to_thread(self._run_security_scan)

        result_text = "🔐 <b>Результаты сканирования:</b>\n\n"
        for key, value in security_results.items():
            result_text += f"• {key}: {value}\n"

        await utils.answer(message, result_text)

    @loader.command(ru_doc=" - Создать отчет о системе")
    async def report(self, message: Message):
        """Создать отчет о системе"""
        await self._show_report(message)

    async def _show_report(self, message):
        report = await asyncio.to_thread(self._generate_system_report)
        report_id = uuid.uuid4().hex
        if len(self.reports) >= 20:
            self.reports.pop(next(iter(self.reports)))
        self.reports[report_id] = report
        buttons = [
            [{"text": fmt.upper(), "callback": self._export, "args": (report_id, fmt)}
             for fmt in ("json", "html", "csv")],
            [{"text": "📊 Загрузка", "callback": self.show_report_charts, "args": (report_id,)},
             {"text": "💾 Сохранить", "callback": self._export,
              "args": (report_id, self.config["export_format"])}],
        ]
        await utils.answer(
            message, self.strings("report_generated") + "\nФайл будет отправлен в Избранное.",
            reply_markup=buttons,
        )

    async def refresh_sysinfo(self, call):
        info = await asyncio.to_thread(self._get_detailed_system_info)
        await call.edit(info, reply_markup=self._system_buttons())
        await call.answer("🔄 Информация обновлена")

    async def toggle_monitoring(self, call):
        """Переключить мониторинг"""
        if self.monitoring_active:
            await self._stop_monitoring()
            await call.answer("⏹️ Мониторинг остановлен")
        else:
            await self._start_monitoring()
            await call.answer("📊 Мониторинг запущен")

    async def change_theme(self, call):
        """Изменить тему"""
        themes = list(self.themes.keys())
        current_theme = self.config["theme"]

        try:
            current_index = themes.index(current_theme)
            next_index = (current_index + 1) % len(themes)
            next_theme = themes[next_index]

            self.config["theme"] = next_theme
            await call.answer(self.strings("theme_changed").format(theme=next_theme))
        except ValueError:
            await call.answer("❌ Ошибка смены темы")

    @staticmethod
    def _report_file(report, fmt):
        """Сериализовать один и тот же снимок без временных файлов."""
        data = json.dumps(report, ensure_ascii=False, indent=2)
        if fmt == "html":
            data = ('<!doctype html><html lang="ru"><meta charset="utf-8">'
                    '<title>SuperNeofetch</title><h1>SuperNeofetch</h1>'
                    f'<pre>{escape(data)}</pre></html>')
        elif fmt in ("xml", "csv", "txt"):
            def rows(mapping, parent=""):
                for key, value in mapping.items():
                    path = f"{parent}.{key}" if parent else key
                    if isinstance(value, dict):
                        yield from rows(value, path)
                    else:
                        yield path, str(value)

            if fmt == "csv":
                buf = io.StringIO(newline="")
                writer = csv.writer(buf)
                writer.writerow(("metric", "value"))
                for key, value in rows(report):
                    writer.writerow(["'" + x if x.lstrip().startswith(("=", "+", "-", "@")) else x
                                     for x in (key, value)])
                data = buf.getvalue()
            elif fmt == "xml":
                data = "<report>" + "".join(
                    f'<metric name="{escape(k)}">{escape(v)}</metric>' for k, v in rows(report)
                ) + "</report>"
            else:
                data = "\n".join(f"{k}: {v}" for k, v in rows(report))
        elif fmt != "json":
            raise ValueError("Unknown format")
        file = io.BytesIO(data.encode("utf-8"))
        file.name = f"superneofetch.{fmt}"
        return file

    async def _send_file(self, call, report, fmt):
        if not report:
            return await call.answer("Снимок устарел. Выполните .report ещё раз.", show_alert=True)
        try:
            with self._report_file(report, fmt) as file:
                await self._client.send_file("me", file, force_document=True)
        except Exception as exc:
            return await call.answer(f"Ошибка экспорта ({type(exc).__name__})", show_alert=True)
        await call.answer("💾 Файл в Избранном")

    async def _export(self, call, report_id, fmt):
        await self._send_file(call, self.reports.get(report_id), fmt)

    async def export_info(self, call):
        report = await asyncio.to_thread(self._generate_system_report)
        await self._send_file(call, report, self.config["export_format"])

    async def run_benchmark(self, call):
        await call.answer("🏃 Запуск бенчмарка…")
        await call.edit(await asyncio.to_thread(self._run_benchmark), reply_markup=self._system_buttons())

    async def generate_report(self, call):
        await self._show_report(call)

    async def show_settings(self, call):
        """Показать настройки"""
        settings_text = "⚙️ <b>Настройки:</b>\n\n"
        settings_text += f"🎨 Тема: {self.config['theme']}\n"
        settings_text += f"🔄 Авто-обновление: {'✅' if self.config['auto_update'] else '❌'}\n"
        settings_text += f"📊 Мониторинг: {'✅' if self.monitoring_active else '❌'}\n"
        settings_text += f"🔔 Уведомления: {'✅' if self.config['notifications'] else '❌'}\n"
        settings_text += f"🌡️ Температуры: {'✅' if self.config['show_temps'] else '❌'}\n"
        settings_text += f"🌐 Сеть: {'✅' if self.config['show_network'] else '❌'}\n"
        settings_text += f"⚙️ Процессы: {'✅' if self.config['show_processes'] else '❌'}\n"
        settings_text += f"🔄 Обновление: {self.config['refresh_rate']}s\n"

        await call.answer(re.sub(r"</?b>", "", settings_text)[:190], show_alert=True)

    async def show_tools(self, call):
        await call.answer(
            "Команды\n.sysinfo · .benchmark · .report\n.gpuinfo · .diskinfo · .netinfo"
            "\n.topproc · .temps · .startmon · .stopmon", show_alert=True,
        )

    @staticmethod
    def _chart(values):
        lines = []
        for label, percent in values:
            size = max(0, min(10, round(percent / 10)))
            lines.append(f"{label} {'█' * size}{'░' * (10 - size)} {percent:.1f}%")
        return "\n".join(lines)

    async def show_charts(self, call):
        if self.system_history and self.monitoring_active:
            last = self.system_history[-1]
            values = [("CPU", last["cpu_percent"]), ("RAM", last["memory_percent"]),
                      ("Диск", last["disk_usage"])]
            return await call.answer(self._chart(values), show_alert=True)
        report = await asyncio.to_thread(self._generate_system_report)
        await self._show_chart(call, report)

    async def _show_chart(self, call, report):
        if not report:
            return await call.answer("Снимок устарел.", show_alert=True)
        values = [("CPU", report["cpu"]["usage"]), ("RAM", report["memory"]["percent"])]
        for device, usage in list(report["disk"].items())[:3]:
            values.append((device[:12], usage["percent"]))
        await call.answer(self._chart(values), show_alert=True)

    async def show_report_charts(self, call, report_id):
        await self._show_chart(call, self.reports.get(report_id))

    def _neofetch_text(self):
        command = ["neofetch", *shlex.split(self.config["args"] or "")]
        if self.config["custom_ascii"]:
            command.extend(["--ascii", self.config["custom_ascii"]])
        process = subprocess.run(command, capture_output=True, text=True, errors="replace",
                                 timeout=15, check=True)
        result = re.sub(r"\x1b\[[0-9;?]*[a-zA-Z]", "", process.stdout)
        if self.config["show_temps"]:
            result += self._get_temperature_info()
        if self.config["show_network"]:
            result += self._get_network_summary()
        if self.config["show_processes"]:
            result += self._get_process_summary()
        return result

    async def _run_neofetch(self, message):
        try:
            result = await asyncio.to_thread(self._neofetch_text)
        except FileNotFoundError:
            return await utils.answer(message, self.strings("no_neofetch"))
        except (subprocess.SubprocessError, OSError, ValueError) as exc:
            return await utils.answer(message, self.strings("err").format(error=type(exc).__name__))
        buttons = [[
            {"text": "🔄 Обновить", "callback": self.refresh_neofetch},
            {"text": "📊 Подробнее", "callback": self.refresh_sysinfo},
            {"text": "💾 Сохранить", "callback": self.save_neofetch, "args": (result,)},
        ]]
        view = result if len(result) <= 3800 else result[:3750] + "\n… Полный текст по кнопке «Сохранить»"
        await utils.answer(message, f"<pre>{escape(view)}</pre>", reply_markup=buttons)

    async def refresh_neofetch(self, call):
        await call.answer("🔄 Обновляю…")
        await self._run_neofetch(call)

    async def save_neofetch(self, call, result):
        await self._send_file(call, {"neofetch": result}, "txt")

    def _get_detailed_system_info(self):
        """Получить подробную информацию о системе"""
        info = "🖥️ <b>Подробная информация о системе</b>\n\n"

        # Основная информация
        info += f"💻 <b>Система:</b> {platform.system()} {platform.release()}\n"
        info += f"🏗️ <b>Архитектура:</b> {platform.architecture()[0]}\n"
        info += f"🖥️ <b>Машина:</b> {platform.machine()}\n"
        info += f"🐍 <b>Python:</b> {sys.version.split()[0]}\n"

        # CPU информация
        info += f"\n🔥 <b>CPU:</b>\n"
        info += f"• Ядра: {psutil.cpu_count()}\n"
        info += f"• Загрузка: {psutil.cpu_percent(interval=0.25)}%\n"

        # Память
        memory = psutil.virtual_memory()
        info += f"\n💾 <b>Память:</b>\n"
        info += f"• Всего: {memory.total // (1024**3)} GB\n"
        info += f"• Используется: {memory.used // (1024**3)} GB\n"
        info += f"• Свободно: {memory.available // (1024**3)} GB\n"
        info += f"• Загрузка: {memory.percent}%\n"

        # Диски
        info += f"\n💿 <b>Диски:</b>\n"
        for partition in psutil.disk_partitions():
            try:
                partition_usage = psutil.disk_usage(partition.mountpoint)
                info += f"• {escape(partition.device)}: {partition_usage.used // (1024**3)} GB / {partition_usage.total // (1024**3)} GB\n"
            except OSError:
                continue

        # Сеть
        if self.config["show_network"]:
            net_info = psutil.net_io_counters()
            info += f"\n🌐 <b>Сеть:</b>\n"
            if net_info is not None:
                info += f"• Отправлено: {net_info.bytes_sent // (1024**2)} MB\n"
                info += f"• Получено: {net_info.bytes_recv // (1024**2)} MB\n"

        # Uptime
        boot_time = psutil.boot_time()
        uptime = time.time() - boot_time
        hours, remainder = divmod(uptime, 3600)
        minutes, seconds = divmod(remainder, 60)
        info += f"\n⏱️ <b>Uptime:</b> {int(hours)}h {int(minutes)}m {int(seconds)}s\n"

        return info

    def _get_gpu_info(self):
        """Получить информацию о GPU"""
        info = "🎮 <b>Информация о GPU</b>\n\n"

        try:
            # Пытаемся получить информацию через nvidia-smi
            result = subprocess.run(
                ["nvidia-smi", "--query-gpu=name,memory.total,memory.used,temperature.gpu", "--format=csv,noheader,nounits"],
                capture_output=True,
                text=True, timeout=5, errors="replace"
            )

            if result.returncode == 0:
                for line in result.stdout.strip().split('\n'):
                    if line:
                        parts = line.split(', ')
                        if len(parts) >= 4:
                            name, total_mem, used_mem, temp = map(escape, parts[:4])
                            info += f"🎮 <b>GPU:</b> {name}\n"
                            info += f"💾 <b>Память:</b> {used_mem} MB / {total_mem} MB\n"
                            info += f"🌡️ <b>Температура:</b> {temp}°C\n\n"
            else:
                info += "❌ NVIDIA GPU не найден\n"

        except (OSError, subprocess.TimeoutExpired):
            info += "❌ nvidia-smi недоступен\n"

        # Пытаемся получить информацию через lspci
        try:
            result = subprocess.run(["lspci", "-v"], capture_output=True, text=True, timeout=5, errors="replace")
            if result.returncode == 0:
                for line in result.stdout.split('\n'):
                    if 'VGA' in line or 'Display' in line:
                        info += f"🎮 <b>Видеоадаптер:</b> {escape(line.split(': ', 1)[-1])}\n"
        except Exception:
            pass

        return info

    def _get_disk_info(self):
        """Получить информацию о дисках"""
        info = "💿 <b>Анализ дисков</b>\n\n"

        # Информация о разделах
        for partition in psutil.disk_partitions():
            try:
                partition_usage = psutil.disk_usage(partition.mountpoint)
                used_gb = partition_usage.used // (1024**3)
                total_gb = partition_usage.total // (1024**3)
                free_gb = partition_usage.free // (1024**3)
                percent = partition_usage.percent

                info += f"💿 <b>{escape(partition.device)}</b>\n"
                info += f"• Файловая система: {partition.fstype}\n"
                info += f"• Размер: {total_gb} GB\n"
                info += f"• Используется: {used_gb} GB ({percent:.1f}%)\n"
                info += f"• Свободно: {free_gb} GB\n"
                info += f"• Точка монтирования: {escape(partition.mountpoint)}\n\n"

            except OSError:
                continue

        # I/O статистика
        disk_io = psutil.disk_io_counters()
        if disk_io:
            info += f"📊 <b>I/O статистика:</b>\n"
            info += f"• Прочитано: {disk_io.read_bytes // (1024**2)} MB\n"
            info += f"• Записано: {disk_io.write_bytes // (1024**2)} MB\n"
            info += f"• Операции чтения: {disk_io.read_count}\n"
            info += f"• Операции записи: {disk_io.write_count}\n"

        return info

    def _get_network_info(self, show_addresses=False):
        """Получить информацию о сети"""
        info = "🌐 <b>Сетевая информация</b>\n\n"

        # Сетевые интерфейсы
        interfaces = psutil.net_if_addrs()
        for interface_name, interface_addresses in interfaces.items():
            info += f"🔌 <b>{escape(interface_name)}</b>\n"
            if not show_addresses:
                continue
            for address in interface_addresses:
                if address.family == 2:  # IPv4
                    info += f"• IPv4: {address.address}\n"
                elif address.family == 10:  # IPv6
                    info += f"• IPv6: {address.address}\n"
                elif address.family == 17:  # MAC
                    info += f"• MAC: {address.address}\n"
            info += "\n"

        # Статистика сети
        net_io = psutil.net_io_counters()
        if net_io:
            info += f"📊 <b>Сетевая статистика:</b>\n"
            info += f"• Отправлено: {net_io.bytes_sent // (1024**2)} MB\n"
            info += f"• Получено: {net_io.bytes_recv // (1024**2)} MB\n"
            info += f"• Пакетов отправлено: {net_io.packets_sent}\n"
            info += f"• Пакетов получено: {net_io.packets_recv}\n"

        return info

    def _get_top_processes(self):
        """Получить топ процессов"""
        info = "⚙️ <b>Топ процессов по использованию CPU</b>\n\n"

        processes = []
        # Первый вызов cpu_percent у нового процесса возвращает 0.
        list(psutil.process_iter(["cpu_percent"]))
        time.sleep(0.2)
        for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
            try:
                processes.append(proc.info)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass

        processes.sort(key=lambda x: x['cpu_percent'] or 0, reverse=True)

        for i, proc in enumerate(processes[:10]):  # Топ 10
            info += f"{i+1}. <b>{escape(proc['name'] or '—')}</b>\n"
            info += f"   PID: {proc['pid']}\n"
            info += f"   CPU: {proc['cpu_percent'] or 0:.1f}%\n"
            info += f"   Memory: {proc['memory_percent'] or 0:.1f}%\n\n"

        return info

    def _get_temperatures(self):
        """Получить температуры"""
        info = "🌡️ <b>Температуры компонентов</b>\n\n"

        try:
            temps = psutil.sensors_temperatures()
            if temps:
                for name, entries in temps.items():
                    info += f"🌡️ <b>{escape(name)}:</b>\n"
                    for entry in entries:
                        info += f"• {escape(entry.label or name)}: {entry.current:.1f}°C\n"
                        if entry.high:
                            info += f"  (макс: {entry.high:.1f}°C)\n"
                    info += "\n"
            else:
                info += "❌ Датчики температуры не найдены\n"
        except Exception:
            info += "❌ Ошибка получения температур\n"

        return info

    def _get_temperature_info(self):
        """Получить краткую информацию о температуре"""
        temp_info = "\n🌡️ Температуры:\n"

        try:
            temps = psutil.sensors_temperatures()
            if temps:
                for name, entries in temps.items():
                    for entry in entries:
                        temp_info += f"• {entry.label or name}: {entry.current:.1f}°C\n"
            else:
                temp_info += "• Датчики не найдены\n"
        except Exception:
            temp_info += "• Ошибка получения данных\n"

        return temp_info

    def _get_network_summary(self):
        """Получить краткую сетевую информацию"""
        net_info = "\n🌐 Сеть:\n"

        try:
            net_io = psutil.net_io_counters()
            if net_io:
                net_info += f"• Отправлено: {net_io.bytes_sent // (1024**2)} MB\n"
                net_info += f"• Получено: {net_io.bytes_recv // (1024**2)} MB\n"
        except Exception:
            net_info += "• Ошибка получения данных\n"

        return net_info

    def _get_process_summary(self):
        """Получить краткую информацию о процессах"""
        proc_info = "\n⚙️ Процессы:\n"

        try:
            processes = list(psutil.process_iter(['name', 'cpu_percent']))
            processes.sort(key=lambda x: x.info['cpu_percent'] or 0, reverse=True)

            for i, proc in enumerate(processes[:3]):  # Топ 3
                proc_info += f"• {proc.info['name']}: {proc.info['cpu_percent']:.1f}%\n"
        except Exception:
            proc_info += "• Ошибка получения данных\n"

        return proc_info

    @staticmethod
    def _run_benchmark():
        """Короткие локальные замеры с явными единицами."""
        start = time.perf_counter()
        sum(i * i for i in range(500_000))
        cpu_ms = 1000 * (time.perf_counter() - start)
        source = bytearray(4 * 1024**2)
        target = bytearray(len(source))
        start = time.perf_counter()
        for _ in range(16):
            target[:] = source
        rate = 64 / max(time.perf_counter() - start, 1e-9)
        return (
            "🏃 <b>Локальный бенчмарк</b>\n"
            f"CPU · сумма 500 000 квадратов: <code>{cpu_ms:.2f} мс</code>\n"
            f"RAM · копирование 64 МиБ: <code>{rate:.1f} МиБ/с</code>"
        )

    def _run_optimization(self):
        """Запустить оптимизацию"""
        results = {}

        # Очистка кэша
        try:
            subprocess.run(['sync'], check=True, timeout=10)
            results['Синхронизация записи на диск'] = '✅'
        except Exception:
            results['Синхронизация записи на диск'] = '❌'

        # Очистка временных файлов
        try:
            temp_files = len(os.listdir('/tmp'))
            results[f'Temp files found'] = str(temp_files)
        except Exception:
            results['Temp files'] = '❌'

        # Проверка swap
        try:
            swap = psutil.swap_memory()
            results['Swap usage'] = f'{swap.percent}%'
        except Exception:
            results['Swap usage'] = '❌'

        return results

    def _run_security_scan(self):
        """Запустить сканирование безопасности"""
        results = {}

        try:
            connections = psutil.net_connections()
            listening_ports = [conn.laddr.port for conn in connections if conn.status == 'LISTEN']
            results['Open ports'] = str(len(listening_ports))
        except Exception:
            results['Open ports'] = '❌'

        # Проверка процессов
        try:
            processes = len(list(psutil.process_iter()))
            results['Running processes'] = str(processes)
        except Exception:
            results['Running processes'] = '❌'

        # Проверка файловой системы
        try:
            disk_usage = psutil.disk_usage('/')
            results['Disk usage'] = f'{(disk_usage.used / disk_usage.total) * 100:.1f}%'
        except Exception:
            results['Disk usage'] = '❌'

        return results

    def _generate_system_report(self):
        """Сгенерировать отчет о системе"""
        network = psutil.net_io_counters() if self.config['show_network'] else None
        report = {
            'timestamp': datetime.now().isoformat(),
            'system': {
                'platform': platform.system(),
                'release': platform.release(),
                'architecture': platform.architecture()[0]
            },
            'cpu': {
                'cores': psutil.cpu_count(),
                'usage': psutil.cpu_percent(interval=0.25)
            },
            'memory': dict(psutil.virtual_memory()._asdict()),
            'disk': {},
            'network': dict(network._asdict()) if network else {},
            'processes': len(list(psutil.process_iter()))
        }

        # Добавляем информацию о дисках
        for partition in psutil.disk_partitions():
            try:
                usage = psutil.disk_usage(partition.mountpoint)
                report['disk'][partition.device] = {
                    'total': usage.total,
                    'used': usage.used,
                    'free': usage.free,
                    'percent': usage.percent
                }
            except Exception:
                pass

        if not report["disk"]:
            report["disk"]["/"] = dict(psutil.disk_usage("/")._asdict())
        return report

    async def _start_monitoring(self):
        """Запустить мониторинг"""
        if self.monitoring_active:
            return

        self.monitoring_active = True
        self.monitoring_task = asyncio.create_task(self._monitoring_loop())

    async def _stop_monitoring(self):
        """Остановить мониторинг"""
        if not self.monitoring_active:
            return

        self.monitoring_active = False
        if self.monitoring_task:
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass

        self.monitoring_task = None
        self._active_alerts.clear()

    async def on_unload(self):
        await self._stop_monitoring()
        self.reports.clear()

    @staticmethod
    def _sample():
        return {
            "timestamp": time.time(),
            "cpu_percent": psutil.cpu_percent(interval=0.2),
            "memory_percent": psutil.virtual_memory().percent,
            "disk_usage": psutil.disk_usage("/").percent,
        }

    async def _monitoring_loop(self):
        """Цикл мониторинга"""
        while self.monitoring_active:
            try:
                # Собираем данные о системе
                system_data = await asyncio.to_thread(self._sample)

                # Добавляем в историю
                self.system_history.append(system_data)

                # Ограничиваем размер истории
                if len(self.system_history) > 1000:
                    self.system_history = self.system_history[-1000:]

                # Проверяем алерты
                await self._check_alerts(system_data)

                # Ждем следующего цикла
                await asyncio.sleep(self.config["refresh_rate"])

            except asyncio.CancelledError:
                break
            except Exception:
                logging.getLogger(__name__).exception("Ошибка мониторинга")
                await asyncio.sleep(self.config["refresh_rate"])

    async def _check_alerts(self, system_data):
        """Проверить алерты"""
        for key, title, limit in (
            ("cpu_percent", "CPU", 90),
            ("memory_percent", "RAM", 90),
            ("disk_usage", "Диск", 95),
        ):
            percent = system_data[key]
            if percent <= limit - 5:
                self._active_alerts.discard(key)
            elif percent > limit and key not in self._active_alerts and self.config["notifications"]:
                await self._client.send_message("me", f"⚠️ SuperNeofetch · {title}: {percent:.1f}%")
                self._active_alerts.add(key)
