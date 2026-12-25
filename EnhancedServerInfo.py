# meta developer: @DC_24V
# requires: psutil
import asyncio
import contextlib
import re
import subprocess
from html import escape
import platform
import sys
import time
from datetime import timedelta
import psutil
from telethon.tl.types import Message
from .. import loader, utils

def bytes_to_megabytes(b: int) -> float:
    return round(b / 1024 / 1024, 1)

def bytes_to_gb(b: int) -> float:
    return round(b / 1024 / 1024 / 1024, 2)

def seconds_to_readable(seconds: int) -> str:
    return str(timedelta(seconds=seconds))

def get_usage_bar(percent: float, length: int = 10) -> str:
    """Create a visual usage bar"""
    filled = int(min(100, max(0, percent)) / 100 * length)
    empty = length - filled

    if percent >= 90:
        bar_color = "🔴"
    elif percent >= 70:
        bar_color = "🟡"
    else:
        bar_color = "🟢"

    return f"{'█' * filled}{'░' * empty} {bar_color}"

def get_temp_emoji(temp: float) -> str:
    """Get temperature emoji based on value"""
    if temp >= 80:
        return "🔥"
    elif temp >= 60:
        return "🌡️"
    else:
        return "❄️"

@loader.tds
class EnhancedServerInfoMod(loader.Module):
    """🚀 Show beautiful detailed server info with visual indicators"""

    strings = {
        "name": "EnhancedServerInfo",
        "loading": "⚡ <b>Scanning system resources...</b> <code>⠋</code>",
        "servinfo": (
            "╭─ <b>🖥️ System Overview</b> ─╮\n"
            "│\n"
            "├ 🧠 <b>CPU:</b> <code>{cpu_cores}</code> cores @ <code>{cpu_freq} GHz</code>\n"
            "│  ├─ Load: <code>{cpu_load}%</code> {cpu_bar}\n"
            "│\n"
            "├ 🎯 <b>Memory:</b> <code>{ram_used}</code>/<code>{ram_total} MB</code>\n"
            "│  ├─ Usage: <code>{ram_percent}%</code> {ram_bar}\n"
            "│\n"
            "├ 💾 <b>Storage:</b> <code>{disk_used}</code>/<code>{disk_total} GB</code>\n"
            "│  ├─ Usage: <code>{disk_percent}%</code> {disk_bar}\n"
            "│\n"
            "├ 🌡️ <b>Temperature:</b> {temperature}\n"
            "├ 💨 <b>Cooling:</b> {fan_speed}\n"
            "├ 📡 <b>Network:</b> <code>{ping}</code> {ping_status}\n"
            "│\n"
            "├─ <b>🔧 System Details</b> ─┤\n"
            "│\n"
            "├ 🐧 <b>OS:</b> <code>{os}</code>\n"
            "├ ⚙️ <b>Kernel:</b> <code>{kernel}</code> <code>({arch})</code>\n"
            "├ 🐍 <b>Python:</b> <code>{python}</code>\n"
            "├ ⏱️ <b>Uptime:</b> <code>{uptime}</code> {uptime_emoji}\n"
            "├ 👥 <b>Users:</b> <code>{users}</code>\n"
            "├ ⚡ <b>Processes:</b> <code>{processes}</code>\n"
            "│\n"
            "╰─ <i>Generated at {timestamp}</i> ─╯"
        ),
    }

    @loader.command()
    async def enhancedinfo(self, message: Message):
        """🚀 Show beautiful detailed server info"""
        status = await utils.answer(message, self.strings("loading"))
        info = await asyncio.to_thread(self._collect_info)
        await utils.answer(status, self.strings("servinfo").format(**info))

    @staticmethod
    def _collect_info():
        info = {}

        # CPU Info
        with contextlib.suppress(Exception):
            info["cpu_cores"] = psutil.cpu_count(logical=True)

        with contextlib.suppress(Exception):
            cpu_freq = psutil.cpu_freq().current / 1000
            info["cpu_freq"] = round(cpu_freq, 2)

        with contextlib.suppress(Exception):
            cpu_load = psutil.cpu_percent(interval=0.25)
            info["cpu_load"] = cpu_load
            info["cpu_bar"] = get_usage_bar(cpu_load)

        # RAM Info
        with contextlib.suppress(Exception):
            ram = psutil.virtual_memory()
            info["ram_used"] = bytes_to_megabytes(ram.used)
            info["ram_total"] = bytes_to_megabytes(ram.total)
            info["ram_percent"] = ram.percent
            info["ram_bar"] = get_usage_bar(ram.percent)

        # Disk Info
        with contextlib.suppress(Exception):
            disk = psutil.disk_usage("/")
            info["disk_used"] = bytes_to_gb(disk.used)
            info["disk_total"] = bytes_to_gb(disk.total)
            info["disk_percent"] = disk.percent
            info["disk_bar"] = get_usage_bar(disk.percent)

        # Kernel and OS Info
        with contextlib.suppress(Exception):
            info["kernel"] = escape(platform.release())

        with contextlib.suppress(Exception):
            info["arch"] = platform.architecture()[0]

        info["os"] = escape(platform.system())
        with contextlib.suppress(AttributeError, OSError):
            info["os"] = escape(platform.freedesktop_os_release().get("PRETTY_NAME", platform.system())[:60])

        # Temperature and Fan Speed
        with contextlib.suppress(Exception):
            temps = psutil.sensors_temperatures()
            readings = [sensor.current for chip in ("coretemp", "k10temp", "cpu_thermal", "acpitz")
                        for sensor in temps.get(chip, []) if sensor.current is not None and 0 < sensor.current < 150]
            if readings:
                temp_val = max(readings)
                temp_emoji = get_temp_emoji(temp_val)
                info["temperature"] = f"<code>{temp_val}°C</code> {temp_emoji}"
            else:
                info["temperature"] = "<code>N/A</code> ❔"

        with contextlib.suppress(Exception):
            fans = psutil.sensors_fans()
            if fans:
                fan_speeds = [f.current for f in fans.get(next(iter(fans)), []) if f.current]
                if fan_speeds:
                    rpm = fan_speeds[0]
                    fan_emoji = "🌪️" if rpm > 3000 else "💨"
                    info["fan_speed"] = f"<code>{rpm} RPM</code> {fan_emoji}"
                else:
                    info["fan_speed"] = "<code>N/A</code> ❔"
            else:
                info["fan_speed"] = "<code>N/A</code> ❔"

        # Show the measured RTT only if ping actually succeeded.
        info.update(ping="N/A", ping_status="❔")
        with contextlib.suppress(OSError, subprocess.SubprocessError):
            result = subprocess.run(
                ["ping", "-n", "-c", "1", "8.8.8.8"], capture_output=True,
                text=True, errors="replace", timeout=3, check=True,
            )
            match = re.search(r"time[=<]([0-9]+(?:[.,][0-9]+)?)\s*ms", result.stdout)
            if match:
                latency = float(match[1].replace(",", "."))
                info["ping"] = f"{latency:g} ms"
                info["ping_status"] = "🟢" if latency < 50 else "🟡" if latency < 150 else "🔴"

        # Uptime with emoji
        with contextlib.suppress(Exception):
            uptime_seconds = time.time() - psutil.boot_time()
            uptime_str = seconds_to_readable(int(uptime_seconds))
            info["uptime"] = uptime_str

            days = int(uptime_seconds / 86400)
            if days > 30:
                info["uptime_emoji"] = "🏆"
            elif days > 7:
                info["uptime_emoji"] = "💪"
            elif days > 1:
                info["uptime_emoji"] = "✅"
            else:
                info["uptime_emoji"] = "🆕"

        # Python Version
        with contextlib.suppress(Exception):
            info["python"] = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"

        # Processes
        with contextlib.suppress(Exception):
            info["processes"] = len(psutil.pids())

        # Users
        with contextlib.suppress(Exception):
            users = psutil.users()
            unique_users = {user.name for user in users}
            info["users"] = len(unique_users)

        # Timestamp
        info["timestamp"] = time.strftime("%H:%M:%S")

        for key in (
            "cpu_cores", "cpu_freq", "cpu_load", "cpu_bar", "ram_used", "ram_total",
            "ram_percent", "ram_bar", "disk_used", "disk_total", "disk_percent", "disk_bar",
            "temperature", "fan_speed", "os", "kernel", "arch", "python", "uptime",
            "uptime_emoji", "users", "processes",
        ):
            if info.get(key) in (None, ""):
                info[key] = "N/A"
        return info
