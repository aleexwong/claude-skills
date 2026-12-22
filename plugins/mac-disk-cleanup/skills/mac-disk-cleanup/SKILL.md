---
name: mac-disk-cleanup
description: Find what is using disk space on a Mac and safely delete it, including caches, old app and extension versions, simulators, git worktrees, unused apps and old code projects. Use when the user says their disk is full, asks what is taking up space, asks what they can delete, or wants to free up storage on macOS. Not for Linux or Windows, or for organizing files without freeing space.
metadata:
  author: aleexwong
  version: "0.1.0"
---

# Mac disk cleanup

Measure first, show a ranked list, delete only what the user approves, and check each result.

## Rules

- **Nothing is deleted without a yes to that item.** A question about an item ("what is this?") is not a yes. Approval for one item doesn't cover the next.
- **Look inside before deleting.** If it holds something the user wasn't told about (projects, recordings, chats, databases), say so and ask.
- **Check it isn't in use** with `lsof -nP` (much faster than plain `lsof`) and `pgrep -f`. Never quit the user's apps; ask them to. A newer version folder existing doesn't mean the app is running from it.
- **Delete by literal absolute path.** Never `rm -rf` a path built from a variable. Never touch `~/Library/Mobile Documents` (iCloud), because deletions sync to other devices. When matching by app name, list the matches and read them before deleting.
- **Don't suppress errors on a delete.** Afterwards, confirm the path is gone and rerun `df`.
- **No sudo.** For root-owned items, including App Store apps, give the user the exact command to run in Terminal.
- **Report honestly.** Credit only the space your deletions freed. macOS can release space by itself during a scan.

## 1. Measure

Run these in parallel, at most about 4 `du` processes at once:

```bash
df -h /System/Volumes/Data          # the real number; "/" is only the system volume
du -xhd1 ~ 2>/dev/null | sort -rh | head -25
du -xhd1 ~/Library 2>/dev/null | sort -rh | head -12
du -xhd1 ~/Library/"Application Support" 2>/dev/null | sort -rh | head -12
du -xhd1 ~/Library/Caches 2>/dev/null | sort -rh | head -15
du -xhd1 /Applications /Library /opt /private/var 2>/dev/null | sort -rh | head -25
tmutil listlocalsnapshots /System/Volumes/Data
```

If the total is far below what `df` reports, say how much is unexplained. Usual reasons: folders blocked by macOS privacy protection (Trash, Mail, Messages, Photos), snapshots, and system assets. Suggest checking the Trash in Finder.

Then give one table sorted by size, and ask which tools and apps the user actually uses. That answer decides most of the rest.

## 2. What to delete

### Usually safe: recreated when needed

| What | Where | Notes |
|---|---|---|
| npm cache | `~/.npm/_cacache`, `~/.npm/_npx` | Root-owned files from an old `sudo npm` may be left behind |
| Playwright browsers | `~/Library/Caches/ms-playwright` | Tests fail until `npx playwright install` is rerun in each project |
| Old editor extension versions | `~/.vscode/extensions`, `~/.cursor/extensions` | Often the biggest surprise. Have the user quit the editor first, since `lsof` misses extensions already loaded into memory. Then use the script below |
| Saved extension installers | `~/Library/Application Support/Code/CachedExtensionVSIXs` | Installed extensions are unaffected |
| Xcode build files | `~/Library/Developer/Xcode/DerivedData`, `*DeviceSupport` | Rebuilt on demand |
| Browser and chat app caches | `~/Library/Caches/<app>`, or `Cache` in the app's Application Support folder | App must be quit. Delete only the cache, never the profile |
| pip and Homebrew caches | `pip cache purge`, `brew cleanup` | Preview with `brew cleanup -n` |
| pnpm store | `pnpm store prune` | Prefer this to deleting the store |

```bash
python3 -I <skill-dir>/scripts/stale_extensions.py ~/.vscode/extensions            # list
python3 -I <skill-dir>/scripts/stale_extensions.py ~/.vscode/extensions --delete   # after approval
```

### Check first

| What | Check before deleting |
|---|---|
| **App update leftovers** (`~/Library/Caches/*.ShipIt`, `*-updater`, Sparkle folders) | Compare the version inside with the installed app's `CFBundleShortVersionString`. Same or older: delete. Newer: it's a pending update, so keep it and have the user restart the app |
| **Old CLI versions** (such as `~/.local/share/claude/versions`) | Keep the symlink's target and anything running |
| **iOS simulators** | List size, last boot and installed apps from `xcrun simctl list devices -j`. Deleting removes app data. `xcrun simctl delete unavailable` clears those whose iOS version is gone |
| **iOS runtimes** | `xcrun simctl runtime list`, then `xcrun simctl runtime delete <id>`. Afterwards check `/System/Volumes/Data/System/Library/AssetsV2/com_apple_MobileAsset_iOSSimulatorRuntime`: Xcode can stop listing a runtime while its files remain. That folder is protected, so suggest a restart and measure again |
| **Data from uninstalled apps** | Confirm the app is missing by bundle ID, not just by name. macOS may protect a few tiny files in `~/Library/Containers` |
| **Docker** | Volumes can hold databases |
| **Java, MySQL and other system-wide installs** (`/Library/Java`, `/usr/local/mysql*`) | See what `JAVA_HOME` points to. Have the user list the database data folder with `sudo ls` before giving them a delete command |
| **AI models** (`~/.cache/huggingface`, browser on-device models) | Check modified dates and which projects use them |
| **Spotify and other media caches** | May be music saved for offline. Clear it in the app |
| **VM images** (such as the Claude desktop app's) | Re-downloaded if the feature is used again |
| **Zips and duplicate files** | Compare checksums with the extracted folder or other copy, not just names |

### Apps

`mdls -name kMDItemLastUsedDate` is often empty. Estimate instead from the dates of the app's files in Preferences, Caches, HTTPStorages and Containers, and say it's an estimate. Look for user projects in Movies, Music and Documents before removing a creative app. Built-in apps can't be deleted. Before calling a developer tool unused, check whether a tool the user keeps depends on it.

### Git worktrees

For each one from `git worktree list`, check:

```bash
git -C <wt> status --porcelain                      # uncommitted work
git -C <wt> log --oneline HEAD --not --remotes      # unpushed commits
git -C <wt> status --porcelain --ignored | grep '^!!'   # .env files, local databases
lsof -nP -a -d cwd -u "$(id -un)" | grep <wt>           # running processes
```

Back up any `.env` that differs from the main checkout. Remove with `git worktree remove <wt>` without `--force`; the branch stays. Skip any with running processes or unpushed commits, and tell the user.

### Old code projects

Smallest step: delete only `node_modules`, `.next`, `venv` and `dist` in projects with no commits for 6+ months.

To move whole projects to GitHub and then delete them:

1. **Check the remote.** `git fetch`, then look at who owns it, whether it's public (`gh repo view --json visibility`) and when it was last pushed. A recently updated repo is active, so leave it.
2. **Scan for secrets** in history, uncommitted changes and untracked files. Print only the type and filename, never the value. Hold back anything with secrets and ask.
3. **Push unfinished work to a new branch**, never to main. If the repo is public or belongs to someone else, use a new private repo.
4. **Check stashes and other local branches** too. If GitHub rejects a push over a private email or a secret, don't work around it. Save a `git bundle` locally and tell the user.
5. **Back up ignored files that can't be recreated** (`.env`, credentials, databases) to a folder with `chmod 700`, and compare the copies.
6. **Verify**: no unpushed commits, and `git ls-remote` contains the local HEAD. Only then delete, by literal path.

## 3. Finish

Report free space before and after, what was deleted, what was kept and why, and what still needs the user (a password command, an app to quit, a restart). Correct any earlier claim that turned out wrong.
