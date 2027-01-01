"""The public repository runs code from strangers, so CI has rules of its own (ADR 013)."""

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parents[2]
SCRIPT = ROOT / ".github/scripts/known_malware.py"


def report(*ids: str) -> str:
    package = {
        "package": {"ecosystem": "npm", "name": "example"},
        "vulnerabilities": [{"id": ids[0], "aliases": list(ids[1:])}],
    }
    return json.dumps({"results": [{"packages": [package]}]})


def run(tmp_path: Path, content: str) -> subprocess.CompletedProcess[str]:
    path = tmp_path / "osv.json"
    path.write_text(content, encoding="utf-8")
    return subprocess.run(  # noqa: S603
        [sys.executable, "-I", str(SCRIPT), str(path)], capture_output=True, text=True, check=False
    )


def test_a_known_malicious_package_fails(tmp_path: Path) -> None:
    for content in (report("MAL-2026-1"), report("GHSA-x", "MAL-2026-1")):
        result = run(tmp_path, content)
        assert result.returncode == 1
        assert "npm example" in result.stdout


def test_an_ordinary_advisory_or_a_clean_report_passes(tmp_path: Path) -> None:
    for content in (report("GHSA-x"), '{"results": []}', '{"results": null}'):
        assert run(tmp_path, content).returncode == 0


def test_workflows_use_only_github_machines_and_pinned_actions() -> None:
    for path in (ROOT / ".github/workflows").glob("*.yml"):
        text = path.read_text(encoding="utf-8")
        assert set(re.findall(r"runs-on: (.+)", text)) == {"ubuntu-latest"}
        assert "pull_request_target" not in text
        assert "${{ secrets" not in text
        for action in re.findall(r"uses: (\S+)", text):
            assert re.fullmatch(r"[\w./-]+@[0-9a-f]{40}", action), action
