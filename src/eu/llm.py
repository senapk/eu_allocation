from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any
import json
import re
import requests

from .config import LLMSettings


class LLMProvider(ABC):
    @abstractmethod
    def get_keywords(self, content: str, count: int) -> list[str]:
        raise NotImplementedError

    @abstractmethod
    def score_match(self, keywords: list[str], items: dict[str, str]) -> dict[str, int]:
        raise NotImplementedError


def _extract_json(raw: str) -> Any:
    cleaned = re.sub(r"```(?:json)?|```", "", raw, flags=re.IGNORECASE).strip()
    blocks = re.findall(r"(\{.*\}|\[.*\])", cleaned, flags=re.DOTALL)
    if blocks:
        cleaned = blocks[0]
    cleaned = re.sub(r",\s*([\]}])", r"\1", cleaned)
    return json.loads(cleaned)


def _clamp_scores(data: dict[str, Any], keys: list[str]) -> dict[str, int]:
    output: dict[str, int] = {}
    for key in keys:
        try:
            value = int(data.get(key, 0))
        except Exception:
            value = 0
        output[key] = max(0, min(10, value))
    return output


class DryRunProvider(LLMProvider):
    def get_keywords(self, content: str, count: int) -> list[str]:
        words = re.findall(r"[A-Za-zÀ-ÿ]{4,}", content.lower())
        unique: list[str] = []
        for word in words:
            if word not in unique:
                unique.append(word)
            if len(unique) == count:
                break
        return unique

    def score_match(self, keywords: list[str], items: dict[str, str]) -> dict[str, int]:
        joined_keywords = " ".join(keywords).lower()
        scores: dict[str, int] = {}
        for key, description in items.items():
            terms = re.findall(r"[A-Za-zÀ-ÿ]{4,}", description.lower())
            matches = sum(1 for term in terms if term in joined_keywords)
            scores[key] = max(0, min(10, matches * 2))
        return scores


class OpenAIProvider(LLMProvider):
    def __init__(self, settings: LLMSettings):
        self.settings = settings

    def _prompt_json(self, prompt: str) -> Any:
        from openai import OpenAI

        client = OpenAI()
        response = client.chat.completions.create(
            model=self.settings.model,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            temperature=self.settings.temperature,
        )
        raw = response.choices[0].message.content
        if raw is None:
            raise RuntimeError("OpenAI returned an empty response")
        return json.loads(raw)

    def get_keywords(self, content: str, count: int) -> list[str]:
        prompt = (
            f"Extraia exatamente {count} palavras-chave do texto. "
            "Retorne somente JSON no formato {\"keywords\": [\"...\"]}.\n\n"
            f"Texto:\n{content}"
        )
        data = self._prompt_json(prompt)
        keywords = data.get("keywords", data if isinstance(data, list) else [])
        if not isinstance(keywords, list):
            raise ValueError("OpenAI response does not contain a keyword list")
        return [str(item) for item in keywords][:count]

    def score_match(self, keywords: list[str], items: dict[str, str]) -> dict[str, int]:
        prompt = (
            "Pontue de 0 a 10 a afinidade das palavras-chave com cada item. "
            "Retorne somente JSON com as mesmas chaves dos itens e valores inteiros.\n\n"
            f"Palavras-chave: {', '.join(keywords)}\n\n"
            f"Itens:\n{json.dumps(items, ensure_ascii=False, indent=2)}"
        )
        data = self._prompt_json(prompt)
        if not isinstance(data, dict):
            raise ValueError("OpenAI response is not a JSON object")
        return _clamp_scores(data, list(items.keys()))


class OllamaProvider(LLMProvider):
    def __init__(self, settings: LLMSettings):
        self.settings = settings
        self.url = "http://localhost:11434/api/generate"

    def _run_prompt(self, prompt: str) -> Any:
        response = requests.post(
            self.url,
            json={
                "model": self.settings.model,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": self.settings.temperature},
            },
            timeout=300,
        )
        response.raise_for_status()
        raw = response.json().get("response", "")
        return _extract_json(raw)

    def get_keywords(self, content: str, count: int) -> list[str]:
        prompt = (
            f"Extraia exatamente {count} palavras-chave do texto. "
            "Retorne somente um JSON array de strings.\n\n"
            f"Texto:\n{content[:3000]}"
        )
        data = self._run_prompt(prompt)
        if not isinstance(data, list):
            raise ValueError("Ollama response is not a JSON array")
        return [str(item) for item in data][:count]

    def score_match(self, keywords: list[str], items: dict[str, str]) -> dict[str, int]:
        prompt = (
            "Pontue de 0 a 10 a afinidade das palavras-chave com cada item. "
            "Retorne somente JSON com as mesmas chaves dos itens e valores inteiros.\n\n"
            f"Palavras-chave: {', '.join(keywords)}\n\n"
            f"Itens:\n{json.dumps(items, ensure_ascii=False, indent=2)}"
        )
        data = self._run_prompt(prompt)
        if not isinstance(data, dict):
            raise ValueError("Ollama response is not a JSON object")
        return _clamp_scores(data, list(items.keys()))


class GeminiProvider(LLMProvider):
    def __init__(self, settings: LLMSettings):
        self.settings = settings

    def _run_prompt(self, prompt: str) -> Any:
        from google import genai

        client = genai.Client()
        response = client.models.generate_content(model=self.settings.model, contents=[prompt])
        raw = getattr(response, "text", "")
        if not raw:
            raise RuntimeError("Gemini returned an empty response")
        return _extract_json(raw)

    def get_keywords(self, content: str, count: int) -> list[str]:
        prompt = (
            f"Extraia exatamente {count} palavras-chave do texto. "
            "Retorne somente um JSON array de strings.\n\n"
            f"Texto:\n{content}"
        )
        data = self._run_prompt(prompt)
        if not isinstance(data, list):
            raise ValueError("Gemini response is not a JSON array")
        return [str(item) for item in data][:count]

    def score_match(self, keywords: list[str], items: dict[str, str]) -> dict[str, int]:
        prompt = (
            "Pontue de 0 a 10 a afinidade das palavras-chave com cada item. "
            "Retorne somente JSON com as mesmas chaves dos itens e valores inteiros.\n\n"
            f"Palavras-chave: {', '.join(keywords)}\n\n"
            f"Itens:\n{json.dumps(items, ensure_ascii=False, indent=2)}"
        )
        data = self._run_prompt(prompt)
        if not isinstance(data, dict):
            raise ValueError("Gemini response is not a JSON object")
        return _clamp_scores(data, list(items.keys()))


def build_provider(settings: LLMSettings, dry_run: bool = False) -> LLMProvider:
    if dry_run:
        return DryRunProvider()
    provider = settings.provider.lower()
    if provider == "openai":
        return OpenAIProvider(settings)
    if provider == "ollama":
        return OllamaProvider(settings)
    if provider == "gemini":
        return GeminiProvider(settings)
    raise ValueError(f"Unsupported LLM provider: {settings.provider}")
