from __future__ import annotations
import json
import os
from typing import Any

class LLMData:
    class Keys:
        label = "label"
        keywords = "keywords"
        keywords_version = "keywords_version"
        categories_scores = "categories"
        categories_version = "categories_version"
        revisors_scores = "revisors"
        revisors_version = "revisors_version"

    def __init__(self):
        self.label: str = ""
        self.keywords: list[str] = []
        self.keywords_version: int = 1
        self.categories_scores: dict[str, int] = {} # exatas, tecnologia, design, humanas 0 a 10
        self.categories_version: int = 1
        self.revisors_scores: dict[str, int] = {} # score per revisor 0 a 10
        self.revisors_version: int = 1
        self.queries: dict[str, int] = {} #

    def set_from_dict(self, data: dict[str, Any]):
        self.label = data.get(LLMData.Keys.label, "")
        self.keywords_version = data.get(LLMData.Keys.keywords_version, 1)
        self.keywords = data.get(LLMData.Keys.keywords, [])
        self.categories_version = data.get(LLMData.Keys.categories_version, 1)
        self.categories_scores = data.get(LLMData.Keys.categories_scores, {})
        self.revisors_version = data.get(LLMData.Keys.revisors_version, 1)
        self.revisors_scores = data.get(LLMData.Keys.revisors_scores, {})

    def get_dict(self) -> dict[str, Any]:
        return {
            LLMData.Keys.label: self.label,
            LLMData.Keys.keywords: self.keywords,
            LLMData.Keys.keywords_version: self.keywords_version,
            LLMData.Keys.categories_scores: self.categories_scores,
            LLMData.Keys.categories_version: self.categories_version,
            LLMData.Keys.revisors_scores: self.revisors_scores,
            LLMData.Keys.revisors_version: self.revisors_version,
        }

    def load_from_file(self, filepath: str, force: bool = False) -> LLMData:
        if not os.path.exists(filepath):
            if not force:
                raise FileNotFoundError(f"File not found: {filepath}")
            else:
                return self
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
            self.set_from_dict(data)
        return self

    def __str__(self):
        return json.dumps(self.get_dict(), ensure_ascii=False, indent=4)

    def save_to_file(self, filepath: str):
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(self.get_dict(), f, ensure_ascii=False, indent=4)

    @staticmethod
    def load_multiple_from_dir(directory: str) -> dict[str, LLMData]:
        paths = [os.path.join(directory, f) for f in os.listdir(directory) if f.endswith(".json")]
        return LLMData.load_multiple_from_files(paths)
    
    @staticmethod
    def load_multiple_from_files(filepaths: list[str]) -> dict[str, LLMData]:
        llm_data_dict = {}
        for filepath in filepaths:
            if os.path.isfile(filepath) and filepath.endswith(".json"):
                llm_data = LLMData().load_from_file(filepath)
                llm_data_dict[llm_data.label] = llm_data
        return llm_data_dict