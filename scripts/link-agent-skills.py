#!/usr/bin/env python3
"""Link the skills Claude Code loads into ~/.agents/skills, for the other agents.

Codex, pi and agy read user skills from ~/.agents/skills; Claude Code reads
~/.claude/skills and its plugins. sync-pull.sh runs this after each pull so the
other agents see the same skills: one symlink ~/.agents/skills/<name> per skill
under ~/.claude/skills and per skill of an enabled, installed plugin, where
<name> is the skill's frontmatter name.

Rules, so nothing another tool put there is lost:
- only symlinks that point into the claude dir are ours; anything else in
  ~/.agents/skills (Orca's skills, a real directory) is never touched, and a
  skill whose name it already takes is skipped;
- our links that no longer match a wanted skill are removed, so a plugin update
  (a new version directory) or a disabled plugin is followed on the next run;
- on a name clash ~/.claude/skills wins over a plugin, and an earlier plugin in
  enabledPlugins over a later one;
- plugins in CLAUDE_ONLY are not linked;
- of claude.ai's synced skills (skills/synced), only those in SYNCED_PORTABLE
  are linked, from the bucket whose last sync round finished most recently;
  they rank after ~/.claude/skills and before plugins.
agy reads ~/.agents/skills only when its ~/.gemini/config/skills.json lists it
by absolute path, so that entry is added when agy's config directory exists;
the file's other entries are kept.
The dotclaude agy plugin (agy-plugin/, the hooks agy shares with Claude Code) is
linked as <agy_config_dir>/plugins/dotclaude, which agy discovers on its own;
anything else already at that path is reported and left alone.
Some upstreams ship one version of a skill per agent. When an enabled plugin
comes from a git-subdir source under claude-code/ (foxn2000/grove-deep-research
installs claude-code/grove-insight), the repository is checked out at the
plugin's installed commit into the cache dir, and its codex/ and antigravity/
siblings are that skill's versions for Codex and agy. Such a skill leaves the
shared ~/.agents/skills, since Codex and agy read it too and Codex keeps both
copies of a name; it is linked per tool instead: <codex_dir>/skills gets the
codex/ version, <agy_config_dir>/skills the antigravity/ version, and
<pi_agent_dir>/skills the Claude Code one, each only when that directory's tool
is installed (its parent exists) and with the Claude Code version wherever the
upstream has no version for the tool. In those per-tool dirs only links into the
plugin cache or the cache dir are ours, so a link someone made there into
~/.claude/skills stays. A checkout is made once per commit, so a
plugin update is followed on the next run; one no link uses any more is removed
seven days later, so a long research run started from it can finish. When the
checkout fails (offline, no git), the skill stays in ~/.agents/skills as before
and the next run tries again.
Usage: link-agent-skills.py [claude_dir] [agents_skills_dir] [agy_config_dir]
                            [codex_dir] [pi_agent_dir] [cache_dir]
       (defaults: $CLAUDE_SYNC_DIR or ~/.claude, ~/.agents/skills, ~/.gemini/config,
        $CODEX_HOME or ~/.codex, ~/.pi/agent, ~/.cache/dotclaude/agent-skills)
Exit status is always 0; problems are reported on stderr.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

# pstack's 59 skills are manual-only and lean on Claude Code's own tools and its
# poteto-mode routing; elsewhere they would only add descriptions to every session.
CLAUDE_ONLY = {"pstack@pstack-mirror"}

# claude.ai syncs its skills into skills/synced/<bucket>/<skill>, one bucket per
# signed-in account. Only these work without Claude's own tools and connectors
# (artifacts, Claude in Chrome, computer use, Claude memory, claude.ai docs).
SYNCED_PORTABLE = ("pdf", "docx", "xlsx", "pptx", "skill-creator")

# Upstream folder holding each tool's version of a skill whose Claude Code
# version sits under claude-code/ (the layout of foxn2000/grove-deep-research).
TOOL_FOLDERS = {"codex": "codex", "agy": "antigravity"}
CLAUDE_FOLDER = "claude-code"
ORPHAN_DAYS = 7
GIT_TIMEOUT = 120


def synced_skills(own):
    """The portable skills of the most recently completed claude.ai sync bucket."""
    root = os.path.join(own, "synced")
    try:
        buckets = [os.path.join(root, b) for b in os.listdir(root) if not b.startswith(".")]
    except OSError:
        return []
    done = [b for b in buckets if os.path.isfile(os.path.join(b, ".last-complete-round"))]
    if not done:
        return []
    latest = max(done, key=lambda b: os.path.getmtime(os.path.join(b, ".last-complete-round")))
    return [os.path.join(latest, n) for n in SYNCED_PORTABLE
            if os.path.isfile(os.path.join(latest, n, "SKILL.md"))]


def log(msg):
    print(f"[claude-sync] {msg}", file=sys.stderr)


def skill_name(skill_dir):
    """The frontmatter name of skill_dir/SKILL.md, or the directory name."""
    try:
        with open(os.path.join(skill_dir, "SKILL.md")) as f:
            lines = f.read().splitlines()
    except OSError:
        return None
    if lines and lines[0].strip() == "---":
        for line in lines[1:]:
            if line.strip() == "---":
                break
            if line.startswith("name:"):
                name = line[5:].strip().strip("'\"")
                if name:
                    return name
    return os.path.basename(os.path.realpath(skill_dir))


def scan(path):
    """Skill directories at path: path itself if it holds SKILL.md, else its children that do."""
    if os.path.isfile(os.path.join(path, "SKILL.md")):
        return [path]
    try:
        names = sorted(os.listdir(path))
    except OSError:
        return []
    return [os.path.join(path, n) for n in names if os.path.isfile(os.path.join(path, n, "SKILL.md"))]


def plugin_skills(root):
    """The skill directories Claude Code loads from a plugin installed at root."""
    try:
        with open(os.path.join(root, ".claude-plugin", "plugin.json")) as f:
            extra = json.load(f).get("skills", [])
    except (OSError, ValueError):
        extra = []
    if isinstance(extra, str):
        extra = [extra]
    default = os.path.join(root, "skills")
    if not os.path.isdir(default) and not extra:
        return scan(root)
    dirs = scan(default) if os.path.isdir(default) else []
    for rel in extra:
        dirs += scan(os.path.normpath(os.path.join(root, rel)))
    return dirs


def wanted_skills(claude_dir, agents_dir, plugins=None):
    """(name, skill_dir) pairs in priority order; plugins gets (plugin, install record)."""
    plugins = [] if plugins is None else plugins
    found = []
    own = os.path.join(claude_dir, "skills")
    for entry in sorted(os.listdir(own)) if os.path.isdir(own) else []:
        path = os.path.join(own, entry)
        real = os.path.realpath(path)
        # skip claude.ai's synced bundle, dangling links, and links back into agents_dir
        if entry in ("synced", ".trash") or not os.path.isdir(real) or \
                real.startswith(os.path.realpath(agents_dir) + os.sep):
            continue
        if os.path.isfile(os.path.join(path, "SKILL.md")):
            found.append(path)
    found += synced_skills(own)
    try:
        with open(os.path.join(claude_dir, "settings.json")) as f:
            enabled = [p for p, on in json.load(f).get("enabledPlugins", {}).items() if on is True]
        with open(os.path.join(claude_dir, "plugins", "installed_plugins.json")) as f:
            installed = json.load(f).get("plugins", {})
    except (OSError, ValueError):
        enabled, installed = [], {}
    for plugin in enabled:
        records = installed.get(plugin) or []
        root = records[0].get("installPath") if records else None
        if plugin in CLAUDE_ONLY or not root or not os.path.isdir(root):
            continue
        found += plugin_skills(root)
        plugins.append((plugin, records[0]))
    pairs, names = [], {}
    for path in dict.fromkeys(found):
        name = skill_name(path)
        if not name or "/" in name:
            continue
        if name in names:
            log(f"agent skills: {path} left out, {names[name]} already has the name {name}")
            continue
        names[name] = path
        pairs.append((name, path))
    return pairs


def ours(link, *roots):
    """A symlink this script made: one that points into one of roots (the claude dir, the cache)."""
    if not os.path.islink(link):
        return False
    target = os.readlink(link)
    return any(target.startswith(d.rstrip(os.sep) + os.sep)
               for r in roots for d in (r, os.path.realpath(r)))


def plugin_source(claude_dir, plugin):
    """The marketplace's source entry for plugin (name@marketplace), or None."""
    name, _, market = plugin.partition("@")
    try:
        with open(os.path.join(claude_dir, "plugins", "known_marketplaces.json")) as f:
            entry = json.load(f).get(market) or {}
    except (OSError, ValueError):
        return None
    try:
        with open(os.path.join(entry.get("installLocation") or "", ".claude-plugin",
                               "marketplace.json")) as f:
            listed = json.load(f).get("plugins", [])
    except (OSError, ValueError):
        listed = (entry.get("source") or {}).get("plugins") or []
    for p in listed:
        if isinstance(p, dict) and p.get("name") == name and isinstance(p.get("source"), dict):
            return p["source"]
    return None


def git(*args):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    subprocess.run(["git", *args], check=True, timeout=GIT_TIMEOUT, env=env,
                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def checkout(cache_dir, url, sha):
    """A tree of url at commit sha under cache_dir, cloned on first use; None if that fails."""
    base = os.path.basename(url.rstrip("/"))
    base = base[:-4] if base.endswith(".git") else base
    dest = os.path.join(cache_dir, f"{base or 'repo'}-{sha[:12]}")
    if os.path.isdir(dest):
        return dest
    os.makedirs(cache_dir, exist_ok=True)
    tmp = tempfile.mkdtemp(dir=cache_dir, prefix=".clone-")
    try:
        git("clone", "--quiet", "--no-checkout", "--filter=blob:none", url, tmp)
        git("-C", tmp, "checkout", "--quiet", sha)
        shutil.rmtree(os.path.join(tmp, ".git"))
        os.chmod(tmp, 0o755)
        os.rename(tmp, dest)
    except (OSError, subprocess.SubprocessError) as e:
        shutil.rmtree(tmp, ignore_errors=True)
        if os.path.isdir(dest):  # another session finished the same checkout first
            return dest
        detail = getattr(e, "stderr", None)
        detail = detail.decode(errors="replace").strip().splitlines()[-1:] if detail else [str(e)]
        log(f"agent skills: could not check out {url} at {sha[:12]} ({' '.join(detail)}); "
            f"its skills stay in the shared dir")
        return None
    log(f"agent skills: checked out {url} at {sha[:12]} into {dest}")
    return dest


def tool_versions(claude_dir, cache_dir, plugins):
    """{claude skill dir: {tool: that tool's version}} for plugins whose upstream ships them."""
    versions, used = {}, set()
    for plugin, record in plugins:
        source = plugin_source(claude_dir, plugin)
        sha = record.get("gitCommitSha")
        if not source or source.get("source") != "git-subdir" or not source.get("url") \
                or not isinstance(sha, str) or not sha:
            continue
        sub = os.path.normpath(source.get("path") or "").split(os.sep)
        if len(sub) < 2 or sub[0] != CLAUDE_FOLDER or ".." in sub:
            continue
        tree = checkout(cache_dir, source["url"], sha)
        if not tree:
            continue
        used.add(tree)
        root = record["installPath"]
        for skill in plugin_skills(root):
            rel = os.path.relpath(skill, root)
            found = {}
            for tool, folder in TOOL_FOLDERS.items():
                candidate = os.path.normpath(os.path.join(tree, folder, *sub[1:], rel))
                if os.path.isfile(os.path.join(candidate, "SKILL.md")):
                    found[tool] = candidate
            if found:
                versions[skill] = found
    return versions, used


def prune_cache(cache_dir, used):
    """Mark checkouts no link uses; remove those marked ORPHAN_DAYS ago and stale clones."""
    try:
        entries = os.listdir(cache_dir)
    except OSError:
        return
    now = time.time()
    for entry in entries:
        path = os.path.join(cache_dir, entry)
        if os.path.islink(path) or not os.path.isdir(path):
            continue
        if entry.startswith(".clone-"):
            if now - os.path.getmtime(path) > 3600:
                shutil.rmtree(path, ignore_errors=True)
            continue
        marker = os.path.join(path, ".orphaned_at")
        if path in used:
            if os.path.exists(marker):
                os.unlink(marker)
        elif not os.path.exists(marker):
            open(marker, "w").close()
        elif now - os.path.getmtime(marker) > ORPHAN_DAYS * 86400:
            shutil.rmtree(path, ignore_errors=True)
            log(f"agent skills: removed unused checkout {path}")


def sync_links(target_dir, wanted, roots):
    """Make target_dir hold a link per wanted name; touch only links into roots."""
    added, removed = [], []
    for entry in sorted(os.listdir(target_dir)):
        link = os.path.join(target_dir, entry)
        if ours(link, *roots) and wanted.get(entry) != os.readlink(link):
            os.unlink(link)
            if entry not in wanted:
                removed.append(entry)
    for name, path in wanted.items():
        link = os.path.join(target_dir, name)
        if os.path.lexists(link):
            if not ours(link, *roots):
                log(f"agent skills: {link} is not ours; {name} left out")
            continue
        tmp = link + ".tmp-link"
        if os.path.lexists(tmp):
            os.unlink(tmp)
        os.symlink(path, tmp)
        os.replace(tmp, link)
        added.append(name)
    if added or removed:
        log(f"agent skills in {target_dir}: linked {', '.join(added) or 'none'}; "
            f"removed {', '.join(removed) or 'none'}")


def register_agy(agy_dir, agents_dir):
    """Make agy's skills.json list agents_dir; agy expands neither ~ nor relative paths here."""
    if not os.path.isdir(agy_dir):
        return
    path = os.path.join(agy_dir, "skills.json")
    config = {}
    if os.path.exists(path):
        try:
            with open(path) as f:
                config = json.load(f)
        except ValueError as e:
            log(f"agent skills: {path} is not valid JSON ({e}); agy left as it was")
            return
    entries = config.setdefault("entries", [])
    target = os.path.abspath(agents_dir)
    if any(isinstance(e, dict) and e.get("path") == target for e in entries):
        return
    entries.append({"path": target})
    fd, tmp = tempfile.mkstemp(dir=agy_dir, prefix=".skills.")
    with os.fdopen(fd, "w") as f:
        json.dump(config, f, indent=2)
        f.write("\n")
    os.chmod(tmp, 0o644)
    os.replace(tmp, path)
    log(f"agent skills: added {target} to {path}")


def link_agy_plugin(claude_dir, agy_dir):
    """Link claude_dir/agy-plugin to agy_dir/plugins/dotclaude; agy loads every plugin there."""
    src = os.path.join(claude_dir, "agy-plugin")
    if not os.path.isdir(agy_dir) or not os.path.isdir(src):
        return
    link = os.path.join(agy_dir, "plugins", "dotclaude")
    if os.path.islink(link) and os.readlink(link) == src:
        return
    if os.path.lexists(link) and not ours(link, claude_dir):
        log(f"agent hooks: {link} is not ours; the dotclaude agy plugin left out")
        return
    os.makedirs(os.path.dirname(link), exist_ok=True)
    tmp = link + ".tmp-link"
    if os.path.lexists(tmp):
        os.unlink(tmp)
    os.symlink(src, tmp)
    os.replace(tmp, link)
    log(f"agent hooks: linked {link} -> {src}")


def main():
    arg = lambda i, default: sys.argv[i] if len(sys.argv) > i else default
    claude_dir = arg(1, os.environ.get("CLAUDE_SYNC_DIR", os.path.expanduser("~/.claude")))
    agents_dir = arg(2, os.path.expanduser("~/.agents/skills"))
    agy_dir = arg(3, os.path.expanduser("~/.gemini/config"))
    codex_dir = arg(4, os.environ.get("CODEX_HOME") or os.path.expanduser("~/.codex"))
    pi_dir = arg(5, os.path.expanduser("~/.pi/agent"))
    cache_dir = arg(6, os.path.expanduser("~/.cache/dotclaude/agent-skills"))
    real_claude = os.path.realpath(claude_dir)
    if (os.path.realpath(agents_dir) + os.sep).startswith(real_claude + os.sep):
        log(f"agent skills: {agents_dir} resolves into {claude_dir}; nothing linked")
        return
    os.makedirs(agents_dir, exist_ok=True)
    plugins = []
    shared = dict(wanted_skills(claude_dir, agents_dir, plugins))
    versions, used = tool_versions(claude_dir, cache_dir, plugins)
    per_tool = {"codex": {}, "agy": {}, "pi": {}}
    for name, path in list(shared.items()):
        if path in versions:
            del shared[name]
            for tool, wanted in per_tool.items():
                wanted[name] = versions[path].get(tool, path)
    sync_links(agents_dir, shared, (claude_dir, cache_dir))
    # a tool's own skills dir may hold links someone made into ~/.claude/skills: keep those
    roots = (os.path.join(claude_dir, "plugins", "cache"), cache_dir)
    for tool, home in (("codex", codex_dir), ("agy", agy_dir), ("pi", pi_dir)):
        target = os.path.join(home, "skills")
        if not os.path.isdir(home) or \
                (os.path.realpath(target) + os.sep).startswith(real_claude + os.sep):
            continue
        if not per_tool[tool] and not os.path.isdir(target):
            continue
        os.makedirs(target, exist_ok=True)
        sync_links(target, per_tool[tool], roots)
    prune_cache(cache_dir, used)
    register_agy(agy_dir, agents_dir)
    link_agy_plugin(claude_dir, agy_dir)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # never break session start
        log(f"link-agent-skills failed: {e}")
    sys.exit(0)
