#!/usr/bin/env python3
"""Move Herdr's cmd-* bindings off the Super key on Linux.

On Linux Herdr reads `cmd` as Super, which the window manager (Hyprland/omarchy) owns.
Global bindings move to alt: ctrl would steal keys from the terminal (ctrl-z, ctrl-o).
Bindings scoped to a mod section move to ctrl, the Linux editor convention.

    python3 scripts/linux-rekey.py            # show what would change
    python3 scripts/linux-rekey.py --write    # apply it, keeping keys.json.bak-rekey-<time>

Run it again after a herdr-pkg install or update brings new cmd-* bindings.
"""

import json
import os
import shutil
import sys
import time

GLOBAL = {"cmd-z": "alt-z", "cmd-o": "alt-o", "cmd-shift-u": "alt-u"}
# ctrl-shift-x is the global pane.close.
SCOPED = {"cmd-shift-x": "ctrl-alt-x"}


def remap(keys):
    changes, problems, remapped = [], [], set()
    for section, table in keys.items():
        if not isinstance(table, dict):
            continue
        new = {}
        for key, action in table.items():
            target = key
            if key.startswith("cmd-"):
                target = GLOBAL.get(key) if section == "global" else SCOPED.get(key, "ctrl-" + key[4:])
                if target is None:
                    problems.append(f"{section}: no alt mapping for {key} ({action}); add it to GLOBAL")
                    target = key
                else:
                    remapped.add((section, target))
                    changes.append(f"{section}: {key} -> {target} ({action})")
            if target in new and new[target] != action:
                problems.append(f"{section}: {target} would map to both {new[target]} and {action}")
            new[target] = action
        keys[section] = new
    for section, table in keys.items():
        if section == "global" or not isinstance(table, dict):
            continue
        for key, action in table.items():
            taken = keys.get("global", {}).get(key)
            if (section, key) in remapped and taken and taken != action:
                problems.append(f"{section}: {key} would shadow the global {taken}")
    return changes, problems


def main():
    write = "--write" in sys.argv
    paths = [a for a in sys.argv[1:] if a != "--write"]
    home = os.environ.get("HERDR_APP_HOME", os.path.expanduser("~/.config/herdr-app"))
    path = paths[0] if paths else os.path.join(home, "keys.json")
    with open(path, encoding="utf-8") as f:
        keys = json.load(f)
    changes, problems = remap(keys)
    print("\n".join(changes) or "No cmd-* bindings left.")
    if problems:
        print("\n".join(["Not written:"] + problems), file=sys.stderr)
        return 1
    if write and changes:
        shutil.copy2(path, f"{path}.bak-rekey-{time.strftime('%Y%m%d%H%M%S')}")
        with open(path, "w", encoding="utf-8") as f:
            f.write(json.dumps(keys, indent=2, ensure_ascii=False) + "\n")
        print(f"Written {path}")
    elif changes:
        print("Dry run: add --write to apply.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
