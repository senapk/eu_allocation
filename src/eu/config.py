from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any
import json


DEFAULT_PROJECT_CONFIG: dict[str, Any] = {
    "project_name": "Example Event",
    "input_format": "contest_csv",
    "llm": {
        "provider": "openai",
        "model": "gpt-4.1-mini",
        "temperature": 0,
        "prompt_version": 1,
    },
    "paths": {
        "submissions_csv": "data/raw/submissions.csv",
        "reviewers_csv": "data/raw/reviewers.csv",
        "pdf_dir": "data/raw/pdfs",
        "text_dir": "data/processed/texts",
        "processed_dir": "data/processed",
        "llm_dir": "data/llm",
        "runs_dir": "runs",
    },
}


DEFAULT_REVIEWER_POLICY: dict[str, Any] = {
    "reviewers_per_submission": 2,
    "expanded_submission_load": 3,
    "simple_submission_load": 1,
    "only_homologated": True,
    "max_load_slack": 1,
    "minimum_reviewer_score": 0,
}


DEFAULT_SESSION_LAYOUT: dict[str, Any] = {
    "groups": {
        "Infraestrutura": ["so", "net", "infra", "robotics"],
        "Inteligencia Artificial e Dados": ["graphics", "ai", "db"],
        "Engenharia de Software": ["software"],
        "Servicos de TI": ["services"],
        "Teoria da Computacao e Algoritmos": ["theory"],
        "Design e UX": ["design"],
        "IHC e Sociedade": ["human", "pedagogy"],
        "Negocios e Gestao de TI": ["business"],
    },
    "sessions": [
        {"id": "A1", "group": "Infraestrutura", "capacity": 8},
        {"id": "A2", "group": "Inteligencia Artificial e Dados", "capacity": 8},
        {"id": "A3", "group": "Engenharia de Software", "capacity": 8},
        {"id": "A4", "group": "Servicos de TI", "capacity": 8},
    ],
}


@dataclass(frozen=True)
class LLMSettings:
    provider: str
    model: str
    temperature: float
    prompt_version: int


@dataclass(frozen=True)
class ProjectConfig:
    root: Path
    project_name: str
    input_format: str
    llm: LLMSettings
    paths: dict[str, Path]

    def path(self, key: str) -> Path:
        if key not in self.paths:
            raise KeyError(f"Path '{key}' is not configured in project.json")
        return self.paths[key]


def read_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return data


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def load_project(project_dir: str | Path) -> ProjectConfig:
    root = Path(project_dir).resolve()
    raw = read_json(root / "project.json")
    llm_raw = raw.get("llm", {})
    paths_raw = raw.get("paths", {})
    paths = {
        key: (root / value).resolve()
        for key, value in paths_raw.items()
        if isinstance(value, str)
    }
    return ProjectConfig(
        root=root,
        project_name=str(raw.get("project_name", root.name)),
        input_format=str(raw.get("input_format", "contest_csv")),
        llm=LLMSettings(
            provider=str(llm_raw.get("provider", "openai")),
            model=str(llm_raw.get("model", "gpt-4.1-mini")),
            temperature=float(llm_raw.get("temperature", 0)),
            prompt_version=int(llm_raw.get("prompt_version", 1)),
        ),
        paths=paths,
    )


def init_project(project_dir: str | Path, force: bool = False) -> list[Path]:
    root = Path(project_dir).resolve()
    root.mkdir(parents=True, exist_ok=True)
    created: list[Path] = []

    def create_file(relative: str, data: Any) -> None:
        path = root / relative
        if path.exists() and not force:
            return
        write_json(path, data)
        created.append(path)

    create_file("project.json", DEFAULT_PROJECT_CONFIG)
    create_file("config/reviewer_policy.json", DEFAULT_REVIEWER_POLICY)
    create_file("config/session_layout.json", DEFAULT_SESSION_LAYOUT)
    create_file("config/categories.json", {})
    create_file("config/reviewers.json", {})

    for relative in [
        "data/raw/pdfs",
        "data/processed/texts",
        "data/llm/keywords",
        "data/llm/category_scores",
        "data/llm/reviewer_scores",
        "runs",
    ]:
        path = root / relative
        path.mkdir(parents=True, exist_ok=True)
        created.append(path)
    return created
