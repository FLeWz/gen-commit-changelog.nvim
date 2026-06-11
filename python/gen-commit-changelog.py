#!/usr/bin/env python3

import re
from pathlib import Path
from glob import glob
import subprocess
from collections import defaultdict
import sys

RECIPES = [
    {
        "name": "u-boot",
        "recipe_path": "recipes-bsp/u-boot-mchp/u-boot-mchp.bbappend",
        "upstream_repo": "../build/tmp-glibc/work/hpc-oe-linux/u-boot-mchp/*/build/skylabs_hpc_defconfig/source"
    },
    {
        "name": "linux",
        "recipe_path": "recipes-kernel/linux/mpfs-linux.bbappend",
        "upstream_repo": "../build/tmp-glibc/work/hpc-oe-linux/mpfs-linux/*/linux-hpc-standard-build/source"
    }
]

def run(cmd, cwd=None):
    res = subprocess.run(
        cmd,
        cwd=cwd,
        shell=True,
        text=True,
        capture_output=True
    )

    if res.returncode != 0:
        raise RuntimeError(res.stderr)

    return res.stdout.strip()

def expand_recipes(recipes):
    expanded = []

    for r in recipes:
        matches = glob(str(Path(r["upstream_repo"]).resolve()))

        for m in matches:
            expanded.append({
                "name": r["name"],
                "recipe_path": r["recipe_path"],
                "upstream_repo": m,
            })

    return expanded

def get_file_history(recipe_path):
    raw = run(
        f'git log --reverse -p --pretty=format:"@@@%H" -- {recipe_path}'
    )

    chunks = raw.split("\n@@@")

    history = []

    for c in chunks:
        if not c.strip():
            continue

        lines = c.splitlines()
        commit = lines[0].replace("@@@", "").strip()
        content = run(f"git show {commit}:{recipe_path}")
        history.append((commit, content))

    return history

def extract_srcrevs(content):
    matches = re.findall(
        r'(SRCREV(?::[A-Za-z0-9_\-${}]+)?)\s*=\s*"([0-9a-fA-F]+)"',
        content,
    )

    return dict(matches)

def build_srcrev_timeline(history):
    timeline = defaultdict(list)

    for commit, content in history:
        srcrevs = extract_srcrevs(content)

        for k, v in srcrevs.items():
            timeline[k].append((commit, v))

    return timeline

def find_previous_value(timeline, key, current_value):
    entries = timeline.get(key, [])

    for commit, value in reversed(entries):
        if value != current_value:
            return value, commit

    return None, None

def get_upstream_remote(repo_path):
    try:
        upstream = run(
            f"git -C {repo_path} rev-parse "
            "--abbrev-ref --symbolic-full-name @{u}"
        )
        return upstream.split("/")[0]
    except Exception as e:
        raise RuntimeError(
            f"Unable to determine upstream remote for repository "
            f"{repo_path}: {e}"
        )

def get_commit_log(repo_path, old_rev, new_rev):
    if not old_rev or not new_rev or old_rev == new_rev:
        return []

    remote = get_upstream_remote(repo_path)

    run(f"git -C {repo_path} fetch --quiet {remote}")
    #run(f"git -C {repo_path} fetch --quiet {remote} {old_rev} {new_rev}")

    log = run(
        f'git -C {repo_path} log --pretty=format:"%s (%h)" {old_rev}..{new_rev}'
    )

    if not log:
        return []

    lines = log.splitlines()
    formatted = []
    inside_merge = False

    for line in lines:
        is_merge = line.startswith("Merge branch")

        if is_merge:
            inside_merge = True
            formatted.append(f"- {line}")
            continue

        if inside_merge:
            formatted.append(f"  - {line}")
        else:
            formatted.append(f"- {line}")

    return formatted

def build_tag(changes):
    out = []

    for c in changes:
        out.append(c["name"])
        out.append("-" * len(c["name"]) * 2)
        out.append(f"old: {c['old']}")
        out.append(f"new: {c['new']}")
        out.append("")

        out.append("Changes:")
        out.extend(c["commits"] or ["- No upstream changes found"])
        out.append("\n")

    return "\n".join(out)

def generate_from_current_srcrevs():
    all_changes = []
    recipes = expand_recipes(RECIPES)

    for r in recipes:
        path = r["recipe_path"]

        history = get_file_history(path)
        timeline = build_srcrev_timeline(history)

        current_content = Path(path).read_text()
        current_srcrevs = extract_srcrevs(current_content)

        for key, current in current_srcrevs.items():
            previous, _ = find_previous_value(
                timeline,
                key,
                current
            )

            if not previous:
                continue

            commits = get_commit_log(
                r["upstream_repo"],
                previous,
                current
            )

            all_changes.append({
                "name": r["name"],
                "key": key,
                "old": previous,
                "new": current,
                "commits": commits,
            })

        if not all_changes:
            print("No SRCREV changes detected.")

    return build_tag(all_changes)


def generate_from_commit_range(old_rev, new_rev):
    repo_path = str(Path.cwd().resolve())
    commits = get_commit_log(repo_path, old_rev, new_rev)

    msg = []
    msg.append("Changelog")
    msg.append(f"Range: {old_rev}..{new_rev}")
    msg.append("")
    msg.append("Changes:")
    msg.extend(commits or ["- No changes found"])

    return "\n".join(msg)

def main():
    print("Usage:")
    print("For yocto hpc-bsp:")
    print("  gen-commit-changelog.py")
    print("For in project use:")
    print("  gen-commit-changelog.py <old_hash> <new_hash>")
    print("  gen-commit-changelog.py --tags <old_tag> <new_tag>")
    print("\n")

    args = sys.argv[1:]
    msg = ""

    if len(args) == 0:
        msg = generate_from_current_srcrevs()
    elif len(args) == 2:
        old_rev = args[0]
        new_rev = args[1]
        msg = generate_from_commit_range(old_rev, new_rev)
    elif len(args) == 3 and args[0] == "--tags":
        old_tag = args[1]
        new_tag = args[2]
        old_rev = run(f"git rev-list -n 1 {old_tag}")
        new_rev = run(f"git rev-list -n 1 {new_tag}")
        msg = generate_from_commit_range(old_rev, new_rev)

    print("Generated changelog message:")
    print("-----------------------------------")
    print(msg)
    print("-----------------------------------")

if __name__ == "__main__":
    main()
