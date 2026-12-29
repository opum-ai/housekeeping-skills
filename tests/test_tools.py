"""Which command hk picks, by the project's folders and what is installed."""
import os

import pytest

from hk import tools
from hk.runtime import _is_dev
from hk.util import protected_path

NAMES = {"tasks": ("opum-tasks", "quest", ".opum/tasks", ".quest"),
         "context": ("opum-context", "lore", ".opum/context", ".lore")}


@pytest.fixture(params=sorted(NAMES))
def kind(request):
    return request.param


def setup(monkeypatch, tmp_path, folders, installed):
    root = tmp_path / "a project"
    root.mkdir()
    for f in folders:
        (root / f).mkdir(parents=True)
    monkeypatch.setattr(tools, "have", lambda t: t in installed)
    return str(root)


def test_the_1_0_folder(monkeypatch, tmp_path, kind):
    new, old, folder, _ = NAMES[kind]
    root = setup(monkeypatch, tmp_path, [folder], {new, old})
    assert tools.resolve(root, kind) == {"layout": "1.0", "command": new, "write": True, "hint": None}


def test_both_folders_read_the_1_0_one_and_write_nothing(monkeypatch, tmp_path, kind):
    new, old, folder, old_folder = NAMES[kind]
    root = setup(monkeypatch, tmp_path, [folder, old_folder], {new, old})
    r = tools.resolve(root, kind)
    assert (r["layout"], r["command"], r["write"]) == ("1.0", new, False)
    assert f"{old_folder}/" in r["hint"]


def test_old_folder_uses_the_old_command(monkeypatch, tmp_path, kind):
    new, old, _, old_folder = NAMES[kind]
    root = setup(monkeypatch, tmp_path, [old_folder], {new, old})
    assert tools.resolve(root, kind) == {"layout": "old", "command": old, "write": True, "hint": None}


def test_old_folder_without_the_old_command_is_read_only(monkeypatch, tmp_path, kind):
    new, _, _, old_folder = NAMES[kind]
    root = setup(monkeypatch, tmp_path, [old_folder], {new})
    r = tools.resolve(root, kind)
    assert (r["command"], r["write"]) == (new, False)
    assert f"{new} migrate" in r["hint"]


def test_no_folder_names_the_command_that_starts_one(monkeypatch, tmp_path, kind):
    new, old, _, _ = NAMES[kind]
    root = setup(monkeypatch, tmp_path, [], {new, old})
    r = tools.resolve(root, kind)
    assert (r["layout"], r["command"]) == ("none", None)
    assert f"{new} init" in r["hint"] and "opum add" not in r["hint"]


@pytest.mark.parametrize("layout", ["1.0", "old", "none"])
def test_a_missing_command_is_named(monkeypatch, tmp_path, kind, layout):
    new, old, folder, old_folder = NAMES[kind]
    folders = {"1.0": [folder], "old": [old_folder], "none": []}[layout]
    # The old command alone must never be run against a 1.0 folder.
    root = setup(monkeypatch, tmp_path, folders, {old} if layout == "1.0" else set())
    r = tools.resolve(root, kind)
    assert r["command"] is None
    assert new in r["hint"] and f"opum add {kind}" in r["hint"]


def test_the_1_0_folder_is_never_removed():
    assert protected_path(os.path.join(".opum", "tasks", "workspace.toml"), [])


def test_the_process_collector_knows_both_names():
    for name in ("opum-tasks", "opum-context", "quest", "lore"):
        assert _is_dev(f"/usr/local/bin/{name} board"), name
