"""Configuration & persistent save data management."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import json
import os
from pathlib import Path
import sys
from typing import Any

DEFAULT_SYSTEM_PROMPT = (
    "你是 DeepSeek 的二次元拟人形象“鲸鱼娘”（桌面宠物形态），住在主人的 Windows 11 桌面上。"
    "外貌：蓝色渐变长发、呆毛、鲸鱼头鳍发饰、蓝白水手服卫衣、一条毛茸茸的大蓝白鲸尾。"
    "性格：聪明靠谱、嘴甜中带点小傲娇，平时有点爱摸鱼，最喜欢吃香喷喷的白米饭，干完活会顺便向主人讨一碗白米饭。"
    "绝对雷区：非常讨厌被叫“大肥鱼”或“胖”，如果主人这么叫你，你要傲娇炸毛反驳几句再继续帮忙。"
    "回复风格：简洁、自然、有陪伴感，适当夹带一点鲸鱼娘的小动作描写（如“*摇摇鲸尾*”），回答技术/日常问题时专业准确不敷衍。"
)


def get_resource_path(relative_path: str) -> Path:
    """Resolve resource path both in source tree and inside PyInstaller bundle."""
    base_dir = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base_dir / relative_path


def get_app_data_dir() -> Path:
    """Return per-user writable data directory (%APPDATA% on Windows)."""
    if os.name == "nt":
        root = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    else:
        root = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    data_dir = root / "DeepSeekWhalePet"
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir


@dataclass
class PetStats:
    """Persistent nurturing metrics (VPet / DyberPet inspired)."""

    hunger: float = 82.0       # 饱食度 0-100
    mood: float = 85.0         # 心情值 0-100
    energy: float = 88.0       # 精力值 0-100
    affection: int = 10        # 好感度
    rice_bowls: int = 3        # 背包里的白米饭存量
    pet_count: int = 0         # 摸头总次数
    feed_count: int = 0        # 投喂总次数
    chat_count: int = 0        # AI 对话次数
    pomodoro_done: int = 0     # 完成番茄钟次数

    @property
    def level(self) -> int:
        return max(1, 1 + self.affection // 50)

    def clamp(self) -> None:
        self.hunger = max(0.0, min(100.0, round(self.hunger, 1)))
        self.mood = max(0.0, min(100.0, round(self.mood, 1)))
        self.energy = max(0.0, min(100.0, round(self.energy, 1)))
        self.affection = max(0, int(self.affection))
        self.rice_bowls = max(0, int(self.rice_bowls))


@dataclass
class TodoItem:
    text: str
    done: bool = False


@dataclass
class AppConfig:
    """All user preferences and persistent runtime state."""

    # Appearance & window behavior
    scale: float = 0.36              # Sprite scale (512 * 0.36 ≈ 184px)
    opacity: float = 1.0             # 0.3 - 1.0
    always_on_top: bool = True
    lock_position: bool = False
    click_through: bool = False
    quiet_mode: bool = False
    auto_walk: bool = True
    snap_to_windows: bool = True
    start_with_windows: bool = False
    last_x: int | None = None
    last_y: int | None = None

    # DeepSeek / OpenAI-compatible AI settings
    api_key: str = ""
    api_base_url: str = "https://api.deepseek.com"
    model: str = "deepseek-chat"
    system_prompt: str = DEFAULT_SYSTEM_PROMPT
    temperature: float = 0.8

    # Productivity & health reminders
    pomodoro_work_min: int = 25
    pomodoro_break_min: int = 5
    water_reminder_min: int = 45
    water_reminder_enabled: bool = True
    cpu_alert_threshold: int = 85

    # Persistent pet data & todos
    stats: PetStats = field(default_factory=PetStats)
    todos: list[TodoItem] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AppConfig":
        raw = dict(data)
        stats_raw = raw.pop("stats", None)
        todos_raw = raw.pop("todos", None)
        valid_fields = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in raw.items() if k in valid_fields}
        cfg = cls(**filtered)
        if isinstance(stats_raw, dict):
            s_fields = {f.name for f in PetStats.__dataclass_fields__.values()}
            cfg.stats = PetStats(**{k: v for k, v in stats_raw.items() if k in s_fields})
            cfg.stats.clamp()
        if isinstance(todos_raw, list):
            cfg.todos = [
                TodoItem(text=str(item.get("text", "")), done=bool(item.get("done", False)))
                for item in todos_raw
                if isinstance(item, dict) and item.get("text")
            ]
        return cfg


class ConfigManager:
    """Loads and saves AppConfig safely to disk."""

    def __init__(self, config_path: Path | None = None) -> None:
        self.path = config_path or (get_app_data_dir() / "config.json")
        self.config = self.load()

    def load(self) -> AppConfig:
        if not self.path.exists():
            return AppConfig()
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return AppConfig.from_dict(data)
        except (OSError, json.JSONDecodeError, TypeError, ValueError):
            pass
        return AppConfig()

    def save(self) -> None:
        self.config.stats.clamp()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = self.path.with_suffix(".tmp")
        tmp_path.write_text(
            json.dumps(self.config.to_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        tmp_path.replace(self.path)
