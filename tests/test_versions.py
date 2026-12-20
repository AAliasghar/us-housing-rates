"""The Airflow image must run the library versions the tests run with."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _pins(path: Path) -> dict[str, str]:
    """Return {package: version} for every `name==version` line, ignoring comments."""
    pins = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^\s*([A-Za-z0-9_.\-\[\]]+)==([^\s#]+)", line)
        if match:
            pins[match.group(1).lower()] = match.group(2)
    return pins


def test_image_libraries_match_requirements_dev():
    dev = _pins(ROOT / "requirements-dev.txt")
    for package, version in _pins(ROOT / "orchestration" / "requirements.txt").items():
        assert dev.get(package) == version, f"{package}: image {version}, dev {dev.get(package)}"


def test_image_dbt_matches_requirements_dev():
    dev = _pins(ROOT / "requirements-dev.txt")
    dockerfile = (ROOT / "orchestration" / "Dockerfile").read_text(encoding="utf-8")
    for package in ("dbt-core", "dbt-postgres"):
        assert f"{package}=={dev[package]}" in dockerfile
