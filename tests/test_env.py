"""Tests for read_env_file. Each test writes a small .env file into a temporary folder."""

from pipeline.env import read_env_file


def test_one_setting_becomes_one_dict_entry(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("FRED_API_KEY=abc123\n")

    assert read_env_file(env_file) == {"FRED_API_KEY": "abc123"}


def test_several_settings_are_all_read(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("FRED_API_KEY=abc123\nPGPORT=5433\n")

    assert read_env_file(env_file) == {"FRED_API_KEY": "abc123", "PGPORT": "5433"}


def test_blank_lines_and_comments_are_skipped(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("# my secrets\n\nFRED_API_KEY=abc123\n\n")

    assert read_env_file(env_file) == {"FRED_API_KEY": "abc123"}


def test_spaces_around_key_and_value_are_removed(tmp_path):
    # Real case: echo "FRED_API_KEY=... " left a space at the end, and FRED would refuse the key.
    env_file = tmp_path / ".env"
    env_file.write_text("FRED_API_KEY = abc123 \n")

    assert read_env_file(env_file) == {"FRED_API_KEY": "abc123"}
