from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import csv
import hashlib
import json
import shutil

from .config import ProjectConfig, read_json, write_json
from .domain import (
    Reviewer,
    Submission,
    load_contest_submissions_csv,
    load_reviewers_csv,
    load_reviewers_json,
    load_score_jsons,
    load_submissions_json,
    normalize_text,
    write_dataclass_json,
)
from .llm import build_provider


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def import_submissions(project: ProjectConfig) -> Path:
    if project.input_format != "contest_csv":
        raise ValueError(f"Unsupported input_format: {project.input_format}")
    rows = load_contest_submissions_csv(project.path("submissions_csv"))
    output = project.path("processed_dir") / "submissions.normalized.json"
    write_dataclass_json(output, rows)
    return output


def import_reviewers(project: ProjectConfig) -> tuple[Path, Path]:
    rows = load_reviewers_csv(project.path("reviewers_csv"))
    processed = project.path("processed_dir") / "reviewers.normalized.json"
    write_dataclass_json(processed, rows)
    config_output = project.root / "config" / "reviewers.json"
    write_json(config_output, {row.id: ", ".join(row.fields) for row in rows})
    return processed, config_output


def extract_text(project: ProjectConfig, force: bool = False) -> int:
    import fitz

    pdf_dir = project.path("pdf_dir")
    text_dir = project.path("text_dir")
    text_dir.mkdir(parents=True, exist_ok=True)
    count = 0
    for pdf_path in sorted(pdf_dir.glob("*.pdf")):
        output = text_dir / f"{pdf_path.stem}.txt"
        if output.exists() and not force:
            continue
        text = ""
        with fitz.open(pdf_path) as document:
            for page in document:
                text += page.get_text("text")
        output.write_text(text, encoding="utf-8")
        count += 1
    return count


def _llm_record(project: ProjectConfig, submission_id: str, input_text: str, key: str, value: Any) -> dict[str, Any]:
    return {
        "submission_id": submission_id,
        "provider": project.llm.provider,
        "model": project.llm.model,
        "prompt_version": project.llm.prompt_version,
        "input_hash": _sha256(input_text),
        "created_at": _now(),
        key: value,
    }


def analyze_keywords(project: ProjectConfig, count: int = 10, dry_run: bool = False, force: bool = False) -> int:
    provider = build_provider(project.llm, dry_run=dry_run)
    source_dir = project.path("text_dir")
    output_dir = project.path("llm_dir") / "keywords"
    output_dir.mkdir(parents=True, exist_ok=True)
    written = 0
    for text_path in sorted(source_dir.glob("*.txt")):
        content = text_path.read_text(encoding="utf-8")
        output = output_dir / f"{text_path.stem}.json"
        if output.exists() and not force:
            continue
        keywords = provider.get_keywords(content, count)
        write_json(output, _llm_record(project, text_path.stem, content, "keywords", keywords))
        written += 1
    return written


def score_items(project: ProjectConfig, kind: str, dry_run: bool = False, force: bool = False) -> int:
    if kind not in {"categories", "reviewers"}:
        raise ValueError("kind must be 'categories' or 'reviewers'")
    item_path = project.root / "config" / ("categories.json" if kind == "categories" else "reviewers.json")
    items = read_json(item_path)
    provider = build_provider(project.llm, dry_run=dry_run)
    keyword_dir = project.path("llm_dir") / "keywords"
    output_dir = project.path("llm_dir") / ("category_scores" if kind == "categories" else "reviewer_scores")
    output_dir.mkdir(parents=True, exist_ok=True)
    written = 0
    for keyword_path in sorted(keyword_dir.glob("*.json")):
        data = read_json(keyword_path)
        keywords = data.get("keywords", [])
        if not isinstance(keywords, list):
            continue
        output = output_dir / keyword_path.name
        if output.exists() and not force:
            continue
        input_text = json.dumps({"keywords": keywords, "items": items}, ensure_ascii=False, sort_keys=True)
        scores = provider.score_match([str(item) for item in keywords], {str(k): str(v) for k, v in items.items()})
        write_json(output, _llm_record(project, keyword_path.stem, input_text, "scores", scores))
        written += 1
    return written


def allocate_reviewers(project: ProjectConfig) -> Path:
    submissions = load_submissions_json(project.path("processed_dir") / "submissions.normalized.json")
    reviewers = load_reviewers_json(project.path("processed_dir") / "reviewers.normalized.json")
    scores = load_score_jsons(project.path("llm_dir") / "reviewer_scores")
    policy_path = project.root / "config" / "reviewer_policy.json"
    policy = read_json(policy_path) if policy_path.exists() else {}
    reviewers_per_submission = int(policy.get("reviewers_per_submission", 2))
    expanded_load = int(policy.get("expanded_submission_load", 3))
    simple_load = int(policy.get("simple_submission_load", 1))
    only_homologated = bool(policy.get("only_homologated", True))
    minimum_score = int(policy.get("minimum_reviewer_score", 0))

    reviewer_by_key: dict[str, Reviewer] = {}
    for reviewer in reviewers:
        reviewer_by_key[reviewer.id] = reviewer
        reviewer_by_key[normalize_text(reviewer.name)] = reviewer
        if reviewer.email:
            reviewer_by_key[reviewer.email] = reviewer
    loads = {reviewer.id: 0 for reviewer in reviewers}
    assignments: list[dict[str, Any]] = []
    for submission in submissions:
        if only_homologated and not submission.homologated:
            continue
        submission_scores = scores.get(submission.id, {})
        advisor_keys = {submission.advisor_email, normalize_text(submission.advisor_name)}
        candidate_scores: dict[str, int] = {}
        for reviewer_key, score in submission_scores.items():
            normalized_key = normalize_text(reviewer_key)
            reviewer = reviewer_by_key.get(reviewer_key) or reviewer_by_key.get(normalized_key)
            if reviewer is None or reviewer.id in advisor_keys or normalize_text(reviewer.name) in advisor_keys:
                continue
            if score >= minimum_score:
                candidate_scores[reviewer.id] = max(candidate_scores.get(reviewer.id, 0), score)
        candidates = list(candidate_scores.items())
        candidates.sort(key=lambda item: (-item[1], loads.get(item[0], 0), item[0]))
        selected = candidates[:reviewers_per_submission]
        load = expanded_load if "expandido" in submission.load_type else simple_load
        for reviewer_id, score in selected:
            loads[reviewer_id] += load
            reviewer = reviewer_by_key[reviewer_id]
            assignments.append(
                {
                    "submission_id": submission.id,
                    "title": submission.title,
                    "type": submission.type,
                    "advisor": submission.advisor_name,
                    "reviewer_id": reviewer.id,
                    "reviewer_name": reviewer.name,
                    "score": score,
                    "load": load,
                }
            )

    run_dir = create_run_dir(project)
    output = run_dir / "exports" / "reviewer_allocation.csv"
    write_csv(output, assignments)
    write_json(run_dir / "metrics.json", {"reviewer_loads": loads, "assignments": len(assignments)})
    return output


def allocate_sessions(project: ProjectConfig) -> Path:
    submissions = load_submissions_json(project.path("processed_dir") / "submissions.normalized.json")
    scores = load_score_jsons(project.path("llm_dir") / "category_scores")
    layout = read_json(project.root / "config" / "session_layout.json")
    groups = layout.get("groups", {})
    sessions = layout.get("sessions", [])
    buckets = {session["id"]: [] for session in sessions}

    for submission in submissions:
        sub_scores = scores.get(submission.id, {})
        best_session = None
        best_score = -1
        for session in sessions:
            if len(buckets[session["id"]]) >= int(session.get("capacity", 9999)):
                continue
            categories = groups.get(session.get("group"), [])
            score = sum(int(sub_scores.get(category, 0)) for category in categories)
            if score > best_score:
                best_score = score
                best_session = session
        if best_session is not None:
            buckets[best_session["id"]].append((submission, best_score, best_session.get("group", "")))

    rows: list[dict[str, Any]] = []
    for session_id, items in buckets.items():
        for submission, score, group in items:
            rows.append(
                {
                    "session": session_id,
                    "group": group,
                    "submission_id": submission.id,
                    "title": submission.title,
                    "author": submission.author_name,
                    "advisor": submission.advisor_name,
                    "score": score,
                }
            )
    run_dir = create_run_dir(project)
    output = run_dir / "exports" / "sessions.csv"
    write_csv(output, rows)
    return output


def export_presented(project: ProjectConfig) -> Path:
    submissions = load_submissions_json(project.path("processed_dir") / "submissions.normalized.json")
    rows = [
        {
            "track": sub.track,
            "authors": sub.author_name,
            "title": sub.title,
            "type": sub.type,
        }
        for sub in submissions
        if sub.presented
    ]
    run_dir = create_run_dir(project)
    output = run_dir / "exports" / "presented.csv"
    write_csv(output, rows)
    return output


def create_run_dir(project: ProjectConfig) -> Path:
    run_dir = project.path("runs_dir") / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    (run_dir / "exports").mkdir(parents=True, exist_ok=True)
    write_json(
        run_dir / "manifest.json",
        {
            "project_name": project.project_name,
            "created_at": _now(),
            "llm": asdict(project.llm),
        },
    )
    return run_dir


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = sorted({key for row in rows for key in row.keys()})
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def migrate_current_layout(project_dir: Path) -> None:
    mapping = {
        "raw/submissions.csv": "data/raw/submissions.csv",
        "raw/revisors.csv": "data/raw/reviewers.csv",
        "param/categories.json": "config/categories.json",
        "param/revisors.json": "config/reviewers.json",
    }
    for source, destination in mapping.items():
        source_path = project_dir / source
        destination_path = project_dir / destination
        if source_path.exists() and not destination_path.exists():
            destination_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source_path, destination_path)
    files_dir = project_dir / "files"
    pdf_dir = project_dir / "data/raw/pdfs"
    text_dir = project_dir / "data/processed/texts"
    llm_dir = project_dir / "data/llm"
    if files_dir.exists():
        for source in files_dir.glob("*.pdf"):
            destination = pdf_dir / source.name
            if not destination.exists():
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, destination)
        for source in files_dir.glob("*.txt"):
            destination = text_dir / source.name
            if not destination.exists():
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, destination)
        for source in files_dir.glob("*.json"):
            data = read_json(source)
            if "keywords" in data:
                write_json(llm_dir / "keywords" / source.name, _legacy_record(data, "keywords"))
            if "categories" in data:
                write_json(llm_dir / "category_scores" / source.name, _legacy_record(data, "scores", "categories"))
            if "revisors" in data:
                write_json(llm_dir / "reviewer_scores" / source.name, _legacy_record(data, "scores", "revisors"))


def _legacy_record(data: dict[str, Any], target_key: str, source_key: str | None = None) -> dict[str, Any]:
    source_key = source_key or target_key
    return {
        "submission_id": str(data.get("label", "")),
        "provider": "legacy",
        "model": "unknown",
        "prompt_version": int(data.get("keywords_version", 0) or 0),
        "input_hash": "",
        "created_at": "",
        target_key: data.get(source_key, {}),
    }
