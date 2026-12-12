# Adoption log

One line per item adopted from elsewhere, and per item considered and declined. Git history
is filled with automatic commits from the sync hooks, so the intent behind any single
change does not survive there.

Since 2026-11-10, skills from elsewhere are installed as plugins and used unmodified
(README "Settings every machine shares"); the plugin carries its own license. A skill kept
in `skills/` carries its source and license in a comment at the top of `SKILL.md`, so
attribution survives even when the file is passed around on its own. This file is the index
over both, and it also lists what was declined and what was retired. The full license texts and copyright lines are in
`THIRD_PARTY_NOTICES.md`.

Add new rows above the existing ones.

## Installed as plugins

Declared in `settings.shared.json`, updated from upstream automatically (LAB-1360).

| Plugin | Source | License | Replaced |
| --- | --- | --- | --- |
| `html-plan` | [anthropics/claude-plugins-community](https://github.com/anthropics/claude-plugins-community), `html-plan` | MIT | nothing; shared in `settings.shared.json` so M1 and other synced machines match Mac mini (LAB-1732). Model-invoked, no hook. Note: upstream repo announced deprecation/eventual deletion on 2026-12-08 (`0e5d6c4`), so migrate or disable before it disappears |
| `grove-insight`, `grove-search` | [foxn2000/grove-deep-research](https://github.com/foxn2000/grove-deep-research), only `claude-code/grove-insight` and `claude-code/grove-search` | MIT | nothing; added for long deep-research runs (LAB-1941). The search workers run as `codex exec` in a workspace-write sandbox, so a run spends the ChatGPT plan as well as Claude usage; reports go to `~/research/grove-*/`. Its text says `cd ~/.claude/skills/grove-insight` and reads yomiyasu from `~/.claude/skills/yomiyasu`; as plugins both live elsewhere, so the model uses the skill's base directory instead, and the scripts find their siblings through `__file__`. Model-invoked, no hook |
| `gridlines` | [pritamux/gridlines](https://github.com/pritamux/gridlines), only `skills/gridlines` | MIT | nothing; added for alignment passes (LAB-1771). It draws vertical guide lines through a sidebar, toolbar, panel or table, lists every item that misses its line and fixes the padding. Its `audit.mjs` measures a page headlessly with Playwright, installed into a scratch folder when missing. Model-invoked, no hook |
| `skill-diet` | [nicobailon/skill-diet](https://github.com/nicobailon/skill-diet), only `skills/skill-diet` | MIT | nothing; added for the many `SKILL.md` files kept here and in `~/server` (LAB-1771). A checklist runs before any edit to a skill, and a full diet trims a bloated one and proves the result with evals. `eval.mjs` runs each task's `setup` and `check` shell commands, so only point it at task files you wrote. Model-invoked, no hook. Its sibling `skill-model-gap` was not taken |
| `unslop` | [heydamir/unslop](https://github.com/heydamir/unslop), through its own marketplace `heydamir` | CC-BY-4.0 | nothing; added for redesigning a screen that looks AI-made (LAB-1771). It picks a direction from the product, then fixes spacing, color, icons, copy, type, layout, visuals and motion in that order, and uses an image generation tool for a hero when one is available. `unslop-ui` stays for cleanup that leaves the design as it is. Its scripts (Playwright snapshots, ffmpeg videos) run only when asked. Model-invoked, no hook |
| `unslop-ui` | [felipebasurto/unslop-ui](https://github.com/felipebasurto/unslop-ui), through its own marketplace | MIT | nothing; added for `/unslop-ui`, which cuts AI tells from interface and chart copy (eyebrow labels, decorative numbering, botsplaining captions, badges without real state) and, with `--surface`, gradients, off-scale spacing, heavy weights and decorative motion (LAB-1659). Manual-only, no hook. The marketplace's plugin copy uses only Read, Grep and Glob; the repository's `skills/` copy, which runs Python counters, is not installed. It applies the rules of `pstack:unslop` when that is installed |
| `explain-like-im-10` | [gitsukrit/claude-skills](https://github.com/gitsukrit/claude-skills), only `explain-like-im-10` | MIT | nothing; added for everyday replies that assume context, stay abstract, bury the point or say too much (LAB-1582). It defines terms on first use, puts the concrete case before the rule and the whole shape before the parts. Model-invoked, no hook. `eli5` stays for on-demand picture explainers. The repository's other skills were not taken |
| `learn-taste` | [emilkowalski/skills](https://github.com/emilkowalski/skills), only `skills/learn-taste` | MIT | nothing; added for `/learn-taste`, which turns a session's design corrections into rules in the project's `DESIGN.md`. Manual-only, no hook. The repository's other skills were not taken |
| `modern-web-guidance` | [GoogleChrome/modern-web-guidance](https://github.com/GoogleChrome/modern-web-guidance), through claude-plugins-official | Apache-2.0 | nothing; added for web UI work. It runs `npx -y modern-web-guidance@latest` on HTML, CSS and client-side JS tasks, and that CLI sends Google anonymous usage events, the search phrase among them, unless `DISABLE_TELEMETRY=1` |
| `mattpocock-skills` | [mattpocock/skills](https://github.com/mattpocock/skills) | MIT | `z-teach`, `z-to-questionnaire`, `z-prototype`, `z-grilling`, `z-wait-what`, and `z-catch-up` / `z-wrap-up` (by `handoff`) |
| `yomiyasu` | [nanaism/yomiyasu](https://github.com/nanaism/yomiyasu) | MIT | `z-natural-japanese`, `z-japanese-proofreading`, `z-cognitive-rhythm-writing`. Its 2.0.0 keeps the source's spacing around Latin text, which removed the reason it was declined before |
| `humanizer` | [blader/humanizer](https://github.com/blader/humanizer) | MIT | `z-humanizer` |
| `i-have-adhd` | [ayghri/i-have-adhd](https://github.com/ayghri/i-have-adhd) | MIT | `output-styles/concise.md`. Always-on through the tracked `.i-have-adhd-always` |
| `show-me` | [humanlayer/skills](https://github.com/humanlayer/skills) | MIT | `z-show-me` |
| `eli5` | [claude-plugins-community](https://github.com/anthropics/claude-plugins-community) | MIT | `z-eli5` |
| `oi-owarasero` | [nwiizo/oi-owarasero](https://github.com/nwiizo/oi-owarasero) | MIT | `z-unstuck` |
| `agent-browser` | [vercel-labs/agent-browser](https://github.com/vercel-labs/agent-browser) | Apache-2.0 | `browsing-web` |
| `pstack` | [backnotprop/pstack](https://github.com/backnotprop/pstack), a mirror of [cursor/plugins `pstack`](https://github.com/cursor/plugins/tree/main/pstack) | MIT | nothing; added for `interrogate`, `how`, `why` and `arena`. The whole mirror, because its skills read one another by path; all manual-only, no hook. `poteto-mode` is run by hand only |
| `frontend-design` | claude-plugins-official | upstream | set in `settings.example.json`, not shared |

Orca brings its own `orchestration` skill on the machines that run it, which replaced
`z-orchestrate`. `z-writing-for-readers` and `z-design-ui` were retired with no replacement.

## Kept in this repository

| Name | Source | License | What was changed |
| --- | --- | --- | --- |
| `design-ux` | Research for LAB-769 (2026-10): Garrett's *Elements of User Experience*, Basecamp *Shape Up*, GOV.UK Service Manual, NN/g, OOUX (Sophia Prater), Scott Hurff's UI stack, design-cognition research (Schön, Cross, Dorst), Kim Goodwin's stakeholder questions, *The Mom Test*; skills read for comparison: [pbakaus/impeccable](https://github.com/pbakaus/impeccable) at dad8dbb, [julianoczkowski/designer-skills](https://github.com/julianoczkowski/designer-skills) at c259656, [borghei/claude-skills](https://github.com/borghei/claude-skills) at 4a698e8 | impeccable, designer-skills: Apache-2.0; borghei: MIT with Commons Clause (nothing taken) | Ideas only, text written from scratch. From impeccable, few questions per round with a stated guess; from designer-skills, files that the next step reads; from borghei, listing assumptions when the user leaves it to Claude. Own additions: the designer stance and lenses, the three coverage checks with `check_package.py`, evidence labels, and the ask/research/reason order |
| `review-ux` | Research for LAB-1772 (2026-11): NN/g's 10 usability heuristics and severity ratings, Laws of UX (Jon Yablonski), GOV.UK Design System and Service Manual, Inclusive Components (Heydon Pickering), Apple HIG Patterns | none taken | Hand-written: the questions and source pointers per heuristic in `references/heuristics.md`, and one screenshot per finding with its element outlined by `agent-browser highlight` |
| `gemini-write` | the workflow in [this note article](https://note.com/genkaijokyo/n/n8562c2500420) | none taken | Only the idea (Gemini rewrites, Claude checks for meaning drift). Script, prompt and procedure written from scratch; OpenRouter added as a paid route used only on the user's approval |

## Declined

| Name | Source | Reason |
| --- | --- | --- |
| [obra/superpowers](https://github.com/obra/superpowers) as a whole | as linked | Requires a skill before any reply and writes specs into `docs/superpowers/`; it takes over how every session runs (2026-11-10) |
| [pstack-claude](https://github.com/michael-denyer/pstack-claude) | as linked | A port with a `SessionStart` hook that routes every task to `poteto-mode` and 65 policy forks of its own; the mirror is used instead (2026-11-10) |
| [caveman](https://github.com/JuliusBrussee/caveman), [andrej-karpathy-skills](https://github.com/forrestchang/andrej-karpathy-skills) | as linked | caveman imposes its own speech style over the language rule; the Karpathy file is a `CLAUDE.md` with no license that overlaps this one (2026-11-10) |
| [addyosmani/clarity](https://github.com/addyosmani/clarity) | as linked | Considered as the successor to `z-writing-for-readers`; Marty decided against it (2026-11-10) |
| Handoff skills: [conorbronsdon `/end`](https://github.com/conorbronsdon/claude-code-skills), [HumanLayer `create_handoff`](https://github.com/humanlayer/humanlayer/blob/main/.claude/commands/create_handoff.md), [ykdojo `handoff`](https://github.com/ykdojo/claude-code-tips/blob/main/skills/handoff/SKILL.md), [REMvisual](https://github.com/REMvisual/claude-handoff), [bugiiiii11 `/wrap`](https://github.com/bugiiiii11/handoff), [Sonovore](https://github.com/Sonovore/claude-code-handoff) | as linked | All write a similar handoff file, none clears the conversation, and each brings its own state layout inside the repository (`sessions/`, `thoughts/`, `HANDOFF.md`). `z-wrap-up` borrows the section list from the first two and writes outside the repository |
| [GGPrompts `/wipe`](https://gist.github.com/GGPrompts/62bbf077596dc47d9f424276575007a1) | gist | The one that clears, by typing `/clear` through tmux. No license, and this machine runs cmux. The same move is done with `cmux send` in `z-wrap-up` |
| [safe-compact](https://github.com/gokturkgocen/safe-compact), [precompact-hook](https://github.com/mvara-ai/precompact-hook), [claude-mem](https://github.com/thedotmack/claude-mem) | as linked | Aimed at compaction or at recording everything automatically. `z-wrap-up` is deliberate and targets `/clear`; its re-injection on `SessionStart` is the documented `additionalContext` mechanism safe-compact also uses |
| [stop-slop](https://github.com/hardikpandya/stop-slop), [avoid-ai-writing](https://github.com/conorbronsdon/avoid-ai-writing), [no-ai-slop](https://github.com/petergyang/no-ai-slop) | as linked | English AI-tell catalogues from the same Wikipedia list as `z-humanizer`. stop-slop's hard bans (no dashes at all) over-constrain technical prose; avoid-ai-writing is 74 patterns plus a Node detector, heavier than the job; no-ai-slop is lighter than humanizer but lacks its guard against inventing facts |
| [vale-ai-tells](https://github.com/tbhb/vale-ai-tells) | as linked | Vale rules for AI tells, the only set with commit-message rules. Not adopted yet; a candidate for a commit-message hook once the prose skills have settled |

## Hand-written

`design-ux`, `gemini-write` (until 2026-11-10 `z-design-ux` and `z-gemini-write`) and
`review-ux` (added 2026-11-23) are the hand-written skills. `z-create-pr`, `z-start-task`,
`z-write-task` and `z-review-finding` moved to Startup's own skills on the MacBook
(LAB-1361), where they dropped the `z-` too. Retired on 2026-11-10:
`z-cognitive-rhythm-writing`, `z-writing-for-readers`, `z-catch-up`, `z-wrap-up`; their text
stays in git history.

The symlinks directly under `skills/` (`computer-use`, `find-skills`, `orca-cli`,
`orchestration`, `orca-computer-use`) are created per machine by Orca and are excluded from
tracking in `.gitignore`.
