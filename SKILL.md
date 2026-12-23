---
name: navindex
description: >-
  Generate and consult NAV INDEX navigation aids for a codebase: a compact line-range symbol
  header at the top of large source and Markdown files, and a __navi__.md outline map per folder. Use this
  skill whenever you (1) finish substantially editing or creating an indexed file — refresh its
  header so its line numbers stay accurate; (2) add, remove, move, or rename files or symbols in
  a folder — regenerate that folder's __navi__.md; or (3) are about to explore or broadly search
  an unfamiliar area of a large codebase — read that folder's __navi__.md FIRST to orient in a
  single read instead of grepping blindly. Strongly prefer this skill when working in big files
  (1000+ lines), navigating an unfamiliar module, answering "where is X defined", building or
  refreshing code outlines / folder maps, or keeping navigation indexes current after a refactor.
  Works in any git repo for Python, JS/JSX/TS/TSX, Go, PowerShell, C#, and Markdown.
---

<!-- ====================== BEGIN NAV INDEX ====================== -->
<!-- NAV INDEX — auto-generated symbol map (refresh via the navindex skill: https://github.com/Codyte/navindex) -->
<!--   L28      55B  navindex — navigation indexes for large codebases -->
<!--   L30     1.7K  Twin skill: onecall (and companion: handoff) -->
<!--   L55     2.2K  Why this exists -->
<!--   L85     1.3K  When to READ an index (do this first) -->
<!--   L104    1.2K  When to GENERATE / REFRESH -->
<!--   L127    4.4K  How to run -->
<!--   L190    419B  Proof / sanity check -->
<!--   L198    969B  Housekeeping -->
<!-- ======================= END NAV INDEX ======================= -->

# navindex — navigation indexes for large codebases

## Twin skill: onecall (and companion: handoff)

`navindex` and [Codyte/onecall](https://github.com/Codyte/onecall.git) are **twin skills**:
- `navindex` provides persistent headers + `__navi__.md` maps **and** a pure in-memory `outline()`
  API (`--outline`) covering code, Markdown, `git diff`, `grep`/`rg`, JSON, and sectioned logs.
- `onecall` (`oc.py` + `hooks/posttool.py`) calls `navindex.outline()` automatically whenever a
  shell output spills/overflows or when a large unindexed file (> 400 lines) is read, injecting a
  compact line map (≤ 900 B) so the agent jumps directly to the right slice without an extra turn.
- **If `onecall` is missing on this machine:** install and wire it once from git:
  ```
  git clone https://github.com/Codyte/onecall.git "$HOME/.agents/skills/onecall"
  python "$HOME/.agents/skills/onecall/scripts/install.py"
  ```
  Reuse `~/.agents/skills/onecall` if present; never clone a duplicate copy per host.

To save/resume work across sessions, use [Codyte/handoff](https://github.com/Codyte/handoff.git).
Reuse `~/.agents/skills/handoff` if present. If missing and needed, install with
`git clone https://github.com/Codyte/handoff.git "$HOME/.agents/skills/handoff"`, then read its
`SKILL.md` for hook setup. On Windows the shared root is `$HOME\.agents\skills`; create it if
absent. Never overwrite an existing directory or clone a separate copy per host; use a supported
discovery path or junction. If unavailable, write a brief manual state note. Navindex itself is
available at [Codyte/navindex](https://github.com/Codyte/navindex.git), normally checked out at
`~/.agents/skills/navindex`. Load handoff only when session continuity is needed; indexing alone
does not require it.

## Why this exists

Reading a 2000-line file or grepping blindly across an unfamiliar folder burns context and time.
NAV INDEX fixes that with three compact, always-accurate artifacts forming a **2-read navigation
model**: the root tree tells you *which folder*, the folder map tells you *which line*.

- **Root tree (`__navi__.md` at the repo root)** — a global index: every folder below → the files
  it holds (names + line counts, NO symbols) and a clickable pointer to that folder's own map. One
  read shows the whole repo layout and which folder map to open next. Written only on a repo-root
  run.
- **Folder map (`__navi__.md`, one per *substantial* folder)** — lists code files with their symbol
  outline; Markdown only with the line range of its in-file NAV header; other text only by name/size.
  It never duplicates document headings. A breadcrumb points back to the root tree. Folders of trivial
  stubs (no extracted symbols and nothing past `--threshold`) get **no** map — they're listed in the
  root tree instead, and any stale map left behind by a prior run in the folders it walks is auto-deleted. This keeps deep,
  narrow trees (e.g. one tiny `main.ps1` per leaf) from spawning hundreds of near-empty maps.
- **In-file header** — a comment block at the top of a large source file, or after Markdown YAML
  front matter, mapping `line number → bytes up to the next entry → symbol/heading`
  (`L42  1.9K  Why this exists`), so a section's `sed` is sized before it runs. Maps and the root
  tree tag only files a whole read would blow the ~30 KB tool cap on (`48K`) or whose single lines
  exceed 1 000 chars (`wide`: `grep` there needs `| cut -c1-N`); ordinary files stay untagged. An
  agent that reads only the first ~40 lines instantly knows where everything is.

To find a function deep in the tree: read the **root tree** (locate its folder) → read that
**folder map** (locate its line) → open the file. Two index reads, no blind grep.

Both are **generated from the code**, so they never drift if you regenerate them after changes.
The whole point is accuracy: a stale index is worse than none, because it sends you to the wrong
line. That is why the discipline below ties regeneration to the moments code structure changes.

## When to READ an index (do this first)

- **To locate anything in an unfamiliar repo**, read the **root `__navi__.md` tree first** — it
  lists every folder and its files in one read, so you know exactly which folder map to open next.
- **Before a broad search or exploring an unfamiliar area**, read that folder's `__navi__.md` if
  one exists. It orients you in a single read — which file holds what, and at which lines — so you
  can open exactly the right file/lines instead of fanning out with grep.
- **When opening a large file**, read its NAV INDEX header (the top comment block) first and jump
  straight to the line you need.
- **Read the range in the same call that finds it.** The map (or the NAV header) says *where*; the
  `sed -n` of that range belongs in the same call, not the next one — a line number fetched in one
  call and spent in the next is the most common way one question turns into three calls.
- **Prefer a text anchor to a pasted number.** `sed -n '/^## Section/,/^## /p'` survives a
  regenerated header and an edited file; `sed -n '120,160p'` returns the wrong lines, or none, the
  moment the file moves under it — and it fails silently.

If a `__navi__.md` looks out of date (line numbers don't match, files missing), regenerate it
(below) rather than trusting it.

## When to GENERATE / REFRESH

Regenerate right after the code structure changes, so the index stays trustworthy:

- **After substantially editing or creating a source or Markdown file** → refresh its header so its
  line numbers are correct again. Small edits that don't move symbols don't need it; anything that
  shifts where functions live does.
- **After structural changes in a folder** (added / removed / moved files, renamed symbols, a big
  refactor) → regenerate that folder's `__navi__.md` (this also refreshes headers on large files
  in one pass).

By convention, a substantially edited/created source file and every Markdown file should carry a
NAV INDEX header, and each large area should have a current `__navi__.md`.

**Or stop remembering: install the pre-commit hook once per repo** —
```
python <skill>/scripts/navindex.py --install-hook
```
Every commit then auto-refreshes headers on staged source/Markdown files (code only when already
headered or at/above `--threshold`; Markdown always) and re-stages them, so committed headers cannot
go stale. Delete `.git/hooks/pre-commit` to uninstall; a foreign pre-commit hook is never
overwritten. Folder maps still need a manual folder run after structural changes.

## How to run

One bundled script, `scripts/navindex.py`, does both jobs — it **auto-detects the mode from the
positional argument**: a file → refresh that file's header; a folder (or nothing) → build that
folder's `__navi__.md` and refresh headers inside it. **Run from the repository root** — the tool
detects the repo root from your current directory (nearest ancestor with a `.git`), and that's
where it writes its cache and computes paths. Invoke by the script's path inside this skill
(substitute the real skill path for `<skill>`):

**Refresh one (or more) file's header** — pass file paths (any size; idempotent):
```
python <skill>/scripts/navindex.py path/to/file.py [more.py ...]
```
Supported code: `.py`, `.js`, `.mjs`, `.cjs`, `.jsx`, `.ts`, `.tsx`, `.go`, `.ps1`, `.psm1`, `.cs`, `.rs`, `.sql`, `.sh`, `.bash`, `.st`, `.scl`.
Markdown `.md` receives a hidden HTML-comment header for `#`/`##`; maps show only its NAV range.
`README.md`, `CONTRIBUTING.md`, `LICENSE`/`LICENSE.md`, and `SECURITY.md` are always header-exempt.

**Refresh a whole folder** — pass a directory; regenerates `__navi__.md` and refreshes headers on
large files in one pass:
```
python <skill>/scripts/navindex.py backend/src --depth 4
```
Pass no argument to map the whole repo from its root.

**Read-only in-memory outline** — print a compact line map of any file or stdin without touching disk (what `onecall` calls on cuts/overflows):
```
python <skill>/scripts/navindex.py --outline path/to/big.py --max-bytes 900
```

Flags (folder mode only unless noted):

| Flag | Default | Meaning |
|------|---------|---------|
| `paths` (positional) | repo root | a folder to map, OR file(s) to header-refresh |
| `--outline` | off | **[read-only]** print a compact in-memory line map of a file (or `-` for stdin) without modifying disk; supports code, Markdown, `git diff`/`log`, `grep`, JSON, and test/build/sectioned logs |
| `--find PATTERN` | — | **[read-only]** search indexed symbols across `.navindex-cache.json` (or live walk), printing `file:Lline  symbol` |
| `--slice FILE SYMS` | — | **[read-only]** extract exact line range(s) for comma-separated symbol(s) in `FILE` |
| `--context SYMBOL` | — | **[read-only]** locate definition(s), slice body, and gather up to 10 references |
| `--max-bytes N` | 1000 / 4000 / 9000 | `[--outline / --find / --slice / --context]` max UTF-8 bytes of printed output |
| `--max-entries N` | 25 | `[--outline]` max entries in the printed map |
| `--md-depth N` | 2 | `[file/folder]` Markdown depth: `2` (adaptive `###` on >6 KB sections) or `3` (all `###`) |
| `--check` | off | **[read-only]** scan without writing; exit 1 if any header or `__navi__.md` would change |
| `--include-autosynced` | off | also update/insert headers in `AUTO-SYNCED` files (default: skip them) |
| `--cap N` | 30000 | byte threshold for heft size tags in maps (e.g. `10000` for Antigravity) |
| `--depth N` | 6 | how many subfolder levels to recurse (0 = root only). **Ignored on a repo-root run** — the global tree is always built full-depth so deep trees aren't silently truncated |
| `--threshold N` | 300 | minimum line count for a file to get a new in-file header; an existing header is always refreshed |
| `--min-lines N` | 0 | skip files shorter than N lines entirely (not even mapped) — drop trivial files |
| `--max-lines N` | 8000 | skip files longer than N lines (generated/huge) |
| `--map-only` | off | only (re)build `__navi__.md`, don't touch any headers |
| `--no-map` | off | only refresh headers, don't write `__navi__.md` |
| `--install-hook` | — | install a git pre-commit hook in the current repo (see above) |
| `--auto` | off | file mode: only touch files already carrying a header or at/above `--threshold` — what the hook passes |

The three line-count gates work together: a file is **considered** only when `--min-lines ≤ its
length ≤ --max-lines`; considered Markdown always gets a header, while code needs `--threshold` or an existing header.
(File mode — passing a path explicitly — always builds the header, ignoring these
gates, because you asked for that file by name.)

Folder mode is **cache-aware**: it reads a body-hash of each file from
`<repo_root>/.navindex-cache.json` and skips the header rewrite for unchanged files, so re-running
across a large tree is cheap. Only a repo-root run writes that cache; a folder run writes nothing
outside its folder. The output line `headers refreshed=R skipped=S` tells you what it did.

## Proof / sanity check

Both scripts are idempotent — re-running produces an identical file (the header is stripped and
rebuilt, not stacked). After generating, you can confirm the result is sound by re-running the
same command: a folder run should report `refreshed=0` for files you didn't change, and a
language compile/lint (e.g. `python -m compileall <dir>`) should still pass, since headers are
only comments.

## Housekeeping

- **Commit** the `__navi__.md` maps and the in-file headers — they're part of the source.
- **Don't commit** `.navindex-cache.json` — it's a disposable local cache. Add it to
  `.gitignore`.
- The driver never indexes: `node_modules`, `.git`, build/dist output, virtualenvs,
  `cache`/`.cache` and other caches, `migrations`/`alembic`, `vendor`, `volumes`, dotfolders,
  dotfiles, content-addressed cache blobs (sha-named files like `<hex>.json`), generated/minified
  bundles (`*.min.js`, `*.bundle.js`, `*.module.js`), `.env` files, or files over 8000 lines. Files
  carrying `AUTO-SYNCED` in their first 15 lines are skipped for header updates by default (pass
  `--include-autosynced` to opt in). If a symbol you expect is missing, see
  `references/internals.md` for the exact extraction rules.

For the precise symbol-extraction rules per language, the skip list rationale, and how the cache
hash is computed, read `references/internals.md`.
