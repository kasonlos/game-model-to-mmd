"""Small standard-library CLI: validate profiles, inspect evidence, view stages."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from . import __version__
from .config import STAGES, ConfigError, executable_present, load_project
from .reports import ReportSummary, summarize_report


def _print_error(message: str) -> None:
    print(f"error: {message}", file=sys.stderr)


def cmd_validate_config(args: argparse.Namespace) -> int:
    try:
        profile = load_project(args.profile)
    except ConfigError as exc:
        _print_error(str(exc))
        return 2
    if args.json:
        print(json.dumps({"valid": True, "project": profile.project_id, "adapter": profile.adapter, "stages": list(profile.stages)}, ensure_ascii=False))
    else:
        print(f"OK project={profile.project_id} adapter={profile.adapter} source={profile.source_format} stages={len(profile.stages)}")
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    try:
        profile = load_project(args.profile)
    except ConfigError as exc:
        _print_error(str(exc))
        return 2
    rows = [{"tool": name, "executable": exe, "present": executable_present(exe)} for name, exe in profile.tools.items()]
    problems = [row["tool"] for row in rows if not row["present"]]
    if profile.workspace:
        rows.append({"tool": "workspace", "executable": profile.workspace, "present": Path(profile.workspace).is_dir()})
        if not rows[-1]["present"]:
            problems.append("workspace")
    if args.json:
        print(json.dumps({"project": profile.project_id, "adapter": profile.adapter, "tools": rows, "problems": problems}, ensure_ascii=False))
    else:
        for row in rows:
            print(f"{'OK' if row['present'] else 'MISSING':7} {row['tool']:12} {row['executable']}")
        print(f"adapter={profile.adapter} present={sum(r['present'] for r in rows)}/{len(rows)}")
    return 0 if not problems else 1


def cmd_plan(args: argparse.Namespace) -> int:
    try:
        profile = load_project(args.profile)
    except ConfigError as exc:
        _print_error(str(exc))
        return 2
    ordered = [stage for stage in STAGES if stage in profile.stages]
    data = {"project": profile.project_id, "adapter": profile.adapter, "stages": ordered}
    if args.json:
        print(json.dumps(data, ensure_ascii=False))
    else:
        print(f"{profile.display_name} [{profile.project_id}] adapter={profile.adapter} source={profile.source_format}")
        for i, stage in enumerate(ordered, 1):
            print(f"{i:2}. {stage}")
    return 0


def cmd_inspect_report(args: argparse.Namespace) -> int:
    try:
        data = json.loads(Path(args.report).read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("report root must be an object")
        summary: ReportSummary = summarize_report(data, args.report)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        _print_error(str(exc))
        return 2
    if args.json:
        print(json.dumps(summary.as_dict(), ensure_ascii=False))
    else:
        print(f"{'PASS' if summary.all_passed else 'FAIL'} {summary.path.name}: {summary.checks_passed}/{summary.checks_total} boolean checks passed")
        for name in summary.failed:
            print(f"  FAILED {name}")
    return 0 if summary.all_passed else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="mmd-pipeline", description="Generic rigged-character → MMD pipeline metadata and validation helpers")
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("validate-config", help="validate a project profile")
    p.add_argument("profile"); p.add_argument("--json", action="store_true"); p.set_defaults(func=cmd_validate_config)
    p = sub.add_parser("doctor", help="check configured tool paths")
    p.add_argument("profile"); p.add_argument("--json", action="store_true"); p.set_defaults(func=cmd_doctor)
    p = sub.add_parser("plan", help="print ordered pipeline stages")
    p.add_argument("profile"); p.add_argument("--json", action="store_true"); p.set_defaults(func=cmd_plan)
    p = sub.add_parser("inspect-report", help="summarize and gate a JSON verification report")
    p.add_argument("report"); p.add_argument("--json", action="store_true"); p.set_defaults(func=cmd_inspect_report)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
