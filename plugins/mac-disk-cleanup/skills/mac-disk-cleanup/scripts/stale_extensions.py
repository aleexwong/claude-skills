"""List (default) or delete (--delete) superseded VS Code-style extension folders.

Usage: python3 -I stale_extensions.py ~/.vscode/extensions [--delete]
Only touches folders that extensions.json no longer registers, that have a
registered current version on disk, and that no running process has open.
"""
import json, os, re, shutil, subprocess, sys


def ext_id(folder):
    return re.sub(r"-\d+\.\d+.*", "", folder).lower()


def stale(folders, registered, in_use):
    current = {ext_id(r) for r in registered if r in folders}
    return sorted(f for f in folders
                  if f not in registered and ext_id(f) in current and f not in in_use)


def main():
    base = os.path.realpath(os.path.expanduser(sys.argv[1]))
    with open(os.path.join(base, "extensions.json")) as fh:
        registered = {e.get("relativeLocation") or os.path.basename(e["location"]["path"])
                      for e in json.load(fh)}
    folders = {f for f in os.listdir(base)
               if os.path.isdir(os.path.join(base, f)) and not os.path.islink(os.path.join(base, f))}
    open_files = subprocess.run(["lsof", "-nP", "-u", str(os.getuid())],
                                capture_output=True, text=True, errors="replace").stdout
    if not open_files:
        sys.exit("lsof returned nothing; cannot tell what is in use, stopping")
    in_use = {f for f in folders if os.path.join(base, f) + "/" in open_files}
    found = stale(folders, registered, in_use)
    for f in found:
        if "--delete" in sys.argv[2:]:
            shutil.rmtree(os.path.join(base, f))
            print("deleted", f)
        else:
            print("stale", f)
    print(f"{len(found)} stale, {len(registered)} registered, {len(in_use)} in use")


if __name__ == "__main__":
    # self-check: keeps the current version, in-use copies and unknown folders
    assert stale({"a.b-1.0.0", "a.b-2.0.0", "a.b-1.5.0", "c.d-1.0.0"},
                 {"a.b-2.0.0"}, {"a.b-1.5.0"}) == ["a.b-1.0.0"]
    main()
