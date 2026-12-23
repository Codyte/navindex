"""Self-check for navindex.py — run: python scripts/test_navindex.py (exit 0 = ok)."""
# ====================== BEGIN NAV INDEX ======================
# NAV INDEX — auto-generated symbol map (refresh via the navindex skill: https://github.com/Codyte/navindex)
#   L27     2.3K  HERE
#   L119    103B  labels
#   L122    2.5K  check_folder_scope
#   L168    1.0K  check_small_headered_refresh
#   L191    1.1K  check_partial_commit_resync
#   L206    6.2K  check_outline
#   L341    3.5K  check_wave2_cli
#   L403    7.1K  check_wave3
#   L532     75B  _read_bytes
#   L537     91B  _read_text
#   L542    4.7K  test_autosynced_skip
#   L630    3.6K  test_line_endings_preserved
#   L701     10K  _run_core
#   L904     35B  test_core
#   L908    566B  test_repo_root_auto_resolution
#   L921    249B  main
# ======================= END NAV INDEX =======================

import json, os, shutil, subprocess, sys, tempfile, time
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import navindex as nv
HERE = os.path.dirname(os.path.abspath(__file__))

PY = (
    '"""doc."""\n'
    "import os\n"
    "class Svc:\n"
    "    def __init__(self):\n"
    "        pass\n"
    "    async def fetch(self):\n"
    "        def inner():\n"
    "            pass\n"
    "        return inner\n"
    "TOP_CONST = 1\n"
    "def solo():\n"
    "    pass\n"
)

TS = (
    "export interface Job { id: string }\n"
    "export type Mode = 'a' | 'b'\n"
    "export class Runner {\n"
    "  constructor(private q: Queue) {}\n"
    "  async run(job: Job): Promise<void> {\n"
    "    fetch(url).then(r => {\n"
    "      log(r)\n"
    "    })\n"
    "  }\n"
    "  onDone = async (r) => {\n"
    "  }\n"
    "}\n"
    "export function main() {}\n"
)

CS = (
    "using System;\n"
    "\n"
    "namespace App\n"
    "{\n"
    "    /// <summary>doc.</summary>\n"
    "    internal static class Runner\n"
    "    {\n"
    "        // ---------- dispatch ----------\n"
    "        public string Name { get; set; } = \"x\";\n"
    "        private static readonly Regex Rx = new Regex(\"a\");\n"
    "        public Runner(int q)\n"
    "        {\n"
    "        }\n"
    "        internal static Dictionary<string, object> Run(string[] args)\n"
    "        {\n"
    "            foreach (var a in args)\n"
    "            {\n"
    "                switch (a)\n"
    "                {\n"
    "                    case \"list-blocks\":\n"
    "                        return null;\n"
    "                    case \"BOOL\":\n"
    "                        return null;\n"
    "                }\n"
    "            }\n"
    "            if (args.Length > 0) return null;\n"
    "            return null;\n"
    "        }\n"
    "        public int Total => 1;\n"
    "    }\n"
    "}\n"
)

GO = (
    "//go:build windows\n"
    "\n"
    "// Package demo exercises Go NAV INDEX generation.\n"
    "package demo\n"
    "\n"
    "type Runner struct{}\n"
    "type Pair[T any] struct { A, B T }\n"
    "func NewRunner() *Runner { return &Runner{} }\n"
    "func (r *Runner) Run() {}\n"
    "func (p Pair[T]) Swap() Pair[T] { return Pair[T]{p.B, p.A} }\n"
)

MD = (
    "# Audit map\n"
    "text\n"
    "## Findings\n"
    "```md\n"
    "## Not a real section\n"
    "```\n"
    "### Detail intentionally omitted\n"
    "## Actions ##\n"
    "## C#\n"
)

def labels(text, ext):
    return [lbl for _, lbl in nv.symbols(text.splitlines(keepends=True), ext)]

def check_folder_scope():
    """A folder run writes nothing outside its folder, and deletes only maps in the folders it
    evaluated: a map beyond that scope was never visited, so it is not known to be stale."""
    args = SimpleNamespace(depth=1, threshold=1, min_lines=0, max_lines=8000,
                           map_only=False, no_map=False, include_ignored=False)
    marker = "<!-- navindex · 2020-01-01 · DO NOT EDIT BY HAND; regen via navindex skill -->"

    def put(repo, rel, text):
        path = os.path.join(repo, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "w", encoding="utf-8", newline="\n").write(text)

    def snapshot(repo):
        out = {}
        for cur, _, files in os.walk(repo):
            for f in files:
                with open(os.path.join(cur, f), "rb") as handle:
                    out[os.path.relpath(os.path.join(cur, f), repo)] = handle.read()
        return out

    repo = tempfile.mkdtemp()
    try:
        put(repo, ".navindex-cache.json", "{}\n")
        put(repo, "src/a.py", "def a():\n    pass\n")
        put(repo, "src/deep/x/y/z/z.py", "def z():\n    pass\n")  # beyond --depth 1 of src
        put(repo, os.path.join("src", "deep", "x", "y", "z", nv.MAP_NAME), f"# __navi__ · old\n{marker}\n")
        put(repo, "sibling/b.py", "def b():\n    pass\n")
        put(repo, os.path.join("sibling", nv.MAP_NAME), f"# __navi__ · old\n{marker}\n")
        put(repo, os.path.join("dist", "deep", nv.MAP_NAME), f"# __navi__ · old\n{marker}\n")  # skipped dir
        deep = os.path.join("src", "deep", "x", "y", "z", nv.MAP_NAME)
        dist = os.path.join("dist", "deep", nv.MAP_NAME)

        before = snapshot(repo)
        nv.run_folder(os.path.join(repo, "src"), repo, args)
        after = snapshot(repo)
        outside = sorted(k for k in set(before) | set(after)
                         if before.get(k) != after.get(k) and not k.startswith("src" + os.sep))
        assert not outside, f"folder run changed files outside its folder: {outside}"
        assert after.get(deep) == before[deep], "folder run touched a map beyond --depth"

        nv.run_folder(repo, repo, args)  # root run evaluates every folder, so nothing it can see is stale
        assert os.path.exists(os.path.join(repo, deep)), "root run deleted a deep map it still evaluates"
        assert os.path.exists(os.path.join(repo, dist)), "root run deleted a map in a folder it never walks"
    finally:
        shutil.rmtree(repo, ignore_errors=True)

def check_small_headered_refresh():
    """A folder run refreshes a header that a small file already has, and adds none to a bare one."""
    import subprocess
    import sys
    with tempfile.TemporaryDirectory() as repo:
        os.mkdir(os.path.join(repo, ".git"))
        old, bare = os.path.join(repo, "old.py"), os.path.join(repo, "bare.py")
        for p in (old, bare):
            with open(p, "w") as f:
                f.write("def a():\n    pass\n")
        nv.build(old, explicit=True)
        with open(old) as f:
            text = f.read()
        with open(old, "w") as f:
            f.write(text.replace("def a():", "X = 1\n\ndef a():"))
        subprocess.run([sys.executable, nv.__file__, "."], cwd=repo, check=True, capture_output=True)
        with open(old) as f:
            lines = f.read().split("\n")
        entry = next(l for l in lines if l.startswith("#   L") and l.endswith(" a"))
        assert lines[int(entry.split()[1][1:]) - 1] == "def a():", entry
        with open(bare) as f:
            assert "NAV INDEX" not in f.read()

def check_partial_commit_resync():
    """`git commit -- path` must end clean: the post-commit hook resyncs the index the pre-commit hook could not reach."""
    with tempfile.TemporaryDirectory() as d:
        def git(*a): return subprocess.run(["git", "-C", d, *a], capture_output=True, text=True).stdout
        git("init", "-q"); git("config", "user.email", "t@t"); git("config", "user.name", "t"); git("config", "core.autocrlf", "false")
        subprocess.run([sys.executable, os.path.join(HERE, "navindex.py"), "--install-hook"], cwd=d, capture_output=True)
        for n in "ab":
            with open(os.path.join(d, n + ".py"), "w", newline="\n") as f: f.write("".join(f"def {n}{i}(): pass\n" for i in range(400)))
        git("add", "-A"); git("commit", "-qm", "init")
        for n in "ab":
            with open(os.path.join(d, n + ".py"), "a", newline="\n") as f: f.write("def x(): pass\n")
        git("add", "a.py", "b.py"); git("commit", "-qm", "part", "--", "a.py")
        st = git("status", "--short").split("\n")
        assert st[0] == "M  b.py" and len([x for x in st if x]) == 1, st

def check_outline():
    """In-memory outline() handles code, diff, grep, JSON, respects max_bytes, and never mutates disk."""
    big_py = "\n".join(f"def fn_{i}():\n    return {i}\n" for i in range(60))
    om = nv.outline(big_py, path_hint="demo.py", max_entries=20, max_bytes=600)
    assert "[navindex map" in om and "fn_0" in om and len(om.encode("utf-8")) <= 600, om

    diff = ("diff --git a/src/a.py b/src/a.py\n+line1\n+line2\n-old\n" + " ctx\n" * 6
            + "diff --git a/src/b.py b/src/b.py\n+only\n" + " ctx\n" * 6)
    dm = nv.outline(diff, max_bytes=500)
    assert "src/a.py" in dm and "+2/-1" in dm and "src/b.py" in dm, dm

    grep = "\n".join([f"src/a.py:{i}: match {i}" for i in range(1, 8)]
                     + [f"src/b.py:{i}: match {i}" for i in range(1, 6)])
    gm = nv.outline(grep, max_bytes=500)
    assert "L1-L7" in gm and "7x" in gm and "src/b.py" in gm, gm

    js = '{\n  "alpha": [\n    1,\n    2,\n    3,\n    4\n  ],\n  "beta": {\n    "k": 1,\n    "m": 2\n  },\n  "gamma": 3\n}\n'
    jm = nv.outline(js, path_hint="cfg.json", max_bytes=500)
    assert '"alpha"' in jm and '"beta"' in jm and '"gamma"' in jm, jm

    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "ro.py")
        open(p, "w", newline="\n").write(big_py)
        before = open(p, "rb").read()
        r = subprocess.run([sys.executable, os.path.join(HERE, "navindex.py"), "--outline", p, "--max-bytes", "500"],
                           capture_output=True, text=True, check=True)
        assert "[navindex map" in r.stdout and len(r.stdout.encode("utf-8")) <= 505, r.stdout
        assert open(p, "rb").read() == before, "--outline mutated file on disk"

    # F91: explicit Lstart-Lend ranges on code, Markdown, JSON
    assert "L1-L3" in om, om
    md_big = "\n".join([f"## Sec {i}\ntext line\nmore text\n" for i in range(6)])
    mm = nv.outline(md_big, path_hint="notes.md", max_bytes=800)
    assert "L1-L4" in mm and "Sec 0" in mm, mm
    assert "L2-L7" in jm, jm

    # F21 + F62: Windows absolute paths in grep/Select-String + BOM strip
    win_grep = "\ufeff" + "\n".join(
        [f"C:\\Users\\dev\\app.py:{i}: hit {i}" for i in range(1, 7)]
        + [f"D:\\proj\\lib.ts:{i}: hit {i}" for i in range(1, 6)]
    )
    wgm = nv.outline(win_grep, max_bytes=600)
    assert "C:\\Users\\dev\\app.py" in wgm and "L1-L6" in wgm and "6x" in wgm, wgm

    # F22 + F01: tab-indented JSON, minified JSON, array of objects, content-first override
    tab_json = "{\n\t\"alpha\": [\n\t\t1,\n\t\t2\n\t],\n\t\"beta\": {\n\t\t\"x\": 1\n\t},\n\t\"gamma\": 3\n}\n"
    tjm = nv.outline(tab_json, path_hint="wrong.py", max_bytes=600)
    assert '"alpha"' in tjm and '"beta"' in tjm and '"gamma"' in tjm, tjm
    assert nv.outline(diff, path_hint="fake.py", max_bytes=500).startswith("[navindex map")
    assert "6x" in nv.outline(win_grep, path_hint="fake.py", max_bytes=600)

    min_obj = json.dumps({"alpha": [1, 2, 3], "beta": {"k": 1}, "gamma": "hello"})
    mom = nv.outline(min_obj, max_bytes=500)
    assert '"alpha"' in mom and "[3]" in mom and '"beta"' in mom, mom

    min_arr = json.dumps([{"id": f"i{i}", "name": f"n{i}", "type": "node"} for i in range(40)])
    mam = nv.outline(min_arr, max_bytes=700, max_entries=5)
    assert "40 items" in mam and 'id="i0"' in mam and "[+35 more]" in mam, mam

    arr_multiline = (
        "[\n"
        "  {\n"
        '    "id": "u1",\n'
        '    "name": "Alpha",\n'
        '    "type": "admin"\n'
        "  },\n"
        "  {\n"
        '    "id": "u2",\n'
        '    "name": "Beta",\n'
        '    "type": "user"\n'
        "  }\n"
        "]\n"
    )
    amm = nv.outline(arr_multiline, path_hint="users.json", max_bytes=600)
    assert "L2-L6" in amm and 'id="u1"' in amm and 'type="admin"' in amm and "L7-L11" in amm, amm

    # F23-F25: testlog, buildlog, gitlog
    testlog = (
        "=== FAILURES ===\n"
        "___ test_one ___\n"
        "def test_one():\n"
        ">       assert 1 == 2\n"
        "E       AssertionError: bad\n"
        "FAILED tests/test_a.py::test_one - AssertionError\n"
        "FAILED tests/test_b.py::test_two - ValueError\n"
        "=== short test summary info ===\n"
        "=== 2 failed, 10 passed in 0.42s ===\n"
        "done\n"
    )
    tlm = nv.outline(testlog, max_bytes=700)
    assert "results" in tlm and "FAILED tests/test_a.py" in tlm and "2 failed, 10 passed" in tlm, tlm

    buildlog = (
        "Microsoft (R) Build Engine\n"
        "src\\A.cs(10,5): error CS1002: ; expected\n"
        "src\\B.ts(22,3): error TS2322: Type 'string' is not assignable\n"
        "foo.c:12:5: error: undeclared identifier\n"
        "line 5\nline 6\nline 7\nline 8\nline 9\n"
        "Build FAILED.\n"
    )
    blm = nv.outline(buildlog, max_bytes=700)
    assert "errors" in blm and "CS1002" in blm and "TS2322" in blm and "Build FAILED" in blm, blm

    gitlog = "\n".join(
        f"commit {i:07x}abcdef\nAuthor: Dev <d@e>\nDate: Mon\n\n    feat: change {i}\n"
        for i in range(1, 5)
    )
    glm = nv.outline(gitlog, max_bytes=700)
    assert "commits" in glm and "feat: change 1" in glm and "L1-L6" in glm, glm
    oneline_git = "\n".join(f"{i:07x} feat: commit {i}" for i in range(1, 13))
    ogm = nv.outline(oneline_git, max_bytes=700)
    assert "commits" in ogm and "0000001" in ogm and "feat: commit 1" in ogm, ogm

    # F95: secret redaction
    sec_log = (
        "=== Auth token=super_secret_tok ===\n"
        "line 2\nline 3\nline 4\nline 5\nline 6\nline 7\n"
        "ERROR Bearer eyJhbGciOi.payload.sig failed\n"
        "ERROR key ghp_1234567890abcdef sk-proj1234567890abcdef1234\n"
        "=== End api_key: my_api_secret_99 ===\n"
    )
    slm = nv.outline(sec_log, max_bytes=900)
    for leaked in ("super_secret_tok", "eyJhbGciOi", "ghp_1234567890abcdef", "sk-proj1234567890abcdef1234", "my_api_secret_99"):
        assert leaked not in slm, (leaked, slm)
    assert "[REDACTED]" in slm, slm

    # Latency: 5000-line Python file < 50 ms
    py5k = "\n".join(f"def fn_{i}(x):\n    y = x + {i}\n    return y\n" for i in range(1670))
    t0 = time.perf_counter()
    om5k = nv.outline(py5k, path_hint="big5k.py", max_bytes=1000)
    dt_ms = (time.perf_counter() - t0) * 1000.0
    assert "[navindex map" in om5k and dt_ms < 50.0, f"5k outline took {dt_ms:.1f} ms"
    return dt_ms


def check_wave2_cli():
    """Verify --cap, --check, --find, and --slice CLI features."""
    assert nv.heft(["x" * 99 + "\n"] * 120) == ""
    assert nv.heft(["x" * 99 + "\n"] * 120, cap=10000) == "11K"

    with tempfile.TemporaryDirectory() as d:
        os.mkdir(os.path.join(d, ".git"))
        src = os.path.join(d, "src")
        os.mkdir(src)
        big = os.path.join(src, "mod.py")
        open(big, "w", newline="\n").write(
            "".join(f"def helper_{i}():\n    return {i}\n\n" for i in range(120))
        )
        doc = os.path.join(src, "guide.md")
        open(doc, "w", newline="\n").write("# Intro\ntext\n## Details\nmore\n")

        # --check on unindexed repo -> exits 1 and writes nothing
        r1 = subprocess.run([sys.executable, nv.__file__, "--check"], cwd=d, capture_output=True, text=True)
        assert r1.returncode == 1, r1.stdout + r1.stderr
        assert not os.path.exists(os.path.join(d, nv.MAP_NAME))
        assert not os.path.exists(os.path.join(d, nv.CACHE_NAME))
        assert "NAV INDEX" not in open(big).read()

        # --find without cache (live walk)
        rf_live = subprocess.run([sys.executable, nv.__file__, "--find", "helper_42"],
                                 cwd=d, capture_output=True, text=True, check=True)
        assert "src/mod.py:L" in rf_live.stdout and "helper_42" in rf_live.stdout, rf_live.stdout

        # Full run (with root code file too) -> --check exits 0
        open(os.path.join(d, "root_app.py"), "w", newline="\n").write("def root_fn():\n    return 1\n")
        subprocess.run([sys.executable, nv.__file__, "--cap", "10000"], cwd=d, check=True, capture_output=True)
        r2 = subprocess.run([sys.executable, nv.__file__, "--check"], cwd=d, capture_output=True, text=True)
        assert r2.returncode == 0, r2.stdout + r2.stderr

        # Edit file -> --check detects drift and exits 1 without mutating
        with open(big, "a", newline="\n") as f:
            f.write("def brand_new():\n    return 999\n")
        before = open(big, "rb").read()
        r3 = subprocess.run([sys.executable, nv.__file__, "--check", big], cwd=d, capture_output=True, text=True)
        assert r3.returncode == 1 and open(big, "rb").read() == before

        # --find with cache + --max-bytes cap
        rf_cache = subprocess.run([sys.executable, nv.__file__, "--find", "helper_", "--max-bytes", "300"],
                                  cwd=d, capture_output=True, text=True, check=True)
        assert "src/mod.py:L" in rf_cache.stdout and len(rf_cache.stdout.encode("utf-8")) <= 305, rf_cache.stdout

        # --slice Python & Markdown symbols, bounded by --max-bytes
        rs_py = subprocess.run([sys.executable, nv.__file__, "--slice", big, "helper_0,helper_1"],
                               cwd=d, capture_output=True, text=True, check=True)
        assert "def helper_0():" in rs_py.stdout and "def helper_1():" in rs_py.stdout, rs_py.stdout
        assert "def helper_2():" not in rs_py.stdout

        rs_md = subprocess.run([sys.executable, nv.__file__, "--slice", doc, "Details"],
                               cwd=d, capture_output=True, text=True, check=True)
        assert "## Details" in rs_md.stdout and "more" in rs_md.stdout, rs_md.stdout
        assert "# Intro" not in rs_md.stdout

        rs_cap = subprocess.run([sys.executable, nv.__file__, "--slice", big, "helper_0,helper_1,helper_2", "--max-bytes", "110"],
                                cwd=d, capture_output=True, text=True, check=True)
        assert len(rs_cap.stdout.encode("utf-8")) <= 115 and "truncated" in rs_cap.stdout, rs_cap.stdout


def check_wave3():
    """Verify Wave 3 parsers, adaptive MD, map/safety polish, hook v2, and --context."""
    # F31: multi-line C# & TS/JS signatures
    ts_ml = (
        "export class Api {\n"
        "  async request(\n"
        "    path: string,\n"
        "    body: Record<string, unknown>,\n"
        "  ): Promise<Response> {\n"
        "    return fetch(path)\n"
        "  }\n"
        "}\n"
    )
    assert labels(ts_ml, ".ts") == ["class Api", ".request"], labels(ts_ml, ".ts")

    cs_ml = (
        "public class Worker\n"
        "{\n"
        "    #region Helpers\n"
        "    public async Task<int> RunAsync(\n"
        "        string input,\n"
        "        CancellationToken ct)\n"
        "    {\n"
        "        return input switch\n"
        "        {\n"
        '            "ping" => 1,\n'
        '            "Status" => 2,\n'
        "        };\n"
        "    }\n"
        "}\n"
    )
    cs_lbls = labels(cs_ml, ".cs")
    assert cs_lbls == ["class Worker", "Helpers", ".RunAsync", '"ping" =>'], cs_lbls

    # F34: Python decorator + def fusion
    py_dec = (
        '@app.get("/users")\n'
        "async def list_users():\n"
        "    return []\n"
        "@cached\n"
        "def compute(x):\n"
        "    return x\n"
    )
    py_syms = nv.symbols(py_dec.splitlines(keepends=True), ".py")
    assert py_syms == [(1, 'list_users (@app.get("/users"))'), (4, "compute (@cached)")], py_syms

    # F37: .rs, .sql, .sh/.bash, .st/.scl
    rs_src = "pub struct Cfg { x: i32 }\npub enum Mode { A, B }\npub trait Run { fn go(&self); }\nimpl Run for Cfg {\n    fn go(&self) {}\n}\npub async fn main() {}\n"
    assert labels(rs_src, ".rs") == ["struct Cfg", "enum Mode", "trait Run", "impl Run for Cfg", ".go", "main"], labels(rs_src, ".rs")
    assert nv.comment_token("lib.rs") == "//"

    sql_src = "CREATE TABLE IF NOT EXISTS users (id INT);\nCREATE OR REPLACE VIEW active_users AS SELECT * FROM users;\nCREATE INDEX idx_u ON users(id);\n"
    assert labels(sql_src, ".sql") == ["TABLE users", "VIEW active_users", "INDEX idx_u"], labels(sql_src, ".sql")
    assert nv.comment_token("q.sql") == "--"

    sh_src = "#!/usr/bin/env bash\nbuild_all() {\n  echo ok\n}\nfunction deploy_app {\n  echo go\n}\n"
    assert labels(sh_src, ".sh") == ["build_all", "deploy_app"], labels(sh_src, ".sh")
    assert nv.comment_token("run.sh") == "#"

    st_src = "FUNCTION_BLOCK FB_Drive\nEND_FUNCTION_BLOCK\nFUNCTION Calc : INT\nEND_FUNCTION\nPROGRAM Main\nEND_PROGRAM\nVAR_GLOBAL\nEND_VAR\n"
    assert labels(st_src, ".st") == ["FUNCTION_BLOCK FB_Drive", "FUNCTION Calc", "PROGRAM Main", "VAR_GLOBAL"], labels(st_src, ".st")
    assert nv.comment_token("plc.st") == "//" and nv.comment_token("plc.scl") == "//"

    # F38: Adaptive Markdown ### (> 6000 B section or md_depth=3)
    big_sec = "# Title\n## Small\ntext\n### Skipped\n## Huge\n" + ("word " * 1400 + "\n") + "### IncludedSub\ntext\n"
    ds_adapt = [lbl for _, lbl in nv.doc_symbols(big_sec.splitlines(keepends=True), ".md")]
    assert "IncludedSub" in ds_adapt and "Skipped" not in ds_adapt, ds_adapt
    ds_d3 = [lbl for _, lbl in nv.doc_symbols(MD.splitlines(keepends=True), ".md", md_depth=3)]
    assert "Detail intentionally omitted" in ds_d3, ds_d3

    # F42, F48, F75, F67/F71, F97
    with tempfile.TemporaryDirectory() as d:
        def git(*a):
            return subprocess.run(["git", "-C", d, *a], capture_output=True, text=True)
        git("init", "-q"); git("config", "user.email", "t@t"); git("config", "user.name", "t"); git("config", "core.autocrlf", "false")

        # F75: merge conflict markers skip indexing/rewriting
        conf = os.path.join(d, "conflict.py")
        conf_txt = "def a():\n<<<<<<< HEAD\n    return 1\n=======\n    return 2\n>>>>>>> branch\n"
        open(conf, "w", newline="\n").write(conf_txt)
        ok, _ = nv.build(conf, explicit=True)
        assert not ok and open(conf, encoding="utf-8").read() == conf_txt

        # F42: write_map …+N suffix when > 24 symbols + F48: date-stamp invariance
        many = os.path.join(d, "many.py")
        open(many, "w", newline="\n").write("".join(f"def fn_{i}():\n    return {i}\n" for i in range(30)))
        caller = os.path.join(d, "caller.py")
        open(caller, "w", newline="\n").write("from many import fn_3\nx = fn_3()\ny = fn_3()\n")
        os.makedirs(os.path.join(d, "sub"), exist_ok=True)
        sub_f = os.path.join(d, "sub", "item.py")
        open(sub_f, "w", newline="\n").write("def sub_fn():\n    return 1\n")

        subprocess.run([sys.executable, nv.__file__, "sub", "--threshold", "1"], cwd=d, check=True, capture_output=True)
        sub_map = os.path.join(d, "sub", nv.MAP_NAME)
        # Replace date stamp with an older date (F48) and verify _write_if_changed skips rewrite
        old_text = open(sub_map, encoding="utf-8").read().replace(str(nv.datetime.date.today()), "2020-01-01")
        open(sub_map, "w", encoding="utf-8", newline="\n").write(old_text)
        subprocess.run([sys.executable, nv.__file__, "sub", "--threshold", "1"], cwd=d, check=True, capture_output=True)
        assert "2020-01-01" in open(sub_map, encoding="utf-8").read(), "F48: date-only diff rewrote map"

        subprocess.run([sys.executable, nv.__file__, "--threshold", "1"], cwd=d, check=True, capture_output=True)
        # Test F42 on a subfolder with >24 symbols
        os.makedirs(os.path.join(d, "bigmod"), exist_ok=True)
        shutil.copy(many, os.path.join(d, "bigmod", "many.py"))
        subprocess.run([sys.executable, nv.__file__, "bigmod", "--threshold", "1"], cwd=d, check=True, capture_output=True)
        big_map = open(os.path.join(d, "bigmod", nv.MAP_NAME), encoding="utf-8").read()
        assert "…+6" in big_map, big_map

        # F97: --context <symbol>
        rc = subprocess.run([sys.executable, nv.__file__, "--context", "fn_3", "--max-bytes", "9000"],
                            cwd=d, capture_output=True, text=True, check=True)
        assert "def fn_3():" in rc.stdout and "References (" in rc.stdout and "caller.py:L" in rc.stdout and "x = fn_3()" in rc.stdout, rc.stdout
        assert "BEGIN NAV INDEX" not in rc.stdout and "25B  fn_3" not in rc.stdout, rc.stdout
        assert len(rc.stdout.encode("utf-8")) <= 9000

        # F67 + F71: hook v2 normalizes python path and regenerates map on A/D/R
        subprocess.run([sys.executable, nv.__file__, "--install-hook"], cwd=d, check=True, capture_output=True)
        hook_txt = open(os.path.join(d, ".git", "hooks", "pre-commit"), encoding="utf-8").read()
        assert sys.executable.replace(os.sep, "/") in hook_txt and "--diff-filter=ADR" in hook_txt and "--map-only" in hook_txt
        os.makedirs(os.path.join(d, "pkg"), exist_ok=True)
        open(os.path.join(d, "pkg", "added.py"), "w", newline="\n").write("def pkg_fn():\n    return 1\n")
        git("add", "pkg/added.py")
        cm = git("commit", "-m", "add pkg")
        assert cm.returncode == 0, cm.stdout + cm.stderr
        assert os.path.exists(os.path.join(d, "pkg", nv.MAP_NAME)), "F71 hook did not generate pkg/__navi__.md"
        tracked = git("ls-files", "pkg/__navi__.md").stdout.strip()
        assert tracked == "pkg/__navi__.md", tracked


def _read_bytes(p):
    with open(p, "rb") as f:
        return f.read()


def _read_text(p):
    with open(p, "r", encoding="utf-8") as f:
        return f.read()


def test_autosynced_skip():
    """Files with AUTO-SYNCED in the first 15 lines are skipped by default; --include-autosynced opts in."""
    with tempfile.TemporaryDirectory() as d:
        os.mkdir(os.path.join(d, ".git"))
        synced_cs = os.path.join(d, "CliKit.cs")
        synced_cs_txt = "// AUTO-SYNCED from cli/csharp/Start.Cli.Kit\n// DO NOT EDIT\npublic class Kit\n{\n    public static void Run() {}\n}\n"
        with open(synced_cs, "w", encoding="utf-8", newline="\n") as f:
            f.write(synced_cs_txt)

        # Generated + auto-synced at line 14: must NOT be stripped or rewritten
        synced_py = os.path.join(d, "docs_scrub.py")
        synced_py_txt = (
            "# Generated by sync. Do not edit\n"
            + "".join(f"# pad {i}\n" for i in range(12))
            + "# auto-synced marker on line 14\n"
            "def check():\n    return True\n"
        )
        with open(synced_py, "w", encoding="utf-8", newline="\n") as f:
            f.write(synced_py_txt)

        # Existing large NAV INDEX header (>15 lines) pushing Auto-Synced past raw line 15
        synced_hdr = os.path.join(d, "CommercialLicense.py")
        pad_syms = "".join(f"#   L{30 + i:<5}    5B  f{i}\n" for i in range(18))
        synced_hdr_txt = (
            "# ====================== BEGIN NAV INDEX ======================\n"
            "# NAV INDEX — stale\n"
            + pad_syms
            + "# ======================= END NAV INDEX =======================\n\n"
            "# Auto-Synced from cli/\n"
            "def verify():\n    return 1\n"
        )
        with open(synced_hdr, "w", encoding="utf-8", newline="\n") as f:
            f.write(synced_hdr_txt)

        # File mentioning auto-synced only at line 25 (beyond first 15 lines) MUST be indexed
        normal_py = os.path.join(d, "normal.py")
        normal_py_txt = "".join(f"X_{i} = {i}\n" for i in range(24)) + "# auto-synced note below line 15\ndef real_fn():\n    return 2\n"
        with open(normal_py, "w", encoding="utf-8", newline="\n") as f:
            f.write(normal_py_txt)

        before_cs = _read_bytes(synced_cs)
        before_py = _read_bytes(synced_py)
        before_hdr = _read_bytes(synced_hdr)

        # Direct build() and _wants_header() respect default skip
        ok, _ = nv.build(synced_cs, explicit=True)
        assert ok and _read_bytes(synced_cs) == before_cs
        assert not nv._wants_header(synced_cs, 1)
        assert not nv._wants_header(synced_hdr, 1)

        # Folder run skips all 3 AUTO-SYNCED files, updates normal.py, and reports count
        r_folder = subprocess.run([sys.executable, nv.__file__, "--threshold", "1"],
                                  cwd=d, capture_output=True, text=True, check=True)
        assert "auto-synced skipped=3" in r_folder.stdout, r_folder.stdout
        assert _read_bytes(synced_cs) == before_cs
        assert _read_bytes(synced_py) == before_py
        assert _read_bytes(synced_hdr) == before_hdr
        assert "BEGIN NAV INDEX" in _read_text(normal_py)
        assert "CliKit.cs" in _read_text(os.path.join(d, nv.MAP_NAME))

        # --check on repo exits 0 even though AUTO-SYNCED files have no/stale headers
        r_chk = subprocess.run([sys.executable, nv.__file__, "--threshold", "1", "--check"],
                               cwd=d, capture_output=True, text=True)
        assert r_chk.returncode == 0, r_chk.stdout + r_chk.stderr

        # File mode (explicit, --auto, --check) leaves AUTO-SYNCED files untouched
        for extra in ([], ["--auto"], ["--check"]):
            r_f = subprocess.run([sys.executable, nv.__file__, *extra, synced_cs],
                                 cwd=d, capture_output=True, text=True)
            assert r_f.returncode == 0, (extra, r_f.stdout + r_f.stderr)
            assert _read_bytes(synced_cs) == before_cs

        # --include-autosynced opts back in (folder mode + file mode)
        r_chk_inc = subprocess.run([sys.executable, nv.__file__, "--check", "--include-autosynced", synced_cs],
                                   cwd=d, capture_output=True, text=True)
        assert r_chk_inc.returncode == 1, r_chk_inc.stdout + r_chk_inc.stderr

        r_inc = subprocess.run([sys.executable, nv.__file__, "--threshold", "1", "--include-autosynced"],
                               cwd=d, capture_output=True, text=True, check=True)
        assert "auto-synced skipped" not in r_inc.stdout, r_inc.stdout
        assert "BEGIN NAV INDEX" in _read_text(synced_cs)

        subprocess.run([sys.executable, nv.__file__, "--include-autosynced", synced_hdr],
                       cwd=d, capture_output=True, text=True, check=True)
        assert _read_bytes(synced_hdr) != before_hdr and "def verify" not in _read_text(synced_hdr).splitlines()[2]
        assert "verify" in _read_text(synced_hdr)


def test_line_endings_preserved():
    """Header insert/refresh and map updates preserve dominant CRLF vs LF line endings (plus BOM)."""
    with tempfile.TemporaryDirectory() as d:
        os.mkdir(os.path.join(d, ".git"))
        sub = os.path.join(d, "sub")
        os.mkdir(sub)

        # Pure CRLF & LF via CLI folder mode (insert + refresh)
        crlf_f = os.path.join(sub, "win.py")
        lf_f = os.path.join(sub, "unix.py")
        with open(crlf_f, "w", encoding="utf-8", newline="\r\n") as f:
            f.write(PY)
        with open(lf_f, "w", encoding="utf-8", newline="\n") as f:
            f.write(PY)

        subprocess.run([sys.executable, nv.__file__, "sub", "--threshold", "1"],
                       cwd=d, check=True, capture_output=True)
        b_crlf = _read_bytes(crlf_f)
        b_lf = _read_bytes(lf_f)
        assert b"BEGIN NAV INDEX" in b_crlf and b"\r\n" in b_crlf and b"\n" not in b_crlf.replace(b"\r\n", b"")
        assert b"BEGIN NAV INDEX" in b_lf and b"\r\n" not in b_lf

        # Append a function and refresh -> CRLF stays CRLF
        with open(crlf_f, "a", encoding="utf-8", newline="\r\n") as f:
            f.write("def added():\n    return 42\n")
        subprocess.run([sys.executable, nv.__file__, crlf_f], cwd=d, check=True, capture_output=True)
        b_crlf2 = _read_bytes(crlf_f)
        assert b"added" in b_crlf2 and b"\n" not in b_crlf2.replace(b"\r\n", b"")

        # Mixed file: 1 stray LF line at top, dominant CRLF body -> normalized to CRLF
        mixed_crlf = os.path.join(d, "mixed_crlf.py")
        with open(mixed_crlf, "wb") as f:
            f.write(b"#!/usr/bin/env python3\n" + (b"def f():\r\n    pass\r\n" * 6))
        assert nv.file_eol(mixed_crlf) == "\r\n"
        nv.build(mixed_crlf, explicit=True)
        bm1 = _read_bytes(mixed_crlf)
        assert b"BEGIN NAV INDEX" in bm1 and b"\r\n" in bm1 and b"\n" not in bm1.replace(b"\r\n", b"")

        # Mixed file: 1 stray CRLF line at top, dominant LF body -> normalized to LF
        mixed_lf = os.path.join(d, "mixed_lf.py")
        with open(mixed_lf, "wb") as f:
            f.write(b"#!/usr/bin/env python3\r\n" + (b"def f():\n    pass\n" * 6))
        assert nv.file_eol(mixed_lf) == "\n"
        nv.build(mixed_lf, explicit=True)
        bm2 = _read_bytes(mixed_lf)
        assert b"BEGIN NAV INDEX" in bm2 and b"\r\n" not in bm2

        # BOM + CRLF preserved, and passing \r\n lines directly to build() never creates \r\r\n
        bom_crlf = os.path.join(d, "bom.ps1")
        with open(bom_crlf, "wb") as f:
            f.write(b"\xef\xbb\xbffunction Get-Demo {\r\n    return 1\r\n}\r\n")
        with open(bom_crlf, "r", encoding="utf-8-sig", newline="") as f:
            raw_crlf_lines = f.readlines()
        ok, _ = nv.build(bom_crlf, lines=raw_crlf_lines, explicit=True)
        assert ok
        bb = _read_bytes(bom_crlf)
        assert bb.startswith(b"\xef\xbb\xbf") and b"\r\r\n" not in bb and b"\n" not in bb.replace(b"\r\n", b"")

        # Existing CRLF __navi__.md stays CRLF on update
        sub_map = os.path.join(sub, nv.MAP_NAME)
        map_bytes = _read_bytes(sub_map)
        with open(sub_map, "wb") as f:
            f.write(map_bytes.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
        with open(os.path.join(sub, "extra.py"), "w", encoding="utf-8", newline="\n") as f:
            f.write("def extra():\n    return 1\n")
        subprocess.run([sys.executable, nv.__file__, "sub", "--threshold", "1"],
                       cwd=d, check=True, capture_output=True)
        bm_map = _read_bytes(sub_map)
        assert b"extra.py" in bm_map and b"\r\n" in bm_map and b"\n" not in bm_map.replace(b"\r\n", b"")


def _run_core():
    py = labels(PY, ".py")
    assert py == ["Svc", ".__init__", ".fetch", "TOP_CONST", "solo"], py  # inner() NOT indexed
    ts = labels(TS, ".ts")
    assert ts == ["Job", "Mode", "class Runner", ".constructor", ".run", ".onDone", "main"], ts
    # fetch(...) inside a method body must not appear (deeper than member indent)
    assert ".fetch" not in ts and "fetch" not in ts

    cs = labels(CS, ".cs")
    assert cs == ["class Runner", "dispatch", ".Name", ".Runner", ".Run",
                  'case "list-blocks"', ".Total"], cs
    # statements are never members, `= new Regex(` is a field, and a switch over data
    # values (`case "BOOL"`) is not a dispatch target
    for bad in (".if", ".foreach", ".switch", ".return", ".Regex", ".Rx", 'case "BOOL"'):
        assert bad not in cs, bad
    assert nv.comment_token("x.cs") == "//"
    go = labels(GO, ".go")
    assert go == ["type Runner", "type Pair", "NewRunner", "Runner.Run", "Pair.Swap"], go
    assert nv.comment_token("main.go") == "//"
    assert ".go" in nv.CODE_EXT
    assert nv.doc_symbols(MD.splitlines(keepends=True), ".md") == [
        (1, "Audit map"), (3, "Findings"), (8, "Actions"), (9, "C#")]
    assert nv.doc_symbols(MD.splitlines(keepends=True), ".json") == []
    assert nv.comment_token("notes.md") == "<!--"
    for name in ("README.md", "CONTRIBUTING.md", "LICENSE", "LICENSE.md", "SECURITY.md", nv.MAP_NAME):
        assert nv.header_exempt(name), name

    with tempfile.TemporaryDirectory() as d:
        # EOL preservation: LF stays LF, CRLF stays CRLF, across a header build
        lf, crlf = os.path.join(d, "lf.py"), os.path.join(d, "crlf.py")
        open(lf, "w", newline="\n").write(PY)
        open(crlf, "w", newline="\r\n").write(PY)
        nv.build(lf); nv.build(crlf)
        assert b"\r\n" not in open(lf, "rb").read()
        body = open(crlf, "rb").read()
        assert b"\r\n" in body and b"\n" not in body.replace(b"\r\n", b"")

        # idempotency: second build is byte-identical
        before = open(lf, "rb").read()
        nv.build(lf)
        assert open(lf, "rb").read() == before

        # header line numbers point at the real symbols
        lines = open(lf, encoding="utf-8").read().splitlines()
        for entry in [l for l in lines if l.startswith("#   L")]:
            n, size, lbl = entry[5:].split(None, 2)
            assert size[-1] in "BK" and size[0].isdigit(), entry
            target = lines[int(n) - 1]
            assert lbl.lstrip(".") in target, (entry, target)

        # --auto gate: small headerless file untouched, headered file refreshed
        small = os.path.join(d, "small.py")
        open(small, "w", newline="\n").write("def a():\n    pass\n")
        assert not nv._wants_header(small, 300)
        assert nv._wants_header(lf, 300)  # has a header now, size irrelevant

        # C# header: '//' token, inserted below a leading /* */ banner, idempotent
        cs_path = os.path.join(d, "app.cs")
        open(cs_path, "w", newline="\n").write("/* license */\n" + CS)
        nv.build(cs_path)
        text = open(cs_path, encoding="utf-8").read()
        assert text.startswith("/* license */\n// ====="), text[:80]
        first = open(cs_path, "rb").read()
        nv.build(cs_path)
        assert open(cs_path, "rb").read() == first

        # Go: preserve build constraints and package docs, then insert a valid // header after
        # the package clause. gofmt is an optional stronger syntax check when available.
        go_path = os.path.join(d, "demo.go")
        open(go_path, "w", newline="\n").write(GO)
        nv.build(go_path)
        go_before = open(go_path, "rb").read()
        nv.build(go_path)
        assert open(go_path, "rb").read() == go_before
        go_lines = open(go_path, encoding="utf-8").read().splitlines()
        package_line = go_lines.index("package demo")
        assert go_lines[0] == "//go:build windows"
        assert go_lines[package_line - 1] == "// Package demo exercises Go NAV INDEX generation."
        assert go_lines[package_line + 2].startswith("// ===")
        for entry in [line for line in go_lines if line.startswith("//   L")]:
            n, _size, lbl = entry[6:].split(None, 2)
            target = go_lines[int(n) - 1]
            assert lbl.split(".")[-1].replace("type ", "") in target, (entry, target)
        if gofmt := shutil.which("gofmt"):
            subprocess.run([gofmt, "-w", go_path], check=True)

        # Markdown owns its outline: the folder map only points to this hidden header range.
        md_path = os.path.join(d, "audit.md")
        open(md_path, "w", newline="\n").write(MD)
        nv.build(md_path)
        md_before = open(md_path, "rb").read()
        nv.build(md_path)
        assert open(md_path, "rb").read() == md_before
        md_lines = open(md_path, encoding="utf-8").read().splitlines()
        assert nv.nav_header_range(md_lines, "<!--") == "NAV L1-L7"
        header = "\n".join(md_lines[:7])
        assert "Audit map" in header and "Actions" in header
        assert "Not a real section" not in header
        assert md_lines[8] == "# Audit map"
        assert nv._wants_header(md_path, 300)

        # YAML front matter must remain first; the NAV header starts after it and its blank line.
        front = os.path.join(d, "skill.md")
        open(front, "w", newline="\n").write("---\nname: demo\n---\n\n# Front\n")
        nv.build(front)
        front_lines = open(front, encoding="utf-8").read().splitlines()
        assert front_lines[:4] == ["---", "name: demo", "---", ""]
        assert nv.nav_header_range(front_lines, "<!--") == "NAV L5-L8"
        assert front_lines[9] == "# Front"

        # Generated output never gets an in-file header from a folder or --auto run; a stale one is removed.
        assert nv.is_generated(["x\n", "@generated\n"], "x.md") and not nv.is_generated(["do not edit\n"], "x.md")
        gen_path = os.path.join(d, "coverage.md")
        open(gen_path, "w", newline="\n").write("<!-- Generated by scripts/gen-coverage.ps1. Do not edit by hand. -->\n# Coverage\n")
        nv.build(gen_path)
        assert "BEGIN NAV INDEX" not in open(gen_path, encoding="utf-8").read()
        assert not nv._wants_header(gen_path, 300)
        nv.build(gen_path, explicit=True)  # file mode, named by path: header kept
        assert "BEGIN NAV INDEX" in open(gen_path, encoding="utf-8").read()
        nv.build(gen_path)
        assert "BEGIN NAV INDEX" not in open(gen_path, encoding="utf-8").read()

        # Public repository documents are explicit exceptions, even in direct file mode.
        security = os.path.join(d, "SECURITY.md")
        open(security, "w", newline="\n").write("# Security\n")
        nv.build(security)
        assert "BEGIN NAV INDEX" not in open(security, encoding="utf-8").read()

    with tempfile.TemporaryDirectory() as d:
        # gitignored paths stay out of the walk (and --include-ignored puts them back)
        run = lambda *a: subprocess.run(["git", "-C", d, *a], capture_output=True)
        run("init", "-q")
        open(os.path.join(d, ".gitignore"), "w").write("payload/\nsecret.py\n")
        os.mkdir(os.path.join(d, "payload"))
        for rel in ("keep.py", "secret.py", "payload/leak.py"):
            open(os.path.join(d, rel), "w").write("def f():\n    pass\n")
        ign = nv.git_ignored(d)
        got = {os.path.relpath(p, d).replace(os.sep, "/") for p in nv.walk(d, 6, d, ign)}
        assert got == {"keep.py"}, got
        allf = {os.path.relpath(p, d).replace(os.sep, "/") for p in nv.walk(d, 6, d)}
        assert allf == {"keep.py", "secret.py", "payload/leak.py"}, allf

    with tempfile.TemporaryDirectory() as d:
        # Folder mode is stable; Markdown headings stay in-file, not in the folder map.
        repo = os.path.join(d, "repo")
        pkg = os.path.join(repo, "pkg")
        os.makedirs(os.path.join(repo, ".git"))
        os.makedirs(pkg)
        open(os.path.join(pkg, "demo.go"), "w", newline="\n").write(GO)
        open(os.path.join(pkg, "audit.md"), "w", newline="\n").write(MD)
        old = ("# ====================== BEGIN NAV INDEX ======================\n"
               "# NAV INDEX — old\n"
               "#   L6     Public\n"
               "# ======================= END NAV INDEX =======================\n\n"
               "# Public\n")
        readme = os.path.join(repo, "README.md")
        open(readme, "w", encoding="utf-8", newline="\n").write(old)
        open(os.path.join(repo, "LICENSE"), "w", newline="\n").write("MIT\n")
        assert nv._wants_header(readme, 300)  # cleanup of an old generated header
        args = SimpleNamespace(depth=6, threshold=1, min_lines=0, max_lines=8000,
                               map_only=False, no_map=False, include_ignored=False)
        nv.run_folder(repo, repo, args)
        first_tree = open(os.path.join(repo, nv.MAP_NAME), "rb").read()
        first_map = open(os.path.join(pkg, nv.MAP_NAME), "rb").read()
        assert b"audit.md** (17 ln) \xe2\x80\x94 NAV L1-L7" in first_map
        assert b"Audit map" not in first_map and b"Actions" not in first_map
        assert b"audit.md(17; NAV L1-L7)" in first_tree
        assert b"README.md(1)" in first_tree and b"LICENSE(1)" in first_tree
        assert b"README.md(1; NAV" not in first_tree
        assert open(readme, encoding="utf-8").read() == "# Public\n"
        assert not nv._wants_header(readme, 300)
        nv.run_folder(repo, repo, args)
        assert open(os.path.join(repo, nv.MAP_NAME), "rb").read() == first_tree
        assert open(os.path.join(pkg, nv.MAP_NAME), "rb").read() == first_map

    # heft: ordinary file silent; big or wide file flagged for the map
    assert nv.heft(["x\n"] * 10) == ""
    assert nv.heft(["x" * 99 + "\n"] * 400) == "39K"
    assert nv.heft(["y" * 2000 + "\n"]) == "2.0K wide"
    assert nv._size(1023) == "1023B" and nv._size(1536) == "1.5K" and nv._size(20480) == "20K"

    # unsupported types are never written; .mjs/.cjs get // comments
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "a.vue")
        open(p, "w").write("x\n")
        nv.build(p, explicit=True)
        assert open(p).read() == "x\n"
    assert nv.comment_token("a.mjs") == nv.comment_token("a.cjs") == "//"
    assert labels("export default async function serve() {}\n", ".mjs") == ["serve"]
    with tempfile.TemporaryDirectory() as d:
        mp = os.path.join(d, nv.MAP_NAME)
        assert nv._write_if_changed(mp, ["# __navi__ · `./`", "<!-- navindex · 2026-12-20 · x -->", "", "- **a.mjs** (1 ln)"])
        assert b"\r\n" not in open(mp, "rb").read(), "new __navi__.md should be LF"

    check_folder_scope()
    check_small_headered_refresh()
    check_partial_commit_resync()
    dt_ms = check_outline()
    check_wave2_cli()
    check_wave3()
    return dt_ms


def test_core():
    _run_core()


def test_repo_root_auto_resolution():
    with tempfile.TemporaryDirectory() as d:
        git_dir = os.path.join(d, "subrepo", ".git")
        os.makedirs(git_dir)
        sub_src = os.path.join(d, "subrepo", "src")
        os.makedirs(sub_src)
        target_file = os.path.join(sub_src, "main.py")
        open(target_file, "w").write("def foo():\n    pass\n" * 50)
        
        # Call find_repo_root with target path from parent CWD
        r = nv.find_repo_root(target_file)
        assert os.path.abspath(r) == os.path.abspath(os.path.join(d, "subrepo"))

def main():
    dt_ms = _run_core()
    test_autosynced_skip()
    test_line_endings_preserved()
    test_repo_root_auto_resolution()
    print(f"test_navindex: all checks passed (5k outline: {dt_ms:.1f} ms)")

if __name__ == "__main__":
    main()
