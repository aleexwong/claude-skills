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

## Results from the session it came from

One developer's Mac with a 460 GB disk:

| | Before | After |
|---|---|---|
| Free space | 23 GB | 126 GB |
| Disk used | 95% | 71% |

**About 73 GB of that came from deletions.** The other 30 GB or so was released while the
first scan was running, before anything was deleted, so it isn't counted.

| What was deleted | Free space gained |
|---|---|
| iOS simulators and runtimes | about 18 GB |
| Superseded VS Code and Cursor extension versions | about 13 GB |
| Old git worktrees and leftover downloads | about 12 GB |
| npm cache and Playwright browsers | about 12 GB |
| Old code projects, after moving them to GitHub | about 5 GB |
| Unused apps, app caches and old CLI versions | about 5 GB |
| Data left by an uninstalled editor | about 4 GB |
| Outdated app update downloads | about 4 GB |
| Leftovers from other tools, and one project's packages | about 2 GB |

Rows are rounded changes in free space, so they don't add up exactly. This is one machine,
not a benchmark: what you get back depends on what you have installed.

## What that session improved

Each of these went wrong, or nearly did, and is now a rule or a check in the skill:

- **"Old" can still be in use.** A chat app was running from the version that looked
  outdated, so the skill checks running processes before deleting.
- **Deleted isn't always gone.** Xcode stopped listing two iOS runtimes while 17 GB of
  their files stayed on disk, so the skill measures again afterwards.
- **Some leftover updates are new.** Three of six were newer than the installed app, so the
  skill compares versions first.
- **Name matching reaches too far.** A search for one app's leftovers also matched iCloud
  folders, so the skill reads the matches first and leaves iCloud alone.
- **The in-use check is faster.** Skipping network name lookups cut `lsof` to under a second.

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
