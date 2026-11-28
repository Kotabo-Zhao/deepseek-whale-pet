"""Windows 11 native integration utilities (DPI, active window perch, autostart, system monitor)."""

from __future__ import annotations

from dataclasses import dataclass
import os
import sys
from typing import Optional

try:
    import psutil  # type: ignore
except ImportError:
    psutil = None

IS_WINDOWS = os.name == "nt"


@dataclass
class SystemMetrics:
    cpu_percent: float
    memory_percent: float
    memory_used_gb: float
    memory_total_gb: float


@dataclass
class WindowRect:
    left: int
    top: int
    right: int
    bottom: int
    title: str = ""


def enable_windows_dpi_awareness() -> None:
    """Enable Per-Monitor DPI Awareness v2 on Windows 10/11 for razor-sharp sprites."""
    if not IS_WINDOWS:
        return
    try:
        import ctypes

        # DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 = -4
        ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    except Exception:
        try:
            import ctypes

            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            pass


def get_active_window_rect(exclude_hwnd: int | None = None) -> Optional[WindowRect]:
    """Return bounding box of the current foreground visible window on Windows 11."""
    if not IS_WINDOWS:
        return None
    try:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        if not hwnd or (exclude_hwnd is not None and hwnd == exclude_hwnd):
            return None
        if not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
            return None

        rect = wintypes.RECT()
        if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
            return None

        length = user32.GetWindowTextLengthW(hwnd)
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buf, length + 1)
        title = buf.value.strip()

        # Ignore desktop shell / taskbar / tiny tool windows
        if not title or title in {"Program Manager", "Windows Input Experience"}:
            return None
        if (rect.right - rect.left) < 220 or (rect.bottom - rect.top) < 120:
            return None

        return WindowRect(
            left=rect.left,
            top=rect.top,
            right=rect.right,
            bottom=rect.bottom,
            title=title,
        )
    except Exception:
        return None


def set_windows_autostart(enabled: bool, app_name: str = "DeepSeekWhalePet") -> bool:
    """Register or remove app from HKCU Run registry key on Windows 11."""
    if not IS_WINDOWS:
        return False
    try:
        import winreg  # type: ignore

        key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE) as key:
            if enabled:
                if getattr(sys, "frozen", False):
                    cmd = f'"{sys.executable}"'
                else:
                    script = os.path.abspath(sys.argv[0])
                    pythonw = sys.executable.replace("python.exe", "pythonw.exe")
                    exe = pythonw if os.path.exists(pythonw) else sys.executable
                    cmd = f'"{exe}" "{script}"'
                winreg.SetValueEx(key, app_name, 0, winreg.REG_SZ, cmd)
            else:
                try:
                    winreg.DeleteValue(key, app_name)
                except FileNotFoundError:
                    pass
        return True
    except Exception:
        return False


def get_system_metrics() -> SystemMetrics:
    """Read current CPU and RAM utilization with zero-dependency Windows fallback."""
    if psutil is not None:
        cpu = float(psutil.cpu_percent(interval=None))
        vm = psutil.virtual_memory()
        return SystemMetrics(
            cpu_percent=round(cpu, 1),
            memory_percent=round(float(vm.percent), 1),
            memory_used_gb=round(vm.used / (1024**3), 2),
            memory_total_gb=round(vm.total / (1024**3), 2),
        )

    if IS_WINDOWS:
        try:
            import ctypes

            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            stat = MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
            total_gb = stat.ullTotalPhys / (1024**3)
            used_gb = (stat.ullTotalPhys - stat.ullAvailPhys) / (1024**3)
            return SystemMetrics(
                cpu_percent=0.0,
                memory_percent=float(stat.dwMemoryLoad),
                memory_used_gb=round(used_gb, 2),
                memory_total_gb=round(total_gb, 2),
            )
        except Exception:
            pass

    return SystemMetrics(cpu_percent=0.0, memory_percent=0.0, memory_used_gb=0.0, memory_total_gb=0.0)
