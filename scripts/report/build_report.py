#!/usr/bin/env python3
"""Builds the Live City report (Markdown + one self-contained HTML) from the code, the catalogues and the evidence files.

    python3 scripts/report/build_report.py [--out docs/report] [--no-diagrams]

Inputs : the sources (static extraction), `scripts/report/dump_registry.ts` (event plugins, presets, parameters), docs/report/evidence/*
Outputs: HANOI_LIVE_REPORT.md, HANOI_LIVE_REPORT.html, diagrams/*.svg
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from diagrams import DIAGRAMS  # noqa: E402
from docmodel import Doc, render_html, render_md  # noqa: E402
from report_text import write_text_sections  # noqa: E402
from sources import (  # noqa: E402
    GROUP_LABEL, LIVE, ROOT, WEB, extract_py, extract_ts, group_of, import_edges, live_files, render_file, whole_file_block,
)

TITLE = "Hà Nội sống — Live City: báo cáo kỹ thuật chi tiết (từng tệp, từng hàm, từng đoạn mã)"


def render_diagrams(out: Path, diagrams: dict[str, tuple[str, str, str]], enabled: bool) -> dict[str, str]:
    svgs: dict[str, str] = {}
    if not enabled:
        return svgs
    d = out / "diagrams"
    d.mkdir(parents=True, exist_ok=True)
    cfg = d / "_mermaid.json"
    cfg.write_text(json.dumps({"theme": "neutral", "flowchart": {"htmlLabels": True, "useMaxWidth": True, "curve": "basis"}, "themeVariables": {"fontFamily": "Arial, sans-serif", "fontSize": "14px"}}))
    pp = d / "_pp.json"
    pp.write_text(json.dumps({"args": ["--no-sandbox"]}))
    for i, (title, _cap, src) in diagrams.items():
        h = hashlib.sha1(src.encode()).hexdigest()[:10]
        svg = d / f"{i}.svg"
        stamp = d / f"{i}.{h}.stamp"
        if not (svg.exists() and stamp.exists()):
            mmd = d / f"{i}.mmd"
            mmd.write_text(src, encoding="utf8")
            r = subprocess.run(["mmdc", "-i", str(mmd), "-o", str(svg), "-p", str(pp), "-c", str(cfg), "-b", "white"], capture_output=True, text=True)
            if r.returncode != 0 or not svg.exists():
                print(f"!! mermaid failed for {i}: {r.stderr[-400:]}", file=sys.stderr)
                continue
            for old in d.glob(f"{i}.*.stamp"):
                old.unlink()
            stamp.write_text("ok")
        s = svg.read_text(encoding="utf8")
        s = re.sub(r"<\?xml[^>]*\?>", "", s)
        # unique ids per diagram so that several inline SVGs do not clash
        s = s.replace("my-svg", f"svg-{i}")
        svgs[i] = s
    return svgs


def dependency_diagrams(ex: dict[str, dict], edges: dict[tuple[str, str], dict]) -> list[tuple[str, str, str, str]]:
    """Two generated diagrams: directory-level graph and file-level graph of the simulation core."""
    gl = {"core": "core", "environment": "environment", "physics": "physics", "render": "render", "nn": "nn", "ai": "ai", "events": "events", "app": "app", "ui": "ui (React)", "tools": "tools", "replay": "replay (hanoiCity)", "python": "python"}
    cnt: Counter[tuple[str, str]] = Counter()
    for (a, b), e in edges.items():
        ga, gb = group_of(a), group_of(b)
        if ga != gb and ga in gl and gb in gl:
            cnt[(ga, gb)] += e["n"]
    lines = ["flowchart LR"]
    for g in gl:
        if any(group_of(p) == g for p in ex):
            lines.append(f'  {g}["{gl[g]}"]')
    for (a, b), n in sorted(cnt.items()):
        lines.append(f"  {a} -->|{n}| {b}")
    d10 = ("D10", "Đồ thị phụ thuộc giữa các nhóm mô-đun (sinh tự động từ câu lệnh import)", "Nhãn cạnh = số câu lệnh import từ nhóm nguồn sang nhóm đích. Chiều phụ thuộc đi từ ngoài vào trong: nhóm `core`/`environment`/`physics` chỉ import đúng một mô-đun ngoài nhóm (kiểu dữ liệu đầu vào kịch bản `events/state.ts`) và không import `render`, `ui`, `app`, `ai`, `nn`.", "\n".join(lines))
    core = [p for p in ex if group_of(p) in ("core", "environment", "physics") and p.endswith(".ts")]
    cs = set(core)
    ids = {p: re.sub(r"[^a-zA-Z0-9]", "_", p.split("hanoiLive/")[-1][:-3]) for p in core}
    sub: dict[str, list[str]] = defaultdict(list)
    for p in core:
        sub[group_of(p)].append(p)
    ls = ["flowchart LR"]
    for g, ps in sub.items():
        ls.append(f'  subgraph S_{g}["{g}"]')
        for p in ps:
            ls.append(f'    {ids[p]}["{p.split("/")[-1][:-3]}"]')
        ls.append("  end")
    for (a, b), e in sorted(edges.items()):
        if a in cs and b in cs and e["runtime"]:
            ls.append(f"  {ids[a]} --> {ids[b]}")
    d11 = ("D11", "Phụ thuộc runtime giữa các tệp của lõi, môi trường và vật lý (sinh tự động)", "Chỉ các import có giá trị chạy (không tính `import type`). `engine.ts` là điểm hợp nhất duy nhất.", "\n".join(ls))
    return [d10, d11]


def py_index(doc: Doc) -> None:
    """Appendix: every Python module of simulation-core, one table each (brief: no code)."""
    base = ROOT / "simulation-core"
    mods = sorted(p for p in base.glob("*.py"))
    doc.p(f"{len(mods)} mô-đun Python của lõi tham chiếu (bộ giải replay). Chỉ liệt kê ký hiệu công khai; mã nguồn nằm trong gói zip. "
          "Các tệp trong `simulator._CODE_FILES` (11 tệp) được băm SHA-256 và không bị sửa trong giai đoạn Live City.")
    rows = []
    for p in mods:
        try:
            f = extract_py(p.relative_to(ROOT).as_posix())
        except SyntaxError:
            continue
        pub = [s for s in f["symbols"] if s.get("exported") and s["kind"] in ("function", "class")]
        rows.append([f"`{p.name}`", str(f["loc"]), str(len(pub)), (f["header"].split("\n")[0][:130] if f["header"] else "")])
    doc.table(["Mô-đun", "Dòng", "Hàm/lớp công khai", "Mô tả (dòng đầu docstring)"], rows)
    doc.h(3, "Chi tiết ký hiệu công khai theo mô-đun")
    for p in mods:
        try:
            f = extract_py(p.relative_to(ROOT).as_posix())
        except SyntaxError:
            continue
        pub = [s for s in f["symbols"] if s.get("exported") and s["kind"] in ("function", "class")]
        if not pub:
            continue
        doc.h(4, f"`simulation-core/{p.name}`")
        if f["header"]:
            doc.p(f["header"].split("\n\n")[0][:600].replace("\n", " "))
        trs = []
        for s in pub:
            d = (s["doc"].split("\n")[0] if s["doc"] else "")[:140]
            trs.append([s["kind"], f"`{s['name']}`", f"{s['line0']}–{s['line1']}", f"`{s['signature'][:110]}`", d])
            for m in s.get("members", []):
                if m.get("vis") == "public" and not m["name"].startswith("__"):
                    trs.append(["phương thức", f"`{s['name']}.{m['name']}`", f"{m['line0']}–{m['line1']}", f"`{m['signature'][:110]}`", (m["doc"].split("\n")[0] if m["doc"] else "")[:140]])
        doc.table(["Loại", "Tên", "Dòng", "Chữ ký", "Mô tả"], trs)
    tests = sorted((base / "tests").glob("test_*.py"))
    doc.h(3, "Bộ kiểm thử Python")
    trs = []
    tot = 0
    for p in tests:
        f = extract_py(p.relative_to(ROOT).as_posix())
        tot += len(f["tests"])
        trs.append([f"`tests/{p.name}`", str(f["loc"]), str(len(f["tests"]))])
    doc.p(f"{len(tests)} tệp, {tot} hàm `test_*` (một số được tham số hóa nên số ca chạy của pytest lớn hơn).")
    doc.table(["Tệp", "Dòng", "Hàm test"], trs)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "docs/report"))
    ap.add_argument("--no-diagrams", action="store_true")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "evidence").mkdir(exist_ok=True)

    groups = live_files()
    ts_paths = [p for g, v in groups.items() for p in v if g != "python" and p.endswith((".ts", ".tsx", ".mjs", ".js"))]
    ex = extract_ts(ts_paths)
    for g in ("ui",):  # css / html: whole file
        for p in groups.get(g, []):
            if p.endswith((".css", ".html")):
                txt = (ROOT / p).read_text(encoding="utf8")
                ex[p] = dict(path=p, loc=txt.count("\n") + 1, bytes=len(txt.encode()), header="", imports=[], symbols=[], tests=[])
    for p in [x for v in groups.values() for x in v if x.endswith(".py")]:
        ex[p] = extract_py(p)
    known = set(ex)
    edges = import_edges({k: v for k, v in ex.items() if k.endswith((".ts", ".tsx", ".mjs"))}, known)
    rev: dict[str, list[str]] = defaultdict(list)
    for (x, y) in edges:
        rev[y].append(x)
    reg = json.loads(subprocess.run([str(ROOT / "node_modules/.bin/tsx"), str(ROOT / "scripts/report/dump_registry.ts")], capture_output=True, text=True, check=True, cwd=ROOT / WEB).stdout)

    diagrams = {i: (t, c, s) for i, t, c, s in DIAGRAMS}
    for i, t, c, s in dependency_diagrams({k: v for k, v in ex.items() if not k.startswith("scripts/report")}, edges):
        diagrams[i] = (t, c, s)

    stats = {}
    for g, ps in groups.items():
        stats[g] = dict(files=len(ps), loc=sum(ex[p]["loc"] for p in ps if p in ex))
    ctx = dict(groups=groups, ex=ex, edges=edges, reg=reg, stats=stats, root=ROOT, out=out)

    doc = Doc(TITLE)
    write_text_sections(doc, ctx)

    # --- Appendix A: per-file reference --------------------------------------------------------------------------------------------
    doc.h(2, "Phụ lục A — Tham chiếu từng tệp, từng hàm, từng đoạn mã (Live City)")
    doc.p("Mỗi tệp: mục đích/mô hình (chú thích đầu tệp), phụ thuộc, nơi được dùng, bảng ký hiệu, rồi từng hàm/lớp/phương thức với chữ ký, chú thích và **mã nguồn đầy đủ** (gập lại; bấm để mở). "
          "Số dòng là của tệp ở thời điểm sinh báo cáo.")
    order = ["core", "environment", "physics", "render", "nn", "ai", "events", "app", "ui", "tools", "python"]
    for g in order:
        ps = groups.get(g, [])
        if not ps:
            continue
        doc.h(2 if False else 3, f"A.{order.index(g) + 1} {GROUP_LABEL[g]} — {len(ps)} tệp, {stats[g]['loc']} dòng")
        for p in ps:
            f = ex[p]
            render_file(doc, f, ex, rev, with_code=True, level=4)
            if p.endswith((".css", ".html")):
                whole_file_block(doc, p)
            elif not f["symbols"] and not f.get("tests") and p.endswith((".ts", ".mjs")):
                whole_file_block(doc, p)
            elif f.get("tests") and p.startswith(f"{WEB}/tools/"):
                # test / tool scripts: also show the whole script once (the test bodies are inside)
                whole_file_block(doc, p, f"toàn bộ tệp ({f['loc']} dòng) — gồm thân các ca kiểm thử")

    # --- Appendix B: replay viewer (brief) -----------------------------------------------------------------------------------------
    doc.h(2, "Phụ lục B — Viewer replay Hà Nội 3D (giai đoạn trước, giữ nguyên)")
    doc.p("Viewer đọc kết quả replay do `simulation-core` (Python) sinh ra trên cùng dữ liệu `city.json`; chế độ Live City dùng lại `CityScene`, `geometry` và `types` của viewer này. Chỉ liệt kê chữ ký (không kèm mã).")
    rp = groups.get("replay", [])
    rex = extract_ts(rp)
    for p in rp:
        render_file(doc, rex[p], rex, rev, with_code=False, level=3)

    # --- Appendix C: python simulation-core --------------------------------------------------------------------------------------
    doc.h(2, "Phụ lục C — Lõi tham chiếu Python (`simulation-core`)")
    py_index(doc)

    # --- Appendix D: parameters catalogue ----------------------------------------------------------------------------------------
    doc.h(2, "Phụ lục D — Danh mục tham số người dùng (bảng điều khiển trước mô phỏng)")
    doc.table(["Đường dẫn", "Nhãn", "Nhóm", "Khoảng", "Mặc định", "Đơn vị", "Áp dụng"], [[f"`{p['path']}`", p["label"], p["group"], f"{p['min']} … {p['max']} (bước {p['step']})", str(p["def"]), p["unit"], "dựng lại" if p["applies"] == "rebuild" else "ngay"] for p in reg["params"]])

    svgs = render_diagrams(out, diagrams, not a.no_diagrams)
    md = render_md(doc, diagrams)
    (out / "HANOI_LIVE_REPORT.md").write_text(md, encoding="utf8")
    html = render_html(doc, diagrams, svgs, out)
    (out / "HANOI_LIVE_REPORT.html").write_text(html, encoding="utf8")
    print(f"MD   {len(md) / 1024:.0f} KB   HTML {len(html) / 1024:.0f} KB   diagrams {len(svgs)}/{len(diagrams)}   files {sum(len(v) for v in groups.values())}")


if __name__ == "__main__":
    main()
