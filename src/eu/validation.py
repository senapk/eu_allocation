from __future__ import annotations

from pathlib import Path
from typing import Any
import csv
import json

from .config import ProjectConfig, read_json
from .domain import load_reviewers_csv, load_score_jsons, normalize_text


REQUIRED_CONTEST_HEADERS = {
    "idTrabalho",
    "tituloTrabalho",
    "modalidadeSubmissao",
    "tipoSubmissao",
    "orientador",
    "homologado",
    "trabalhoApresentado",
    "nomeTrilha",
    "autor",
}

REQUIRED_REVIEWER_HEADERS = {"name", "type", "email"}


def validate_project(project: ProjectConfig) -> list[str]:
    issues: list[str] = []
    issues.extend(_validate_project_paths(project))
    submissions_csv = project.paths.get("submissions_csv")
    if submissions_csv and submissions_csv.exists():
        issues.extend(_validate_csv_headers(submissions_csv, REQUIRED_CONTEST_HEADERS))
        submission_ids = _submission_ids(submissions_csv)
        issues.extend(_validate_artifact_sets(project, submission_ids))
    reviewers_csv = project.paths.get("reviewers_csv")
    if reviewers_csv and reviewers_csv.exists():
        issues.extend(_validate_csv_headers(reviewers_csv, REQUIRED_REVIEWER_HEADERS))
        issues.extend(_validate_reviewer_duplicates(reviewers_csv))
    issues.extend(_validate_llm_metadata(project))
    issues.extend(_validate_category_keys(project))
    return issues


def _validate_project_paths(project: ProjectConfig) -> list[str]:
    issues: list[str] = []
    for key in ["submissions_csv", "reviewers_csv", "pdf_dir", "text_dir", "llm_dir", "runs_dir"]:
        if key not in project.paths:
            issues.append(f"project.json missing paths.{key}")
    return issues


def _validate_csv_headers(path: Path, required: set[str]) -> list[str]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        headers = set(next(reader, []))
    missing = sorted(required - headers)
    return [f"{path}: missing required headers: {', '.join(missing)}"] if missing else []


def _submission_ids(path: Path) -> set[str]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return {row.get("idTrabalho", "").strip() for row in csv.DictReader(f) if row.get("idTrabalho")}


def _validate_artifact_sets(project: ProjectConfig, submission_ids: set[str]) -> list[str]:
    issues: list[str] = []
    checks = {
        "txt": project.path("text_dir"),
        "keywords": project.path("llm_dir") / "keywords",
        "category_scores": project.path("llm_dir") / "category_scores",
        "reviewer_scores": project.path("llm_dir") / "reviewer_scores",
    }
    pdf_dir = project.path("pdf_dir")
    text_dir = project.path("text_dir")
    if pdf_dir.exists() and (list(pdf_dir.glob("*.pdf")) or not list(text_dir.glob("*.txt"))):
        checks["pdf"] = pdf_dir
    for label, directory in checks.items():
        if not directory.exists():
            issues.append(f"{directory}: directory does not exist")
            continue
        suffix = ".pdf" if label == "pdf" else ".txt" if label == "txt" else ".json"
        ids = {path.stem for path in directory.glob(f"*{suffix}")}
        missing = sorted(submission_ids - ids)
        extra = sorted(ids - submission_ids)
        if missing:
            issues.append(f"{label}: {len(missing)} submissions without artifact; examples: {', '.join(missing[:5])}")
        if extra:
            issues.append(f"{label}: {len(extra)} artifacts without submission; examples: {', '.join(extra[:5])}")
    return issues


def _validate_reviewer_duplicates(path: Path) -> list[str]:
    issues: list[str] = []
    reviewers = load_reviewers_csv(path)
    emails: dict[str, int] = {}
    names: dict[str, int] = {}
    for reviewer in reviewers:
        if reviewer.email:
            emails[reviewer.email] = emails.get(reviewer.email, 0) + 1
        names[normalize_text(reviewer.name)] = names.get(normalize_text(reviewer.name), 0) + 1
    duplicate_emails = [key for key, count in emails.items() if count > 1]
    duplicate_names = [key for key, count in names.items() if count > 1]
    if duplicate_emails:
        issues.append(f"reviewers: duplicate emails: {', '.join(duplicate_emails[:5])}")
    if duplicate_names:
        issues.append(f"reviewers: duplicate normalized names: {', '.join(duplicate_names[:5])}")
    return issues


def _validate_llm_metadata(project: ProjectConfig) -> list[str]:
    issues: list[str] = []
    for directory in [
        project.path("llm_dir") / "keywords",
        project.path("llm_dir") / "category_scores",
        project.path("llm_dir") / "reviewer_scores",
    ]:
        if not directory.exists():
            continue
        for path in directory.glob("*.json"):
            try:
                data = read_json(path)
            except json.JSONDecodeError as exc:
                issues.append(f"{path}: invalid JSON: {exc}")
                continue
            for key in ["submission_id", "provider", "model", "prompt_version", "input_hash", "created_at"]:
                if key not in data:
                    issues.append(f"{path}: missing metadata field '{key}'")
    return issues


def _validate_category_keys(project: ProjectConfig) -> list[str]:
    categories_path = project.root / "config" / "categories.json"
    if not categories_path.exists():
        return []
    categories = set(read_json(categories_path).keys())
    if not categories:
        return []
    score_keys: set[str] = set()
    for scores in load_score_jsons(project.path("llm_dir") / "category_scores").values():
        score_keys.update(scores.keys())
    unknown = sorted(score_keys - categories)
    return [f"category_scores: unknown category keys: {', '.join(unknown[:10])}"] if unknown else []
