# dotclaude

`~/.claude` is a git repository. Every machine that runs Claude Code pulls it when a
session starts, and the machine you edit on pushes it when the session ends. Nothing else
is needed to keep instructions, skills and output styles identical everywhere.

The same directory is also where Claude Code dumps conversation logs, caches and OAuth
tokens. Those never enter the repository: `.gitignore` starts with `*` and then names the
handful of files that are configuration.

## Fifteen paths travel between machines; `settings.json` stays home

| Path | Contents |
| --- | --- |
| `CLAUDE.md` | Claude Code's entry: imports `AGENTS.md` and the machine's rules, plus what only Claude Code needs |
| `skills/` | The skills this repository writes itself. Skills taken from elsewhere come in as plugins instead |
| `scripts/` | What the hooks run, and the new-machine bootstrap |
| `statusline.sh` | The statusline |
| `settings.example.json` | Where a new machine's `settings.json` starts from |
| `settings.shared.json` | The settings keys every machine must have: the plugins and their marketplaces |
| `agy.shared.json` | The keys agy's `settings.json` must have on every machine |
| `agy-plugin/` | The agy plugin that gives agy the hooks it shares with Claude Code |
| `.i-have-adhd-always` | An empty file that turns on the i-have-adhd plugin's always-on mode |
| `ADOPTIONS.md` | What was taken from other repositories, and what was declined |
| `THIRD_PARTY_NOTICES.md` | Upstream licenses for the adopted files |
| `AGENTS.md` | The rules for every agent (Claude Code, agy, Codex, pi), applied to every project |
| `backlog/` | Tasks closed before the move to Linear, and their design notes |
| `research/` | Research behind a skill, kept for reference; skills do not read it |
| `.claude-plugin/` | The manifests claude.ai reads to install `skills/` as a plugin |

`settings.json` is the file Claude Code actually reads, and it is not tracked. On the
machine where Orca runs, Orca writes thirteen hooks into it; the headless Mac mini runs
hooks of its own and pulls on a cron schedule instead of a session hook. A month of
syncing the file produced conflicts and nothing else, so since 2026-09-26 each machine
keeps its own copy and a new machine copies `settings.example.json` once. A hook or
permission that every machine should have goes into the example file and is copied over
by hand. The plugins are the exception; see [Settings every machine shares](#settings-every-machine-shares).

Two more things live under `skills/` without being tracked. Orca symlinks four of its own
skills there (`computer-use`, `find-skills`, `orca-cli`, `orchestration`), and claude.ai
syncs a bundle into `skills/synced/` and moves deleted skills into `skills/.trash/`. Both
are per machine, both are ignored. The Mac mini also keeps five skills of its own under
`skills/` as untracked symlinks (`adding-services`, `reading-x`, `recovering-gateway`,
`restoring-media-mount`, `tracking-tasks`). `.gitignore` lists those names, so
`sync-push.sh` never stages them and a pull never tracks them. They are part of the
device-local layer described in [Pull-only devices](#pull-only-devices).

To start tracking a new file, add a `!name` line to `.gitignore`; a directory needs
`!name/` and `!name/**`.

## Two hooks do all the syncing

```mermaid
flowchart LR
    subgraph marty["Marty (edits here)"]
        m_cfg["~/.claude<br/>CLAUDE.md · skills/ · scripts/ · settings.shared.json"]
        m_set["settings.json<br/>(ignored, Orca hooks inside)"]
    end
    subgraph gh["github.com/new-marty/dotclaude"]
        main["main"]
    end
    subgraph mini["mac-mini (~/.claude pull only)"]
        n_cfg["~/.claude<br/>same tracked files"]
        n_set["settings.json<br/>(ignored, its own hooks)"]
        n_own["skills/&lt;own&gt; symlinks<br/>(untracked)"]
        n_dev["~/dev/dotclaude<br/>separate clone for development"]
    end
    m_cfg -- "SessionEnd: sync-push.sh<br/>add · commit · push" --> main
    main -- "SessionStart: sync-pull.sh<br/>pull --rebase --autostash<br/>(writers; devices fast-forward)" --> m_cfg
    main -- "05:00 cron: git pull" --> n_cfg
    n_dev -- "push, on request" --> main
```

`settings.example.json` registers `scripts/sync-pull.sh` on `SessionStart` and
`scripts/sync-push.sh` on `SessionEnd`, so a machine set up from it syncs from its first
session. A pull-only machine drops the `SessionEnd` hook and pulls whenever it likes;
see [Pull-only devices](#pull-only-devices).
The same file registers `scripts/handoff-inject.py` on `SessionStart`. It brought back the
handoff that the retired `z-wrap-up` skill wrote; with that skill gone it finds nothing and
exits, and it stays only because existing machines still call it from their hooks.

It also registers `scripts/ja-reply-gate.py` on `Stop`. When the user's last prompt is
Japanese and the reply is mostly English, the hook blocks the stop once and asks for the
reply again in Japanese; headless runs, JSON replies and API errors pass. Run
`scripts/ja-reply-gate.py --scan ~/.claude/projects/<dir>` to replay transcripts and list
what it would block. A machine set up before 2026-11-12 adds the hook by hand.

`scripts/check-upstream.sh` tells you when something we adopted has changed upstream. It reads the revisions we adopted from `scripts/upstream.tsv`, asks each upstream for its current head with `git ls-remote`, and prints `current` or `CHANGED` with a compare link. It exits 0 when all are current, 1 when any changed, 2 when a fetch failed. The mac-mini runs it every morning after its dotclaude pull and files each `CHANGED` upstream as a Linear issue, keeping one open issue per upstream and adding a comment when its head moves again; elsewhere, run it by hand. After re-reading a changed upstream, update its revision in the list.

The mac-mini's `~/.claude` only pulls. The mac-mini develops this repository in a separate
clone, `~/dev/dotclaude`, and pushes from there when asked; the `~/.claude` copy never
holds its edits. Marty's main machine pulls with the `SessionStart` hook and pushes with
the `SessionEnd` hook. Tasks for this repository are Linear issues (team LAB, Repo label
`dotclaude`), not GitHub Issues; `backlog/` keeps only the ones closed before 2026-10-13.

Within one session the two scripts do this:

```mermaid
sequenceDiagram
    participant CC as Claude Code
    participant P as sync-pull.sh
    participant G as .git
    participant R as origin/main
    Note over P,R: writer path; a pull-only device fetches and fast-forwards instead
    CC->>P: SessionStart hook
    P->>G: rebase in progress or unmerged files?
    alt conflict left from an earlier run
        P-->>CC: skip, statusline shows ".claude CONFLICT"
    else clean
        P->>R: git pull --rebase --autostash
        R-->>G: remote commits replayed under local edits
    end
    Note over CC: session runs, files under ~/.claude change
    CC->>P: SessionEnd hook → sync-push.sh
    P->>G: mkdir .git/claude-sync.lock (one session at a time)
    P->>G: git add -A (only what .gitignore allows)
    P->>G: commit "Sync Claude Code configuration from <host>"
    P->>R: git fetch, rebase onto origin/main (abort on conflict)
    P->>R: git push origin HEAD:main
    R-->>CC: statusline shows "⇡N" until the push lands
```

The pull uses `--autostash`, so edits you made on this machine before the session are
shelved, the remote commits come in underneath, and the edits are put back on top. If
putting them back conflicts, the rebase stops there and both hooks refuse to touch the
repository until you resolve it (below). A pull-only device does not autostash; it only
fast-forwards (see [Pull-only devices](#pull-only-devices)).

The push takes a lock by creating a directory, because two sessions can end at the same
moment. The second one to arrive exits without committing; its changes wait for the next
session's push. A lock older than five minutes is treated as left over from a killed
session and taken over.

## Settings every machine shares

Skills taken from other repositories are installed as Claude Code plugins, unmodified, so
they update with their upstream. `settings.shared.json` declares them: each marketplace
under `extraKnownMarketplaces` with `autoUpdate: true`, and each plugin under
`enabledPlugins`. After every pull, `scripts/sync-pull.sh` runs
`scripts/apply-shared-settings.py`, which merges those keys into the machine's own
`settings.json`. An object key merges entry by entry, each entry replaced whole; any other
key is set outright; keys the shared file does not name are left alone, so Orca's hooks
and a machine's own plugins survive. The script writes only when something changed and
keeps the previous file as `settings.json.bak-shared`. The shared `env` sets
`CLAUDE_CODE_AUTO_COMPACT_WINDOW` to 500000, so sessions compact at 500k tokens instead of
near the 1M limit. The shared `attribution` sets both `commit` and `pr` to empty strings,
so Claude Code adds no co-author trailer or "Generated with" line; `AGENTS.md` asks the
same of every other agent. The mac-mini gets the same merge,
because its morning `dotclaude-sync.sh` calls `sync-pull.sh`.

Claude Code fetches a newly declared marketplace and its enabled plugins in the background
after a session starts; run `/reload-plugins` or start another session to load them. A
plugin fetched that way has no entry in `plugins/installed_plugins.json`, and
`claude plugin update`, which auto-update runs, then calls it not installed. So the same
script starts `claude plugin install <plugin> --scope user` in the background for each
enabled plugin without an entry, logging to `plugins/shared-install.log`.

The same script merges `agy.shared.json` into agy's own
`~/.gemini/antigravity-cli/settings.json`, on machines where that directory exists. It
sets `toolPermission` to `always-proceed`, so agy runs every tool without asking, as if
started with `--dangerously-skip-permissions`; that includes agy started by Orca, which
reads the same file.

To stop using a plugin everywhere, set it to `false` in `settings.shared.json` rather than
deleting the line: the merge never removes a key, so a deleted line stays `true` on every
machine that already had it.

`scripts/check-plugins.py` watches that auto-update keeps up. For each shared plugin it
compares the installed version with the one upstream publishes, and reports a plugin still
behind after two days as a `CHANGED` line; `check-upstream.sh` runs it, so the mac-mini's
morning check files it in Linear like any other upstream change.

pstack has no Claude Code marketplace of its own, so `settings.shared.json` declares an
inline one, `pstack-mirror`, whose single plugin is the whole
[backnotprop/pstack](https://github.com/backnotprop/pstack) mirror. Its skills call one
another by path, so taking a subset would break them; every skill in it is manual-only and
it ships no hook.

[emilkowalski/skills](https://github.com/emilkowalski/skills) has no marketplace either, and
only its `learn-taste` skill is wanted. The inline marketplace `emilkowalski` fetches that one
directory with a `git-subdir` source; a plugin root holding just a `SKILL.md` loads as a
single skill, so the repository's other skills stay out. `modern-web-guidance` comes from
claude-plugins-official, which every machine knows without a declaration.

[gitsukrit/claude-skills](https://github.com/gitsukrit/claude-skills) is the same case: the
inline marketplace `gitsukrit` fetches only its `explain-like-im-10` directory.
The owner's own [hl-design-reference](https://github.com/new-marty/hl-design-reference), the
design and data-visualization principles and preferences, ships as a plugin the same way, so
every machine and every agent gets its `design-reference` skill.
The inline marketplaces `pritamux` and `nicobailon` do the same for
[pritamux/gridlines](https://github.com/pritamux/gridlines) (`skills/gridlines`) and
[nicobailon/skill-diet](https://github.com/nicobailon/skill-diet) (`skills/skill-diet`,
leaving out its `skill-model-gap`).
The inline marketplace `foxn2000` does the same for the two Claude Code skills of
[foxn2000/grove-deep-research](https://github.com/foxn2000/grove-deep-research)
(`grove-insight` and `grove-search`), one plugin each, leaving out its Codex and ChatGPT copies.

## Other agents see the same rules and skills

The rules for every agent live in `AGENTS.md`. Claude Code reaches them through
`CLAUDE.md`, which imports `AGENTS.md`, then `CLAUDE.machine.md` (the machine's own rules,
which may import more), and adds the few lines only Claude Code needs. agy, Codex and pi
read one global file each and cannot follow Claude's `@path` imports, so after each pull
`sync-pull.sh` runs `scripts/link-agent-rules.py`. It expands every file `CLAUDE.md`
imports, in order, and writes the result to `~/.gemini/AGENTS.md`, `~/.codex/AGENTS.md`
and `~/.pi/agent/AGENTS.md` for the agents whose directory exists. Every agent therefore
reads what Claude Code reads, minus `CLAUDE.md`'s own lines. An edit to the machine's rules
reaches the copies on the next sync. The script replaces only symlinks and its own copies
(they start with a comment naming it), reports any other file it finds there, and removes a
`~/.gemini/GEMINI.md` symlink, which agy would otherwise load besides `AGENTS.md`.


Codex and pi read user skills from `~/.agents/skills`, and so does agy once
`~/.gemini/config/skills.json` lists that directory by absolute path. After each pull,
`sync-pull.sh` runs `scripts/link-agent-skills.py`, which gives every skill Claude Code
loads a symlink there: each entry of `~/.claude/skills` (the local ones included) and each
skill of an enabled, installed plugin, named by the skill's frontmatter `name`. Links into
the plugin cache move to the new version directory on the next pull after an update, and a
disabled plugin's links go. The script touches only symlinks that point into `~/.claude`,
so Orca's skills and anything else placed there stay, and it adds the agy entry when
`~/.gemini/config` exists. pstack is left out: its 59 manual-only skills lean on Claude
Code's tools. Of the skills claude.ai syncs into `skills/synced/`, only `pdf`, `docx`,
`xlsx`, `pptx` and `skill-creator` are linked, from the bucket that finished syncing last;
the rest need Claude's artifacts, browser, computer use, memory or connectors.

Some upstreams write a separate version of a skill for each agent.
`foxn2000/grove-deep-research` keeps the Claude Code `grove-insight` and `grove-search` in
`claude-code/`, the Codex ones in `codex/` and the agy ones in `antigravity/`, and Claude
Code installs only the `claude-code/` folder. For an enabled plugin whose git-subdir source
lies under `claude-code/`, the script checks the repository out at the plugin's installed
commit into `~/.cache/dotclaude/agent-skills/` and looks for those siblings. A skill that
has them leaves `~/.agents/skills`, because Codex reads that directory and
`~/.codex/skills` alike and would list both copies. It is linked per tool instead:
`~/.codex/skills` gets the `codex/` version, `~/.gemini/config/skills` the `antigravity/`
one, and `~/.pi/agent/skills` the Claude Code one, which is what upstream says pi should
use. A tool gets a link only when its directory (`~/.codex`, `~/.gemini/config`,
`~/.pi/agent`) exists. A tool with no version of its own gets the Claude Code one. A plugin
update brings a new commit and a new checkout on the next pull. A checkout that no link
uses any more is deleted after seven days, so a research run that started from it can
finish. If the checkout fails, because the machine is offline or has no git, the skill
stays in `~/.agents/skills` and the next run tries again.

agy gets the hooks every machine needs through `agy-plugin/`, an agy plugin.
`link-agent-skills.py` links it as `~/.gemini/config/plugins/dotclaude`, where agy finds
plugins on its own, so the `hooks.json` that Orca writes in `~/.gemini/config` is never
touched. The plugin runs `ja-reply-gate.py --agy` on `Stop`: agy's interactive sessions
get the same Japanese-reply check as Claude Code, and `agy -p` runs are skipped like
headless Claude runs. The other hooks in `settings.example.json` stay Claude-only:
`sync-pull.sh` and `sync-push.sh` sync `~/.claude`, which Claude sessions or the mac-mini
cron already do; `handoff-inject.py` finds nothing since `z-wrap-up` was retired; and
`archive-transcripts.sh` copies Claude's transcripts, and agy has no `SessionEnd` event to
run it on.

## Keeping conversation logs is opt-in per machine

Claude Code deletes a session's transcript under `~/.claude/projects/` once it is older
than `cleanupPeriodDays`, and `settings.example.json` keeps that at 14 days. A machine that
wants its history for later analysis turns on two things in its own `settings.json`:

```json
"cleanupPeriodDays": 36500,
"env": { "DOTCLAUDE_ARCHIVE_DIR": "/Volumes/media/backups/claude-history" }
```

The first stops local deletion; the setting accepts any positive integer. The second
switches on `scripts/archive-transcripts.sh`, which `settings.example.json` registers on
`SessionEnd` and which exits at once while the variable is unset. When it is set, each
end of an interactive (`cli`) session, Remote Control included, copies every `*.jsonl`
under `projects/`, plus `history.jsonl` (every prompt typed), to
`<DOTCLAUDE_ARCHIVE_DIR>/<LocalHostName>/`. Machines can therefore share one archive
directory, and each gets its own subdirectory. The copy only adds and updates files, so a
transcript deleted locally stays in the archive. It runs detached, so a slow share does
not hold up the session's exit.

Other sessions, such as `claude -p`, never copy. When a program without network-volume
access starts `claude -p` (uv, on Marty), macOS asks that program for access; on a
headless Mac nobody answers, the copy hangs, and the waiting request in `tccd` stalls every
other process that reaches the share, backups included. The next `cli` session copies what
the skipped sessions wrote.

The directory must already exist. On Marty it is the Unraid `media` share mounted over
SMB; when the share is not mounted the run is skipped rather than writing into an empty
local `/Volumes/media`, and the next `cli` session copies whatever was missed. Each machine
sets its own path, since the share is mounted in different places. The logs hold
whatever was typed or pasted into a session, tokens included, so the archive needs the
same care as `~/.claude` itself.

## The statusline is where you notice a stuck sync

`statusline.sh` draws up to four lines: machine, account, model, directory and git on the
first; context usage on the second; the five-hour and seven-day usage limits on the third
and fourth. When usage cannot be fetched, on first launch or while the keychain is locked,
the last two lines are simply absent.

The model is followed by the session's effort level and, while it is on, `ultracode`.
Claude Code does not send the ultracode switch to the statusline, so the script starts
from the `ultracode` setting and then takes the last `/effort` result recorded in the
transcript ("Ultracode on …" or "Ultracode off …"). It remembers how far it has read in
`/tmp/claude-ultracode-<session id>` and reads only what was appended since, so a long
transcript costs one full read per session. A session started with
`claude --effort ultracode` shows nothing until `/effort` runs in it.

The usage limits belong to a claude.ai subscription, so they appear only there. A session
billed per token (Bedrock, Vertex, Foundry, an API key or an `apiKeyHelper`) starts the
first line with the provider and shows the session's estimated cost instead, plus the
spend limit when a gateway sets one. Claude Code does not tell the statusline which
billing path it is on, so the script follows Claude Code's
[authentication precedence](https://code.claude.com/docs/en/authentication#authentication-precedence),
and takes `rate_limits` in its input as proof of a subscription.

The first line names the account only when it is not the default. Under `~/work`,
`CLAUDE_SECURESTORAGE_CONFIG_DIR=~/.claude-work` is set and the line starts with
`work`. Claude Code stores each account's credentials under its own keychain service
name (`Claude Code-credentials-<tag>`, where `<tag>` is the first eight hex digits of the
SHA-256 of that directory's path), and the statusline derives the same name, so the usage
it shows is the signed-in account's. The cache under `/tmp/claude-usage-cache*.json` is
split the same way.

The end of the first line is the sync state, and it is empty when all is well. `.claude ⇡N`
means N commits have not reached GitHub: the SSH agent is locked, the network is down, or
the remote moved ahead. `⚠ .claude CONFLICT` means the last pull stopped on a conflict.
`⚠ .claude DIVERGED` means the last push found the other machine's commits and could not
rebase onto them without a conflict (or was rejected anyway); the rebase was aborted, the
commits are still local, and the marker `.git/claude-sync-diverged` stays until a push lands.
`sync-push.sh` also exits 2 then, which is how a SessionEnd hook gets its stderr shown.
`⚠ .claude COMMIT FAILED` means the session-end commit itself failed (for example, commit
signing got no answer from 1Password): the edits are still staged, nothing was pushed, and
git's message is in `.git/claude-sync-commit-failed`. `sync-pull.sh` repeats that message
at the next session start. The next session end retries the commit and removes the marker
once it succeeds.

## On a writer, a conflict stops both hooks until you resolve it by hand

This section is for writers. A pull-only device resolves conflicts as described under
[Pull-only devices](#pull-only-devices).

```bash
git -C ~/.claude status          # which files
git -C ~/.claude diff            # which hunks
# edit, remove the markers
git -C ~/.claude add <file>
git -C ~/.claude rebase --continue
```

Your pre-pull state is also in `git -C ~/.claude stash list` if you want to compare.

## Pull-only devices

A pull-only device is a machine whose `~/.claude` pulls this repository and never pushes:
the Mac mini, or a company Mac where hooks and scripts may be blocked. It keeps its own
instructions, skills and settings next to the shared ones, and a pull never overwrites them.

A device is marked by a git setting that lives in `.git/config`, so no pull touches it:

```bash
git -C ~/.claude config dotclaude.role pull-only
```

With the setting, `sync-push.sh` exits at once and `sync-pull.sh` only fast-forwards. A
machine without it is a writer and behaves as described above.

### The local layer

These paths are listed in `.gitignore` under "Device-local layer". Upstream never tracks them,
so a device may keep anything there:

| To | Create |
| --- | --- |
| add or override instructions | `~/.claude/CLAUDE.machine.md`, starting with "Where these rules conflict with the shared ones above, these win." Claude Code concatenates memory files and ranks none, so the text has to say it |
| add rules for some files only | `~/.claude/rules/<name>.md` with `paths:` frontmatter |
| add a skill | `~/.claude/skills/local-<name>/SKILL.md`, or a symlink at that path |
| add an output style | `~/.claude/output-styles/local-<name>.md` |
| hide a shared skill | `"skillOverrides": {"<name>": "off"}` in `~/.claude/settings.json`; only this string form works. `"name-only"` keeps it listed without its description, `"user-invocable-only"` keeps only `/<name>`. A plugin's skills ignore it; turn the plugin off in `enabledPlugins` instead |
| use its own statusline | `~/.claude/statusline.local.sh`, set as `statusLine` in `settings.json` |

Keep device files at these paths only. A root-level file with any other name is ignored too,
but if upstream ever adds a file of that name, the pull overwrites the device's copy without
a word. Never `git add -f` a path in this list: the same overwrite happens in the other
direction. `scripts/test-sync-push.sh` fails if one of them becomes tracked or stops being
ignored. `CLAUDE.md` ends with `@~/.claude/CLAUDE.machine.md`, so the file loads when it
exists, and a missing one does not fail a session.

### Updating without local edits

The device stays on `main` and only fast-forwards. `sync-pull.sh` does this at session start
where hooks run; by hand:

```bash
git -C ~/.claude pull --ff-only
```

A fast-forward cannot conflict. If the device has changed a shared file, the pull refuses:
for an uncommitted change git names the file ("Your local changes to the following files
would be overwritten by merge"), for a commit on `main` it says only "Not possible to
fast-forward". Nothing is lost. `sync-pull.sh` then prints "pull failed" with git's output
and a line pointing here, and exits 0.

### Updating with local edits to shared files

A device that edits a shared file keeps the edit as a commit on a branch named `local`.
Once:

```bash
git -C ~/.claude switch -c local
git -C ~/.claude branch -u origin/main            # a new branch tracks nothing until told
git -C ~/.claude config merge.conflictStyle zdiff3
git -C ~/.claude commit -am "local: <what changed>"
git -C ~/.claude branch -D main                   # so `switch main` cannot hide the edits
```

Each update:

```bash
git -C ~/.claude status --short                   # commit any new edit first
git -C ~/.claude fetch
git -C ~/.claude merge origin/main
```

On any branch other than `main`, `sync-pull.sh` only fetches and tells you how many commits
you are behind; merging stays manual. When the merge stops:

- `CONFLICT (content)`: the file shows `<<<<<<< HEAD` (this device), `||||||| <hash>` (the
  common ancestor) and `>>>>>>> origin/main` (upstream). Edit to the wanted text,
  `git add <file>`, `git commit --no-edit`.
- `CONFLICT (modify/delete)`: `git rm <file>` takes upstream's deletion, `git add <file>`
  keeps the file; then `git commit --no-edit`.
- `git merge --abort` returns to the state before the update.

Commits on `local` use the device's git identity and signing settings. If company settings
require signing and the device has no key, those commits fail; signing with a device key, or
`git -C ~/.claude config commit.gpgsign false` for commits that never leave the device, is a
deliberate choice about company policy.

### Setting up a device

```bash
# A. No ~/.claude yet
git clone https://github.com/new-marty/dotclaude.git ~/.claude

# B. ~/.claude exists (Claude Code has run here): make it a clone, keep its old files aside
cd ~/.claude && git init -b main
git remote add origin https://github.com/new-marty/dotclaude.git && git fetch origin
git reset origin/main && git checkout-index -a
mkdir -p ~/claude-before
git diff -z --name-only | while IFS= read -r -d '' f; do
  mkdir -p ~/claude-before/"$(dirname "$f")" && cp -p "$f" ~/claude-before/"$f"
done
git restore . && cd -
#   Move what you want to keep from ~/claude-before into the local layer.
#   A skill of your own that shows as "?? skills/<name>/": rename it to skills/local-<name>.

# Then, for both:
git -C ~/.claude config dotclaude.role pull-only
git -C ~/.claude branch -u origin/main
cp -n ~/.claude/settings.example.json ~/.claude/settings.json
```

Then edit `settings.json`: remove the `SessionEnd` hook (it exits at once on a device anyway);
keep the `SessionStart` hook only if hooks are allowed; review `permissions.defaultMode`,
`skipDangerousModePermissionPrompt` and `skipAutoPermissionPrompt` against the company's rules.

Check after setup and after each update: `/context` lists `CLAUDE.machine.md` under memory
files, and `/skills` lists the shared skills and the `local-` ones.

### What the statusline shows on a device

`.claude ⇣N` means N upstream commits have not been merged, as of the last fetch (the
statusline makes no network call). On a branch other than `main` it also says `local`, as in
`.claude local ⇣2`. `⚠ .claude CONFLICT` still appears while a merge is unresolved;
`DIVERGED` and `⇡N` never appear, because nothing pushes.

### When it goes wrong

| What happens | What you see | What to do |
| --- | --- | --- |
| A device edits a shared file, then pulls with `--ff-only` | the pull refuses | the section on local edits |
| Upstream adds a file at a path a device uses without the `local-` prefix | "untracked working tree files would be overwritten" | rename the device's file to `local-...`, pull again |
| A device forgets to pull for weeks | `⇣N` after any fetch, nothing without one | `git fetch`; no reminder exists without hooks |
| The company blocks `~/.claude/skills` (`strictPluginOnlyCustomization`) | `/skills` lacks the shared skills, with no warning | out of scope; the plugin route (`claude plugin install dotclaude@dotclaude`) is untested, and carries no `CLAUDE.md` |
| A company `CLAUDE.md` contradicts the device's | Claude may follow either | nothing in dotclaude ranks them |

## Set up on a new machine

Install Claude Code first, then run:

```bash
curl -fsSL https://raw.githubusercontent.com/new-marty/dotclaude/main/scripts/bootstrap.sh | bash
cp -n ~/.claude/settings.example.json ~/.claude/settings.json
```

The repository is public, so the script downloads without signing in. The script
([`scripts/bootstrap.sh`](scripts/bootstrap.sh)) turns the existing `~/.claude` into this
repository in place. A plain `git clone` fails because the Claude Code installer has
already created `~/.claude/downloads/` and friends. Files that already exist are left
alone; where they differ from the remote they show up in `git status` for you to pick.
Running the script again does nothing once `origin/main` has been fetched, and a run whose
fetch failed can simply be repeated.

The script sets `origin` to the SSH URL, which a writer needs to push, so the machine must
already reach GitHub over SSH. On a machine without a GitHub SSH key, pass the HTTPS URL
instead:

```bash
curl -fsSL https://raw.githubusercontent.com/new-marty/dotclaude/main/scripts/bootstrap.sh \
  | DOTCLAUDE_REMOTE=https://github.com/new-marty/dotclaude.git bash
```

The `cp` line gives the machine its `settings.json`. Skip it and no hook is registered,
so the machine never syncs. A pull-only device follows
[Setting up a device](#setting-up-a-device) instead.

By hand, the whole bootstrap is:

```bash
mkdir -p ~/.claude && cd ~/.claude
git init -b main
git remote add origin git@github.com:new-marty/dotclaude.git
git fetch origin main
git branch -f main origin/main && git symbolic-ref HEAD refs/heads/main
git branch -u origin/main main
git reset origin/main
git checkout-index -a          # writes only the files that do not exist yet
cp -n settings.example.json settings.json
```

## claude.ai installs the skills as a plugin

`.claude-plugin/` holds two manifests that make this repository a plugin marketplace with
one plugin, `dotclaude`. The plugin's root is the repository root, so claude.ai finds the
skills in `skills/` and no file has to move. Add the repository once on claude.ai under
Customize > Plugins > Add > Add marketplace (the repository is public), and turn on Sync
automatically so that pushes to `main` reach the account.
[Plugins](https://claude.com/docs/plugins/overview) in the Claude docs has the steps.

Only `skills/` takes effect there. Chat on the web, in the desktop app and in the mobile
apps loads a plugin's skills and ignores its output styles and hooks, and `CLAUDE.md` is
not part of a plugin. A skill that tells Claude to follow `CLAUDE.md` therefore finds no
such rules in chat, and a skill that runs `gh`, `git` or a script under `~/.claude` cannot
do its work there.

A plugin installed on the account also comes back to Claude Code, on every machine signed
in to that account, as `dotclaude@synced`. That machine already loads the same skills from
`skills/`, so `settings.example.json` sets `"dotclaude@synced": false` under
`enabledPlugins` to keep the second copy from loading. A machine whose `settings.json` was
copied before that line existed needs it added by hand.

Edits travel one way. Change a skill in this repository and push; a change made on
claude.ai stays on claude.ai.

## Adopted skills say where they came from

A skill taken from another repository keeps its source URL and license in a comment at
the top of `SKILL.md`, and that comment says where upstream ends and local edits begin.
`ADOPTIONS.md` is the index over all of them, including the ones looked at and declined.
When you adopt or decline something, add the row there in the same commit.
