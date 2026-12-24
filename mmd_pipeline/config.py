"""Project profile loading and validation.

The profile describes a character and the tools needed by its adapter. It is
deliberately engine/tool agnostic: executable names and paths are parameters.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping
import json


class ConfigError(ValueError):
    """A project profile is malformed or incomplete."""


@dataclass(frozen=True)
class ProjectProfile:
    path: Path
    project_id: str
    display_name: str
    source_format: str
    adapter: str
    workspace: str | None
    tools: Mapping[str, str]
    stages: tuple[str, ...]
    raw: Mapping[str, Any]


STAGES = (
    "acquire",
    "normalize_pbr",
    "convert_mmd",
    "build_expressions",
    "build_physics",
    "validate_structure",
    "validate_native",
    "promote_release",
)


def _require_text(obj: Mapping[str, Any], key: str, where: str) -> str:
    value = obj.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"{where}.{key} must be a non-empty string")
    return value


def _mapping(obj: Mapping[str, Any], key: str) -> Mapping[str, Any]:
    value = obj.get(key, {})
    if not isinstance(value, Mapping):
        raise ConfigError(f"{key} must be an object")
    return value


def load_project(path: str | Path) -> ProjectProfile:
    """Load a JSON project profile and fail with actionable messages."""
    profile_path = Path(path).expanduser().resolve()
    try:
        raw = json.loads(profile_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ConfigError(f"profile not found: {profile_path}") from exc
    except json.JSONDecodeError as exc:
        raise ConfigError(f"invalid JSON in {profile_path}: {exc}") from exc
    if not isinstance(raw, Mapping):
        raise ConfigError("profile root must be an object")
    if raw.get("schema_version") != "1.0":
        raise ConfigError("schema_version must be '1.0'")

    project = _mapping(raw, "project")
    paths = _mapping(raw, "paths")
    tools_raw = _mapping(paths, "tools")
    tools: dict[str, str] = {}
    for name, executable in tools_raw.items():
        if not isinstance(executable, str) or not executable.strip():
            raise ConfigError(f"paths.tools.{name} must be a non-empty string")
        tools[name] = executable
    for key in ("blender", "mmd", "python"):
        if key not in tools:
            raise ConfigError(f"paths.tools.{key} is required")

    requested = raw.get("stages", list(STAGES))
    if not isinstance(requested, list) or not requested:
        raise ConfigError("stages must be a non-empty list")
    unknown = [stage for stage in requested if stage not in STAGES]
    if unknown:
        raise ConfigError(f"unknown stage(s): {', '.join(unknown)}")
    if list(dict.fromkeys(requested)) != requested:
        raise ConfigError("stages must not contain duplicates")

    adapter = raw.get("adapter", "reference").strip()
    if not adapter:
        raise ConfigError("adapter must name an adapter implementation")
    workspace = paths.get("workspace")
    if workspace is not None and (not isinstance(workspace, str) or not workspace.strip()):
        raise ConfigError("paths.workspace must be a non-empty string when present")

    return ProjectProfile(
        path=profile_path,
        project_id=_require_text(project, "id", "project"),
        display_name=_require_text(project, "display_name", "project"),
        source_format=_require_text(project, "source_format", "project"),
        adapter=adapter,
        workspace=workspace,
        tools=tools,
        stages=tuple(requested),
        raw=raw,
    )


def executable_present(executable: str) -> bool:
    """Check a concrete path or PATH entry; placeholders count as absent."""
    if "<" in executable and ">" in executable:
        return False
    candidate = Path(executable)
    if candidate.is_absolute() or any(sep in executable for sep in ("/", "\\")):
        return candidate.is_file()
    from shutil import which

    return which(executable) is not None
