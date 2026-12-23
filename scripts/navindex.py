"""navindex — one universal NAV INDEX tool (per-file headers + folder maps).

Two modes, auto-detected from the positional argument:
  • FILE mode   — pass one or more files → refresh each file's NAV INDEX header (any size).
  • FOLDER mode — pass a single folder (or nothing → repo root) → (re)build that folder's
                  __navi__.md map AND refresh headers on large files in one pass.

Portable: the repo root is detected from the current working directory (nearest ancestor with a
.git, else CWD) — NOT from where this script lives — so the bundled skill works in any repo. Run
it from inside the target repo.

Idempotent: re-running rebuilds the header/map in place (the old block is stripped first), so it
never stacks. Supported code: .py, .js/.mjs/.cjs/.jsx/.ts/.tsx, .go, .ps1, .cs.

Gitignored paths are skipped in a git repo (one `git ls-files` call per run) — a generated map
must not leak the contents of folders the repo deliberately keeps out. `--include-ignored` opts out.

Usage:
  python navindex.py path/to/file.py [more.py ...]        # FILE mode
  python navindex.py backend/src --depth 4                # FOLDER mode
  python navindex.py                                       # FOLDER mode on the repo root
  python navindex.py --install-hook                        # pre-commit hook: headers never stale
Folder flags: --depth N (recursion, default 6) · --threshold N (min lines for a header,
default 300) · --min-lines N (skip files shorter than N entirely, default 0) · --max-lines N
(skip files longer than N — generated/huge, default 8000) · --map-only (only __navi__.md) ·
--no-map (only headers) · --include-ignored (map gitignored paths too). File flags: --auto (only
files already carrying a header or at/above --threshold — what the pre-commit hook passes).
"""
# ====================== BEGIN NAV INDEX ======================
# NAV INDEX — auto-generated symbol map (refresh via the navindex skill: https://github.com/Codyte/navindex)
#   L122     44B  REPO
#   L123     90B  TOP
#   L124    138B  HEADER_EXEMPT_DOCS
#   L127     82B  per-file core
#   L129    273B  comment_token
#   L137    117B  header_exempt
#   L141    409B  is_generated
#   L147    438B  is_auto_synced
#   L156    102B  comment_line
#   L159    652B  file_eol
#   L175    160B  JS_KW
#   L178    233B  _go_receiver_name
#   L183     95B  CS_KW
#   L184    544B  CS_MOD
#   L190     90B  CS_TYPE
#   L191     92B  CS_METHOD
#   L192    100B  CS_PROP
#   L193    766B  CS_CASE
#   L202     49B  CS_CASE_VERB
#   L203     63B  CS_SWITCH_ARM
#   L206    904B  _peek_multiline_sig
#   L231    191B  _TS_ML_METHOD
#   L235    141B  _CS_ML_METHOD
#   L240    469B  _has_conflict_markers
#   L255     10K  symbols
#   L423    1.4K  docstring_end
#   L456    1.3K  strip_old
#   L483    489B  strip_headers
#   L495    434B  nav_header_range
#   L506    204B  _size
#   L511    389B  heft
#   L518    3.8K  build
#   L590     82B  folder driver
#   L592    154B  CODE_EXT
#   L594    362B  SKIP_DIRS
#   L598     94B  CACHE_VER
#   L599     98B  HASHFILE
#   L600     67B  MAX_LINES
#   L601    144B  DOC_EXT
#   L603     25B  MAP_NAME
#   L604     37B  CACHE_NAME
#   L606    158B  _is_vendor
#   L610    495B  find_repo_root
#   L623    2.0K  doc_symbols
#   L670    492B  body_hash
#   L681    1.1K  git_ignored
#   L701   1017B  scoped_dirs
#   L723    1.0K  walk
#   L743    7.4K  run_folder
#   L888    377B  _is_generated_map
#   L898    818B  cleanup_stale_maps
#   L916    479B  _is_detailed
#   L923    2.0K  write_map
#   L957     64B  _STAMP
#   L959    672B  _write_if_changed
#   L975    1.6K  write_tree
#   L1001    84B  pre-commit hook
#   L1003    42B  HOOK_MARK
#   L1005   896B  _wants_header
#   L1021   3.7K  install_hook
#   L1086    86B  in-memory outline
#   L1088    51B  _DIFF_RE
#   L1089    68B  _GREP_RE
#   L1090    60B  _JSON_KEY_RE
#   L1091    62B  _JSON_ARR_OBJ_RE
#   L1092   115B  _JSON_ITEM_FIELD_RE
#   L1093    68B  _GIT_COMMIT_RE
#   L1094    61B  _GIT_ONELINE_RE
#   L1095   159B  _BUILD_ERR_RE
#   L1099   167B  _BUILD_SUM_RE
#   L1103   154B  _TEST_FAIL_RE
#   L1106   264B  _TEST_SUM_RE
#   L1110    74B  _SEC_RE
#   L1111    75B  _ERR_RE
#   L1112   319B  _SECRET_RES
#   L1120   100B  _redact_secrets
#   L1126   417B  _looks_like_json
#   L1139   522B  _json_item_label
#   L1153   2.3K  _guess_kind
#   L1203    10K  outline
#   L1449   1.4K  _iter_indexed_symbols
#   L1485   1.1K  find_symbols
#   L1518   957B  _match_symbol_ranges
#   L1543   1.8K  slice_symbols
#   L1592   4.0K  context_symbol
#   L1699    79B  entrypoint
#   L1701   7.6K  main
# ======================= END NAV INDEX =======================

import argparse, hashlib, json, os, re, subprocess, sys, datetime

REPO = "https://github.com/Codyte/navindex"
TOP = f"NAV INDEX — auto-generated symbol map (refresh via the navindex skill: {REPO})"
HEADER_EXEMPT_DOCS = frozenset({"readme.md", "contributing.md", "license", "license.md",
                                "security.md"})

# ---------------------------------------------------------------- per-file core

def comment_token(path):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".md":
        return "<!--"
    if ext == ".sql":
        return "--"
    return "//" if ext in (".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx", ".go", ".cs", ".rs", ".st", ".scl") else "#"

def header_exempt(path):
    b = os.path.basename(path).lower()
    return b in HEADER_EXEMPT_DOCS or b == MAP_NAME

def is_generated(lines, path):
    """Generator output: `@generated` or both "generated" and "do not edit" in the first 5 lines.
    Such a file never gets an in-file header; a folder or --auto run removes a stale one."""
    head = " ".join(strip_headers(lines, path)[:5]).lower()  # a NAV header would push the marker down
    return "@generated" in head or ("generated" in head and "do not edit" in head)

def is_auto_synced(lines, path=None):
    """True if 'AUTO-SYNCED' (case-insensitive) appears in the first 15 lines (raw or after
    stripping any existing NAV INDEX header). Synced files are left untouched by default."""
    if any("auto-synced" in ln.lower() for ln in lines[:15]):
        return True
    if path is not None:
        return any("auto-synced" in ln.lower() for ln in strip_headers(lines, path)[:15])
    return False

def comment_line(tok, body):
    return f"<!-- {body} -->\n" if tok == "<!--" else f"{tok} {body}\n"

def file_eol(path):
    """'\\r\\n' if the file's dominant (or tied-first) line break is CRLF, else '\\n'. Rewrites
    must keep the original EOL: open(..., 'w') without newline= translates \\n -> os.linesep,
    which would CRLF-ify an LF repo on Windows and turn a header refresh into a whole-file diff."""
    try:
        with open(path, "rb") as f:
            chunk = f.read(65536)
    except OSError:
        return "\n"
    crlf = chunk.count(b"\r\n")
    lf = chunk.count(b"\n") - crlf
    if crlf != lf:
        return "\r\n" if crlf > lf else "\n"
    j = chunk.find(b"\n")
    return "\r\n" if j > 0 and chunk[j - 1:j] == b"\r" else "\n"

JS_KW = {"if", "for", "while", "switch", "catch", "return", "else", "do", "try",
         "new", "function", "typeof", "await", "yield"}  # never method names

def _go_receiver_name(spec):
    """Return the base receiver type from `r *Runner`, `*Runner`, or `p Pair[T]`."""
    m = re.search(r"(?:^|\s)\*?([A-Za-z_]\w*)(?:\s*\[[^]]+\])?\s*$", spec.strip())
    return m.group(1) if m else ""

CS_KW = JS_KW | {"foreach", "using", "lock", "fixed", "when", "throw", "checked", "unchecked"}
CS_MOD = (r"(?:(?:public|private|protected|internal|static|virtual|override|abstract|sealed|"
          r"async|extern|unsafe|new|partial|readonly|const|event|volatile)\s+)")
# A member line must carry at least one modifier (CS_MOD+), which is what keeps statements
# (`if (x)`, `foreach (var y in z)`) out — they live deeper than the member indent anyway, but
# the modifier is the cheap structural guard. `[^()=]*?` = the return type: barring '=' stops
# `static readonly Regex Rx = new Regex(...)` from being read as a method named Regex.
CS_TYPE = re.compile(r"^\s*" + CS_MOD + r"*(class|struct|interface|enum|record)\s+(\w+)")
CS_METHOD = re.compile(r"^\s*" + CS_MOD + r"+(?:[^()=]*?\s+)?(\w+)\s*(?:<[^<>()]*>)?\s*\(")
CS_PROP = re.compile(r"^\s*" + CS_MOD + r"+(?:[^()=]*?\s+)?(\w+)\s*(?:\{\s*(?:get|set|init)\b|=>)")
CS_CASE = re.compile(r'^\s*case\s+"([^"]+)":')  # string-literal dispatch (CLI verb tables)
# Only all-lowercase literals index: a CLI verb is lowercase by universal convention
# (`list-blocks`, `gen-profinet`), while a switch over data values carries capitals
# (`case "Coil"`, `case "BOOL"`, `case "LEITURA_ALTA"`) and is not a navigation target.
# Measured on a 10.7k-line C# CLI: keeps 77/77 real verbs, drops all 25 data cases.
# ponytail: convention bet, not a parse — a repo dispatching on PascalCase literals
# (`case "OrderPlaced":`, event routing) loses those from the index. Only the case
# labels; methods/types are unaffected. Fix if it ever bites: also accept PascalCase
# of 2+ words, which keeps single-word data values (`Coil`, `Move`, `Eq`) out.
CS_CASE_VERB = re.compile(r"^[a-z][a-z0-9_-]*$")
CS_SWITCH_ARM = re.compile(r'^\s*"([a-z][a-z0-9_-]*)"\s*=>')


def _peek_multiline_sig(lines, idx_1based, rx):
    """Join line `idx_1based` with up to 4 following lines when '(' isn't closed on the first line."""
    cur = lines[idx_1based - 1].rstrip("\r\n")
    if "(" not in cur or ")" in cur[cur.find("("):]:
        return None
    buf = [cur]
    for k in range(idx_1based, min(len(lines), idx_1based + 4)):
        nxt = lines[k].strip()
        if not nxt:
            break
        buf.append(nxt)
        joined = " ".join(buf)
        if ")" in joined[joined.find("("):]:
            m = rx.match(joined)
            if m:
                return m
            # C# Allman style places `{` on the line right after `)`
            if k + 1 < len(lines) and lines[k + 1].lstrip().startswith(("{", "=>")):
                m = rx.match(joined + " " + lines[k + 1].strip())
                if m:
                    return m
            break
    return None


_TS_ML_METHOD = re.compile(
    r"^\s+(?:(?:public|private|protected|static|readonly|async|get|set|override|abstract)\s+)*"
    r"(\w+)\s*(?:<[^<>()]*>)?\s*\(.*\)\s*(?::[^;{}]+)?(?:\{|=>)"
)
_CS_ML_METHOD = re.compile(
    r"^\s*" + CS_MOD + r"+(?:[^()=]*?\s+)?(\w+)\s*(?:<[^<>()]*>)?\s*\(.*\)\s*(?:where\s+[^{}=;]+)?(?:\{|=>)"
)


def _has_conflict_markers(lines):
    """True if lines contain git merge conflict markers (avoids false positives on MD '=======')."""
    has_s = has_m = has_e = False
    for ln in lines:
        if ln.startswith("<<<<<<< "):
            has_s = True
        elif ln.rstrip("\r\n") == "=======":
            has_m = True
        elif ln.startswith(">>>>>>> "):
            has_e = True
        if has_s and has_m and has_e:
            return True
    return False


def symbols(lines, ext, md_depth=2):
    if ext == ".md":
        return doc_symbols(lines, ext, md_depth=md_depth)
    out = []
    in_class = False   # inside a top-level class/impl body → members index as ".name"
    m_indent = None    # member indent = indent of the FIRST non-blank line after `class`;
                       # only lines at exactly that indent are members, so statements inside
                       # method bodies (always deeper) can never false-positive as methods.
    pending_dec = None  # (line_no, "@decorator") for Python decorator + def fusion (F34)
    for i, ln in enumerate(lines, 1):
        s = ln.rstrip("\r\n")
        ind = len(s) - len(s.lstrip())
        if in_class and s.strip() and m_indent is None and not (ext in (".cs", ".rs") and s.strip() == "{"):
            m_indent = ind  # C#/Rust: the brace under `class`/`impl` sits at the outer indent
        if ext in (".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx"):
            m = (re.match(r"^export default (?:abstract )?class (\w+)", s)
                 or re.match(r"^(?:export )?(?:abstract )?class (\w+)", s))
            if m:
                out.append((i, "class " + m.group(1))); in_class, m_indent = True, None; continue
            if s and not s[0].isspace() and not s.startswith("//"):
                in_class, m_indent = False, None  # any other column-0 code ends the class body
            m = (re.match(r"^export default (?:async )?function (\w+)", s) or re.match(r"^export (?:async )?function (\w+)", s)
                 or re.match(r"^export const (\w+)", s) or re.match(r"^(?:async )?function (\w+)", s)
                 or re.match(r"^const (\w+) = ", s)
                 or re.match(r"^(?:export )?(?:declare )?(?:interface|enum) (\w+)", s)
                 or re.match(r"^(?:export )?type (\w+) *=", s))
            if m: out.append((i, m.group(1)))
            elif re.match(r"^export default ", s): out.append((i, "export default"))
            elif in_class and ind == m_indent and (
                    (mm := re.match(r"^\s+(?:(?:public|private|protected|static|readonly|async|get|set|override|abstract)\s+)*(\w+)\s*\([^)]*\)[^;{}]*\{[\s}]*$", s))
                    or (mm := re.match(r"^\s+(?:(?:public|private|protected|static|readonly)\s+)*(\w+)\s*=\s*(?:async\s*)?\(", s))
                    or (mm := _peek_multiline_sig(lines, i, _TS_ML_METHOD))):
                if mm.group(1) not in JS_KW: out.append((i, "." + mm.group(1)))
            elif re.match(r"^// ?[-=]{3,}", s):
                lbl = s.lstrip("/ -=")[:70]
                if lbl: out.append((i, lbl))  # drop banners that are only dashes/equals (empty label)
        elif ext == ".go":
            m = re.match(r"^type\s+([A-Za-z_]\w*)\b", s)
            if m:
                out.append((i, "type " + m.group(1)))
                continue
            m = re.match(r"^func\s+\(([^)]*)\)\s+([A-Za-z_]\w*)\s*\(", s)
            if m:
                receiver = _go_receiver_name(m.group(1))
                out.append((i, f"{receiver}.{m.group(2)}" if receiver else m.group(2)))
            elif (m := re.match(r"^func\s+([A-Za-z_]\w*)\s*(?:\[[^]]+\]\s*)?\(", s)):
                out.append((i, m.group(1)))
            elif re.match(r"^// ?[-=]{3,}", s):
                lbl = s.lstrip("/ -=")[:70]
                if lbl: out.append((i, lbl))
        elif ext == ".cs":
            m = CS_TYPE.match(s)
            if m:
                out.append((i, f"{m.group(1)} {m.group(2)}"))
                # A NESTED type keeps the outer member indent: resetting it here would make every
                # member after the nested class measure against the nested body and vanish.
                if m_indent is None or ind < m_indent:
                    in_class, m_indent = True, None
                continue
            if in_class and ind == m_indent and (
                    (mm := CS_METHOD.match(s)) or (mm := CS_PROP.match(s))
                    or (mm := _peek_multiline_sig(lines, i, _CS_ML_METHOD))):
                if mm.group(1) not in CS_KW: out.append((i, "." + mm.group(1)))
            elif (mm := CS_CASE.match(s)) and CS_CASE_VERB.match(mm.group(1)):
                # `case "verb":` is the jump target in a CLI dispatch switch, wherever it is
                # nested — so this one is NOT gated on the member indent.
                out.append((i, f'case "{mm.group(1)}"'))
            elif (mm := CS_SWITCH_ARM.match(s)) and CS_CASE_VERB.match(mm.group(1)):
                out.append((i, f'"{mm.group(1)}" =>'))
            elif (mm := re.match(r"^\s*#region\s+(.+)$", s)):
                lbl = mm.group(1).strip()[:70]
                if lbl: out.append((i, lbl))
            elif re.match(r"^\s*// ?[-=]{3,}", s):
                lbl = s.strip().lstrip("/ -=").rstrip(" -=")[:70]
                if lbl: out.append((i, lbl))
        elif ext in (".ps1", ".psm1"):
            m = re.match(r"^\s*function\s+([\w-]+)", s, re.I)
            if m: out.append((i, m.group(1)))
            # NOTE: bare `param(` blocks are intentionally NOT indexed — they're not jump targets
            # (the function name above them is), and every function has one, so they flood the map.
            elif re.match(r"^class\s+([\w-]+)", s, re.I):
                # ponytail: PS class methods not indexed — rare; add member matching if a repo needs it
                out.append((i, "class " + re.match(r"^class\s+([\w-]+)", s, re.I).group(1)))
            elif re.match(r"^#\s?[-=]{3,}", s):
                lbl = s.lstrip("# -=")[:70]
                if lbl: out.append((i, lbl))
        elif ext == ".rs":
            m = re.match(r"^(?:pub(?:\([^)]*\))?\s+)?(?:unsafe\s+)?(struct|enum|trait)\s+([A-Za-z_]\w*)", s)
            if m:
                out.append((i, f"{m.group(1)} {m.group(2)}"))
                in_class, m_indent = False, None
                continue
            m = re.match(r"^(?:unsafe\s+)?impl(?:<[^>]*>)?\s+(?:([A-Za-z_]\w*(?:<[^>]*>)?)\s+for\s+)?([A-Za-z_]\w*)", s)
            if m:
                lbl = f"impl {m.group(1)} for {m.group(2)}" if m.group(1) else f"impl {m.group(2)}"
                out.append((i, lbl[:70]))
                in_class, m_indent = True, None
                continue
            if s and not s[0].isspace() and not s.startswith(("//", "#[")):
                in_class, m_indent = False, None
            if (m := re.match(r"^(?:pub(?:\([^)]*\))?\s+)?(?:async\s+|unsafe\s+|const\s+|extern(?:\s+\"[^\"]*\")?\s+)*fn\s+([A-Za-z_]\w*)", s)):
                out.append((i, m.group(1)))
            elif in_class and ind == m_indent and (mm := re.match(r"^\s+(?:pub(?:\([^)]*\))?\s+)?(?:async\s+|unsafe\s+|const\s+)*fn\s+([A-Za-z_]\w*)", s)):
                out.append((i, "." + mm.group(1)))
            elif re.match(r"^// ?[-=]{3,}", s):
                lbl = s.lstrip("/ -=")[:70]
                if lbl: out.append((i, lbl))
        elif ext == ".sql":
            m = re.match(
                r"^\s*CREATE\s+(?:OR\s+REPLACE\s+)?(?:UNIQUE\s+|TEMP(?:ORARY)?\s+)?"
                r"(TABLE|VIEW|FUNCTION|PROCEDURE|INDEX)\s+(?:IF\s+NOT\s+EXISTS\s+)?"
                r"([A-Za-z_\"`\[]\S*?)(?:\s*\(|\s+ON\b|\s+AS\b|\s*;|\s*$)",
                s, re.I,
            )
            if m:
                out.append((i, f"{m.group(1).upper()} {m.group(2).rstrip('(')}"[:70]))
            elif re.match(r"^\s*--\s?[-=]{3,}", s):
                lbl = s.strip().lstrip("- =")[:70]
                if lbl: out.append((i, lbl))
        elif ext in (".sh", ".bash"):
            m = (re.match(r"^\s*function\s+([A-Za-z_][\w-]*)\s*(?:\(\s*\))?\s*(?:\{|$)", s)
                 or re.match(r"^\s*([A-Za-z_][\w-]*)\s*\(\s*\)\s*(?:\{|$)", s))
            if m and m.group(1) not in JS_KW:
                out.append((i, m.group(1)))
            elif re.match(r"^# ?[-=]{3,}", s):
                lbl = s.lstrip("# -=")[:70]
                if lbl: out.append((i, lbl))
        elif ext in (".st", ".scl"):
            m = re.match(r"^\s*(FUNCTION_BLOCK|FUNCTION|PROGRAM|TYPE|VAR_GLOBAL)\b(?:\s+([A-Za-z_]\w*))?", s, re.I)
            if m:
                lbl = f"{m.group(1).upper()} {m.group(2)}" if m.group(2) else m.group(1).upper()
                out.append((i, lbl[:70]))
            elif re.match(r"^\s*// ?[-=]{3,}", s):
                lbl = s.strip().lstrip("/ -=")[:70]
                if lbl: out.append((i, lbl))
        else:
            m = re.match(r"^(async def|def|class) (\w+)", s)
            if m:
                if pending_dec is not None and m.group(1) in ("def", "async def"):
                    d_ln, d_txt = pending_dec
                    out.append((d_ln, f"{m.group(2)} ({d_txt})"[:70]))
                    pending_dec = None
                else:
                    pending_dec = None
                    out.append((i, m.group(2)))
                in_class, m_indent = (m.group(1) == "class"), None
                continue
            if s.startswith("@") and not s[0].isspace():
                pending_dec = (pending_dec[0] if pending_dec else i, s.strip())
                in_class, m_indent = False, None
                continue
            if pending_dec is not None:
                # Non-def followed a decorator: emit only if it was a route decorator
                if re.match(r"^@\w[\w.]*\.(?:get|post|put|patch|delete|head|options|websocket|route)\(", pending_dec[1]):
                    out.append((pending_dec[0], pending_dec[1][:70]))
                pending_dec = None
            if s and s[0] not in " \t#@":
                in_class, m_indent = False, None  # column-0 code (not comment/decorator) ends the class
            if in_class and ind == m_indent and (mm := re.match(r"^\s+(?:async def|def) (\w+)", s)):
                out.append((i, "." + mm.group(1)))
            elif re.match(r"^# ?[-=]{3,}", s):
                lbl = s.lstrip("# -=")[:70]
                if lbl: out.append((i, lbl))  # drop banners that strip to empty
            elif re.match(r"^[A-Z_][A-Z0-9_]{2,} = ", s): out.append((i, s.split("=")[0].strip()))
    if pending_dec is not None and re.match(r"^@\w[\w.]*\.(?:get|post|put|patch|delete|head|options|websocket|route)\(", pending_dec[1]):
        out.append((pending_dec[0], pending_dec[1][:70]))
    return out

def docstring_end(lines, ext):
    """Index (0-based) right after a leading module docstring / banner comment."""
    i = 0
    if lines and lines[0].startswith("#!"): i = 1
    if ext == ".md" and lines and lines[0].strip() == "---":
        for j in range(1, len(lines)):
            if lines[j].strip() == "---":
                end = j + 1
                return end + 1 if end < len(lines) and not lines[end].strip() else end
        return 0
    if ext == ".go":
        # Build constraints and package documentation must stay before `package`; inserting the
        # header after the package clause preserves both Go semantics and godoc association.
        for j, line in enumerate(lines):
            if re.match(r"^package\s+[A-Za-z_]\w*\s*$", line.rstrip("\r\n")):
                return j + 2 if j + 1 < len(lines) and not lines[j + 1].strip() else j + 1
        return 0
    if ext in (".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx", ".cs", ".rs", ".st", ".scl"):
        if i < len(lines) and lines[i].lstrip().startswith("/*"):
            while i < len(lines) and "*/" not in lines[i]: i += 1
            i += 1
        return i
    q = None
    if i < len(lines):
        st = lines[i].lstrip()
        if st.startswith('"""') or st.startswith("'''"):
            q = st[:3]
            if st.count(q) >= 2 and len(st.strip()) > 3: return i + 1
            i += 1
            while i < len(lines) and q not in lines[i]: i += 1
            return i + 1
    return i

def strip_old(lines, tok):
    # Marker lines are `<tok> ==== BEGIN/END NAV INDEX ====`. A symbol ENTRY that mentions the
    # marker (`<tok>   L60    END NAV INDEX ...`) must NOT match, or the strip truncates
    # mid-header and leaves the tail behind as an orphan block that stacks forever.
    def marker(ln, kind):
        return (ln.startswith(tok) and f"{kind} NAV INDEX" in ln
                and ln[len(tok):].lstrip().startswith("="))
    while True:
        start = end = None
        for i, ln in enumerate(lines):
            if start is None and marker(ln, "BEGIN"): start = i
            if marker(ln, "END"): end = i; break
        if end is None: return lines
        if start is None or start > end:
            # orphan tail (END without BEGIN, left by older buggy strips): walk back over
            # its entry/title lines so the whole block dies, not just the END line
            start = end
            while start > 0:
                p = lines[start - 1]
                body = p[len(tok):].lstrip() if p.startswith(tok) else None
                if body is not None and (re.match(r"L\d+\s", body) or "NAV INDEX" in p):
                    start -= 1
                else:
                    break
        del lines[start:end + 1]
        if start < len(lines) and lines[start].strip() == "": del lines[start]

def strip_headers(lines, path):
    """Remove current and legacy NAV blocks for a file.

    Markdown used ``#`` before gaining hidden HTML-comment headers, so refreshes must clean both
    forms. The marker text is navindex-specific, avoiding accidental removal of ordinary headings.
    """
    tokens = ("<!--", "#") if os.path.splitext(path)[1].lower() == ".md" else (comment_token(path),)
    out = list(lines)
    for tok in tokens:
        out = strip_old(out, tok)
    return out

def nav_header_range(lines, tok):
    start = end = None
    for i, line in enumerate(lines, 1):
        body = line[len(tok):].lstrip() if line.startswith(tok) else ""
        if body.startswith("=") and "BEGIN NAV INDEX" in line:
            start = i
        if start and body.startswith("=") and "END NAV INDEX" in line:
            end = i
            break
    return f"NAV L{start}-L{end}" if start and end else "NAV missing"

def _size(b):
    return f"{b}B" if b < 1024 else f"{b / 1024:.1f}K" if b < 10240 else f"{b // 1024}K"

HEAVY_BYTES, WIDE_CHARS = 30000, 1000  # tool-result cap ~30 KB; a wider line breaks `grep` output

def heft(lines, cap=HEAVY_BYTES):
    """'' for an ordinary file; '48K' when it can't be read whole, plus ' wide' when a single line
    is long enough that an uncut grep match alone can blow the tool cap."""
    b = sum(len(l.encode("utf-8")) for l in lines)
    wide = any(len(l) > WIDE_CHARS for l in lines)
    return (_size(b) if b > cap or wide else "") + (" wide" if wide else "")

def build(path, lines=None, explicit=False, check=False, md_depth=2, include_autosynced=False):
    """Insert/refresh the NAV INDEX header on a single file. Idempotent.

    `lines` may be passed (raw readlines, header still present) to avoid re-reading
    when the caller already holds the buffer. When `check=True`, never writes to disk.
    Returns (ok, out_lines): ok=False and out_lines=[] if the file isn't decodable as utf-8."""
    if os.path.splitext(path)[1].lower() not in CODE_EXT + (".md",):
        # an unknown type would get a "#" header, which can be a syntax error there
        print(f"navindex: skip (unsupported type): {path}", file=sys.stderr)
        return False, []
    ext = os.path.splitext(path)[1].lower()
    tok = comment_token(path)
    if lines is None:
        try:
            # utf-8-sig: um BOM lido como utf-8 vira '﻿' na linha 1 — o header seria
            # inserido ANTES dele, deixando o BOM no MEIO do arquivo (quebra o parse do PS)
            with open(path, "r", encoding="utf-8-sig") as f:
                lines = f.readlines()
        except (UnicodeDecodeError, OSError) as e:
            print(f"navindex: skip (not utf-8) {os.path.basename(path)}: {e}", file=sys.stderr)
            return (False, [])
    else:
        lines = [ln.replace("\r\n", "\n") for ln in lines]
    try:
        with open(path, "rb") as f:
            had_bom = f.read(3) == b"\xef\xbb\xbf"
    except OSError:
        had_bom = False
    if lines and lines[0].startswith("﻿"):  # caller read without -sig
        lines[0] = lines[0][1:]
    if _has_conflict_markers(lines):
        print(f"navindex: skip (merge conflict markers): {os.path.basename(path)}", file=sys.stderr)
        return (False, [])
    orig = list(lines)
    if not include_autosynced and is_auto_synced(lines, path):
        if not check:
            print(f"navindex: {os.path.basename(path)} (auto-synced skipped)")
        return (True, orig)
    gen = not explicit and is_generated(lines, path)  # explicit = named by path in file mode (not --auto)
    if gen or header_exempt(path):
        out = strip_headers(lines, path)
        if not check and out != orig:
            with open(path, "w", encoding="utf-8-sig" if had_bom else "utf-8",
                      newline=file_eol(path)) as f:
                f.writelines(out)
        if not check or out != orig:
            print(f"navindex: {os.path.basename(path)} ({'generated' if gen else 'header-exempt'})")
        return (True, out)
    lines = strip_headers(lines, path)
    ins = docstring_end(lines, ext)
    syms = [(n, lbl) for (n, lbl) in symbols(lines, ext, md_depth=md_depth) if n - 1 >= ins and "NAV INDEX" not in lbl]
    block = [comment_line(tok, "=" * 22 + " BEGIN NAV INDEX " + "=" * 22),
             comment_line(tok, TOP)]
    height = len(syms) + 4  # 2 header (begin+title) + each sym + 1 end + 1 trailing blank
    # each entry carries the bytes from its line to the next entry (or EOF): the reader sizes a
    # `sed` of that section before running it, with no `wc` round-trip
    ends = [n for n, _ in syms[1:]] + [len(lines) + 1]
    for (n, lbl), e in zip(syms, ends):
        size = _size(sum(len(l.encode("utf-8")) for l in lines[n - 1:e - 1]))
        block.append(comment_line(tok, f"  L{n + height:<5} {size:>5}  {lbl}"))
    block.append(comment_line(tok, "=" * 23 + " END NAV INDEX " + "=" * 23))
    block.append("\n")
    assert len(block) == height, f"height mismatch {len(block)} vs {height}"
    out = lines[:ins] + block + lines[ins:]
    # preserva o BOM original: PS5 lê utf-8 sem BOM como ANSI (mojibake nos acentos)
    if not check and out != orig:
        with open(path, "w", encoding="utf-8-sig" if had_bom else "utf-8", newline=file_eol(path)) as f:
            f.writelines(out)
    if not check or out != orig:
        print(f"navindex: {os.path.basename(path)} ({len(syms)} symbols)")
    return (True, out)

# ---------------------------------------------------------------- folder driver

CODE_EXT = (".py", ".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx", ".go", ".ps1", ".psm1", ".cs",
            ".rs", ".sql", ".sh", ".bash", ".st", ".scl")
SKIP_DIRS = {"__pycache__", "node_modules", ".git", "dist", "build", ".venv", "venv",
             ".pytest_cache", ".mypy_cache", "migrations", "alembic", "assets", "vendor",
             "volumes",   # 'volumes' = runtime bind-mount data (DB/redis/etc.) — never map
             "cache", ".cache"}  # generated tool caches (e.g. content-addressed AST dumps)
CACHE_VER = 10 # bump when symbol/header extraction changes, to invalidate stale cached lists
HASHFILE = re.compile(r"^[0-9a-f]{32,}\.")  # content-addressed cache artifacts (sha-named blobs)
MAX_LINES = 8000  # default upper cap; overridable via --max-lines
DOC_EXT = {".md", ".json", ".html", ".htm", ".css", ".yml", ".yaml",
           ".txt", ".toml", ".ini", ".cfg"}  # .env intentionally excluded
MAP_NAME = "__navi__.md"
CACHE_NAME = ".navindex-cache.json"

def _is_vendor(path):
    b = os.path.basename(path).lower()
    return b.endswith((".min.js", ".bundle.js", ".module.js")) or b in {"three.js", "chart.js"}

def find_repo_root(start=None):
    """Nearest ancestor of `start` (default CWD) containing a .git entry; else the start dir.
    Detecting from CWD — not __file__ — is what makes the bundled skill portable across repos."""
    base = os.path.abspath(start or os.getcwd())
    cur = base
    while True:
        if os.path.exists(os.path.join(cur, ".git")):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            return base
        cur = parent

def doc_symbols(lines, ext, md_depth=2):
    """Return major Markdown headings for its in-file NAV header, ignoring fenced examples.

    Includes `#`, `##`, numbered `### N.N ...`, plus all `###` when `md_depth >= 3` or
    when the enclosing `##` section exceeds 6000 bytes (F38)."""
    if ext != ".md":
        return []
    major, h3_all, fence = [], [], None
    for i, line in enumerate(lines, 1):
        s = line.rstrip("\r\n")
        marker = re.match(r"^\s{0,3}(`{3,}|~{3,})", s)
        if marker:
            token = marker.group(1)[0]
            fence = None if fence == token else (token if fence is None else fence)
            continue
        if fence is not None:
            continue
        if (m := re.match(r"^\s{0,3}(#{1,2})\s+(.+?)\s*$", s)):
            major.append((i, len(m.group(1)), re.sub(r"\s+#+\s*$", "", m.group(2)).strip()))
        elif (m := re.match(r"^\s{0,3}###\s+(.+?)\s*$", s)):
            title = re.sub(r"\s+#+\s*$", "", m.group(1)).strip()
            if md_depth >= 3 or re.match(r"^\d+\.\d+\s", title):
                major.append((i, 3, title))
            else:
                h3_all.append((i, title))
    if md_depth >= 3 or not h3_all:
        return [(i, lbl) for i, _, lbl in major]

    # Adaptive F38: include ### inside any ## section whose byte span > 6000 B
    offs = [0]
    for ln in lines:
        offs.append(offs[-1] + len(ln.encode("utf-8", "replace")))
    h12 = [(i, lvl) for i, lvl, _ in major if lvl <= 2]
    wide_ranges = []
    for idx, (s_ln, lvl) in enumerate(h12):
        e_ln = h12[idx + 1][0] - 1 if idx + 1 < len(h12) else len(lines)
        if lvl == 2 and (offs[e_ln] - offs[s_ln - 1]) > 6000:
            wide_ranges.append((s_ln, e_ln))
    if not wide_ranges:
        return [(i, lbl) for i, _, lbl in major]
    out = [(i, lbl) for i, _, lbl in major]
    for i, title in h3_all:
        if any(s_ln < i <= e_ln for s_ln, e_ln in wide_ranges):
            out.append((i, title))
    out.sort(key=lambda x: x[0])
    return out

def body_hash(path, lines=None):
    """SHA1 of the file with any NAV INDEX block stripped — stable across header refreshes.
    Pass `lines` (raw readlines) to hash an already-read buffer without re-opening."""
    if lines is None:
        try:
            lines = open(path, encoding="utf-8-sig").readlines()
        except (UnicodeDecodeError, OSError):
            return None
    lines = strip_headers(lines, path)
    return hashlib.sha1("".join(lines).encode("utf-8")).hexdigest()

def git_ignored(rroot):
    """POSIX-relative paths git ignores under `rroot` — a wholly ignored folder collapses to one
    entry with a trailing '/'. ONE subprocess per run: `git check-ignore` per file would be
    thousands of processes. `core.quotePath=false` keeps non-ASCII folder names readable instead
    of octal-escaped, or the prefix match below would never hit them.

    Why this exists: a generated map is committed, so it must not enumerate what the repo
    deliberately keeps out — gitignored payload folders leak names (customer projects, exports)
    into a public repo. Empty set if git is missing or this isn't a repo: mapping a bit too much
    beats crashing."""
    try:
        r = subprocess.run(["git", "-c", "core.quotePath=false", "-C", rroot, "ls-files",
                            "--others", "--ignored", "--exclude-standard", "--directory"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
    except OSError:
        return set()
    if r.returncode != 0:
        return set()
    return {ln.strip() for ln in r.stdout.splitlines() if ln.strip()}

def scoped_dirs(root, depth, rroot, ignored=frozenset()):
    """Yield (folder, files) for every folder a run of `depth` evaluates under root, skips applied.
    walk() and cleanup_stale_maps() both iterate it, so the deletion scope cannot drift from the
    evaluation scope."""
    root = os.path.abspath(root)
    rroot = os.path.abspath(rroot)
    base_depth = root.rstrip(os.sep).count(os.sep)

    def rel(p):
        return os.path.relpath(p, rroot).replace(os.sep, "/")

    for cur, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith("."))
        if ignored:
            # Pruning at the first ignored level is enough: os.walk is top-down, so its children
            # (which git collapsed into that one entry) are never visited.
            dirs[:] = [d for d in dirs if rel(os.path.join(cur, d)) + "/" not in ignored]
        if cur.count(os.sep) - base_depth > depth:
            dirs[:] = []
            continue
        yield cur, files

def walk(root, depth, rroot=None, ignored=frozenset()):
    """Yield code/doc files within `depth` subfolder levels of root (depth 0 = root only),
    skipping anything in `ignored` (see git_ignored)."""
    rroot = os.path.abspath(rroot or root)

    def rel(p):
        return os.path.relpath(p, rroot).replace(os.sep, "/")

    for cur, files in scoped_dirs(root, depth, rroot, ignored):
        for f in sorted(files):
            if ignored and rel(os.path.join(cur, f)) in ignored:
                continue  # ignored file sitting in a tracked folder
            if f in (MAP_NAME, CACHE_NAME) or f.startswith("."):
                continue  # generated maps, the cache, and dotfiles are not source
            if HASHFILE.match(f):
                continue  # sha-named cache blob (e.g. <hash>.json) — generated junk, not source
            if (os.path.splitext(f)[1].lower() in CODE_EXT or os.path.splitext(f)[1].lower() in DOC_EXT
                    or f.lower() in HEADER_EXEMPT_DOCS):
                yield os.path.join(cur, f)

def run_folder(root, rroot, args):
    check = bool(getattr(args, "check", False))
    cap = getattr(args, "cap", HEAVY_BYTES)
    md_depth = getattr(args, "md_depth", 2)
    include_autosynced = bool(getattr(args, "include_autosynced", False))
    cache_path = os.path.join(rroot, CACHE_NAME)
    cache = {}
    if os.path.exists(cache_path):
        try: cache = json.load(open(cache_path, encoding="utf-8"))
        except Exception: cache = {}
    if cache.get("__ver__") != CACHE_VER:  # extraction rules changed → cached symbols are stale
        cache = {"__ver__": CACHE_VER}

    is_global = os.path.abspath(root) == os.path.abspath(rroot)  # running at the repo root
    # The root tree is meant to be the COMPLETE universal index, so a global run ignores --depth
    # (a deep menu tree must not be silently truncated). Subfolder runs still honor --depth.
    eff_depth = 10**6 if is_global else args.depth
    ignored = set() if args.include_ignored else git_ignored(rroot)
    files = list(walk(root, eff_depth, rroot, ignored))
    refreshed = skipped = auto_skipped = 0
    seen = set()  # code rels processed this run — used to prune dead cache entries below
    entries = []  # (relpath, n_lines, [(line, label), ...], compact map note)

    def _clean_syms(lines, ext):
        return [(ln, lbl) for ln, lbl in symbols(lines, ext, md_depth=md_depth) if "NAV INDEX" not in lbl]

    for path in files:
        rel = os.path.relpath(path, rroot).replace(os.sep, "/")
        ext = os.path.splitext(path)[1].lower()
        is_code = ext in CODE_EXT
        is_markdown = ext == ".md"
        is_exempt = header_exempt(path)
        is_indexed = is_code or (is_markdown and not is_exempt)

        # ---- one read per file (reused for line count, hash, symbols, header build) ----
        raw, decoded = None, True
        try:
            raw = open(path, encoding="utf-8-sig").readlines()
        except (UnicodeDecodeError, OSError):
            decoded = False
        if not decoded:
            if is_indexed:  # can't safely rewrite a non-utf-8 indexed file
                print(f"navindex: skip (not utf-8) {rel}", file=sys.stderr)
                continue
            raw = open(path, encoding="utf-8", errors="ignore").readlines()  # docs: lossy ok

        n_lines = len(raw)
        # line-count gates for whether a file is "considered" at all:
        #   < min_lines  → too trivial to index;  > max_lines → generated/huge, skip.
        if _is_vendor(path) or n_lines > args.max_lines or n_lines < args.min_lines:
            continue
        if _has_conflict_markers(raw):
            print(f"navindex: skip (merge conflict markers) {rel}", file=sys.stderr)
            continue

        auto_synced = (not include_autosynced) and is_auto_synced(raw, path)
        if is_indexed:
            seen.add(rel)
            h = body_hash(path, raw)
            cached = cache.get(rel)
            hit = (not check) and isinstance(cached, dict) and cached.get("h") == h  # dict = new schema; str = stale
            gen = is_generated(raw, path)  # generated: no header, and a stale one is removed
            has_header = nav_header_range(raw, comment_token(path)) != "NAV missing"
            if auto_synced and not args.map_only:
                auto_skipped += 1
            need_header = (not args.map_only) and (is_markdown or n_lines >= args.threshold or has_header) and not gen and not auto_synced
            strip_only = gen and has_header and not args.map_only and not auto_synced

            if hit and (not need_header or has_header) and not strip_only:
                syms = [tuple(x) for x in cached.get("s", [])]
                if need_header:
                    skipped += 1
            else:
                if need_header or strip_only:
                    ok, out = build(path, list(raw), check=check, md_depth=md_depth,
                                    include_autosynced=include_autosynced)
                    if ok:
                        changed = out != raw
                        raw = out
                        n_lines = len(out)
                        syms = _clean_syms(out, ext)  # post-build buffer: line nums incl. header
                        if changed or not check:
                            refreshed += 1
                        else:
                            skipped += 1
                    else:
                        syms = _clean_syms(raw, ext)
                else:
                    syms = _clean_syms(raw, ext)
                if not check:
                    cache[rel] = {"h": h, "n": n_lines, "s": [[ln, lbl] for ln, lbl in syms]}

            if not args.no_map:
                note = nav_header_range(raw, comment_token(path)) if is_markdown and not gen else ""
                note = "; ".join(x for x in (note, heft(raw, cap)) if x)
                entries.append((rel, n_lines, [] if is_markdown else syms, note))
        else:
            if auto_synced and not args.map_only:
                auto_skipped += 1
            elif is_exempt and not args.map_only and strip_headers(raw, path) != raw:
                ok, out = build(path, list(raw), check=check, include_autosynced=include_autosynced)
                if ok:
                    raw, n_lines = out, len(out)
                    refreshed += 1
            if not args.no_map:
                entries.append((rel, n_lines, [], heft(raw, cap)))

    # prune dead cache entries (deleted/renamed files) so the cache can't grow without bound.
    # SCOPED: only entries under the folder we just walked are candidates for removal — a subfolder
    # run must not evict entries for files it never visited.
    root_rel = os.path.relpath(root, rroot).replace(os.sep, "/")
    prefix = "" if root_rel == "." else root_rel + "/"
    pruned = {"__ver__": CACHE_VER}
    for k, v in cache.items():
        if k == "__ver__":
            continue
        in_scope = (not prefix) or k.startswith(prefix)
        if in_scope and k not in seen:
            continue  # was under this run's root but no longer exists → drop
        pruned[k] = v
    cache = pruned
    if is_global and not check and not args.map_only:  # the cache sits at the repo root: never write on --check or --map-only hook runs
        json.dump(cache, open(cache_path, "w", encoding="utf-8"), indent=0)
    detailed = set()
    removed = 0
    map_stats = {"changed": 0}
    if not args.no_map:
        detailed = write_map(root, rroot, args, entries, check=check, stats=map_stats, skip_root=is_global)
        if is_global:
            # overwrite the root map with the global TREE (every folder -> filenames, no symbols)
            # so one read of the root gives the whole layout + which folder map to open next.
            if write_tree(rroot, args, entries, detailed, check=check):
                map_stats["changed"] += 1
        keep = set(detailed) | ({"."} if is_global else set())
        removed = cleanup_stale_maps(root, rroot, keep, eff_depth, ignored, check=check)

    print(f"navindex: {len(files)} files | headers refreshed={refreshed} skipped={skipped}"
          + (f" | auto-synced skipped={auto_skipped}" if auto_skipped else "")
          + ("" if args.no_map else f" | maps written={len(detailed)}"
             + (f" | maps changed={map_stats['changed']}" if check else "")
             + (f" | stale removed={removed}" if removed else "")
             + (" | + root tree" if is_global else "")))
    if check and (refreshed > 0 or map_stats["changed"] > 0 or removed > 0):
        sys.exit(1)

def _is_generated_map(path):
    """True only for a __navi__.md the tool itself wrote (carries the navindex marker on line 2).
    Guards cleanup so a hand-written file of the same name is never deleted."""
    try:
        with open(path, encoding="utf-8") as f:
            f.readline()
            return "navindex" in f.readline()
    except OSError:
        return False

def cleanup_stale_maps(root, rroot, keep, depth, ignored=frozenset(), check=False):
    """Delete navindex-generated __navi__.md files in folders this run evaluated (same scope as walk)
    that no longer earn one: now trivial, or now skipped. A map outside that scope was never visited,
    so it is not known to be stale and stays. A stale map is worse than none: it points at wrong lines."""
    removed = 0
    for cur, files in scoped_dirs(root, depth, rroot, ignored):
        if MAP_NAME not in files:
            continue
        rel = os.path.relpath(cur, rroot).replace(os.sep, "/") or "."
        if rel in keep:
            continue
        p = os.path.join(cur, MAP_NAME)
        if _is_generated_map(p):
            if not check:
                os.remove(p)
            removed += 1
    return removed

def _is_detailed(items, args):
    """A folder earns its own __navi__.md only if it holds something worth a symbol map: a file
    with extracted symbols, or one big enough for an in-file header. Folders of trivial stubs
    (e.g. a 3-line main.ps1 with no functions) are folded into the root tree instead — emitting a
    near-empty map per leaf just multiplies files without adding navigation value."""
    return any(syms or n >= args.threshold for _, n, syms, _ in items)

def write_map(root, rroot, args, entries, check=False, stats=None, skip_root=False):
    """Write a __navi__.md only in directories that are 'detailed' (see _is_detailed): lists code
    symbols and only the in-file NAV range for Markdown, plus a breadcrumb to the root tree.
    Returns the set of POSIX-relative dirs that got a map (so the tree can mark them)."""
    by_dir = {}
    for rel, n_lines, syms, desc in entries:
        d = os.path.dirname(os.path.join(rroot, rel))
        by_dir.setdefault(d, []).append((rel, n_lines, syms, desc))

    detailed = set()
    for d, items in sorted(by_dir.items()):
        if not _is_detailed(items, args):
            continue  # trivial folder → no map; its files are listed in the root tree
        rel_dir = os.path.relpath(d, rroot).replace(os.sep, "/") or "."
        if skip_root and rel_dir == ".":
            continue  # root __navi__.md is owned by write_tree on global runs
        detailed.add(rel_dir)
        depth = 0 if rel_dir == "." else rel_dir.count("/") + 1
        up = ("../" * depth + MAP_NAME) if depth else None  # path back to the repo-root tree
        out = [f"# __navi__ · `{rel_dir}/` — {len(items)} files → code symbols / text NAV ranges",
               f"<!-- navindex · {datetime.date.today()} · DO NOT EDIT BY HAND; regen via navindex skill · {REPO} -->",
               *( [f"↑ repo tree: [`{up}`]({up})", ""] if up else [""] )]
        for rel, n_lines, syms, desc in sorted(items):
            fname = os.path.basename(rel)
            suffix = f" — {desc}" if desc else ""
            out.append(f"- **{fname}** ({n_lines} ln){suffix}")
            if syms:
                preview = "  ".join(f"L{ln}:{lbl}" for ln, lbl in syms[:24])
                out.append(f"  <sub>{preview}{f' …+{len(syms) - 24}' if len(syms) > 24 else ''}</sub>")
        out.append("")
        if _write_if_changed(os.path.join(d, MAP_NAME), out, check=check) and stats is not None:
            stats["changed"] = stats.get("changed", 0) + 1
    return detailed

_STAMP = re.compile(r"<!-- navindex · \d{4}-\d{2}-\d{2} · ")

def _write_if_changed(path, out, check=False):
    """Write a map unless only its date stamp would change: a regen of one folder must leave the
    unchanged maps around it byte-identical. Returns True when the file changed or would change."""
    text = "\n".join(out).rstrip() + "\n"
    try:
        old = open(path, encoding="utf-8").read()
    except OSError:
        old = None
    if old is not None and _STAMP.sub("", old) == _STAMP.sub("", text):
        return False
    if not check:
        eol = file_eol(path) if os.path.exists(path) else "\n"
        with open(path, "w", encoding="utf-8", newline=eol) as f:
            f.writelines(text)
    return True

def write_tree(rroot, args, entries, detailed, check=False):
    """Root-level GLOBAL index: every folder below -> files and line counts; Markdown adds only its
    in-file NAV range. The folder PATH is written ONCE; folders with a detailed code map carry a
    ' → __navi__.md' marker (open `<that path>/__navi__.md` for symbols). One read of this gives
    the whole layout; any symbol is then 2 reads away (this tree -> that folder's map)."""
    by_dir = {}
    for rel, n_lines, syms, desc in entries:
        d, _, name = rel.rpartition("/")  # d == "" for files directly in the repo root
        by_dir.setdefault(d, []).append((name, n_lines, desc))
    nfiles = sum(len(v) for v in by_dir.values())
    out = [f"# __navi__ · repo tree — {nfiles} files in {len(by_dir)} folders",
           f"<!-- navindex · {datetime.date.today()} · DO NOT EDIT BY HAND; regen via navindex skill · {REPO} -->",
           "",
           "Universal index: every folder below -> filenames; Markdown adds only its in-file NAV "
           "range. A `→ __navi__.md` marker means that folder has a detailed code map — open "
           "`<that path>/__navi__.md` for exact symbol lines.",
           ""]
    for d in sorted(by_dir):
        rel_dir = d or "."
        marker = " → __navi__.md" if rel_dir in detailed else ""
        out.append(f"## `{rel_dir}/` ({len(by_dir[d])} files){marker}")
        out.append("  ".join(f"{name}({n}{'; ' + desc if desc else ''})"
                            for name, n, desc in sorted(by_dir[d])))
        out.append("")
    return _write_if_changed(os.path.join(rroot, MAP_NAME), out, check=check)

# ---------------------------------------------------------------- pre-commit hook

HOOK_MARK = "# navindex pre-commit hook"

def _wants_header(path, threshold, include_autosynced=False):
    """--auto gate: touch only files that already carry a header, or are big enough to earn one.
    Keeps the pre-commit hook from stamping headers onto every tiny staged file."""
    try:
        with open(path, encoding="utf-8-sig") as f:
            lines = f.readlines()
    except (UnicodeDecodeError, OSError):
        return False
    if (not include_autosynced) and is_auto_synced(lines, path):
        return False
    # ponytail: header is searched in the first 50 lines — enough past any shebang/docstring
    has_header = any("BEGIN NAV INDEX" in ln for ln in lines[:50])
    if header_exempt(path) or is_generated(lines, path):
        return has_header  # one cleanup pass: an older version inserted a header, or the file is generated
    return path.lower().endswith(".md") or len(lines) >= threshold or has_header

def install_hook(rroot):
    """Write the repo's pre-commit hook: refresh headers on staged source files (--auto) and
    re-stage them, so committed headers can never go stale. Refuses to clobber a foreign hook.
    Hooks dir comes from `git rev-parse --git-path hooks`, so worktrees resolve to the main
    repo's .git/hooks (one install covers every worktree)."""
    import subprocess
    hooks = ""
    try:
        r = subprocess.run(["git", "rev-parse", "--git-path", "hooks"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=rroot)
        if r.returncode == 0:
            hooks = os.path.join(rroot, r.stdout.strip())  # join keeps an absolute path as-is
    except OSError:
        pass
    if not hooks:
        hooks = os.path.join(rroot, ".git", "hooks")  # fallback: plain repo layout, no git CLI
        if not os.path.isdir(os.path.join(rroot, ".git")):
            sys.exit("navindex: no .git found — run from inside a git repo")
    os.makedirs(hooks, exist_ok=True)
    dst = os.path.join(hooks, "pre-commit")
    me = os.path.abspath(__file__).replace(os.sep, "/")
    py_exe = (sys.executable or "").replace(os.sep, "/")
    if os.path.exists(dst) and HOOK_MARK not in open(dst, encoding="utf-8", errors="ignore").read():
        sys.exit(f"navindex: {dst} exists and isn't ours — add the navindex call to it manually")
    body = (
        "#!/bin/sh\n"
        f"{HOOK_MARK} (auto-generated; delete this file to uninstall)\n"
        f"PY=\"{py_exe}\"\n"
        "[ -x \"$PY\" ] || PY=$(command -v python3 || command -v python)\n"
        "staged=$(git diff --cached --name-only --diff-filter=ACM | grep -E '\\.(go|py|jsx?|tsx?|mjs|cjs|ps1|psm1|cs|rs|sql|sh|bash|st|scl|md)$')\n"
        "if [ -n \"$staged\" ]; then\n"
        f"  echo \"$staged\" | tr '\\n' '\\0' | xargs -0 \"$PY\" \"{me}\" --auto || exit 1\n"
        "  echo \"$staged\" | tr '\\n' '\\0' | xargs -0 git add\n"
        "fi\n"
        "adr=$(git diff --cached --name-only --diff-filter=ADR)\n"
        "if [ -n \"$adr\" ]; then\n"
        "  dirs=$(printf '%s\\n' \"$adr\" | while IFS= read -r f; do dirname \"$f\"; done | sort -u)\n"
        "  printf '%s\\n' \"$dirs\" | while IFS= read -r d; do\n"
        "    if [ -d \"$d\" ]; then\n"
        f"      \"$PY\" \"{me}\" \"$d\" --depth 0 --map-only || exit 1\n"
        "      if [ -f \"$d/__navi__.md\" ] || git ls-files --error-unmatch \"$d/__navi__.md\" >/dev/null 2>&1; then\n"
        "        git add -- \"$d/__navi__.md\"\n"
        "      fi\n"
        "    fi\n"
        "  done\n"
        "fi\n")
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        f.write(body)
    os.chmod(dst, 0o755)
    print(f"navindex: pre-commit hook installed -> {dst}")
    # `git commit -- paths` holds the real index locked while pre-commit runs, so its `git add` only reaches the
    # temp index: HEAD gets the new header, the real index keeps the old one (status `MM`). Resync after the commit.
    post = os.path.join(hooks, "post-commit")
    if os.path.exists(post) and HOOK_MARK not in open(post, encoding="utf-8", errors="ignore").read():
        print(f"navindex: {post} exists and isn't ours — partial commits (`git commit -- path`) may leave `MM`")
        return
    with open(post, "w", encoding="utf-8", newline="\n") as f:
        f.write("#!/bin/sh\n"
                f"{HOOK_MARK} (post-commit resync; delete this file to uninstall)\n"
                "git -c core.quotepath=off diff-tree --no-commit-id --name-only -r --diff-filter=ACM HEAD | while IFS= read -r f; do\n"
                "  git diff --quiet HEAD -- \"$f\" && ! git diff --cached --quiet -- \"$f\" && git add -- \"$f\"\n"
                "done\n"
                "exit 0\n")
    os.chmod(post, 0o755)

# ---------------------------------------------------------------- in-memory outline

_DIFF_RE = re.compile(r"^diff --git a/.+ b/(.+)$")
_GREP_RE = re.compile(r"^((?:[A-Za-z]:)?[^\s:][^:]{0,200}):(\d+):")
_JSON_KEY_RE = re.compile(r'^([ \t]+)"([^"\\]{1,80})"\s*:')
_JSON_ARR_OBJ_RE = re.compile(r'^\s*\{\s*"[^"\\]{1,80}"\s*:')
_JSON_ITEM_FIELD_RE = re.compile(r'"(id|name|type)"\s*:\s*(?:"([^"\\]{0,50})"|(-?\d+(?:\.\d+)?|true|false|null))')
_GIT_COMMIT_RE = re.compile(r"^commit ([0-9a-f]{7,40})(?:\s|$|\()")
_GIT_ONELINE_RE = re.compile(r"^([0-9a-f]{7,40})\s+(\S.*)$")
_BUILD_ERR_RE = re.compile(
    r"(?::\s*(?:fatal\s+)?error(?:\s+[A-Z]+\d+)?\s*:|\berror\s+(?:CS|TS|MSB|LNK|C|E)\d+\b|^error(?:\[[A-Z0-9]+\])?:)",
    re.I,
)
_BUILD_SUM_RE = re.compile(
    r"^\s*(?:Build (?:FAILED|succeeded)\.?|\d+\s+Error\(s\)|\d+\s+Warning\(s\)|Found \d+ errors?|error: could not compile)\b",
    re.I,
)
_TEST_FAIL_RE = re.compile(
    r"^(?:FAILED\s+\S|ERROR\s+\S|not ok \d+|[✖✘×]\s+\S|\s*\[-\]\s+\S|\s*Failed\s+\S|FAIL\s+\S)|(?:\bAssertionError\b)"
)
_TEST_SUM_RE = re.compile(
    r"^(?:=+\s*(?:FAILURES|ERRORS|short test summary info|\d+\s+(?:failed|passed|skipped|error).*?)\s*=+"
    r"|\s*(?:Failed!|Passed!)\s+-\s+Failed:|Tests completed in |Passed:\s*\d+,\s*Failed:\s*\d+|ℹ\s+(?:tests|pass|fail)\s+\d+)"
)
_SEC_RE = re.compile(r"^(?:===+\s*.+?\s*===+|---\s*\S.+|#{1,3}\s+\S.+)$")
_ERR_RE = re.compile(r"\b(ERROR|FAIL(?:ED)?|FATAL|Traceback|Exception)\b")
_SECRET_RES = (
    (re.compile(r"\bBearer\s+[A-Za-z0-9._-]+"), "Bearer [REDACTED]"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]+"), "[REDACTED]"),
    (re.compile(r"\bsk-[A-Za-z0-9_-]{16,}"), "[REDACTED]"),
    (re.compile(r"(?i)(\b(?:password|passwd|token|secret|api_key|apikey)\s*[=:]\s*)\S+"), r"\1[REDACTED]"),
)


def _redact_secrets(s):
    for rx, repl in _SECRET_RES:
        s = rx.sub(repl, s)
    return s


def _looks_like_json(lines, sample, non_empty):
    if not non_empty:
        return False
    first = non_empty[0].lstrip()
    if not first.startswith(("{", "[")):
        return False
    if any(_JSON_KEY_RE.match(l) or _JSON_ARR_OBJ_RE.match(l) for l in sample):
        return True
    if len(lines) <= 3 and re.match(r'^(?:\{\s*"|\[\s*[\{"\d\[]|\[\s*\]|\{\s*\})', first):
        return True
    return False


def _json_item_label(item, idx):
    if isinstance(item, dict):
        parts = []
        for k in ("id", "name", "type"):
            if k in item and item[k] is not None:
                v = item[k]
                parts.append(f'{k}="{v}"' if isinstance(v, str) else f"{k}={v}")
        if parts:
            return f"[{idx}] " + " ".join(parts)
        keys = list(item.keys())[:3]
        return f"[{idx}] {{{', '.join(str(k) for k in keys)}}}" if keys else f"[{idx}] {{}}"
    return f"[{idx}] {repr(item)[:50]}"


def _guess_kind(lines, path_hint=""):
    sample = [l.rstrip("\r\n") for l in lines[:60]]
    non_empty = [l for l in sample if l.strip()]
    # Content-first detection for diff/buildlog/grep/json before trusting a code path_hint (F01)
    if any(_DIFF_RE.match(l) for l in sample):
        return "diff"
    build_hits = sum(1 for l in sample if _BUILD_ERR_RE.search(l))
    if build_hits >= 2 or (build_hits >= 1 and any(_BUILD_SUM_RE.search(l) for l in sample)):
        return "buildlog"
    grep_hits = sum(1 for l in sample if _GREP_RE.match(l))
    if grep_hits >= 3 and grep_hits >= len(non_empty) // 3:
        return "grep"
    if _looks_like_json(lines, sample, non_empty):
        return ".json"

    ext = os.path.splitext(path_hint or "")[1].lower()
    if ext in CODE_EXT + (".md", ".json"):
        return ext

    if sum(1 for l in sample if _GIT_COMMIT_RE.match(l)) >= 2:
        return "gitlog"
    if non_empty and sum(1 for l in sample if _GIT_ONELINE_RE.match(l)) >= max(3, len(non_empty) // 2):
        return "gitlog"
    if sum(1 for l in sample if _TEST_FAIL_RE.search(l) or _TEST_SUM_RE.match(l)) >= 2:
        return "testlog"

    joined = "\n".join(sample)
    if re.search(r"^(?:def |async def |class \w+.*:)", joined, re.M):
        return ".py"
    if re.search(r"^(?:package \w+|func (?:\([^)]+\) )?\w+\()", joined, re.M):
        return ".go"
    if re.search(r"^\s*(?:public|private|internal|static)\s+(?:partial\s+)?(?:class|struct|interface|record)\s+\w+", joined, re.M):
        return ".cs"
    if re.search(r"^(?:export (?:default )?(?:function|class|const|interface|type)|(?:async )?function \w+)", joined, re.M):
        return ".ts"
    if re.search(r"^\s*function\s+[\w-]+\s*(?:\{|\()", joined, re.M | re.I):
        return ".ps1"
    if re.search(r"^(?:pub(?:\([^)]*\))?\s+)?(?:fn|struct|enum|trait|impl)\s+\w+", joined, re.M):
        return ".rs"
    if re.search(r"^\s*CREATE\s+(?:OR\s+REPLACE\s+)?(?:TABLE|VIEW|FUNCTION|PROCEDURE|INDEX)\b", joined, re.M | re.I):
        return ".sql"
    if re.search(r"^\s*(?:FUNCTION_BLOCK|PROGRAM|VAR_GLOBAL)\b", joined, re.M | re.I):
        return ".st"
    if sample and re.match(r"^#!.*\b(?:ba)?sh\b", sample[0]):
        return ".sh"
    if sum(1 for l in sample if re.match(r"^#{1,2}\s+\S", l)) >= 2:
        return ".md"
    return "sections"


def outline(text, path_hint="", max_entries=25, max_bytes=1000):
    """Build a compact in-memory line map of `text` (never touches disk).

    Supports code/Markdown (via `symbols`), git diffs/logs, grep/rg listings, test/build logs,
    large or minified JSON, and sectioned/error logs. Returns '' when fewer than 2 landmarks are found.
    """
    if not text or max_bytes < 120:
        return ""
    if text.startswith("\ufeff"):
        text = text.lstrip("\ufeff")
    lines = text.splitlines(keepends=True)
    kind = _guess_kind(lines, path_hint)
    if len(lines) < 10 and not (kind == ".json" and (len(lines) <= 3 or len(text) >= 500)):
        return ""
    entries = []  # list of (line_range_str, size_or_meta_str, label)
    label_kind = "symbols"
    total_entries = None

    def _rng(s_ln, e_ln):
        e_ln = max(s_ln, e_ln)
        return f"L{s_ln}-L{e_ln}" if e_ln > s_ln else f"L{s_ln}"

    if kind in CODE_EXT + (".md",):
        syms = symbols(lines, kind)
        if len(syms) > max_entries:
            top = [s for s in syms if not s[1].startswith(".")]
            if len(top) >= 2:
                syms = top
        offs = [0]
        for ln in lines:
            offs.append(offs[-1] + len(ln.encode("utf-8", "replace")))
        total = offs[-1]
        for idx, (ln_no, name) in enumerate(syms):
            nxt = syms[idx + 1][0] - 1 if idx + 1 < len(syms) else len(lines)
            span = (offs[nxt] if nxt < len(offs) else total) - offs[ln_no - 1]
            entries.append((_rng(ln_no, nxt), _size(max(0, span)), name))
    elif kind == "diff":
        label_kind = "files"
        cur = None
        for i, ln in enumerate(lines, 1):
            m = _DIFF_RE.match(ln.rstrip("\r\n"))
            if m:
                if cur:
                    entries.append((_rng(cur[0], i - 1), f"+{cur[2]}/-{cur[3]}", cur[1]))
                cur = [i, m.group(1), 0, 0]
            elif cur:
                if ln.startswith("+") and not ln.startswith("+++"):
                    cur[2] += 1
                elif ln.startswith("-") and not ln.startswith("---"):
                    cur[3] += 1
        if cur:
            entries.append((_rng(cur[0], len(lines)), f"+{cur[2]}/-{cur[3]}", cur[1]))
    elif kind == "grep":
        label_kind = "files"
        groups = []
        for i, ln in enumerate(lines, 1):
            m = _GREP_RE.match(ln)
            if not m:
                continue
            f = m.group(1)
            if groups and groups[-1][0] == f:
                groups[-1][2] = i
                groups[-1][3] += 1
            else:
                groups.append([f, i, i, 1])
        for f, s_ln, e_ln, cnt in groups:
            entries.append((_rng(s_ln, e_ln), f"{cnt}x", f))
    elif kind == "gitlog":
        label_kind = "commits"
        if any(_GIT_COMMIT_RE.match(ln.rstrip("\r\n")) for ln in lines[:60]):
            cur = None  # [start_ln, sha7, subject]
            for i, ln in enumerate(lines, 1):
                s = ln.rstrip("\r\n")
                m = _GIT_COMMIT_RE.match(s)
                if m:
                    if cur:
                        entries.append((_rng(cur[0], i - 1), cur[1], cur[2] or cur[1]))
                    cur = [i, m.group(1)[:7], ""]
                elif cur and not cur[2]:
                    st = s.strip()
                    if st and not st.startswith(("Author:", "Date:", "Merge:", "AuthorDate:", "Commit:", "CommitDate:")):
                        cur[2] = st[:72]
            if cur:
                entries.append((_rng(cur[0], len(lines)), cur[1], cur[2] or cur[1]))
        else:
            for i, ln in enumerate(lines, 1):
                m = _GIT_ONELINE_RE.match(ln.rstrip("\r\n"))
                if m:
                    entries.append((f"L{i}", m.group(1)[:7], m.group(2)[:72]))
    elif kind == "buildlog":
        label_kind = "errors"
        errs, sums = [], []
        for i, ln in enumerate(lines, 1):
            s = ln.strip()
            if not s:
                continue
            if _BUILD_ERR_RE.search(s):
                errs.append((f"L{i}", "err", s[:72]))
            elif _BUILD_SUM_RE.search(s):
                sums.append((f"L{i}", "sum", s[:72]))
        total_entries = len(errs) + len(sums)
        if total_entries > max_entries and sums:
            keep_errs = max(1, max_entries - min(2, len(sums)))
            entries = errs[:keep_errs] + sums[-2:]
        else:
            entries = sorted(errs + sums, key=lambda x: int(x[0][1:]))
    elif kind == "testlog":
        label_kind = "results"
        fails, sums = [], []
        for i, ln in enumerate(lines, 1):
            s = ln.strip()
            if not s:
                continue
            if _TEST_FAIL_RE.search(s):
                fails.append((f"L{i}", "FAIL", s[:72]))
            elif _TEST_SUM_RE.match(s):
                sums.append((f"L{i}", "sum", s[:72]))
        total_entries = len(fails) + len(sums)
        if total_entries > max_entries and sums:
            keep_fails = max(1, max_entries - min(2, len(sums)))
            entries = fails[:keep_fails] + sums[-2:]
        else:
            entries = sorted(fails + sums, key=lambda x: int(x[0][1:]))
    elif kind == ".json":
        parsed_minified = False
        if len(lines) <= 3 and len(text.encode("utf-8", "replace")) < 512 * 1024:
            try:
                data = json.loads(text)
                if isinstance(data, dict):
                    label_kind = "keys"
                    total_entries = len(data)
                    for k, v in list(data.items())[:max_entries]:
                        meta = (f"[{len(v)}]" if isinstance(v, list)
                                else f"{{{len(v)}}}" if isinstance(v, dict)
                                else f"{len(v)}c" if isinstance(v, str) else "")
                        entries.append(("L1", meta, f'"{k}"'))
                    parsed_minified = True
                elif isinstance(data, list):
                    label_kind = "items"
                    total_entries = len(data)
                    for idx, item in enumerate(data[:max_entries]):
                        entries.append(("L1", f"#{idx}", _json_item_label(item, idx)))
                    parsed_minified = True
            except Exception:
                pass
        if not parsed_minified:
            first_ne = next((l.lstrip() for l in lines if l.strip()), "")
            arr_items = []
            if first_ne.startswith("["):
                elem_ind = None
                cur = None  # [start_ln, fields_dict]
                for i, ln in enumerate(lines, 1):
                    s_rstrip = ln.rstrip("\r\n")
                    if cur is None:
                        mo = re.match(r"^([ \t]*)\{(.*)$", s_rstrip)
                        if mo and (elem_ind is None or len(mo.group(1)) == elem_ind):
                            if elem_ind is None:
                                elem_ind = len(mo.group(1))
                            fields = {}
                            for fm in _JSON_ITEM_FIELD_RE.finditer(mo.group(2)):
                                fk = fm.group(1)
                                if fk not in fields:
                                    fields[fk] = fm.group(2) if fm.group(2) is not None else fm.group(3)
                            if s_rstrip.rstrip().endswith(("}", "},")) and s_rstrip.count("{") == s_rstrip.count("}"):
                                arr_items.append((i, i, fields))
                            else:
                                cur = [i, fields]
                    else:
                        for fm in _JSON_ITEM_FIELD_RE.finditer(s_rstrip):
                            fk = fm.group(1)
                            if fk not in cur[1]:
                                cur[1][fk] = fm.group(2) if fm.group(2) is not None else fm.group(3)
                        mc = re.match(r"^([ \t]*)\}[,]?\s*$", s_rstrip)
                        if mc and len(mc.group(1)) == elem_ind:
                            arr_items.append((cur[0], i, cur[1]))
                            cur = None
                if cur is not None:
                    arr_items.append((cur[0], len(lines), cur[1]))
            if len(arr_items) >= 2:
                label_kind = "items"
                offs = [0]
                for ln in lines:
                    offs.append(offs[-1] + len(ln.encode("utf-8", "replace")))
                for idx, (s_ln, e_ln, fields) in enumerate(arr_items):
                    span = offs[min(e_ln, len(offs) - 1)] - offs[s_ln - 1]
                    parts = [f'{k}="{fields[k]}"' if k in fields else "" for k in ("id", "name", "type")]
                    tag = " ".join(p for p in parts if p)
                    lbl = f"[{idx}] {tag}" if tag else f"[{idx}] item"
                    entries.append((_rng(s_ln, e_ln), _size(max(0, span)), lbl))
            else:
                label_kind = "keys"
                raw_keys = []
                min_ind = None
                for i, ln in enumerate(lines, 1):
                    m = _JSON_KEY_RE.match(ln)
                    if m:
                        ind = len(m.group(1))
                        if min_ind is None or ind < min_ind:
                            min_ind = ind
                        raw_keys.append((i, ind, m.group(2)))
                top_keys = [(i, k) for i, ind, k in raw_keys if ind == min_ind]
                offs = [0]
                for ln in lines:
                    offs.append(offs[-1] + len(ln.encode("utf-8", "replace")))
                for idx, (ln_no, k) in enumerate(top_keys):
                    nxt = top_keys[idx + 1][0] - 1 if idx + 1 < len(top_keys) else len(lines)
                    span = (offs[nxt] if nxt < len(offs) else offs[-1]) - offs[ln_no - 1]
                    entries.append((_rng(ln_no, nxt), _size(max(0, span)), f'"{k}"'))
    else:
        label_kind = "landmarks"
        err_seen = 0
        for i, ln in enumerate(lines, 1):
            s = ln.strip()
            if not s:
                continue
            if _SEC_RE.match(s):
                entries.append((f"L{i}", "", s[:72]))
            elif _ERR_RE.search(s) and err_seen < 12:
                err_seen += 1
                entries.append((f"L{i}", "err", s[:72]))

    total_entries = total_entries if total_entries is not None else len(entries)
    if total_entries < 2 or len(entries) < 2:
        return ""

    header = f"[navindex map · {len(lines)} lines · {total_entries} {label_kind}]"
    out_lines = [header]
    used = len(header.encode("utf-8")) + 1
    shown = 0
    for rng, meta, lbl in entries[:max_entries]:
        lbl = _redact_secrets(lbl)
        row = f"  {rng:<9} {meta:>6}  {lbl[:70]}" if meta else f"  {rng:<9} {lbl[:76]}"
        b = len(row.encode("utf-8")) + 1
        if used + b + 24 > max_bytes:
            break
        out_lines.append(row)
        used += b
        shown += 1
    if shown == 0:
        return ""
    rem = total_entries - shown
    if rem > 0:
        out_lines.append(f"  …[+{rem} more]")
    return "\n".join(out_lines)


def _iter_indexed_symbols(search_root, rroot):
    """Yield (relpath, line_no, label) across repo cache or live walk."""
    root_rel = os.path.relpath(search_root, rroot).replace(os.sep, "/")
    prefix = "" if root_rel in (".", "") else root_rel.rstrip("/") + "/"
    cache_path = os.path.join(rroot, CACHE_NAME)
    cache = {}
    if os.path.exists(cache_path):
        try:
            cache = json.load(open(cache_path, encoding="utf-8"))
        except Exception:
            cache = {}

    if isinstance(cache, dict) and cache.get("__ver__") == CACHE_VER and len(cache) > 1:
        for rel, info in sorted(cache.items()):
            if rel == "__ver__" or not isinstance(info, dict):
                continue
            if prefix and not rel.startswith(prefix):
                continue
            for ln, lbl in info.get("s", []):
                yield rel, ln, lbl
    else:
        ignored = git_ignored(rroot)
        for path in walk(search_root, 10**6, rroot, ignored):
            ext = os.path.splitext(path)[1].lower()
            if ext not in CODE_EXT + (".md",):
                continue
            try:
                lines = open(path, encoding="utf-8-sig").readlines()
            except (UnicodeDecodeError, OSError):
                continue
            rel = os.path.relpath(path, rroot).replace(os.sep, "/")
            for ln, lbl in symbols(lines, ext):
                if "NAV INDEX" not in lbl:
                    yield rel, ln, lbl


def find_symbols(pattern, search_root, rroot, max_bytes=4000):
    """Search indexed symbols across repo cache (or live walk if no cache), capped at `max_bytes`."""
    try:
        rx = re.compile(pattern, re.I)
        matcher = lambda s: rx.search(s) is not None
    except re.error:
        low = pattern.lower()
        matcher = lambda s: low in s.lower()

    hits = [(rel, ln, lbl) for rel, ln, lbl in _iter_indexed_symbols(search_root, rroot) if matcher(lbl)]

    if not hits:
        return ""
    out_lines = []
    used = 0
    shown = 0
    for rel, ln, lbl in hits:
        row = f"{rel}:L{ln}  {_redact_secrets(lbl)}"
        b = len(row.encode("utf-8")) + 1
        if used + b + 24 > max_bytes:
            break
        out_lines.append(row)
        used += b
        shown += 1
    if shown == 0 and hits:
        row = f"{hits[0][0]}:L{hits[0][1]}  {_redact_secrets(hits[0][2])}"
        return row.encode("utf-8")[:max_bytes].decode("utf-8", "ignore")
    rem = len(hits) - shown
    if rem > 0:
        out_lines.append(f"…[+{rem} more]")
    return "\n".join(out_lines)


def _match_symbol_ranges(ranges, sym_names):
    selected = []
    seen_rng = set()
    for req in sym_names:
        q = req.strip()
        if not q:
            continue
        ql = q.lower()
        q_bare = q.lstrip(".")
        ql_bare = q_bare.lower()
        exact = [r for r in ranges if r[2] == q or r[2].lstrip(".") == q_bare
                 or r[2].split()[0] == q or r[2].split()[-1] == q or r[2].split(".")[-1] == q_bare]
        if not exact:
            exact = [r for r in ranges if r[2].lower() == ql or r[2].lstrip(".").lower() == ql_bare
                     or r[2].split()[0].lower() == ql or r[2].split()[-1].lower() == ql or r[2].split(".")[-1].lower() == ql_bare]
        if not exact:
            exact = [r for r in ranges if ql in r[2].lower()]
        for r in exact:
            key = (r[0], r[1])
            if key not in seen_rng:
                seen_rng.add(key)
                selected.append(r)
    return selected


def slice_symbols(target, sym_names, max_bytes=9000):
    """Extract exact line ranges for requested symbol(s) in `target`, bounded at `max_bytes`."""
    try:
        with open(target, "r", encoding="utf-8-sig") as f:
            lines = f.readlines()
    except (UnicodeDecodeError, OSError) as e:
        sys.exit(f"navindex: --slice cannot read {target}: {e}")
    ext = os.path.splitext(target)[1].lower()
    if ext not in CODE_EXT + (".md",):
        sys.exit(f"navindex: --slice unsupported file type: {target}")
    syms = [(ln, lbl) for ln, lbl in symbols(lines, ext) if "NAV INDEX" not in lbl]
    ranges = []
    for idx, (ln_no, lbl) in enumerate(syms):
        end_ln = syms[idx + 1][0] - 1 if idx + 1 < len(syms) else len(lines)
        ranges.append((ln_no, max(ln_no, end_ln), lbl))

    selected = _match_symbol_ranges(ranges, sym_names)

    if not selected:
        return ""

    out = []
    used = 0
    note_reserve = 48
    for s_ln, e_ln, lbl in selected:
        hdr = f"=== {target}:L{s_ln}-L{e_ln}  {lbl} ===\n"
        hb = len(hdr.encode("utf-8"))
        if used + hb + note_reserve > max_bytes:
            out.append(f"…[truncated at {max_bytes}B]\n")
            break
        out.append(hdr)
        used += hb
        truncated = False
        for i in range(s_ln, e_ln + 1):
            ln_txt = lines[i - 1]
            if not ln_txt.endswith("\n"):
                ln_txt += "\n"
            lb = len(ln_txt.encode("utf-8"))
            if used + lb + note_reserve > max_bytes:
                out.append(f"…[truncated at {max_bytes}B; stopped at L{i - 1} of L{s_ln}-L{e_ln}]\n")
                truncated = True
                break
            out.append(ln_txt)
            used += lb
        if truncated:
            break
    return "".join(out).rstrip("\n")


def context_symbol(sym_name, search_root, rroot, max_bytes=9000):
    """Locate definition(s) of `sym_name`, slice body, and gather up to 10 call-sites/references."""
    q = sym_name.strip()
    if not q:
        return ""
    q_bare = q.lstrip(".")
    ql = q_bare.lower()
    all_recs = list(_iter_indexed_symbols(search_root, rroot))

    def _is_exact(lbl, ci=False):
        parts = (lbl, lbl.lstrip("."), lbl.split()[0], lbl.split()[-1], lbl.split(".")[-1])
        return any((p.lower() == ql if ci else p == q_bare) for p in parts)

    defs = [r for r in all_recs if _is_exact(r[2], ci=False)]
    if not defs:
        defs = [r for r in all_recs if _is_exact(r[2], ci=True)]
    if not defs:
        defs = [r for r in all_recs if ql in r[2].lower()]

    def_files = []
    seen_f = set()
    for rel, _, _ in defs:
        if rel not in seen_f:
            seen_f.add(rel)
            def_files.append(rel)
        if len(def_files) >= 3:
            break

    # Resolve exact definition line ranges per file so call-site scan skips the definition body
    def_spans = {}  # rel -> [(s_ln, e_ln), ...]
    for rel in def_files:
        fpath = os.path.join(rroot, rel.replace("/", os.sep))
        ext = os.path.splitext(fpath)[1].lower()
        try:
            lines = open(fpath, "r", encoding="utf-8-sig").readlines()
        except (UnicodeDecodeError, OSError):
            continue
        syms = [(ln, lbl) for ln, lbl in symbols(lines, ext) if "NAV INDEX" not in lbl]
        ranges = [(ln_no, max(ln_no, syms[idx + 1][0] - 1 if idx + 1 < len(syms) else len(lines)), lbl)
                  for idx, (ln_no, lbl) in enumerate(syms)]
        matched = _match_symbol_ranges(ranges, [q])
        if matched:
            def_spans[rel] = [(s, e) for s, e, _ in matched]

    # Scan tracked code files for up to 10 call-sites / references
    ref_rx = re.compile(rf"\b{re.escape(q_bare)}\b") if re.match(r"^[A-Za-z_]\w*$", q_bare) else None
    refs = []
    ignored = git_ignored(rroot)
    for path in walk(search_root, 10**6, rroot, ignored):
        if os.path.splitext(path)[1].lower() not in CODE_EXT:
            continue
        rel = os.path.relpath(path, rroot).replace(os.sep, "/")
        spans = def_spans.get(rel, [])
        try:
            with open(path, "r", encoding="utf-8-sig") as f:
                in_nav = False
                for i, ln in enumerate(f, 1):
                    if i <= 60 and "BEGIN NAV INDEX" in ln:
                        in_nav = True
                        continue
                    if in_nav:
                        if "END NAV INDEX" in ln:
                            in_nav = False
                        continue
                    if any(s <= i <= e for s, e in spans):
                        continue
                    if (ref_rx.search(ln) if ref_rx else (q_bare in ln)):
                        refs.append(f"  {rel}:L{i}: {_redact_secrets(ln.strip())[:100]}")
                        if len(refs) >= 10:
                            break
        except (UnicodeDecodeError, OSError):
            continue
        if len(refs) >= 10:
            break

    if not def_files and not refs:
        return ""

    ref_block = ""
    if refs:
        ref_block = f"=== References ({len(refs)}) ===\n" + "\n".join(refs)
    ref_bytes = len(ref_block.encode("utf-8")) + (2 if ref_block else 0)
    def_budget = max(300, max_bytes - ref_bytes - 32)

    def_chunks = []
    used_def = 0
    for rel in def_files:
        rem_b = def_budget - used_def
        if rem_b < 120:
            break
        fpath = os.path.join(rroot, rel.replace("/", os.sep))
        chunk = slice_symbols(fpath, [q], max_bytes=rem_b)
        if chunk:
            def_chunks.append(chunk)
            used_def += len(chunk.encode("utf-8")) + 1

    parts = []
    if def_chunks:
        parts.append("\n".join(def_chunks))
    if ref_block:
        parts.append(ref_block)
    out = "\n".join(parts)
    if len(out.encode("utf-8")) > max_bytes:
        out = out.encode("utf-8")[:max_bytes].decode("utf-8", "ignore").rstrip()
    return out


# ---------------------------------------------------------------- entrypoint

def main():
    ap = argparse.ArgumentParser(description="Universal NAV INDEX tool (per-file headers + folder maps).")
    ap.add_argument("paths", nargs="*", default=["."],
                    help="file(s) to header-refresh, OR a single folder to map (default: repo root)")
    ap.add_argument("--depth", type=int, default=6,
                    help="[folder] subfolder recursion depth (0 = root only). Ignored on a repo-root "
                         "run — the global tree is always full-depth so it can't be truncated.")
    ap.add_argument("--threshold", type=int, default=300, help="[folder] min lines for an in-file header")
    ap.add_argument("--min-lines", type=int, default=0,
                    help="[folder] skip files with fewer than N lines entirely (default 0 = keep all)")
    ap.add_argument("--max-lines", type=int, default=MAX_LINES,
                    help="[folder] skip files with more than N lines (generated/huge; default 8000)")
    ap.add_argument("--cap", type=int, default=HEAVY_BYTES,
                    help="[folder] byte threshold for heft size tags in maps (default 30000; e.g. 10000)")
    ap.add_argument("--md-depth", type=int, default=2,
                    help="[file/folder] Markdown heading depth: 2 (adaptive ### on >6KB sections) or 3 (all ###)")
    ap.add_argument("--map-only", action="store_true", help="[folder] only (re)build __navi__.md, no headers")
    ap.add_argument("--no-map", action="store_true", help="[folder] only refresh headers, no __navi__.md")
    ap.add_argument("--check", action="store_true",
                    help="[read-only] check whether any header or __navi__.md would change; exit 1 if stale")
    ap.add_argument("--include-ignored", action="store_true",
                    help="[folder] also map gitignored paths (default: skip them, so a committed "
                         "map can't leak the contents of folders the repo keeps out)")
    ap.add_argument("--include-autosynced", action="store_true",
                    help="also update/insert headers in AUTO-SYNCED files (default: skip them)")
    ap.add_argument("--install-hook", action="store_true",
                    help="install a git pre-commit hook that auto-refreshes headers on staged files")
    ap.add_argument("--auto", action="store_true",
                    help="[file] only touch files that already have a header or meet --threshold "
                         "(what the pre-commit hook passes)")
    ap.add_argument("--outline", action="store_true",
                    help="[read-only] print a compact in-memory line map of a file (or '-' for stdin) without modifying disk")
    ap.add_argument("--find", metavar="PATTERN",
                    help="[read-only] search indexed symbols across repo cache or live walk")
    ap.add_argument("--slice", nargs="+", metavar="ARG",
                    help="[read-only] extract symbol range(s): --slice <file> <sym1,sym2>")
    ap.add_argument("--context", metavar="SYMBOL",
                    help="[read-only] locate definition + slice body + up to 10 call-sites/references")
    ap.add_argument("--max-bytes", type=int, default=None,
                    help="[--outline/--find/--slice/--context] max UTF-8 bytes of output (defaults: 1000/4000/9000/9000)")
    ap.add_argument("--max-entries", type=int, default=25,
                    help="[--outline] max entries in the printed map (default 25)")
    args = ap.parse_args()
    paths = args.paths or ["."]
    # Auto-resolve repo root from the first target path if given, falling back to CWD
    target_for_root = paths[0] if paths else "."
    if os.path.isfile(target_for_root) or os.path.isdir(target_for_root):
        rroot = find_repo_root(target_for_root)
    else:
        rroot = find_repo_root()

    if args.outline:
        max_b = 1000 if args.max_bytes is None else args.max_bytes
        target = paths[0] if paths else "-"
        if target == "-":
            text = sys.stdin.buffer.read().decode("utf-8", "replace")
            hint = ""
        elif os.path.isfile(target):
            with open(target, "rb") as f:
                text = f.read(2 * 1024 * 1024).decode("utf-8", "replace")
            hint = target
        else:
            sys.exit(f"navindex: --outline target not found: {target}")
        res = outline(text, path_hint=hint, max_entries=args.max_entries, max_bytes=max_b)
        if res:
            sys.stdout.buffer.write((res + "\n").encode("utf-8"))
        return

    if args.find is not None:
        max_b = 4000 if args.max_bytes is None else args.max_bytes
        p = paths[0]
        search_root = os.path.abspath(p) if os.path.isdir(p) else rroot
        res = find_symbols(args.find, search_root, rroot, max_bytes=max_b)
        if res:
            sys.stdout.buffer.write((res + "\n").encode("utf-8"))
        return

    if args.slice:
        max_b = 9000 if args.max_bytes is None else args.max_bytes
        s_args = list(args.slice)
        if len(s_args) >= 2 and os.path.isfile(s_args[0]):
            target, raw_syms = s_args[0], s_args[1:]
        elif paths and os.path.isfile(paths[0]):
            target, raw_syms = paths[0], s_args
        else:
            sys.exit(f"navindex: --slice target not found: {s_args[0]}")
        sym_names = [x.strip() for part in raw_syms for x in part.split(",") if x.strip()]
        if not sym_names:
            sys.exit("navindex: --slice requires at least one symbol name")
        res = slice_symbols(target, sym_names, max_bytes=max_b)
        if res:
            sys.stdout.buffer.write((res + "\n").encode("utf-8"))
        return

    if args.context:
        max_b = 9000 if args.max_bytes is None else args.max_bytes
        p = paths[0]
        search_root = os.path.abspath(p) if os.path.isdir(p) else rroot
        res = context_symbol(args.context, search_root, rroot, max_bytes=max_b)
        if res:
            sys.stdout.buffer.write((res + "\n").encode("utf-8"))
        return

    if args.install_hook:
        install_hook(rroot)
        return

    # FOLDER mode: a single positional that resolves to a directory (CWD- or repo-root-relative).
    if len(paths) == 1:
        p = paths[0]
        cand_cwd = os.path.abspath(p)
        cand_root = p if os.path.isabs(p) else os.path.join(rroot, p)
        folder = cand_cwd if os.path.isdir(cand_cwd) else (cand_root if os.path.isdir(cand_root) else None)
        if folder:
            run_folder(folder, rroot, args)
            return

    # FILE mode: header-refresh each path that is a file.
    any_file = False
    stale = False
    for p in paths:
        if os.path.isfile(p):
            if args.auto and not _wants_header(p, args.threshold, include_autosynced=args.include_autosynced):
                continue  # hook mode: small file without a header — leave it alone
            any_file = True
            if args.check:
                try:
                    orig = open(p, "r", encoding="utf-8-sig").readlines()
                except (UnicodeDecodeError, OSError):
                    continue
                ok, out = build(p, list(orig), explicit=not args.auto, check=True,
                                md_depth=args.md_depth, include_autosynced=args.include_autosynced)
                if ok and out != orig:
                    stale = True
            else:
                build(p, explicit=not args.auto, md_depth=args.md_depth,
                      include_autosynced=args.include_autosynced)
        else:
            print(f"navindex: skip (not a file or folder): {p}", file=sys.stderr)
    if not any_file and not args.auto:  # --auto skipping everything is success, not an error
        sys.exit("navindex: nothing to do (no valid file or folder given)")
    if args.check and stale:
        sys.exit(1)

if __name__ == "__main__":
    main()
