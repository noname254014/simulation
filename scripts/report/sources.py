"""Source discovery, static extraction (TypeScript via the compiler API, Python via ast), import graph and the per-file reference section."""
from __future__ import annotations

import ast
import json
import os
import re
import subprocess
from collections import defaultdict
from pathlib import Path, PurePosixPath

from docmodel import Doc

ROOT = Path(__file__).resolve().parents[2]
WEB = "frontend/web"
LIVE = f"{WEB}/src/lib/hanoiLive"

GROUP_LABEL = {
    "core": "Lõi mô phỏng (thế giới, giao thông, tác tử, đèn, metro)",
    "environment": "Môi trường (địa hình, thời tiết, lũ)",
    "physics": "Vật lý và hư hại (công trình, cây, đồ vật, rác, mặt đất)",
    "render": "Dựng hình 3D (Three.js)",
    "nn": "Mạng nơ-ron điều phối",
    "ai": "Cầu nối AI ngoài",
    "events": "Động cơ kịch bản",
    "app": "Bộ điều khiển ứng dụng",
    "ui": "Giao diện React",
    "tools": "Công cụ kiểm thử, hiệu chỉnh, benchmark, báo cáo",
    "python": "Python — bộ huấn luyện mạng nơ-ron",
    "replay": "Viewer replay Hà Nội 3D (giai đoạn trước, giữ nguyên)",
}


def rel(p: Path) -> str:
    return p.relative_to(ROOT).as_posix()


def live_files() -> dict[str, list[str]]:
    """group -> sorted relative paths of the Live City sources"""
    g: dict[str, list[str]] = defaultdict(list)
    base = ROOT / LIVE
    for p in sorted(base.rglob("*.ts")):
        r = rel(p)
        sub = p.relative_to(base).parts
        g[sub[0] if len(sub) > 1 else "core"].append(r)
    ui = [f"{WEB}/src/components/hanoiLive/{p.name}" for p in sorted((ROOT / WEB / "src/components/hanoiLive").glob("*.tsx"))]
    ui += [f"{WEB}/src/components/HanoiLiveViewer.tsx", f"{WEB}/src/pages/HanoiLivePage.tsx", f"{WEB}/src/liveMain.tsx", f"{WEB}/src/hanoiLive.css", f"{WEB}/live.html"]
    g["ui"] = [x for x in ui if (ROOT / x).exists()]
    tools = sorted((ROOT / WEB / "tools").glob("*.ts"))
    g["tools"] = [rel(p) for p in tools] + ["scripts/ai-proxy.mjs", "scripts/report/dump_registry.ts", "scripts/report/extract_ts.mjs", "scripts/report/build_report.py", "scripts/report/sources.py", "scripts/report/docmodel.py", "scripts/report/diagrams.py"]
    g["python"] = ["simulation-core/neural_orchestrator.py", "simulation-core/tests/test_neural_orchestrator.py"]
    g["replay"] = [f"{WEB}/src/lib/hanoiCity/{p.name}" for p in sorted((ROOT / WEB / "src/lib/hanoiCity").glob("*.ts"))] + [f"{WEB}/src/components/HanoiCityViewer.tsx"]
    # order within core: engine order
    order = ["rng", "params", "world", "routing", "signals", "traffic", "pedestrians", "metro", "agents", "kpi", "engine"]
    g["core"].sort(key=lambda r: order.index(Path(r).stem) if Path(r).stem in order else 99)
    return {k: [x for x in v if (ROOT / x).exists()] for k, v in g.items()}


def group_of(path: str) -> str:
    if path.startswith(LIVE + "/"):
        sub = path[len(LIVE) + 1 :].split("/")
        return sub[0] if len(sub) > 1 else "core"
    if "components/hanoiLive" in path or path.endswith(("HanoiLiveViewer.tsx", "HanoiLivePage.tsx", "liveMain.tsx", "hanoiLive.css", "live.html")):
        return "ui"
    if "/tools/" in path or path.startswith("scripts/"):
        return "tools"
    if path.startswith("simulation-core/"):
        return "python"
    if "hanoiCity" in path or "HanoiCityViewer" in path:
        return "replay"
    return "other"


# --- TypeScript extraction -------------------------------------------------------------------------------------------------------
def extract_ts(paths: list[str]) -> dict[str, dict]:
    ts = [p for p in paths if p.endswith((".ts", ".tsx", ".mjs", ".js"))]
    out = subprocess.run(["node", str(ROOT / "scripts/report/extract_ts.mjs"), str(ROOT), *ts], capture_output=True, text=True, check=True, cwd=ROOT).stdout
    return {f["path"]: f for f in json.loads(out)["files"]}


# --- Python extraction -----------------------------------------------------------------------------------------------------------
def _sig(src: str, node: ast.AST) -> str:
    seg = ast.get_source_segment(src, node) or ""
    head = seg.split("\n", 1)[0]
    # multi-line signatures: take until the line that ends with ':' at depth 0
    depth = 0
    buf = []
    for ch in seg:
        buf.append(ch)
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        elif ch == ":" and depth == 0 and "".join(buf).lstrip().startswith(("def ", "async def ", "class ")):
            break
    s = re.sub(r"\s+", " ", "".join(buf)).strip()
    return s if s else head


def extract_py(path: str) -> dict:
    src = (ROOT / path).read_text(encoding="utf8")
    tree = ast.parse(src)
    doc = ast.get_docstring(tree) or ""
    symbols = []
    tests = []
    imports = []
    for st in tree.body:
        if isinstance(st, (ast.Import, ast.ImportFrom)):
            imports.append(ast.get_source_segment(src, st) or "")
        elif isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef)):
            d = dict(kind="function", name=st.name, line0=st.lineno, line1=st.end_lineno, signature=_sig(src, st), doc=ast.get_docstring(st) or "", code=ast.get_source_segment(src, st) or "", exported=not st.name.startswith("_"))
            symbols.append(d)
            if st.name.startswith("test_"):
                tests.append(dict(name=st.name, line0=st.lineno, line1=st.end_lineno))
        elif isinstance(st, ast.ClassDef):
            mem = []
            for m in st.body:
                if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    mem.append(dict(kind="method", name=m.name, line0=m.lineno, line1=m.end_lineno, signature=_sig(src, m), doc=ast.get_docstring(m) or "", code=ast.get_source_segment(src, m) or "", vis="private" if m.name.startswith("_") and not m.name.startswith("__") else "public"))
                    if m.name.startswith("test_"):
                        tests.append(dict(name=f"{st.name}.{m.name}", line0=m.lineno, line1=m.end_lineno))
            symbols.append(dict(kind="class", name=st.name, line0=st.lineno, line1=st.end_lineno, signature=_sig(src, st), doc=ast.get_docstring(st) or "", code="", members=mem, exported=not st.name.startswith("_")))
        elif isinstance(st, (ast.Assign, ast.AnnAssign)):
            tgt = st.targets[0] if isinstance(st, ast.Assign) else st.target
            if isinstance(tgt, ast.Name) and tgt.id.isupper():
                symbols.append(dict(kind="const", name=tgt.id, line0=st.lineno, line1=st.end_lineno, signature=(ast.get_source_segment(src, st) or "").split("\n", 1)[0][:200], doc="", code=ast.get_source_segment(src, st) or "", exported=True))
    return dict(path=path, loc=src.count("\n") + 1, bytes=len(src.encode()), header=doc, imports=[dict(from_=i, typeOnly=False, names="") for i in imports], symbols=symbols, tests=tests)


# --- import graph ----------------------------------------------------------------------------------------------------------------
def resolve(frm: str, spec: str, known: set[str]) -> str | None:
    if not spec.startswith("."):
        return None
    base = PurePosixPath(frm).parent
    parts: list[str] = []
    for seg in (base / spec).parts:
        if seg == "..":
            if parts:
                parts.pop()
        elif seg != ".":
            parts.append(seg)
    cand = "/".join(parts)
    for suf in ("", ".ts", ".tsx", "/index.ts", "/index.tsx", ".mjs"):
        if cand + suf in known:
            return cand + suf
    return None


def import_edges(ex: dict[str, dict], known: set[str]) -> dict[tuple[str, str], dict]:
    """(from, to) -> {"n": count, "runtime": bool}"""
    edges: dict[tuple[str, str], dict] = {}
    for p, f in ex.items():
        for im in f["imports"]:
            if "from" not in im:
                continue
            to = resolve(p, im["from"], known)
            if to and to != p:
                e = edges.setdefault((p, to), {"n": 0, "runtime": False})
                e["n"] += 1
                if not im.get("typeOnly"):
                    e["runtime"] = True
    return edges


def externals(f: dict) -> list[str]:
    s = []
    for im in f["imports"]:
        spec = im.get("from")
        if spec and not spec.startswith(".") and spec not in s:
            s.append(spec)
    return s


# --- reference rendering ---------------------------------------------------------------------------------------------------------
def first_sentence(text: str, n: int = 150) -> str:
    t = re.sub(r"\s+", " ", text.strip())
    m = re.search(r"(.{20,}?[.!?])(\s|$)", t)
    s = m.group(1) if m else t
    return (s[: n - 1] + "…") if len(s) > n else s


def lang_of(path: str) -> str:
    return {".ts": "ts", ".tsx": "tsx", ".mjs": "js", ".js": "js", ".py": "python", ".css": "css", ".html": "html"}.get(Path(path).suffix, "text")


def _kind_vi(k: str) -> str:
    return {"function": "hàm", "class": "lớp", "interface": "interface", "type": "kiểu", "const": "hằng", "method": "phương thức", "constructor": "hàm dựng", "getter": "getter", "setter": "setter", "property": "thuộc tính", "reexport": "re-export", "enum": "enum", "field": "trường"}.get(k, k)


MAX_INLINE_CODE_LINES = 400


def render_file(doc: Doc, f: dict, ex_all: dict[str, dict], rev: dict[str, list[str]], with_code: bool, level: int = 3) -> None:
    path = f["path"]
    doc.h(level, f"`{path}`")
    syms = f["symbols"]
    n_fn = sum(1 for s in syms if s["kind"] == "function") + sum(1 for s in syms if s["kind"] == "class" for m in s.get("members", []) if m["kind"] in ("method", "constructor", "getter", "setter"))
    doc.p(f"{f['loc']} dòng · {f['bytes'] / 1024:.1f} KB · {len(syms)} ký hiệu cấp tệp · {n_fn} hàm/phương thức" + (f" · {len(f['tests'])} ca kiểm thử" if f.get("tests") else ""))
    if f["header"]:
        doc.p("**Mục đích / mô hình:**")
        doc.code("text", f["header"])
    deps = sorted({im["from"] for im in f["imports"] if im.get("from", "").startswith(".")})
    ext = externals(f)
    used = rev.get(path, [])
    if deps:
        doc.p("**Phụ thuộc nội bộ:** " + ", ".join(f"`{d}`" for d in deps))
    if ext:
        doc.p("**Thư viện ngoài:** " + ", ".join(f"`{d}`" for d in ext))
    if used:
        doc.p("**Được dùng bởi:** " + ", ".join(f"`{Path(u).name}`" for u in used))
    if f.get("tests"):
        doc.p("**Ca kiểm thử:**")
        doc.ul([f"`{t['name']}` (dòng {t['line0']}–{t['line1']})" for t in f["tests"]])
    if syms:
        doc.table(
            ["Loại", "Tên", "Dòng", "Xuất", "Mô tả"],
            [[_kind_vi(s["kind"]), f"`{s['name'][:60]}`", f"{s['line0']}–{s['line1']}", "có" if s.get("exported") else "", first_sentence(s["doc"]) if s["doc"] else ""] for s in syms],
        )
    for s in syms:
        _render_symbol(doc, s, path, with_code, level + 1)
    if not syms and with_code:
        # CSS / HTML / pure-script files: show the whole file
        pass


def _code_block(doc: Doc, lang: str, code: str, summary: str) -> None:
    lines = code.split("\n")
    if len(lines) > MAX_INLINE_CODE_LINES:
        code = "\n".join(lines[:MAX_INLINE_CODE_LINES]) + f"\n// … ({len(lines) - MAX_INLINE_CODE_LINES} dòng nữa — xem tệp nguồn)"
    doc.code(lang, code, summary)


def _render_symbol(doc: Doc, s: dict, path: str, with_code: bool, level: int) -> None:
    lang = lang_of(path)
    kind = _kind_vi(s["kind"])
    if s["kind"] == "reexport":
        return
    doc.h(level + 1, f"{kind} `{s['name'][:70]}`  (dòng {s['line0']}–{s['line1']})")
    if s["signature"]:
        doc.code(lang, s["signature"][:600])
    if s["doc"]:
        doc.p(s["doc"] if len(s["doc"]) < 1800 else s["doc"][:1800] + " …")
    if s["kind"] == "interface" and s.get("members"):
        doc.table(["Trường", "Khai báo", "Mô tả"], [[f"`{m['name']}`", f"`{m['signature'][:110]}`", first_sentence(m.get("doc", ""))] for m in s["members"]])
    elif s["kind"] == "class":
        members = s.get("members", [])
        for m in members:
            if m["kind"] == "property":
                continue
            vis = "" if m.get("vis", "public") == "public" else f" [{m['vis']}]"
            st = " [static]" if m.get("static") else ""
            doc.h(level + 2, f"{_kind_vi(m['kind'])} `{s['name']}.{m['name']}`{vis}{st}  (dòng {m['line0']}–{m['line1']})")
            doc.code(lang, m["signature"][:500])
            if m["doc"]:
                doc.p(m["doc"] if len(m["doc"]) < 1500 else m["doc"][:1500] + " …")
            if with_code:
                _code_block(doc, lang, m["code"], f"mã nguồn ({m['line1'] - m['line0'] + 1} dòng)")
        props = [m for m in members if m["kind"] == "property"]
        if props:
            doc.table(["Thuộc tính", "Khai báo", "Mô tả"], [[f"`{m['name']}`" + ("" if m.get("vis", "public") == "public" else f" ({m['vis']})"), f"`{m['signature'][:100]}`", first_sentence(m.get("doc", ""))] for m in props])
        return
    if with_code and s["kind"] in ("function", "const", "type", "enum", "interface"):
        _code_block(doc, lang, s["code"], f"mã nguồn ({s['line1'] - s['line0'] + 1} dòng)")


def whole_file_block(doc: Doc, path: str, summary: str | None = None) -> None:
    text = (ROOT / path).read_text(encoding="utf8")
    doc.code(lang_of(path), text, summary or f"toàn bộ tệp ({text.count(chr(10)) + 1} dòng)")
