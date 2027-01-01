"""Repository locations used by the pipelines."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Layout:
    """Every path a pipeline touches, relative to one root so tests can use a temp dir."""

    root: Path = REPO_ROOT

    @property
    def knowledge(self) -> Path:
        return self.root / "knowledge"

    @property
    def schemas(self) -> Path:
        return self.root / "schemas"

    @property
    def reports(self) -> Path:
        return self.root / "reports"

    @property
    def snapshot(self) -> Path:
        return self.root / "third_party" / "offensive-ai-compilation"

    @property
    def manifest(self) -> Path:
        return self.reports / "migration-manifest.json"

    @property
    def exports(self) -> Path:
        return self.root / "apps" / "web" / "public" / "exports" / "v1"
