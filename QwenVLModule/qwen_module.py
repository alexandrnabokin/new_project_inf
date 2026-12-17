"""
Модуль для локального вызова мультимодальной модели Qwen2.5-VL-7B через Ollama.
Поддерживает передачу изображения (локальный файл или URL) в base64.
"""
import base64
import json
from pathlib import Path
from openai import OpenAI

class QwenVLModule:
    def __init__(self, config_path: str = "config.json"):
        with open(config_path, "r", encoding="utf-8") as f:
            self.cfg = json.load(f)

        self.model = self.cfg["model"]
        self.options = self.cfg.get("options", {})
        self.prompt_default = self.cfg.get("prompt", "Что изображено на фото?")

        self.client = OpenAI(
            api_key=self.cfg.get("api_key", "ollama"),
            base_url=self.cfg["base_url"],
        )

    @staticmethod
    def _detect_mime(data: bytes) -> str:
        if data.startswith(b"\xff\xd8"):
            return "image/jpeg"
        if data.startswith(b"\x89PNG"):
            return "image/png"
        if data.startswith(b"RIFF") and b"WEBP" in data[:16]:
            return "image/webp"
        if data.startswith(b"GIF"):
            return "image/gif"
        return "image/jpeg"

    @classmethod
    def _encode_bytes(cls, data: bytes) -> str:
        mime = cls._detect_mime(data)
        b64 = base64.b64encode(data).decode("utf-8")
        return f"data:{mime};base64,{b64}"

    @classmethod
    def _encode_image(cls, source: str) -> str:
        if source.startswith(("http://", "https://")):
            from urllib.request import Request, urlopen
            req = Request(source, headers={"User-Agent": "Mozilla/5.0"})
            with urlopen(req, timeout=15) as resp:
                data = resp.read()
            return cls._encode_bytes(data)

        path = Path(source)
        if not path.exists():
            raise FileNotFoundError(f"Файл не найден: {source}")
        return cls._encode_bytes(path.read_bytes())

    def analyze_image(
        self,
        source: str,
        prompt: str | None = None,
        num_ctx: int | None = None,
        temperature: float | None = None,
    ) -> str:
        prompt = prompt or self.prompt_default
        image_url = self._encode_image(source)

        extra_options = {
            "num_ctx": num_ctx or self.options.get("num_ctx", 8192),
            "temperature": (
                temperature
                if temperature is not None
                else self.options.get("temperature", 0.2)
            ),
            "repeat_penalty": self.options.get("repeat_penalty", 1.3),
            "repeat_last_n": self.options.get("repeat_last_n", 256),
            "num_predict": self.options.get("num_predict", 200),
        }

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": image_url}},
                    ],
                }
            ],
            temperature=extra_options["temperature"],
            extra_body={"options": extra_options},
        )
        return response.choices[0].message.content

    def analyze_to_allowed_list(
        self,
        source: str,
        allowed_names: list[str],
        num_ctx: int | None = None,
        temperature: float | None = None,
    ) -> str:
        allowed_str = ", ".join(allowed_names)
        prompt = (
            "На фото есть продукты. "
            f"Из этого списка выбери ТОЛЬКО те, что видны: {allowed_str}. "
            "КАТЕГОРИЧЕСКИ ЗАПРЕЩЕНО придумывать продукты, которых нет в списке. "
            "КАТЕГОРИЧЕСКИ ЗАПРЕЩЕНО группировать по категориям, банкам, контейнерам. "
            "Формат ответа: только названия из списка через запятую, в одну строку. "
            "Каждое название один раз. Без пояснений."
        )
        return self.analyze_image(
            source,
            prompt=prompt,
            num_ctx=num_ctx,
            temperature=temperature,
        )