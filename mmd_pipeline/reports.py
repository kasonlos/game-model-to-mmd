"""Validation report helpers shared by structural and native-check adapters."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Iterable
import json


@dataclass(frozen=True)
class ReportSummary:
    path: Path
    checks_total: int
    checks_passed: int
    failed: tuple[str, ...]
    nested_all_passed: bool | None
    metric_count: int

    @property
    def all_passed(self) -> bool:
        return self.checks_total > 0 and self.checks_passed == self.checks_total and not self.failed

    @property
    def boolean_fields_total(self) -> int:
        return self.checks_total

    def as_dict(self) -> dict[str, Any]:
        return {
            "path": str(self.path),
            "all_passed": self.all_passed,
            "checks_total": self.checks_total,
            "checks_passed": self.checks_passed,
            "failed": list(self.failed),
            "nested_all_passed": self.nested_all_passed,
            "metric_count": self.metric_count,
        }


def _extract_checks(report: Mapping[str, Any]) -> Mapping[str, Any]:
    checks = report.get("checks")
    if not isinstance(checks, Mapping):
        raise ValueError("report must contain a 'checks' object")
    return checks


def summarize_report(report: Mapping[str, Any], path: Path | str = "<memory>") -> ReportSummary:
    """Require every declared check to be literal true and aggregate explicit failures.

    Optional ``failed`` lists in native-run reports are also consulted; an empty
    list is required when the key is present. Numeric counts in arbitrary custom
    reports are exposed as ``metric_count`` but do not replace boolean checks.
    """
    checks = _extract_checks(report)
    failed: list[str] = []
    counted = 0
    for name, value in checks.items():
        if not isinstance(name, str):
            raise ValueError("check names must be strings")
        if isinstance(value, bool):
            counted += 1
            if value is not True:
                failed.append(name)
    if counted == 0:
        raise ValueError("report has no boolean checks")
    nested = report.get("all_checks_passed")
    if nested is not None and nested is not True:
        failed.append("all_checks_passed")
    for key in ("failed", "failures"):
        extra = report.get(key)
        if isinstance(extra, list) and extra:
            failed.extend(f"{key}[{i}]={item}" for i, item in enumerate(extra))
    for key in ("rc", "returncode"):
        extra = report.get(key)
        if isinstance(extra, int) and extra != 0:
            failed.append(f"{key}={extra}")
    for key in ("missing", "missing_frames"):
        extra = report.get(key)
        if isinstance(extra, int) and extra != 0:
            failed.append(f"{key}={extra}")
    metric_count = sum(
        1
        for key, value in report.items()
        if key != "checks" and isinstance(value, (int, float)) and not isinstance(value, bool)
    )
    return ReportSummary(
        path=Path(path),
        checks_total=counted,
        checks_passed=counted - sum(1 for name in failed if name in checks),
        failed=tuple(dict.fromkeys(failed)),
        nested_all_passed=nested if isinstance(nested, bool) else None,
        metric_count=metric_count,
    )


def load_report(path: str | Path) -> tuple[Mapping[str, Any], ReportSummary]:
    report_path = Path(path).expanduser().resolve()
    report = json.loads(report_path.read_text(encoding="utf-8"))
    if not isinstance(report, Mapping):
        raise ValueError("report root must be an object")
    return report, summarize_report(report, report_path)
