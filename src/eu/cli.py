from __future__ import annotations

import argparse
from pathlib import Path

from .config import init_project, load_project
from .pipeline import (
    allocate_reviewers,
    allocate_sessions,
    analyze_keywords,
    export_presented,
    extract_text,
    import_reviewers,
    import_submissions,
    migrate_current_layout,
    score_items,
)
from .validation import validate_project


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="eu", description="Event submission analysis and allocation toolkit.")
    sub = parser.add_subparsers(dest="command", required=True)

    init = sub.add_parser("init", help="Create a reusable project directory.")
    init.add_argument("project_dir")
    init.add_argument("--force", action="store_true")
    init.add_argument("--migrate-current-layout", action="store_true")

    validate = sub.add_parser("validate", help="Validate project inputs and artifacts.")
    validate.add_argument("--project", required=True)

    import_parser = sub.add_parser("import", help="Import and normalize source data.")
    import_sub = import_parser.add_subparsers(dest="import_command", required=True)
    for name in ["submissions", "reviewers"]:
        item = import_sub.add_parser(name)
        item.add_argument("--project", required=True)

    extract = sub.add_parser("extract", help="Extract deterministic artifacts.")
    extract_sub = extract.add_subparsers(dest="extract_command", required=True)
    text = extract_sub.add_parser("text")
    text.add_argument("--project", required=True)
    text.add_argument("--force", action="store_true")

    analyze = sub.add_parser("analyze", help="Analyze submission texts.")
    analyze_sub = analyze.add_subparsers(dest="analyze_command", required=True)
    keywords = analyze_sub.add_parser("keywords")
    keywords.add_argument("--project", required=True)
    keywords.add_argument("--count", type=int, default=10)
    keywords.add_argument("--dry-run", action="store_true")
    keywords.add_argument("--force", action="store_true")

    score = sub.add_parser("score", help="Score submissions against configured items.")
    score_sub = score.add_subparsers(dest="score_command", required=True)
    for name in ["categories", "reviewers"]:
        item = score_sub.add_parser(name)
        item.add_argument("--project", required=True)
        item.add_argument("--dry-run", action="store_true")
        item.add_argument("--force", action="store_true")

    allocate = sub.add_parser("allocate", help="Create allocations.")
    allocate_sub = allocate.add_subparsers(dest="allocate_command", required=True)
    for name in ["reviewers", "sessions"]:
        item = allocate_sub.add_parser(name)
        item.add_argument("--project", required=True)

    export = sub.add_parser("export", help="Export operational reports.")
    export.add_argument("--project", required=True)
    export.add_argument("--presented", action="store_true", help="Export presented submissions CSV.")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "init":
        created = init_project(args.project_dir, force=args.force)
        if args.migrate_current_layout:
            migrate_current_layout(Path(args.project_dir).resolve())
        print(f"Project initialized: {Path(args.project_dir).resolve()}")
        print(f"Created or verified {len(created)} paths.")
        return 0

    project = load_project(args.project)

    if args.command == "validate":
        issues = validate_project(project)
        if not issues:
            print("Project is valid.")
            return 0
        print("Project validation found issues:")
        for issue in issues:
            print(f"- {issue}")
        return 1

    if args.command == "import":
        if args.import_command == "submissions":
            print(import_submissions(project))
        elif args.import_command == "reviewers":
            processed, config_output = import_reviewers(project)
            print(processed)
            print(config_output)
        return 0

    if args.command == "extract" and args.extract_command == "text":
        print(f"Extracted {extract_text(project, force=args.force)} text files.")
        return 0

    if args.command == "analyze" and args.analyze_command == "keywords":
        count = analyze_keywords(project, count=args.count, dry_run=args.dry_run, force=args.force)
        print(f"Wrote {count} keyword files.")
        return 0

    if args.command == "score":
        kind = "categories" if args.score_command == "categories" else "reviewers"
        count = score_items(project, kind=kind, dry_run=args.dry_run, force=args.force)
        print(f"Wrote {count} {kind} score files.")
        return 0

    if args.command == "allocate":
        if args.allocate_command == "reviewers":
            print(allocate_reviewers(project))
        elif args.allocate_command == "sessions":
            print(allocate_sessions(project))
        return 0

    if args.command == "export":
        if args.presented:
            print(export_presented(project))
        else:
            print("No export selected. Use --presented.")
        return 0

    parser.error("Unhandled command")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
