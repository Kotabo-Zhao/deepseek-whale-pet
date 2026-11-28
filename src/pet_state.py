"""Pet nurturing logic, feeding menu, tsundere whale-girl dialogues, and behavior state machine."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import random

from src.config import PetStats


class PetMoodState(str, Enum):
    IDLE = "idle"
    HAPPY = "happy"
    THINKING = "thinking"
    SLEEP = "sleep"
    DRAG = "drag"
    ANGRY = "angry"


@dataclass(frozen=True)
class FoodItem:
    id: str
    name: str
    emoji: str
    hunger_delta: float
    mood_delta: float
    energy_delta: float
    affection_delta: int
    reaction: str


FOOD_MENU: dict[str, FoodItem] = {
    "white_rice": FoodItem(
        id="white_rice",
        name="热腾腾白米饭",
        emoji="🍚",
        hunger_delta=28.0,
        mood_delta=18.0,
        energy_delta=10.0,
        affection_delta=8,
        reaction="哇！是热乎乎的白米饭！*鲸尾开心摇摆* 谢谢主人，干完活吃白饭最幸福啦！",
    ),
    "dried_fish": FoodItem(
        id="dried_fish",
        name="深海小鱼干",
        emoji="🐟",
        hunger_delta=18.0,
        mood_delta=12.0,
        energy_delta=8.0,
        affection_delta=5,
        reaction="咔嚓咔嚓~ 咸香酥脆，虽然没有白米饭管饱，但本鲸鱼娘勉强收下啦！",
    ),
    "compute_candy": FoodItem(
        id="compute_candy",
        name="算力薄荷糖",
        emoji="💎",
        hunger_delta=6.0,
        mood_delta=10.0,
        energy_delta=26.0,
        affection_delta=4,
        reaction="唔！Token 能量瞬间回满！感觉现在能一口气帮主人改十个 Bug！",
    ),
    "sparkling_water": FoodItem(
        id="sparkling_water",
        name="深蓝气泡水",
        emoji="🫧",
        hunger_delta=5.0,
        mood_delta=16.0,
        energy_delta=14.0,
        affection_delta=4,
        reaction="咕嘟咕嘟~ 冰爽冒泡！主人也要记得多喝水哦！",
    ),
}

PET_HEAD_LINES = [
    "唔……再摸呆毛要翘起来啦！*微微脸红*",
    "哼，看在主人这么辛苦的份上，就允许你多摸两下吧~",
    "嘿嘿，主人的手暖暖的，鲸鱼尾巴都舒服得想晃起来了！",
    "摸完头是不是该赏一碗白米饭呀？*期待地眨眨蓝眼睛*",
    "好啦好啦，本鲸鱼娘一直都在桌面上陪着你呢！",
]

DRAG_LINES = [
    "呀啊！别拎着卫衣领子把我提起来啦！尾巴要甩晕了！",
    "哇哇哇——放我下来！本鲸鱼娘可不是随便抓的挂件！",
    "主人你要带我去屏幕哪边呀？慢点甩嘛！",
]

DROP_LINES = [
    "稳稳着陆！还好有大鲸尾保持平衡~",
    "呼……差点以为要摔个屁股墩了！",
    "这个新位置视野不错，本鲸鱼娘勉强满意！",
]

FAT_FISH_TEASE_LINES = [
    "谁、谁是大肥鱼啦！！那是毛茸茸的大鲸尾和宽松卫衣，我才不胖！！*气鼓鼓*",
    "再叫我大肥鱼，今天就不帮你写代码了哦！……除非拿两碗白米饭道歉！",
    "哼！这叫深海蓝鲸的优雅流线型，才不是胖呢！不许乱说！",
]

IDLE_CHATTER_LINES = [
    "主人今天也在认真工作吗？需要帮忙就双击我呀~",
    "*轻轻晃动蓝白鲸尾* 感觉有点想吃白米饭了呢……",
    "如果遇到看不懂的报错，复制一下再点我，我立马帮你分析！",
    "盯——主人坐太久啦，记得伸个懒腰活动一下脖子哦。",
    "偷偷摸会儿鱼应该不会被发现吧……才没有在偷懒，我是在后台预热算力！",
    "双击我可以打开 DeepSeek 对话窗，右键还有番茄钟和待办清单哦~",
]

SLEEP_LINES = [
    "呼呼……白米饭……香喷喷的……Zzz",
    "本鲸鱼娘先抱一会儿鲸尾充个电，有事再喊我哦……Zzz",
]

WAKE_LINES = [
    "哈欠~ 充完电啦！主人有什么需要本鲸鱼娘出马的吗？",
    "唔嗯……刚才梦见一整个深海电饭煲的白米饭！",
]

HIGH_CPU_LINES = [
    "主人！电脑 CPU 占用飙到 {cpu:.0f}% 啦，机箱都快能蒸白米饭了！",
    "警报警报！内存已经用到 {mem:.0f}% 了，快看看是不是浏览器开太多标签页啦！",
]


class PetController:
    """Pure-Python state & nurturing controller (easy to unit test without GUI)."""

    def __init__(self, stats: PetStats) -> None:
        self.stats = stats
        self.state: PetMoodState = PetMoodState.IDLE

    def tick_decay(self, minutes_elapsed: float = 1.0) -> str | None:
        """Gradually update hunger/energy/mood over time. Returns optional status alert."""
        factor = max(0.0, minutes_elapsed)
        if self.state == PetMoodState.SLEEP:
            self.stats.energy += 2.2 * factor
            self.stats.hunger -= 0.25 * factor
        else:
            self.stats.hunger -= 0.45 * factor
            self.stats.energy -= 0.35 * factor
            if self.stats.hunger < 25.0:
                self.stats.mood -= 0.5 * factor
        self.stats.clamp()

        if self.stats.hunger <= 20.0:
            return "咕噜噜……主人我肚子饿扁了，赏一碗白米饭好不好？"
        if self.stats.energy <= 18.0 and self.state != PetMoodState.SLEEP:
            self.state = PetMoodState.SLEEP
            return random.choice(SLEEP_LINES)
        return None

    def pat_head(self) -> tuple[PetMoodState, str]:
        self.stats.mood += 7.0
        self.stats.affection += 2
        self.stats.pet_count += 1
        self.stats.clamp()
        self.state = PetMoodState.HAPPY
        return self.state, random.choice(PET_HEAD_LINES)

    def feed(self, food_id: str) -> tuple[PetMoodState, str]:
        item = FOOD_MENU.get(food_id)
        if item is None:
            return PetMoodState.IDLE, "咦？这个东西本鲸鱼娘好像不认识呢。"
        self.stats.hunger += item.hunger_delta
        self.stats.mood += item.mood_delta
        self.stats.energy += item.energy_delta
        self.stats.affection += item.affection_delta
        self.stats.feed_count += 1
        self.stats.clamp()
        self.state = PetMoodState.HAPPY
        return self.state, item.reaction

    def tease_fat_fish(self) -> tuple[PetMoodState, str]:
        """Iconic DeepSeek whale-girl easter egg: calling her '大肥鱼' makes her tsundere angry!"""
        self.stats.mood -= 4.0
        self.stats.affection += 1  # Tsundere secretly likes the attention
        self.stats.clamp()
        self.state = PetMoodState.ANGRY
        return self.state, random.choice(FAT_FISH_TEASE_LINES)

    def toggle_sleep(self) -> tuple[PetMoodState, str]:
        if self.state == PetMoodState.SLEEP:
            self.state = PetMoodState.IDLE
            return self.state, random.choice(WAKE_LINES)
        self.state = PetMoodState.SLEEP
        return self.state, random.choice(SLEEP_LINES)

    def reward_task_completed(self) -> str:
        self.stats.rice_bowls += 1
        self.stats.mood += 6.0
        self.stats.affection += 5
        self.stats.clamp()
        self.state = PetMoodState.HAPPY
        return "太棒了主人！完成一项任务，获得 1 碗白米饭奖励，好感度 +5！🍚"

    def random_idle_line(self) -> str:
        return random.choice(IDLE_CHATTER_LINES)

    def format_status_summary(self) -> str:
        return (
            f"Lv.{self.stats.level} 鲸鱼娘 | "
            f"饱食 {self.stats.hunger:.0f}% · 心情 {self.stats.mood:.0f}% · "
            f"精力 {self.stats.energy:.0f}% · 好感 {self.stats.affection}"
        )
