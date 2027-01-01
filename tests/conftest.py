import shutil
from pathlib import Path

import pytest

from pipelines.paths import Layout
from pipelines.store import Knowledge

REPO = Layout()


@pytest.fixture(scope="session")
def knowledge() -> Knowledge:
    """The real repository, loaded once. Tests must not modify it."""
    return Knowledge(REPO)


@pytest.fixture
def workspace(tmp_path: Path) -> Layout:
    """A copy of the repository data without resources, ready for a first import."""
    shutil.copytree(
        REPO.knowledge, tmp_path / "knowledge", ignore=shutil.ignore_patterns("resources")
    )
    curated = tmp_path / "knowledge" / "relationships" / "resources.yaml"
    curated.unlink()
    shutil.copytree(REPO.snapshot, tmp_path / REPO.snapshot.relative_to(REPO.root))
    return Layout(tmp_path)
