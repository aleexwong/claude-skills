# mac-disk-cleanup

Finds what is filling up a Mac, ranks it, and deletes only what you approve. It is aimed
at developer machines, where most of the space goes to things no cleanup app explains:
old editor extension versions, simulators, worktrees, and package caches.

## What it covers

- **Usually safe:** npm, Playwright, pip and Homebrew caches, superseded editor
  extensions, Xcode build files, and app caches.
- **Check first:** app updates, iOS simulators and runtimes, Docker, AI models, Java and
  MySQL installs, media caches, and duplicate files. Each comes with the check to run.
- **Old code projects:** scan for secrets, push unfinished work to a private repo, back up
  ignored files, and verify the upload before deleting anything.

## Safety

- Nothing is deleted without a yes to that item.
- It looks inside a folder and checks whether it is in use first.
- It never uses `sudo`. When a password is needed, it gives you the command to run.
- It leaves iCloud folders alone, because deletions there sync to your other devices.

Deletions are permanent and don't go through the Trash, so read each list before you approve it.

## The script

`stale_extensions.py` only lists what it finds unless you add `--delete`. From this folder:

```
python3 -I skills/mac-disk-cleanup/scripts/stale_extensions.py ~/.vscode/extensions
```

Requires macOS and Python 3.

## Install

```
/plugin marketplace add aleexwong/claude-skills
/plugin install mac-disk-cleanup@alex-skills
```

Or copy `skills/mac-disk-cleanup/` into your `~/.claude/skills/` directory.
