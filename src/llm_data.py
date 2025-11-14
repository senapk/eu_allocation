import json
import os
from typing import Any

class LLMData:
    class Keys:
        label = "label"
        keywords = "keywords"
        category_scores = "categories"
        revisors_scores = "revisors"

    def __init__(self):
        self.label: str = ""
        self.keywords: list[str] = []
        self.category_scores: dict[str, int] = {} # exatas, tecnologia, design, humanas 0 a 10
        self.revisors_scores: dict[str, int] = {} # score per revisor 0 a 10

    def set_from_dict(self, data: dict[str, Any]):
        self.label = data.get(LLMData.Keys.label, "")
        self.keywords = data.get(LLMData.Keys.keywords, [])
        self.category_scores = data.get(LLMData.Keys.category_scores, {})
        self.revisors_scores = data.get(LLMData.Keys.revisors_scores, {})

    def get_dict(self) -> dict[str, Any]:
        return {
            LLMData.Keys.label: self.label,
            LLMData.Keys.keywords: self.keywords,
            LLMData.Keys.category_scores: self.category_scores,
            LLMData.Keys.revisors_scores: self.revisors_scores,
        }

    def load_from_file(self, filepath: str):
        if not os.path.exists(filepath):
            return
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
            self.set_from_dict(data)

    def save_to_file(self, filepath: str):
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(self.get_dict(), f, ensure_ascii=False, indent=4)