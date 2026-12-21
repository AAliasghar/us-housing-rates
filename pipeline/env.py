"""Read settings from a .env file: one KEY=value per line, kept out of Git."""

from pathlib import Path


def read_env_file(path: Path) -> dict[str, str]:
    """Return the KEY=value settings of a .env file as a dict.

    Blank lines and lines starting with # are skipped, and spaces around keys and values
    are stripped: "FRED_API_KEY = abc123 " gives {"FRED_API_KEY": "abc123"}.
    """
    settings = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, value = line.split("=", 1)
        settings[key.strip()] = value.strip()
    return settings
