"""Generic, dependency-free helpers for the MMD character pipeline."""

from .config import ConfigError, load_project
from .reports import ReportSummary, summarize_report

__all__ = ["ConfigError", "ReportSummary", "load_project", "summarize_report"]
__version__ = "0.2.0"
