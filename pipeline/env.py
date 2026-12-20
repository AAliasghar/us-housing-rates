"""Read settings from a .env file: one KEY=value per line, kept out of Git."""

from pathlib import Path


def read_env_file(path: Path) -> dict[str, str]:
    """Return the settings in a .env file as a dict.

        FRED_API_KEY=abc123     ->  {"FRED_API_KEY": "abc123"}

    Blank lines and lines starting with # are skipped. Spaces around the key and the value
    are removed, so "FRED_API_KEY = abc123 " gives the same result.
    """
    settings = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, value = line.split("=", 1)
        settings[key.strip()] = value.strip()
    return settings
