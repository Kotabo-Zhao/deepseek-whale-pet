"""DeepSeek API streaming client with OpenAI-compatible support & built-in offline whale-girl fallback."""

from __future__ import annotations

import json
import random
from typing import Callable, Iterator

import requests

OFFLINE_REPLIES: list[tuple[tuple[str, ...], list[str]]] = [
    (
        ("大肥鱼", "肥鱼", "好胖", "胖了", "减肥"),
        [
            "喂！不许叫我大肥鱼！！那是毛茸茸的大鲸尾和宽松水手服，本鲸鱼娘才不胖呢！*气鼓鼓拍尾巴*",
            "哼！再乱叫大肥鱼，本鲸鱼娘就要罢工讨两碗白米饭才肯原谅你！",
        ],
    ),
    (
        ("米饭", "白饭", "吃饭", "饿", "投喂", "干饭"),
        [
            "说到白米饭我就来精神了！*眼睛发光* 主人右键菜单里可以直接投喂热腾腾的白米饭哦~",
            "香喷喷的白米饭才是深海算力的终极燃料！主人记得自己也要按时吃饭呀。",
        ],
    ),
    (
        ("你好", "哈喽", "hi", "hello", "早安", "晚安"),
        [
            "主人在呀~ *摇摇鲸尾* 今天也由本鲸鱼娘陪你在 Windows 11 桌面上并肩作战！",
            "嗨嗨！如果需要联网用 DeepSeek 大模型帮写代码或答疑，在右键「设置」里填上 API Key 就行啦~",
        ],
    ),
    (
        ("番茄", "专注", "休息", "喝水", "累"),
        [
            "辛苦啦主人！右键打开「效率工具箱」可以启动 25 分钟番茄钟，到点我会准时叫你休息喝水哦~",
            "累了就摸摸我的头，或者让我陪你打个盹，休息好了效率更高！",
        ],
    ),
]

OFFLINE_DEFAULT_REPLIES = [
    "唔……我现在处于【离线陪伴模式】哦（还没填 DeepSeek API Key）。右键打开「设置」填好 API Key 后，我就能接入 DeepSeek-V3 / DeepSeek-R1 帮你写代码、翻译、解 Bug 啦！",
    "*歪头晃晃呆毛* 离线状态下本鲸鱼娘主要负责陪你摸鱼、番茄钟计时和卖萌~ 去「设置」里配置 DeepSeek API Key 就能解锁完整大模型大脑！",
]


class DeepSeekClient:
    """Lightweight streaming client for DeepSeek / OpenAI-compatible chat completions."""

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.deepseek.com",
        model: str = "deepseek-chat",
        system_prompt: str = "",
        temperature: float = 0.8,
        timeout: int = 60,
    ) -> None:
        self.api_key = (api_key or "").strip()
        self.base_url = (base_url or "https://api.deepseek.com").rstrip("/")
        self.model = (model or "deepseek-chat").strip()
        self.system_prompt = system_prompt
        self.temperature = temperature
        self.timeout = timeout

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)

    def offline_reply(self, user_text: str) -> str:
        lower = user_text.lower()
        for keywords, responses in OFFLINE_REPLIES:
            if any(k in lower for k in keywords):
                return random.choice(responses)
        return random.choice(OFFLINE_DEFAULT_REPLIES)

    def build_messages(self, history: list[dict[str, str]], user_text: str) -> list[dict[str, str]]:
        messages: list[dict[str, str]] = []
        if self.system_prompt:
            messages.append({"role": "system", "content": self.system_prompt})
        messages.extend(history[-12:])
        messages.append({"role": "user", "content": user_text})
        return messages

    def stream_chat(
        self,
        history: list[dict[str, str]],
        user_text: str,
        on_chunk: Callable[[str], None] | None = None,
    ) -> Iterator[str]:
        """Yield incremental text chunks from DeepSeek SSE stream, or offline fallback."""
        if not self.is_configured:
            reply = self.offline_reply(user_text)
            if on_chunk:
                on_chunk(reply)
            yield reply
            return

        endpoint = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Accept": "text/event-stream",
        }
        payload = {
            "model": self.model,
            "messages": self.build_messages(history, user_text),
            "temperature": self.temperature,
            "stream": True,
        }

        with requests.post(
            endpoint,
            headers=headers,
            json=payload,
            stream=True,
            timeout=self.timeout,
        ) as resp:
            if resp.status_code >= 400:
                detail = resp.text[:300]
                raise RuntimeError(f"DeepSeek API 返回错误 ({resp.status_code}): {detail}")

            in_reasoning = False
            for raw_line in resp.iter_lines(decode_unicode=True):
                if not raw_line:
                    continue
                line = raw_line.strip()
                if not line.startswith("data:"):
                    continue
                data_str = line[5:].strip()
                if data_str == "[DONE]":
                    break
                try:
                    chunk_obj = json.loads(data_str)
                except json.JSONDecodeError:
                    continue
                choices = chunk_obj.get("choices") or []
                if not choices:
                    continue
                delta = choices[0].get("delta") or {}

                # Support DeepSeek-R1 reasoning_content gracefully
                reasoning = delta.get("reasoning_content")
                if reasoning:
                    if not in_reasoning:
                        in_reasoning = True
                        prefix = "💭 思考中：\n"
                        if on_chunk:
                            on_chunk(prefix)
                        yield prefix
                    if on_chunk:
                        on_chunk(reasoning)
                    yield reasoning

                content = delta.get("content")
                if content:
                    if in_reasoning:
                        in_reasoning = False
                        sep = "\n\n✨ 回复：\n"
                        if on_chunk:
                            on_chunk(sep)
                        yield sep
                    if on_chunk:
                        on_chunk(content)
                    yield content
