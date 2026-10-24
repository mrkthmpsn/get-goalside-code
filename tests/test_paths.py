"""data_dir's resolution order and path handling."""

import goalside
from goalside.paths import DATA_DIR_ENV, data_dir


def test_argument_takes_precedence(tmp_path, monkeypatch):
    monkeypatch.setenv(DATA_DIR_ENV, str(tmp_path / "from-env"))
    assert data_dir(tmp_path / "from-arg") == tmp_path / "from-arg"


def test_environment_variable_used_without_argument(tmp_path, monkeypatch):
    monkeypatch.setenv(DATA_DIR_ENV, str(tmp_path / "from-env"))
    assert data_dir() == tmp_path / "from-env"


def test_defaults_to_data_under_working_directory(tmp_path, monkeypatch):
    monkeypatch.delenv(DATA_DIR_ENV, raising=False)
    monkeypatch.chdir(tmp_path)
    assert data_dir() == tmp_path.resolve() / "data"


def test_empty_environment_variable_treated_as_unset(tmp_path, monkeypatch):
    monkeypatch.setenv(DATA_DIR_ENV, "")
    monkeypatch.chdir(tmp_path)
    assert data_dir() == tmp_path.resolve() / "data"


def test_relative_argument_resolves_against_working_directory_at_call(
    tmp_path, monkeypatch
):
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    monkeypatch.chdir(tmp_path / "a")
    first = data_dir("rel")
    monkeypatch.chdir(tmp_path / "b")
    second = data_dir("rel")
    assert first == tmp_path.resolve() / "a" / "rel"
    assert second == tmp_path.resolve() / "b" / "rel"


def test_relative_environment_variable_resolves_at_call(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv(DATA_DIR_ENV, "first")
    first = data_dir()
    monkeypatch.setenv(DATA_DIR_ENV, "second")
    second = data_dir()
    assert first == tmp_path.resolve() / "first"
    assert second == tmp_path.resolve() / "second"


def test_directory_not_created(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv(DATA_DIR_ENV, raising=False)
    data_dir()
    data_dir("explicit")
    assert not (tmp_path / "data").exists()
    assert not (tmp_path / "explicit").exists()


def test_reexported_from_package():
    assert goalside.data_dir is data_dir
