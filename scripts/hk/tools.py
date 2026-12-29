"""Which tracker and docs command to run, decided by the project's folders (Opum 1.0 names).

This is the only place in the engine that knows the 1.0 and pre-1.0 names. The folder wins
over what is installed:

* 1.0 folder (``.opum/tasks``, ``.opum/context``): the 1.0 command.
* both folders: the 1.0 folder wins, but 1.0 writes nothing while the old one is still there.
* only the old folder (``.quest``, ``.lore``): the old command if installed, else the 1.0
  command for reading only (1.0 refuses to write there; ``migrate`` moves the folder).
* neither: there is nothing to run; name the command that starts one.
* the right command is missing: name it and how to add it.
"""
from __future__ import annotations

import os
from typing import Dict, Optional

from .util import have

TOOLS = {
    "tasks": {"folder": os.path.join(".opum", "tasks"), "old_folder": ".quest",
              "command": "opum-tasks", "old_command": "quest", "none": "no tracker"},
    "context": {"folder": os.path.join(".opum", "context"), "old_folder": ".lore",
                "command": "opum-context", "old_command": "lore", "none": "no docs bundle"},
}


def resolve(root: str, kind: str) -> Dict[str, Optional[object]]:
    """``{"layout", "command", "write", "hint"}`` for ``kind`` ("tasks" or "context") in ``root``.

    ``layout`` is "1.0", "old" or "none". ``command`` is None when nothing should be run.
    """
    t = TOOLS[kind]
    new, old = t["command"], t["old_command"]
    add = f"add it with `opum add {kind}`"
    # Moving or starting a project's records is a person's call, never a step to just run.
    ask = "is the user's decision; ask first"
    migrate = f"moving it to 1.0 (`{new} migrate`) {ask}"

    def result(layout, command, write, hint=None):
        return {"layout": layout, "command": command, "write": write, "hint": hint}

    if os.path.isdir(os.path.join(root, t["folder"])):
        if not have(new):
            return result("1.0", None, False, f"{new} is not installed: {add}")
        if os.path.isdir(os.path.join(root, t["old_folder"])):
            return result("1.0", new, False,
                          f"read only: {t['old_folder']}/ is still beside {t['folder']}/, and {new} writes nothing "
                          f"until it is renamed or removed, which {ask}")
        return result("1.0", new, True)
    if os.path.isdir(os.path.join(root, t["old_folder"])):
        if have(old):
            return result("old", old, True)
        if have(new):
            return result("old", new, False,
                          f"read only: {old} is not installed, and {new} does not write to {t['old_folder']}/; "
                          f"{migrate}")
        return result("old", None, False, f"{new} is not installed: {add}. It does not write to {t['old_folder']}/; {migrate}")
    start = f"{t['none']}: starting one (`{new} init`) {ask}"
    return result("none", None, False, start if have(new) else f"{start} ({add})")
