from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any
import csv
import json
import re
import unicodedata


def normalize_text(value: str) -> str:
    value = value.strip().lower()
    value = unicodedata.normalize("NFKD", value)
    value = value.encode("ascii", "ignore").decode("ascii")
    value = re.sub(r"\s+", " ", value)
    return value


def parse_person(value: str) -> tuple[str, str]:
    value = value.strip()
    if "<" not in value or ">" not in value:
        return value, ""
    name, email = value.split("<", 1)
    return name.strip(), email.split(">", 1)[0].strip().lower()


@dataclass
class Submission:
    id: str
    title: str
    type: str
    status: str
    homologated: bool
    presented: bool
    track: str
    author_name: str
    author_email: str
    advisor_name: str
    advisor_email: str
    session_name: str = ""

    @property
    def load_type(self) -> str:
        return normalize_text(self.type)


@dataclass
class Reviewer:
    id: str
    name: str
    email: str
    type: str
    fields: list[str]


def load_contest_submissions_csv(path: Path) -> list[Submission]:
    submissions: list[Submission] = []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            author_name, author_email = parse_person(row.get("autor", ""))
            advisor_name, advisor_email = parse_person(row.get("orientador", ""))
            submissions.append(
                Submission(
                    id=row.get("idTrabalho", "").strip(),
                    title=row.get("tituloTrabalho", "").strip(),
                    type=row.get("modalidadeSubmissao", "").strip(),
                    status=row.get("tipoSubmissao", "").strip(),
                    homologated=row.get("homologado", "").strip().upper() == "SIM",
                    presented=row.get("trabalhoApresentado", "").strip().upper() == "SIM",
                    track=row.get("nomeTrilha", "").strip(),
                    author_name=author_name,
                    author_email=author_email,
                    advisor_name=advisor_name,
                    advisor_email=advisor_email,
                    session_name=row.get("nomeSessao", "").strip(),
                )
            )
    return submissions


def load_reviewers_csv(path: Path) -> list[Reviewer]:
    reviewers: list[Reviewer] = []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            name = row.get("name", "").strip()
            email = row.get("email", "").strip().lower()
            reviewer_id = email or normalize_text(name)
            fields = [
                value.strip()
                for key, value in row.items()
                if key.startswith("field") and value and value.strip()
            ]
            reviewers.append(
                Reviewer(
                    id=reviewer_id,
                    name=name,
                    email=email,
                    type=row.get("type", "").strip(),
                    fields=fields,
                )
            )
    return reviewers


def write_dataclass_json(path: Path, rows: list[Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump([asdict(row) for row in rows], f, ensure_ascii=False, indent=2)
        f.write("\n")


def load_submissions_json(path: Path) -> list[Submission]:
    with path.open("r", encoding="utf-8") as f:
        rows = json.load(f)
    return [Submission(**row) for row in rows]


def load_reviewers_json(path: Path) -> list[Reviewer]:
    with path.open("r", encoding="utf-8") as f:
        rows = json.load(f)
    return [Reviewer(**row) for row in rows]


def load_score_jsons(score_dir: Path) -> dict[str, dict[str, int]]:
    scores: dict[str, dict[str, int]] = {}
    if not score_dir.exists():
        return scores
    for path in score_dir.glob("*.json"):
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        submission_id = str(data.get("submission_id") or path.stem)
        values = data.get("scores", {})
        if isinstance(values, dict):
            scores[submission_id] = {str(k): int(v) for k, v in values.items()}
    return scores
