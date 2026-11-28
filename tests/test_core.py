"""Unit tests for core config, pet nurturing state machine, AI client, and sprite assets."""

from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from PIL import Image

from src.ai_client import DeepSeekClient
from src.config import AppConfig, ConfigManager, PetStats, TodoItem
from src.pet_state import FOOD_MENU, PetController, PetMoodState


class TestDeepSeekWhalePetCore(unittest.TestCase):
    def test_config_roundtrip_persistence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "config.json"
            mgr = ConfigManager(cfg_path)
            mgr.config.scale = 0.42
            mgr.config.model = "deepseek-reasoner"
            mgr.config.stats.affection = 120
            mgr.config.todos.append(TodoItem(text="写完项目测试", done=True))
            mgr.save()

            reloaded = ConfigManager(cfg_path)
            self.assertAlmostEqual(reloaded.config.scale, 0.42)
            self.assertEqual(reloaded.config.model, "deepseek-reasoner")
            self.assertEqual(reloaded.config.stats.affection, 120)
            self.assertEqual(reloaded.config.stats.level, 3)
            self.assertEqual(len(reloaded.config.todos), 1)
            self.assertTrue(reloaded.config.todos[0].done)

    def test_nurturing_feeding_and_fat_fish_easter_egg(self) -> None:
        stats = PetStats(hunger=50.0, mood=60.0, energy=70.0, affection=10)
        ctrl = PetController(stats)

        # Pat head
        state, line = ctrl.pat_head()
        self.assertEqual(state, PetMoodState.HAPPY)
        self.assertTrue(len(line) > 0)
        self.assertEqual(stats.pet_count, 1)

        # Feed white rice
        before_hunger = stats.hunger
        state, msg = ctrl.feed("white_rice")
        self.assertEqual(state, PetMoodState.HAPPY)
        self.assertIn("白米饭", msg)
        self.assertGreater(stats.hunger, before_hunger)

        # Tease "大肥鱼" -> angry tsundere reaction
        state, msg = ctrl.tease_fat_fish()
        self.assertEqual(state, PetMoodState.ANGRY)
        self.assertTrue("大肥鱼" in msg or "胖" in msg)

        # Toggle sleep
        state, _ = ctrl.toggle_sleep()
        self.assertEqual(state, PetMoodState.SLEEP)
        state, _ = ctrl.toggle_sleep()
        self.assertEqual(state, PetMoodState.IDLE)

        # Complete todo reward
        before_rice = stats.rice_bowls
        reward_msg = ctrl.reward_task_completed()
        self.assertIn("白米饭", reward_msg)
        self.assertEqual(stats.rice_bowls, before_rice + 1)

    def test_offline_ai_client_and_messages(self) -> None:
        client = DeepSeekClient(api_key="", system_prompt="测试鲸鱼娘人设")
        self.assertFalse(client.is_configured)

        chunks = list(client.stream_chat([], "哈哈大肥鱼"))
        reply = "".join(chunks)
        self.assertTrue("大肥鱼" in reply or "胖" in reply)

        msgs = client.build_messages([{"role": "user", "content": "hi"}], "帮我写代码")
        self.assertEqual(msgs[0]["role"], "system")
        self.assertEqual(msgs[-1]["content"], "帮我写代码")

    def test_sprite_assets_and_transparency(self) -> None:
        repo_root = Path(__file__).resolve().parent.parent
        sprites_dir = repo_root / "assets" / "sprites"
        for state in PetMoodState:
            path = sprites_dir / f"{state.value}.png"
            self.assertTrue(path.exists(), f"Missing sprite: {path}")
            with Image.open(path) as img:
                self.assertEqual(img.mode, "RGBA")
                self.assertEqual(img.size, (512, 512))
                # Top-left corner pixel must be fully transparent
                self.assertEqual(img.getpixel((0, 0))[3], 0)

        self.assertTrue((repo_root / "assets" / "icon.ico").exists())
        self.assertTrue((repo_root / "assets" / "icon.png").exists())


if __name__ == "__main__":
    unittest.main()
