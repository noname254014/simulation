# Sao lưu — công cụ kiểm tra tài liệu (Python, shell)

> Tạo 2026-11-03T00:54Z. Mỗi tệp nằm trong một khối mã có tiêu đề là tên tệp; chép ra thư mục `tools/` để dùng. Không thuộc bộ đặc tả.

## mdcheck.py

```text
#!/usr/bin/env python3
"""mdcheck: structural checks for spec markdown files.
usage: python3 -I mdcheck.py file.md [file2.md ...]
Checks: fence balance + allowed fence languages, table column consistency, heading numbering jumps,
        math delimiters balance ($$), obvious placeholders (TODO/TBD/XXX), trailing-space-only issues skipped.
Exit code 1 if any error.
"""
import re, sys

ALLOWED_FENCES = {"", "text"}
PLACEHOLDER = re.compile(r"\b(TODO|TBD|XXX|FIXME|lorem ipsum)\b", re.I)


def split_row(line):
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    cells, cur, i = [], "", 0
    in_code = False
    while i < len(s):
        ch = s[i]
        if ch == "\\" and i + 1 < len(s) and s[i + 1] == "|":
            cur += "|"
            i += 2
            continue
        if ch == "`":
            in_code = not in_code
        if ch == "|" and not in_code:
            cells.append(cur)
            cur = ""
        else:
            cur += ch
        i += 1
    cells.append(cur)
    return cells


def check(path):
    errs, warns = [], []
    text = open(path, encoding="utf-8").read()
    lines = text.split("\n")
    in_fence = False
    fence_lang = None
    i = 0
    table_cols = None
    in_table = False
    dollar_open = False
    last_h2 = -1
    for n, line in enumerate(lines, 1):
        st = line.strip()
        if st.startswith("```"):
            if not in_fence:
                in_fence = True
                fence_lang = st[3:].strip()
                if fence_lang not in ALLOWED_FENCES:
                    errs.append(f"{path}:{n}: fence language '{fence_lang}' not allowed (only text)")
            else:
                in_fence = False
            in_table = False
            continue
        if in_fence:
            continue
        # tables
        if st.startswith("|"):
            cells = split_row(line)
            if not in_table:
                in_table = True
                table_cols = len(cells)
                table_start = n
            else:
                if len(cells) != table_cols:
                    errs.append(f"{path}:{n}: table row has {len(cells)} cells, header (line {table_start}) has {table_cols}")
        else:
            in_table = False
        # $$ balance (display math)
        cnt = line.count("$$")
        if cnt % 2 == 1:
            dollar_open = not dollar_open
        m = re.match(r"^(#{2,4}) (\d+)(?:\.(\d+))?(?:\.(\d+))? ", st)
        if m and m.group(1) == "##":
            num = int(m.group(2))
            if last_h2 >= 0 and num != last_h2 + 1:
                warns.append(f"{path}:{n}: H2 numbering jump {last_h2} -> {num}")
            last_h2 = num
        if PLACEHOLDER.search(line):
            warns.append(f"{path}:{n}: placeholder-like token: {PLACEHOLDER.search(line).group(0)}")
    if in_fence:
        errs.append(f"{path}: unclosed code fence")
    if dollar_open:
        errs.append(f"{path}: unbalanced $$ display math")
    return errs, warns


if __name__ == "__main__":
    bad = 0
    for p in sys.argv[1:]:
        e, w = check(p)
        for x in e:
            print("ERROR", x)
        for x in w:
            print("WARN ", x)
        print(f"{p}: {len(e)} errors, {len(w)} warnings")
        bad += len(e)
    sys.exit(1 if bad else 0)
```

## idlint.py

```text
#!/usr/bin/env python3
"""idlint: check ID tokens in spec docs against canonical family ranges + definition rules.
usage: python3 -I idlint.py [--defs] file.md ...
 default: report tokens whose family unknown or index out of range; ranges A…B expanded & checked.
 --defs : additionally report IDs defined (first table cell) in more than one place and (across all files given)
          IDs referenced but never defined (only for families whose defining doc is among the files given).
"""
import re, sys, collections

# family -> (min, max, width)  width = zero padding length
R = {}
def fam(prefix, lo, hi, width=2):
    R[prefix] = (lo, hi, width)

for k, hi in dict(NET=13, GEO=5, WX=5, HYD=7, IMP=3, DEM=5, TRF=6, ASG=4, SIG=3, MTR=6, PWR=4, AIR=3, POP=5, SCN=2, INT=2,
                  MET=3, VAL=3, RUN=3, OBS=7, PRM=15, DST=1).items():
    fam("DAT-" + k, 1, hi)
for k, hi in dict(RUN=8, SCN=2, INT=2, WX=1, HYD=1, IMP=1, NET=3, TRF=2, ASG=1, MET=1, MTR=2, PWR=2, AIR=1, VAL=2, REP=1,
                  CRT=3, CNL=1, ING=2, DA=1, DSET=1).items():
    fam("EVT-" + k, 1, hi)
for k, hi in dict(AUTH=6, USR=2, SCN=9, INT=1, RUN=6, RES=7, CAT=4, CAL=2, ING=4, OPS=5, SYS=4, WS=1, SIM=3, CRT=3).items():
    fam("API-" + k, 1, hi)
for k, hi in dict(AUTH=6, API=10, SIM=13, ING=7, DAT=6, VAL=6).items():
    fam("E-" + k, 1, hi, 3)
for k, hi in dict(UNIT=18, INV=14, CONV=4, MMS=10, DET=5, CON=6, INT=11, E2E=9, GOLD=4, REG=3, VAL=8, PERF=9, SEC=9, AI=7, CTX=8, DOC=4).items():
    fam("TST-" + k, 1, hi)
fam("REQ-F", 1, 44); fam("REQ-N", 1, 24); fam("NB", 1, 15); fam("KPI", 1, 15); fam("INV", 1, 14)
fam("AP", 1, 14); fam("ADR", 1, 43, 3); fam("ASM", 1, 25); fam("EV", 1, 30, 3); fam("RISK", 1, 15)
fam("SCN", 1, 10, 3); fam("PIPE", 1, 9); fam("WF", 1, 7); fam("ALR", 1, 15); fam("DOC", 1, 19); fam("MET", 1, 22)

# ---- extension block: multi-sector packs (doc 20, ADR-044…052). Allocation is canonical; update here when a pack defines new IDs. ----
fam("DAT-PRM", 1, 26)
for k, hi in dict(SPF=4, HAZ=6, VUL=5, WTR=6, TEL=6, HLT=6, ECO=6, SUP=6, EMG=6, STR=6).items():
    fam("DAT-" + k, 1, hi)
for k, hi in dict(SPF=2, HAZ=2, VUL=2, WTR=2, TEL=2, HLT=2, ECO=2, SUP=2, EMG=2, STR=2).items():
    fam("EVT-" + k, 1, hi)
for k, hi in dict(SPK=3, HAZ=3).items():
    fam("API-" + k, 1, hi)
for k, hi in dict(SPF=6, HAZ=4, VUL=4, WTR=4, TEL=4, HLT=4, ECO=3, SUP=4, EMG=4, STR=4).items():
    fam("E-" + k, 1, hi, 3)
for k, hi in dict(SPF=6, HAZ=6, VUL=4, WTR=6, TEL=6, HLT=6, ECO=6, SUP=6, EMG=6, STR=6).items():
    fam("TST-" + k, 1, hi)
fam("TST-INV", 1, 20); fam("TST-AI", 1, 9); fam("TST-GOLD", 1, 6); fam("INV", 1, 20); fam("KPI", 1, 25); fam("NB", 1, 20); fam("DOC", 1, 20)
fam("ADR", 1, 52, 3); fam("ASM", 1, 33); fam("EV", 1, 75, 3); fam("RISK", 1, 20); fam("REQ-F", 1, 59); fam("SCN", 1, 22, 3); fam("PIPE", 1, 13)

MODS = set("STATE CLK BUS GEO NET DEM WX HYD IMP TRF TRFM ASG SIG MET PWR AIR POP SCN INT MTR OPT GAME DA UQ VAL REP DSET CORTEX COUNCIL LLM API AUTH RT ING UIOS UIMAP UISCN UIDASH UIOPS UI3D".split())
NAMED = {
    "MOD": MODS,
    "SVC": set("WEB OPS API ING SIM CRT".split()),
    "DB": set("MYSQL MONGO REDIS".split()),
    "OBS": set("OTEL PROM GRAF".split()),
    "ROLE": set("VIEWER ANALYST PLANNER ADMIN SERVICE".split()),
    "BM": set("DB-01 SIM-01 SIM-02 SIM-03 SIM-04 API-01 BUS-01 MEM-01".split()),
}
MODS |= set("HAZ VUL WTR TEL HLT ECO SUP EMG STR".split())
NAMED["MOD"] = MODS
NAMED["BM"] |= set("SIM-05 SIM-06 SIM-07 SIM-08".split())
FREE = {"RUL", "STD", "MEMR", "GRF", "CTXP", "MCP", "CIV", "FLG", "MEM", "GRAPH", "CTX"}  # families w/o fixed range yet

ID_RE = re.compile(r"\b((?:DAT|EVT|API|TST)-[A-Z0-9]+-\d{2}|E-[A-Z]+-\d{3}|REQ-[FN]-\d{2}|ADR-\d{3}|EV-\d{3}|SCN-\d{3}|"
                   r"(?:NB|KPI|INV|AP|ASM|RISK|PIPE|WF|ALR|DOC|MET)-\d{2}|"
                   r"(?:MOD|SVC|DB|OBS|ROLE)-[A-Z0-9]+|BM-[A-Z]+-\d{2}|P\d{1,2}-[A-Z]+-\d{2})\b")
RANGE_RE = re.compile(r"\b((?:DAT|EVT|API|TST)-[A-Z0-9]+-|E-[A-Z]+-|REQ-[FN]-|ADR-|EV-|SCN-|(?:NB|KPI|INV|AP|ASM|RISK|PIPE|WF|ALR|DOC|MET)-)(\d{2,3})\s*(?:…|\.\.\.|–|-)\s*(\d{2,3})\b")


def family_of(tok):
    m = re.match(r"^((?:DAT|EVT|API|TST)-[A-Z0-9]+)-(\d+)$", tok)
    if m: return m.group(1), int(m.group(2))
    m = re.match(r"^(E-[A-Z]+)-(\d+)$", tok)
    if m: return m.group(1), int(m.group(2))
    m = re.match(r"^(REQ-[FN]|[A-Z]+)-(\d+)$", tok)
    if m: return m.group(1), int(m.group(2))
    return None, None


def first_cell_ids(text):
    out = []
    in_fence = False
    for n, line in enumerate(text.split("\n"), 1):
        s = line.strip()
        if s.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence or not s.startswith("|"):
            continue
        cell = s[1:].split("|")[0].strip().strip("*` ")
        if ID_RE.fullmatch(cell):
            out.append((cell, n))
    return out


def lint_file(path, report_defs=False):
    text = open(path, encoding="utf-8").read()
    problems = []
    toks = collections.Counter()
    for n, line in enumerate(text.split("\n"), 1):
        for m in RANGE_RE.finditer(line):
            pre, a, b = m.group(1), int(m.group(2)), int(m.group(3))
            key = pre.rstrip("-")
            if key in R:
                lo, hi, w = R[key]
                if not (lo <= a <= b <= hi):
                    problems.append(f"{path}:{n}: range {pre}{a}…{b} outside {lo}..{hi}")
        for m in ID_RE.finditer(line):
            tok = m.group(1)
            toks[tok] += 1
            mm = re.match(r"^(MOD|SVC|DB|OBS|ROLE)-(.+)$", tok)
            if mm:
                if mm.group(2) not in NAMED[mm.group(1)]:
                    problems.append(f"{path}:{n}: unknown {tok}")
                continue
            mm = re.match(r"^BM-(.+)$", tok)
            if mm:
                if mm.group(1) not in NAMED["BM"]:
                    problems.append(f"{path}:{n}: unknown {tok}")
                continue
            if re.match(r"^P\d{1,2}-[A-Z]+-\d{2}$", tok):
                continue
            f, idx = family_of(tok)
            if f is None:
                continue
            if f in R:
                lo, hi, w = R[f]
                if not (lo <= idx <= hi):
                    problems.append(f"{path}:{n}: {tok} index outside {lo}..{hi}")
            else:
                problems.append(f"{path}:{n}: unknown family for {tok}")
    defs = first_cell_ids(text)
    return problems, toks, defs


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    show_defs = "--defs" in sys.argv
    allprob = 0
    alldefs = collections.defaultdict(list)
    for p in args:
        pr, toks, defs = lint_file(p)
        for x in pr:
            print("PROBLEM", x)
        allprob += len(pr)
        for d, n in defs:
            alldefs[d].append((p, n))
        print(f"{p}: {len(toks)} distinct ids, {len(pr)} problems, {len(defs)} definitions")
    if show_defs:
        dup = {k: v for k, v in alldefs.items() if len(v) > 1}
        for k, v in sorted(dup.items()):
            print("DUPDEF", k, v)
        print("definitions total:", len(alldefs), " duplicate:", len(dup))
    sys.exit(1 if allprob else 0)
```

## plan_lint.py

```text
#!/usr/bin/env python3
"""plan_lint: structural checks for PLAN task tables + coverage appendices.
usage: python3 -I plan_lint.py [--cover] [--emit OUT.md] file1.md [file2.md ...]
A task row = table row whose first cell matches P<n>-<AREA>-<nn> or MEM-01/GRAPH-01/CTX-01/VAL-01 and has 8 cells."""
import re, sys, collections
TASK = re.compile(r'^(P\d{1,2}-[A-Z]+-\d{2}|MEM-01|GRAPH-01|CTX-01|VAL-01)$')
ROLES = {'R-ARCH','R-BE','R-FE','R-SIM','R-DATA','R-QA','R-AI','R-DEV','R-INT','R-REV'}
SIZES = {'XS','S','M','L','XL'}
TOK = re.compile(r'\b(P\d{1,2}-[A-Z]+-\d{2}|MEM-01|GRAPH-01|CTX-01|VAL-01)\b')
def cells(line):
    s = line.strip().strip('|'); return [c.strip() for c in s.split('|')]
def parse(files):
    tasks = {}; errs = []
    for p in files:
        for n, line in enumerate(open(p, encoding='utf-8').read().split('\n'), 1):
            if not line.startswith('|'): continue
            c = cells(line)
            if not c or not TASK.match(c[0].strip('*` ')): continue
            if len(c) != 8: errs.append(f'{p}:{n}: {c[0]} has {len(c)} cells (need 8)'); continue
            t = c[0].strip('*` ')
            if t in tasks: errs.append(f'{p}:{n}: duplicate task {t}')
            tasks[t] = dict(title=c[1], role=c[2], deps=c[3], read=c[4], acc=c[5], link=c[6], size=c[7], file=p, line=n)
    return tasks, errs
def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    emit = None
    if '--emit' in sys.argv:
        i = sys.argv.index('--emit'); emit = sys.argv[i+1]; args = [a for a in args if a != emit]
    tasks, errs = parse(args)
    for t, d in tasks.items():
        roles = [r.strip() for r in d['role'].split(',')]
        for r in roles:
            if r not in ROLES: errs.append(f'{t}: unknown role {r}')
        if d['size'] not in SIZES: errs.append(f'{t}: bad size {d["size"]}')
        if (len(d['acc'].split()) < 4 and not re.search(r'\b(TST|INV|BM|EV|ADR)-', d['acc'])) or re.search(r'chạy được|trông đúng|^xong$', d['acc']):
            errs.append(f'{t}: acceptance cell too vague: {d["acc"][:60]}')
        for dep in TOK.findall(d['deps']):
            if dep not in tasks: errs.append(f'{t}: dependency {dep} not defined (yet)')
        m = re.match(r'P(\d{1,2})-', t)
        for dep in TOK.findall(d['deps']):
            m2 = re.match(r'P(\d{1,2})-', dep)
            if m and m2 and int(m2.group(1)) > int(m.group(1)): errs.append(f'{t}: depends on later-phase task {dep}')
    # cycle check
    g = {t: [x for x in TOK.findall(d['deps']) if x in tasks] for t, d in tasks.items()}
    color = {}
    def dfs(u, stack):
        color[u] = 1
        for v in g[u]:
            if color.get(v) == 1: errs.append(f'cycle: {" -> ".join(stack + [u, v])}')
            elif v not in color: dfs(v, stack + [u])
        color[u] = 2
    for t in g:
        if t not in color: dfs(t, [])
    print(f'tasks: {len(tasks)}; problems: {len(errs)}')
    for e in errs[:60]: print('PROBLEM', e)
    by = collections.Counter(re.match(r'P(\d{1,2})-', t).group(1) if t.startswith('P') else 'base' for t in tasks)
    print('per phase:', dict(sorted(by.items(), key=lambda kv: (len(kv[0]), kv[0]))))
    if '--cover' in sys.argv or emit:
        req = collections.defaultdict(list); mod = collections.defaultdict(list)
        for t, d in tasks.items():
            for r in set(re.findall(r'REQ-[FN]-\d{2}', d['link'])): req[r].append(t)
            for rr in re.findall(r'REQ-([FN])-(\d{2})\s*…\s*(\d{2})', d['link']):
                for k in range(int(rr[1]), int(rr[2]) + 1): req[f'REQ-{rr[0]}-{k:02d}'].append(t)
            for m_ in set(re.findall(r'MOD-[A-Z0-9]+', d['title'] + ' ' + d['link'])): mod[m_].append(t)
        allf = [f'REQ-F-{i:02d}' for i in range(1, 60)]; alln = [f'REQ-N-{i:02d}' for i in range(1, 25)]
        miss = [r for r in allf + alln if r not in req]
        print('REQ covered:', len([r for r in allf + alln if r in req]), 'of', len(allf + alln))
        print('REQ uncovered:', ' '.join(miss))
        if emit:
            with open(emit, 'w', encoding='utf-8') as o:
                o.write('| REQ | Task phục vụ |\n|---|---|\n')
                for r in allf + alln:
                    o.write(f'| {r} | {", ".join(sorted(set(req.get(r, [])))) or "(chưa có task)"} |\n')
                o.write('\n')
                o.write('| Module | Task chạm module |\n|---|---|\n')
                for m_ in sorted(mod): o.write(f'| {m_} | {", ".join(sorted(set(mod[m_])))} |\n')
    sys.exit(1 if errs else 0)
main()
```

## gen_appendix.py

```text
#!/usr/bin/env python3
"""gen_appendix: build PLAN part 09 (section 17 changelog + appendices A-D) from the task tables.
usage: python3 -I gen_appendix.py [--check]   (--check: only print problems, do not write)
Appendix tables use a '#' first column so that idlint does not see them as ID definitions."""
import re, sys, glob, collections, os

BASE = '/home/claude/hanoi_city_os_spec'
PARTS = sorted(p for p in glob.glob(BASE + '/_parts/PLAN/0[1-8]_*.md'))
OUT = BASE + '/_parts/PLAN/09_changelog_appendices.md'
TASK = re.compile(r'^(P\d{1,2}-[A-Z]+-\d{2}|MEM-01|GRAPH-01|CTX-01|VAL-01)$')
TOK = re.compile(r'\b(P\d{1,2}-[A-Z]+-\d{2}|MEM-01|GRAPH-01|CTX-01|VAL-01)\b')
W = {'XS': 1, 'S': 2, 'M': 3, 'L': 5, 'XL': 8}


def cells(line):
    return [c.strip() for c in line.strip().strip('|').split('|')]


tasks = {}
order = []
for p in PARTS:
    for line in open(p, encoding='utf-8').read().split('\n'):
        if not line.startswith('|'):
            continue
        c = cells(line)
        if len(c) == 8 and TASK.match(c[0].strip('*` ')):
            t = c[0].strip('*` ')
            tasks[t] = dict(title=c[1], role=c[2], deps=c[3], read=c[4], acc=c[5], link=c[6], size=c[7])
            order.append(t)


def phase(t):
    m = re.match(r'P(\d{1,2})-', t)
    return int(m.group(1)) if m else 1


problems = []

# ---------- Appendix A: REQ -> tasks and reverse check
req = collections.defaultdict(list)
for t in order:
    d = tasks[t]
    seen = set(re.findall(r'REQ-[FN]-\d{2}', d['link']))
    for k, a, b in re.findall(r'REQ-([FN])-(\d{2})\s*…\s*(\d{2})', d['link']):
        for i in range(int(a), int(b) + 1):
            seen.add(f'REQ-{k}-{i:02d}')
    for r in seen:
        req[r].append(t)
allreq = [f'REQ-F-{i:02d}' for i in range(1, 60)] + [f'REQ-N-{i:02d}' for i in range(1, 25)]
for r in allreq:
    if r not in req:
        problems.append(f'REQ without task: {r}')
no_req = []
for t in order:
    d = tasks[t]
    has_req = bool(re.search(r'REQ-[FN]-\d{2}', d['link']))
    has_any = bool(re.search(r'\b(REQ-[FN]-\d{2}|ADR-\d{3}|AP-\d{2}|NB-\d{2})\b', d['link']))
    if not has_any:
        problems.append(f'task without REQ/ADR/AP/NB trace: {t} :: {d["link"]}')
    if not has_req:
        no_req.append(t)

# ---------- Appendix B: MOD -> tasks
mod = collections.defaultdict(list)
for t in order:
    d = tasks[t]
    for m in sorted(set(re.findall(r'MOD-[A-Z0-9]+', d['title'] + ' ' + d['link']))):
        mod[m].append(t)

# ---------- Appendix C: forward references closure
FWD = [
    ('P0-DEV-01', 'ghi phiên bản Docker và Compose đã dùng'),
    ('P0-DEV-02', 'đo máy tham chiếu (ASM-10) và thời gian khởi động'),
    ('P0-ARC-02', 'kiểm giấy phép Redis và phương án Valkey'),
    ('P1-ARC-02', 'chọn thư viện UUID v7'),
    ('P1-AUT-01', 'chọn Argon2id và thư viện Redis client'),
    ('P1-BUS-01', 'bus sự kiện và benchmark BM-BUS-01'),
    ('P1-DB-02', 'thử MongoDB time-series, 2dsphere, TTL, change streams và BM-DB-01'),
    ('P1-DB-03', 'CI tương thích Prisma 7 với MySQL 9.7'),
    ('P1-DEV-02', 'kiểm kê phần Tier-0 có sẵn (legacy)'),
    ('P1-OBS-01', 'chọn phiên bản và dựng OpenTelemetry'),
    ('P1-SEC-01', 'ánh xạ điều khoản ASVS L2'),
    ('P1-SIM-01', 'khung svc-sim, khóa uv và ghim FastAPI'),
    ('P1-UI-01', 'chọn cách sinh RTK Query'),
    ('P1-UI-02', 'chọn thư viện i18n'),
    ('P2-SIM-02', 'định cỡ, BM-SIM-01, BM-SIM-02, BM-SIM-04, thư viện SP và Numba'),
    ('P3-DAT-01', 'nguồn dữ liệu Hà Nội và mưa thiết kế'),
    ('P4-QA-02', 'BM-API-01'),
    ('P4-SCN-02', 'xác minh trạng thái thực thi SCN-007'),
    ('P4-UI-03', 'kỹ thuật lớp bản đồ động'),
    ('P5-UQ-01', 'BM-SIM-03: mở rộng ensemble'),
    ('P7-AI-01', 'đo timeout Cortex (BM-SIM-02)'),
    ('P7-AI-02', 'mô hình LLM cục bộ khả dụng (ASM-22)'),
    ('P8-UI-01', 'ADR chọn engine 3D'),
    ('P9-SEC-01', 'ý kiến pháp lý và DPIA'),
    ('P10-AIR-01', 'đối chiếu AQI Việt Nam với quyết định đã ký'),
]
# other documents: any task id token outside PLAN that is not defined
ext_refs = collections.defaultdict(set)
for f in glob.glob(BASE + '/01_SYSTEM_ARCHITECTURE.md') + glob.glob(BASE + '/_parts/0[2-9]*/*.md') + glob.glob(BASE + '/_parts/[1-2][0-9]*/*.md'):
    txt = open(f, encoding='utf-8').read()
    for tk in TOK.findall(txt):
        ext_refs[tk].add(os.path.basename(f)[:14])
for tk in sorted(ext_refs):
    if tk not in tasks:
        problems.append(f'task id referenced outside PLAN but not defined: {tk} (in {sorted(ext_refs[tk])})')
for tk, _ in FWD:
    if tk not in tasks:
        problems.append(f'forward ref not defined: {tk}')

# ---------- Appendix D: critical path
memo, ptr = {}, {}


def cp(t, stack=()):
    if t in memo:
        return memo[t]
    best, bd = 0, None
    for dep in TOK.findall(tasks[t]['deps']):
        if dep in tasks and dep not in stack:
            v = cp(dep, stack + (t,))
            if v > best:
                best, bd = v, dep
    memo[t] = best + W[tasks[t]['size']]
    ptr[t] = bd
    return memo[t]


for t in order:
    cp(t)
end = max(order, key=lambda t: memo[t])
path = []
cur = end
while cur:
    path.append(cur)
    cur = ptr[cur]
path.reverse()

sizes = ['XS', 'S', 'M', 'L', 'XL']
ph = collections.defaultdict(lambda: collections.Counter())
roles = collections.defaultdict(lambda: collections.Counter())
for t in order:
    d = tasks[t]
    ph[phase(t) if t.startswith('P') else 1][d['size']] += 1
    lead = d['role'].split(',')[0].strip()
    roles[lead][d['size']] += 1

GATE = {0: 'G0 (cuối P1)'}
GATE_END = {1: 'G0', 4: 'G1', 6: 'G2', 7: 'G3', 9: 'G4', 13: 'G5'}

if '--check' in sys.argv:
    print('tasks', len(tasks), 'problems', len(problems))
    for p in problems:
        print('PROBLEM', p)
    print('critical path (weighted) length', memo[end], 'tasks on path', len(path))
    sys.exit(1 if problems else 0)

o = []
w = o.append
w('')
w('## 17. Nhật ký thay đổi và quy tắc cập nhật')
w('')
w('| # | Phiên bản | Ngày | Thay đổi |')
w('|---|---|---|---|')
w('| 1 | 0.1.0 | 2026-11-01 | khung §0…§3 (điều khiển, bản đồ tài liệu, quyền định nghĩa ID, quy ước task, pha và cổng) và task P0…P4 |')
w('| 2 | 0.2.0 | 2026-11-02 | task P5…P12 đối chiếu với danh mục API, MOD và TST của [01]; ba mâu thuẫn của [01] ghi để vá ở v1.1 (§1.3) |')
w(f'| 3 | 1.0.0 | 2026-11-03 | task P13, §16.0 (nghĩa ID gói STR) và Phụ lục A…D; tổng {len(tasks)} task, phủ 83 trên 83 REQ; chờ R-HUM duyệt |')
w('')
w('**Quy tắc cập nhật.**')
w('')
w('| # | Quy tắc | Kiểm |')
w('|---|---|---|')
w('| 1 | Đổi mã task, thêm hoặc bỏ task: sửa bảng ở §4…§16 rồi **sinh lại** Phụ lục A…D; sửa tay phụ lục là lỗi | `plan-lint --emit` (cài ở P1-DOC-01) và TST-DOC-02 |')
w('| 2 | Task đã DONE không đổi mã; thay đổi phạm vi là task mới có phụ thuộc vào task cũ | `plan-lint` (mã trùng ⇒ đỏ) |')
w('| 3 | Đổi nghĩa một ID: sửa tài liệu chủ, [14] Phụ lục A và chạy `id-lint` trước khi sửa PLAN | TST-DOC-01, TST-DOC-03 |')
w('| 4 | Thêm gói ngành: theo giao thức của [20 §1.10]; thêm tác vụ vào đúng pha và cổng (§3) | TST-SPF-01…06 và `plan-lint` |')
w('| 5 | Đổi cổng hoặc điều kiện cổng: thay đổi theo [12], R-HUM duyệt, ghi ở [14] | TST-DOC-02 |')
w('')
w('## Phụ lục A. Bảng phủ hai chiều: REQ và task')
w('')
w('Phụ lục được **sinh** từ cột "Liên kết" của các bảng task; một REQ có thể được phục vụ bởi nhiều task và ngược lại. Mọi REQ có ít nhất một task; mọi task truy được về ít nhất một REQ, ADR, AP hoặc NB.')
w('')
w('### A.1 REQ → task')
w('')
w('| # | REQ | Số task | Task phục vụ |')
w('|---|---|---|---|')
for i, r in enumerate(allreq, 1):
    ts = req.get(r, [])
    w(f'| {i} | {r} | {len(ts)} | {", ".join(ts) if ts else "(chưa có task)"} |')
w('')
w('### A.2 Task chỉ truy về ADR, AP hoặc NB (không có REQ)')
w('')
w('| # | Task | Liên kết |')
w('|---|---|---|')
for i, t in enumerate(no_req, 1):
    w(f'| {i} | {t} | {tasks[t]["link"]} |')
w('')
w('## Phụ lục B. Module và task chạm module')
w('')
w('| # | Module | Số task | Task chạm module |')
w('|---|---|---|---|')
for i, m in enumerate(sorted(mod), 1):
    w(f'| {i} | {m} | {len(mod[m])} | {", ".join(mod[m])} |')
w('')
w('## Phụ lục C. Đóng tham chiếu tiến')
w('')
w('Hai mươi lăm mã task mà [01] và các tài liệu khác tham chiếu **phải** được định nghĩa ở PLAN. Bảng dưới liệt kê mã, việc tài liệu kia yêu cầu và nơi PLAN định nghĩa (pha, vai, cỡ).')
w('')
w('| # | Mã task | Việc tài liệu khác yêu cầu | Pha | Vai | Cỡ |')
w('|---|---|---|---|---|---|')
for i, (tk, desc) in enumerate(FWD, 1):
    d = tasks[tk]
    w(f'| {i} | {tk} | {desc} | P{phase(tk)} | {d["role"]} | {d["size"]} |')
w('')
w(f'Kiểm: mọi mã task xuất hiện ở các tài liệu khác ({len(ext_refs)} mã khác nhau tại thời điểm sinh) đều có định nghĩa ở §4…§16.')
w('')
w('## Phụ lục D. Khối lượng, đường găng và làn')
w('')
w('Điểm tương đối theo cỡ: XS = 1, S = 2, M = 3, L = 5, XL = 8. Điểm chỉ để **xếp thứ tự và so sánh**; không phải ngày công và không phải cam kết tiến độ (ASM về năng lực đội ghi ở [14]).')
w('')
w('### D.1 Khối lượng theo pha')
w('')
w('| # | Pha | Số task | XS | S | M | L | XL | Điểm | Cổng đóng |')
w('|---|---|---|---|---|---|---|---|---|---|')
tot = collections.Counter()
for i, p in enumerate(range(0, 14), 1):
    c = ph[p]
    n = sum(c.values())
    pts = sum(W[s] * c[s] for s in sizes)
    tot.update(c)
    w(f'| {i} | P{p} | {n} | {c["XS"]} | {c["S"]} | {c["M"]} | {c["L"]} | {c["XL"]} | {pts} | {GATE_END.get(p, "")} |')
n = sum(tot.values())
w(f'| 15 | Tổng | {n} | {tot["XS"]} | {tot["S"]} | {tot["M"]} | {tot["L"]} | {tot["XL"]} | {sum(W[s] * tot[s] for s in sizes)} | |')
w('')
w('Các task nền MEM-01, GRAPH-01, CTX-01, VAL-01 được tính vào P1.')
w('')
w('### D.2 Khối lượng theo vai chủ trì')
w('')
w('Vai chủ trì là vai đầu tiên trong cột "Vai"; task có hai vai tính một lần cho vai đầu.')
w('')
w('| # | Vai | Số task | XS | S | M | L | XL | Điểm |')
w('|---|---|---|---|---|---|---|---|---|')
for i, r in enumerate(sorted(roles), 1):
    c = roles[r]
    w(f'| {i} | {r} | {sum(c.values())} | {c["XS"]} | {c["S"]} | {c["M"]} | {c["L"]} | {c["XL"]} | {sum(W[s] * c[s] for s in sizes)} |')
w('')
w(f'### D.3 Đường găng tính bằng script ({len(path)} task, tổng {memo[end]} điểm)')
w('')
w('Đường găng là chuỗi phụ thuộc có tổng điểm lớn nhất; rút ngắn bất kỳ task nào trên chuỗi này rút ngắn tổng thời gian, rút ngắn task ngoài chuỗi thì không. Ngoài chuỗi này, các cổng ở §3.2 vẫn chặn pha sau.')
w('')
w('| # | Task | Vai | Cỡ | Điểm tích lũy |')
w('|---|---|---|---|---|')
for i, t in enumerate(path, 1):
    w(f'| {i} | {t} | {tasks[t]["role"]} | {tasks[t]["size"]} | {memo[t]} |')
w('')
w('### D.4 Làn song song theo pha')
w('')
w('Làn chi tiết của từng pha nằm ở mục "Làn" của §4…§16. Quy tắc chung: hai task ở hai làn khác nhau chỉ chạy song song khi **vùng ghi** (§2.1) không giao nhau và không cùng khóa (§2.6); R-INT quyết định khi nghi ngờ.')
w('')
open(OUT, 'w', encoding='utf-8').write('\n'.join(o) + '\n')
print('written', OUT, os.path.getsize(OUT), 'bytes; tasks', len(tasks), 'problems', len(problems))
for p in problems:
    print('PROBLEM', p)
print('critical path tasks', len(path), 'points', memo[end])
```

## mine_ids.py

```text
#!/usr/bin/env python3
"""mine_ids: rebuild a registry of IDs (family -> id -> best context) from the available spec sources.
usage: python3 -I mine_ids.py OUT.md file1.md file2.md ...
For every ID token: sources (file:line count), first-cell definition row if any, else up to 2 context lines."""
import re, sys, collections, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import idlint
out = sys.argv[1]; files = sys.argv[2:]
ctx = collections.defaultdict(list); defrow = {}; cnt = collections.Counter(); where = collections.defaultdict(set)
for p in files:
    t = open(p, encoding='utf-8').read().split('\n')
    infence = False
    for n, line in enumerate(t, 1):
        s = line.strip()
        if s.startswith('```'): infence = not infence; continue
        for m in idlint.ID_RE.finditer(line):
            tok = m.group(1); cnt[tok] += 1; where[tok].add(os.path.basename(p)[:12])
            if s.startswith('|'):
                cell = s[1:].split('|')[0].strip().strip('*` ')
                if cell == tok and tok not in defrow:
                    cells = [c.strip() for c in s.strip('|').split('|')]
                    defrow[tok] = (os.path.basename(p)[:10], n, ' | '.join(cells[1:6])[:260])
            if len(ctx[tok]) < 2 and tok not in defrow:
                c = re.sub(r'\s+', ' ', line.strip())
                i = max(0, c.find(tok) - 70)
                ctx[tok].append((os.path.basename(p)[:10], n, c[i:i + 200]))
fam = collections.defaultdict(list)
for tok in cnt:
    f, idx = idlint.family_of(tok)
    if tok.startswith(('MOD-', 'SVC-', 'DB-', 'OBS-', 'ROLE-', 'BM-')): f = tok.split('-')[0] + '-*'; idx = 0
    if f is None: f = '?'; idx = 0
    fam[f].append((idx, tok))
with open(out, 'w', encoding='utf-8') as o:
    o.write('# R11 — MINED ID REGISTRY (rebuilt %s from sources: %s)\n\n' % ('2026-11-01', ', '.join(os.path.basename(x) for x in files)))
    for f in sorted(fam):
        o.write('## %s (%d ids)\n' % (f, len(fam[f])))
        for idx, tok in sorted(fam[f]):
            if tok in defrow:
                s, n, r = defrow[tok]; o.write('- %s [DEF %s:%d, n=%d] %s\n' % (tok, s, n, cnt[tok], r))
            else:
                c = ctx[tok][0] if ctx[tok] else ('', 0, '')
                o.write('- %s [n=%d, %s] %s:%d: %s\n' % (tok, cnt[tok], ','.join(sorted(where[tok])), c[0], c[1], c[2]))
        o.write('\n')
print('families', len(fam), 'ids', len(cnt), 'bytes', os.path.getsize(out))
for f in sorted(fam): print(f, len(fam[f]), end=' | ')
print()
```

## retention16.py

```text
#!/usr/bin/env python3
"""retention16.py - prototype of TST-DOC-03 for doc 02 section 16 (source ledger).
Counts table rows under each §16 heading and checks them against the inventory table in §16.10.
Usage: python3 -I retention16.py FILE [FILE ...]   (files are concatenated in the given order)
Exit code 1 if any count differs from the expected value.
"""
import re
import sys

EXPECT = [
    # (heading prefix, table index within that section (0-based), expected rows, label)
    ("### 16.2", 0, 26, "26 ho thuat toan"),
    ("### 16.3", 0, 13, "13 huong ung vien"),
    ("### 16.3", 1, 10, "10 khoang trong"),
    ("### 16.4", 0, 12, "12 van de con lai"),
    ("#### 16.5.1", 0, 20, "20 bai toan"),
    ("#### 16.5.2", 0, 7, "7 bai toan loi"),
    ("#### 16.5.2", 1, 4, "4 muc tieu nghien cuu"),
    ("### 16.6 ", 0, 7, "7 he Tier-3"),
    ("#### 16.7.1", 0, 28, "28 thuat toan -> do phuc tap"),
    ("#### 16.8.1", 0, 18, "18 nhom thang thuat toan"),
    ("#### 16.9.1", 0, 41, "41 tai lieu goc"),
    ("#### 16.9.2", 0, 9, "9 cong cu"),
]
LADDER_ITEMS = 197
LADDER_TIERS = {"1": 59, "2": 41, "3": 58, "4": 39}


def split_sections(lines):
    sections = []  # (heading, [lines])
    cur = ("", [])
    for ln in lines:
        if re.match(r"^#{2,4} ", ln):
            sections.append(cur)
            cur = (ln.rstrip("\n"), [])
        else:
            cur[1].append(ln.rstrip("\n"))
    sections.append(cur)
    return sections


def tables(body):
    out, cur = [], []
    for ln in body:
        if ln.startswith("|"):
            cur.append(ln)
        else:
            if cur:
                out.append(cur)
                cur = []
    if cur:
        out.append(cur)
    return out


def cells(row):
    parts = row.strip().strip("|").split("|")
    return [p.strip() for p in parts]


def main(paths):
    lines = []
    for p in paths:
        with open(p, encoding="utf-8") as f:
            lines.extend(f.readlines())
    secs = split_sections(lines)
    bad = 0
    for prefix, idx, expected, label in EXPECT:
        found = None
        for head, body in secs:
            if head.startswith(prefix):
                tl = tables(body)
                if len(tl) > idx:
                    found = tl[idx]
                    break
        if found is None:
            print(f"MISSING  {prefix} table#{idx}  ({label})")
            bad += 1
            continue
        rows = len(found) - 2
        status = "ok" if rows == expected else "DIFF"
        if rows != expected:
            bad += 1
        print(f"{status:8s} {prefix:12s} table#{idx}: rows={rows:3d} expected={expected:3d}  ({label})")
    # ladder item count
    for head, body in secs:
        if head.startswith("#### 16.8.1"):
            tl = tables(body)[0]
            total = 0
            per = {}
            for row in tl[2:]:
                c = cells(row)
                items = [x.strip() for x in c[3 - 1 + 1].split(";") if x.strip()] if len(c) > 3 else []
                # columns: # | tier-group | items | usage | TT  -> items = c[2]
                items = [x.strip() for x in c[2].split(";") if x.strip()]
                total += len(items)
                per[c[0].split(".")[0]] = per.get(c[0].split(".")[0], 0) + len(items)
            st = "ok" if total == LADDER_ITEMS else "DIFF"
            if total != LADDER_ITEMS:
                bad += 1
            print(f"{st:8s} ladder items total={total} expected={LADDER_ITEMS}; per tier={per} expected={LADDER_TIERS}")
            if per != LADDER_TIERS:
                bad += 1
                print("DIFF     per-tier counts differ")
            break
    # every TT cell non-empty in the ladder and the 26-family table
    print("exit", 1 if bad else 0)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

## digest_transcript.py

```text
import json, sys, re
path = sys.argv[1]; start = int(sys.argv[2]); end = int(sys.argv[3])
tw = int(sys.argv[4]) if len(sys.argv) > 4 else 500
rw = int(sys.argv[5]) if len(sys.argv) > 5 else 220
with open(path, encoding="utf-8") as f:
    lines = f.readlines()
for i in range(max(0, start), min(len(lines), end)):
    try:
        d = json.loads(lines[i])
    except Exception:
        continue
    msg = d.get("message", {})
    if not isinstance(msg, dict):
        continue
    role = msg.get("role"); content = msg.get("content"); ts = d.get("timestamp", "")[11:19]
    if isinstance(content, str):
        print(f"{i} {ts} {role} TEXT: {content[:tw]!r}"); continue
    if not isinstance(content, list):
        continue
    for c in content:
        if not isinstance(c, dict): continue
        ct = c.get("type")
        if ct == "text" and c.get("text", "").strip():
            print(f"{i} {ts} {role} TEXT: {c['text'][:tw]!r}")
        elif ct == "tool_use":
            inp = c.get("input", {}); nm = c.get("name")
            if nm in ("Write", "Edit"):
                print(f"{i} {ts} USE {nm} {inp.get('file_path','')[-80:]} len={len(json.dumps(inp))}")
            elif nm == "Bash":
                print(f"{i} {ts} USE Bash: {inp.get('description','')[:120]}")
            elif nm in ("SendUserMessage",):
                print(f"{i} {ts} USE SendUserMessage: {inp.get('message','')[:tw]!r}")
            else:
                print(f"{i} {ts} USE {nm}: {json.dumps(inp, ensure_ascii=False)[:160]}")
        elif ct == "tool_result":
            cc = c.get("content")
            if isinstance(cc, list):
                cc = " ".join(x.get("text", "") for x in cc if isinstance(x, dict))
            cc = str(cc)
            print(f"{i} {ts} RES: {cc[:rw]!r}")
```

## scan_transcript.py

```text
import json, sys
path = sys.argv[1]
with open(path, encoding="utf-8") as f:
    lines = f.readlines()
for i, ln in enumerate(lines):
    try:
        d = json.loads(ln)
    except Exception:
        continue
    msg = d.get("message", {})
    content = msg.get("content") if isinstance(msg, dict) else None
    ts = d.get("timestamp", "")[:19]
    if isinstance(content, str) and content.startswith("This session is being continued"):
        print(i, ts, "COMPACT-SUMMARY-MSG len", len(content))
    if isinstance(content, list):
        for c in content:
            if not isinstance(c, dict): continue
            if c.get("type") == "text" and c.get("text", "").startswith("This session is being continued"):
                print(i, ts, "COMPACT-SUMMARY-MSG(list) len", len(c["text"]))
            if c.get("type") == "tool_use" and c.get("name") in ("Write", "Edit"):
                fp = c.get("input", {}).get("file_path", "")
                if "hanoi_city_os_spec" in fp or "calc" in fp or "STATE" in fp:
                    print(i, ts, c["name"], fp.split("hanoi_city_os_spec/")[-1][-70:], len(json.dumps(c.get("input", {}))))
    if d.get("type") in ("summary",) or d.get("isCompactSummary") or d.get("subtype") == "compact_boundary":
        print(i, ts, "BOUNDARY", d.get("type"), d.get("subtype"), str(d)[:200])
```

## tail_transcript.py

```text
import json, sys
path = sys.argv[1]; start = int(sys.argv[2]); end = int(sys.argv[3]); width = int(sys.argv[4]) if len(sys.argv) > 4 else 400
with open(path, encoding="utf-8") as f:
    lines = f.readlines()
print("total lines", len(lines))
for i in range(max(0, start), min(len(lines), end)):
    try:
        d = json.loads(lines[i])
    except Exception as e:
        print(i, "ERR", e); continue
    t = d.get("type")
    ts = d.get("timestamp", "")
    msg = d.get("message", {})
    role = msg.get("role") if isinstance(msg, dict) else None
    content = msg.get("content") if isinstance(msg, dict) else None
    out = []
    if isinstance(content, str):
        out.append("TEXT: " + content[:width].replace("\n", " "))
    elif isinstance(content, list):
        for c in content:
            if not isinstance(c, dict): continue
            ct = c.get("type")
            if ct == "text":
                out.append("TEXT: " + c.get("text", "")[:width].replace("\n", " "))
            elif ct == "tool_use":
                inp = c.get("input", {})
                s = json.dumps(inp, ensure_ascii=False)[:width]
                out.append("TOOL_USE %s: %s" % (c.get("name"), s))
            elif ct == "tool_result":
                cc = c.get("content")
                if isinstance(cc, list):
                    cc = " ".join(x.get("text", "") for x in cc if isinstance(x, dict))
                out.append("TOOL_RESULT: " + str(cc)[:width].replace("\n", " "))
    print(i, ts[:19], t, role, " || ".join(out))
```

## assemble.sh

```text
#!/bin/sh
# usage: assemble.sh <docname-without-ext>   plain concatenation of _parts/<doc>/*.md in lexical order (each non-first part starts with a blank line)
set -eu
base=/home/claude/hanoi_city_os_spec
doc="$1"
out="$base/$doc.md"
cat "$base/_parts/$doc"/*.md > "$out"
wc -c "$out"
```

## patch_process.py

```text
import datetime, re, sys
S = "/tmp/claude-0/-home-claude/38b8d0af-24ad-58b5-a65c-7247e8f67aef/scratchpad"
old = open(S + "/process_old.md", encoding="utf-8").read().split("\n")
now = datetime.datetime.utcnow()
loc = now + datetime.timedelta(hours=7)
stamp = f"{now:%Y-%m-%d %H:%M}Z ({loc:%H:%M} ngày {loc.day}/{loc.month}, giờ Hà Nội)"

def idx(prefix, start=0):
    for i in range(start, len(old)):
        if old[i].startswith(prefix):
            return i
    raise SystemExit("anchor not found: " + prefix)

# ---- anchors
i_hdr = idx("> **Cập nhật gần nhất:**")
i_s0 = idx("## 0. Nhìn nhanh")
i_sep1 = idx("---", i_s0)             # separator before §1
i_s1 = idx("## 1. CHECKLIST TỔNG")
i_tbl = idx("| # | Tệp | Trạng thái", i_s1)
i_outside = idx("**Ngoài thư mục đặc tả:**")
i_s2 = idx("## 2. TỆP ĐANG LÀM")
i_s7 = idx("## 7. Thứ tự thực hiện")
i_s7t = idx("| Bước | Việc |", i_s7)
i_s8 = idx("## 8. Quy tắc làm việc")
i_r18 = idx("| 18 | Không sửa part đã có")
i_cont = idx("**Cách tiếp tục sau khi phiên bị ngắt")
i_s9 = idx("## 9. Nhật ký")
i_next = idx("| *(tiếp theo)*", i_s9)

out = []
out += old[:i_hdr]
out.append(f"> **Cập nhật gần nhất:** {stamp}.")
out += old[i_hdr + 1:i_s0]

# ---- §0 and §0.1 (rewritten)
out.append("""## 0. Nhìn nhanh

| Chỉ số | Giá trị |
|---|---|
| Đã có và đã giao | **`PLAN.md` v1.0.0 (nháp chờ duyệt)**: 157 998 B, 234 task (P0–P13 và 4 tác vụ nền), 6 cổng G0–G5, phủ 83/83 REQ, đường găng 52 task; gửi ngày 3/11 · **`01`** v1.0 (108 861 B; còn bản vá v1.1) · **`02`** đã giao đủ ngày 25/10 (464 339 B) nhưng **bản trên đĩa của phiên này chỉ còn 9/19 part (237 061 B)** · **`20`** giao bản từng phần s0–s3 ngày 31/10 (đĩa còn 6 part, 211 431 B: §0–§3.4) |
| Đang làm | **`AGENTS_RULES.md`** (kế tiếp), rồi `CODING_STANDARDS.md` và `03_TECHNICAL_SPECS.md` |
| Chưa có | `03`, `AGENTS_RULES`, `CODING_STANDARDS`, `07`–`19` (13 tệp), phần còn lại của `20` (§3.5–§11), `HANOI_CITY_OS_SPEC_BUNDLE.md` |
| Tiến độ theo số tệp | `███░░░░░░░░░░░░░░░░░` 3/20 tệp đã giao (01, 02, PLAN), cộng doc 20 dở dang; **bộ gộp** chưa có |
| Giới hạn đã biết | giới hạn 5 giờ cắt phiên sau ≈ 8–13 phút làm việc nặng; mỗi lần "Tiếp" mở một cửa sổ mới mà **bản tóm tắt khởi động có thể cũ hơn đĩa tới 2 cửa sổ** (P5–P12 từng được viết xong khi bản tóm tắt vẫn ghi "đang viết P5") → luôn đồng bộ từ đĩa và bản ghi phiên (§8 quy tắc 1 và 19–22) |
| Ước lượng còn lại (nhãn U) | ≈ 40–48 part: AGENTS_RULES 2 · CODING_STANDARDS 2–3 · 03: 3–4 · 07–14: 14–16 · 15–19: 7–9 · doc 20 phần mất: 9–10 · vá doc 01: 1 · bộ gộp và kiểm: 2; mỗi cửa sổ xong 1–2 part → nhiều ngày. Giảm bằng cách viết gọn: tài liệu 07–19 chủ yếu là bảng, ≤ 40 KB mỗi tệp |
| Bước kế tiếp | `AGENTS_RULES.md` (RUL-nn; quyền ghi theo AREA của PLAN §2.1) → `CODING_STANDARDS.md` (STD-nn) → `03_TECHNICAL_SPECS.md` → `07`…`14` → `15`…`19` → hoàn tất doc 20 → vá doc 01 → bộ gộp |
| Quyết định đảo thứ tự (1/11) | làm các tệp cốt lõi mà bạn liệt kê ngay từ đầu (PLAN, AGENTS_RULES, CODING_STANDARDS, 03) **trước** khi hoàn tất doc 20: nếu phiên lại mất, bộ tối thiểu vẫn đủ để một AI khác bắt đầu cài đặt; doc 20 giữ nguyên bản từng phần và mọi tham chiếu `[20 §k]` trong PLAN đã khớp tiêu đề có sẵn hoặc được ghi là phần chưa viết |

### 0.1 Hộp kiểm nhanh (một dòng cho mỗi tệp)

Ký hiệu: `[x]` đã có · `[~]` đang làm hoặc dở dang · `[ ]` chưa có.

**A. ĐÃ CÓ**
- [x] `01_SYSTEM_ARCHITECTURE.md` — v1.0 · 108 861 B (⚠ còn bản vá v1.1: sổ R12 §A có 3 mâu thuẫn cần sửa)
- [x] `PLAN.md` — v1.0.0 nháp · 157 998 B · 9 part · đã gửi 3/11
- [x] `02_MATH_AND_PHYSICS.md` — giao đủ 25/10 (464 339 B); ⚠ đĩa phiên này chỉ còn 9/19 part (237 061 B)
- [x] `process.md` — tệp này (bản sao trong Project "hanoi simu": `claude/process.md`)

**B. ĐANG LÀM hoặc DỞ DANG**
- [~] `AGENTS_RULES.md` — kế tiếp
- [~] `20_SECTOR_PACKS.md` — dở: đĩa có §0–§3.4 (6 part, 211 431 B); thiếu §3.5–§3.12 và §4–§11; hoãn sau các tệp cốt lõi

**C. CHƯA CÓ — 15 tệp đặc tả + 1 bộ gộp**
- [ ] `03_TECHNICAL_SPECS.md` — cấu hình DB, queue, giao thức
- [ ] `CODING_STANDARDS.md` — quy chuẩn code toàn dự án
- [ ] `07_REQUIREMENTS_AND_ACCEPTANCE.md`
- [ ] `08_DATA_DICTIONARY_AND_PROVENANCE.md`
- [ ] `09_TESTING_AND_VALIDATION.md`
- [ ] `10_MODULE_CONTRACTS.md`
- [ ] `11_DATA_PIPELINE_AND_SCENARIOS.md`
- [ ] `12_AGENT_WORKFLOW_AND_RECOVERY.md`
- [ ] `13_OBSERVABILITY_AND_PERFORMANCE.md`
- [ ] `14_DECISIONS_AND_ASSUMPTIONS.md`
- [ ] `15_AGENT_MEMORY_POLICY.md`
- [ ] `16_CODE_INTELLIGENCE_GRAPH.md`
- [ ] `17_AGENT_CONTEXT_PROTOCOL.md`
- [ ] `18_MCP_AND_TOOL_INTEGRATION.md`
- [ ] `19_CONTEXT_INTEGRITY_AND_VALIDATION.md`
- [ ] `HANOI_CITY_OS_SPEC_BUNDLE.md` — **một tệp md duy nhất** (làm sau cùng)

**D. Tài sản làm việc (không phải tệp giao):** [x] sổ R5, R8, R9, R10 · [x] R11 (khai thác lại từ cách dùng ID trong doc 01/02/20) · [x] R12 (nghĩa ID gán khi viết PLAN; 3 mâu thuẫn doc 01) · [x] công cụ mdcheck, idlint, plan_lint, gen_appendix, mine_ids, retention16, assemble, digest/scan/tail_transcript · [x] script calc11…calc21d, wtr_solver, wtr_bridge (dựng lại) · ❌ mất hẳn: sổ R1–R4, R6, R7 (thay bằng R11)

### 0.2 Sự cố và phục hồi (1–3/11)

| Thời điểm (UTC) | Sự cố | Hậu quả | Xử lý |
|---|---|---|---|
| 2026-11-01 ≈ 03:00 | môi trường làm việc bị đặt lại | mất thư mục đặc tả, scratchpad, sổ R1–R4/R6/R7, phần lớn doc 02, doc 20 từ §3.5 | khôi phục từ bản ghi phiên (các lần Write/Edit còn lưu) và tệp đính kèm (doc 01 lúc 08:06Z); dựng lại công cụ và sổ; doc 02 còn 9/19 part, doc 20 còn §0–§3.4 |
| 2026-11-01 → 11-03 | giới hạn 5 giờ cắt phiên sau 8–13 phút; mỗi "Tiếp" khởi động từ bản tóm tắt cũ | đối chiếu thừa; viết trùng; P5–P13 hoàn thành khi tóm tắt vẫn ghi "đang viết P5" | đồng bộ từ đĩa và `tools/digest_transcript.py`; quy tắc 19–22 |
| 2026-11-01 | doc 02 và doc 20 (§3.5 trở đi) không dựng lại được từ bản ghi | chưa ghép được bộ gộp đầy đủ | đã nhờ bạn gửi lại tệp (2 lần, chưa có); bộ gộp sẽ nhúng bản bạn gửi hoặc ghi rõ phần thiếu |
""")
out += old[i_sep1:i_s1]           # '---' and blank line before §1

# ---- §1
out += old[i_s1:i_tbl]
repl = {
 "| 02 |": "| 02 | `02_MATH_AND_PHYSICS.md` | ⚠ | giao đủ §0–§17 · 464 339 B · 25/10; **đĩa phiên này: 9/19 part · 237 061 B** | Công thức toán học, mô hình vật lý, thuật toán lõi | cần bạn gửi lại bản đầy đủ (hoặc dựng lại part thiếu) trước khi ghép bộ gộp; đối chiếu 68 con trỏ `[20 §k]` sau |",
 "| 04 |": "| 04 | `PLAN.md` | ✅ | v1.0.0 nháp · 157 998 B · 9 part · 234 task · 83/83 REQ · gửi 3/11 | File Ma trận Task trung tâm, chi tiết hết mức để mọi AI làm theo mà không ảo giác hay lỗi | chờ bạn duyệt; vá doc 01 v1.1 theo R12 §A |",
 "| 05 |": "| 05 | `AGENTS_RULES.md` | 🔧 | đang viết | Quy tắc phân quyền tuyệt đối cho từng AI | quyền theo AREA ở PLAN §2.1; quyền xem kết quả lỗ hổng (ADR-050); cấm tự viết mật mã |",
 "| 20 |": "| 20 | `20_SECTOR_PACKS.md` | ⚠ | dở: đĩa có §0–§3.4 (6 part · 211 431 B); thiếu §3.5–§11 | Mở rộng ngoài giao thông: thiên tai, black swan, điện, nước, viễn thông, y tế, kinh tế, hàng thiết yếu, cứu hộ (chỉ thị 22/10) | hoãn sau các tệp cốt lõi (xem §7) |",
}
for ln in old[i_tbl:i_outside]:
    done = False
    for k, v in repl.items():
        if ln.startswith(k):
            out.append(v); done = True; break
    if not done:
        out.append(ln)
out.append("**Ngoài thư mục đặc tả:** Project claude.ai \"hanoi simu\" hiện có `claude/process.md` (bản sao tệp này) và các bản sao lưu ghi ở §3; bộ nhớ (memory) của Project ⏳ cập nhật ở mốc cuối.")
out += old[i_outside + 1:i_s2 + 1]

# ---- §2 banner
out.append("")
out.append("> **Trạng thái (3/11): hoãn.** Doc 20 giữ nguyên bản từng phần (đĩa: §0–§3.4). Việc kế tiếp của doc 20 chỉ bắt đầu sau `AGENTS_RULES`, `CODING_STANDARDS` và `03` (xem §7). Các bước nhỏ bên dưới là lịch sử.")
out += old[i_s2 + 1:i_s7]

# ---- §7
out.append("## 7. Thứ tự thực hiện (kế hoạch làm việc)")
out.append("")
out.append("""| Bước | Việc | Phụ thuộc | Điều kiện xong | Trạng thái |
|---|---|---|---|---|
| 1 | `PLAN.md` (§0–§17, Phụ lục A–D) | — | lint + phủ 83/83 REQ | ✅ 3/11 |
| 2 | `AGENTS_RULES.md` | 1 | mdcheck + idlint (RUL-nn) | 🔧 |
| 3 | `CODING_STANDARDS.md` | 2 | mdcheck + idlint (STD-nn) | ⏳ |
| 4 | `03_TECHNICAL_SPECS.md` | 3 | lint + tham chiếu | ⏳ |
| 5 | `07` … `14` (14 chứa Phụ lục A bảng giữ kiến thức và định nghĩa EV-036…075) | 4 | lint + TST-DOC-03 | ⏳ |
| 6 | `15` … `19` | 5 | lint | ⏳ |
| 7 | Vá doc 01 → v1.1 (§5 và R12 §A) | 6 | idlint 0 lỗi | ⏳ |
| 8 | Hoàn tất doc 20: §3.5–§3.12, §4–§11 (dựng lại phần mất) | 7 | mọi kiểm xanh | ⏳ |
| 9 | Kiểm chéo toàn bộ → `HANOI_CITY_OS_SPEC_BUNDLE.md` → ghi vào Project → cập nhật memory | 8 | G-doc | ⏳ |
""")
out += old[i_s7t + 12 - 0:i_s8] if False else old[idx("---", i_s7t):i_s8]

# ---- §8
out += old[i_s8:i_r18 + 1]
out.append("| 19 | Giới hạn 5 giờ cắt phiên sau ≈ 8–13 phút làm việc nặng; mỗi \"Tiếp\" mở cửa sổ mới **không có ngữ cảnh của cửa sổ trước**, bản tóm tắt khởi động có thể cũ hơn đĩa tới 2 cửa sổ | P5–P12 đã viết xong trong khi bản tóm tắt vẫn ghi \"đang viết P5\"; một lần ghi `04_p5_p10_tasks.md` từ tóm tắt cũ phải bỏ và viết lại |")
out.append("| 20 | Đầu mỗi lượt: `ls -la --time-style` các part + `python3 tools/digest_transcript.py <jsonl> <từ> <đến>` để đọc việc đã làm (Write/Edit, tin nhắn đã gửi); **chỉ sau đó** mới viết | tránh viết trùng, tránh sửa theo dữ kiện cũ |")
out.append("| 21 | Trước khi viết bảng task, bảng API hay bảng kiểm thử: đối chiếu mọi ID (API-, TST-, EVT-, DAT-, MOD-) với doc 01, 02, 20; không gán nghĩa mới cho ID đã có; nghĩa mới ghi vào sổ R12 | bản P5–P10 đầu tiên dùng endpoint không có trong doc 01 và TST sai nghĩa; phải viết lại |")
out.append("| 22 | Mỗi cửa sổ: một lần Write lớn cho một part + một lần Bash gộp lint và log; không in lại bảng lớn; đọc tệp lớn bằng `grep` hoặc `offset`; ghi `process.md` ngay khi xong một mốc (không để cuối cửa sổ) | cửa sổ ngắn; ba cửa sổ liền (2–3/11) hết giờ trước khi kịp ghi tiến trình |")
out += old[i_r18 + 1:i_cont]
out.append("**Cách tiếp tục sau khi phiên bị ngắt (cho bất kỳ AI nào):** (1) `ls -la --time-style=+%m-%d_%H:%M` thư mục `hanoi_city_os_spec` và `_parts/*`; (2) đọc §0–§2 và §7 của tệp này; (3) đọc việc đã làm từ bản ghi phiên bằng `tools/digest_transcript.py` (từ dòng sau `compact_boundary` cuối cùng) và ~40 dòng cuối STATE.md; (4) chọn **đúng một** việc ở trạng thái 🔧 hoặc ⏳ kế tiếp trong §7; (5) viết → chạy mdcheck/idlint (và plan_lint với PLAN) → ghi §9 và STATE.md; (6) không viết lại part đã có; không tin bản tóm tắt hơn đĩa.")
out += old[i_cont + 1:i_next]

# ---- §9 log
out.append("| 2026-11-01 03:11 | **Khôi phục môi trường** sau khi container bị đặt lại: dựng lại công cụ (mdcheck, idlint, retention16, assemble…), sổ R5/R8/R9/R10, script calc11…calc21d từ bản ghi phiên; doc 02 còn 9/19 part, doc 20 còn §0–§3.4 | tools/, registry/ |")
out.append("| 2026-11-01 08:06 | Khôi phục `01_SYSTEM_ARCHITECTURE.md` (108 861 B) từ tệp đính kèm; lint 0/0 | 01 |")
out.append("| 2026-11-01 13:07–18:18 | **PLAN §0–§8**: điều khiển, bản đồ tài liệu và quyền định nghĩa ID, quy tắc STOP, pha P0–P13, cổng G0–G5, 90 task P0–P4; công cụ `plan_lint.py`, `mine_ids.py` (sổ R11: 109 họ, 707 ID); vá idlint (TST-INV/AI/GOLD, NB, INV). **Đảo thứ tự**: làm tệp cốt lõi trước doc 20 | _parts/PLAN/01–03, R11 |")
out.append("| 2026-11-02 02:33–02:35 | **PLAN P5–P10** viết lại cho khớp doc 01/02 (bỏ endpoint tự bịa; sửa TST/EV/REQ); sổ **R12** (3 mâu thuẫn doc 01; nghĩa TST-DET-02, TST-INT-02/03, TST-AI-06/08/09, TST-CTX-01…05, TST-VAL-08 a–e) | 04_p5_p6, 05_p7_p10, R12 |")
out.append("| 2026-11-02 08:44–08:46 | **PLAN P11 và P12** (gói ngành lõi; gói xã hội và kinh tế): 37 và 22 task | 06_p11, 07_p12 |")
out.append("| 2026-11-02 19:54–19:58 | **PLAN P13** (25 task: stress, sự kiện kép, reverse stress, RDM, cảnh báo sớm, Cortex đa ngành, G5), `gen_appendix.py`, nhật ký thay đổi và Phụ lục A–D (đường găng 52 task, 196 điểm); sửa 3 task thiếu truy vết (P1-ARC-02, P1-AUT-01, P1-UI-01); **ghép `PLAN.md` 157 998 B**: mdcheck, idlint, plan_lint 0 vấn đề, phủ 83/83 REQ; **đã gửi**. Hết giờ trước khi ghi process.md | 08_p13, 09_changelog_appendices, PLAN.md |")
out.append("| 2026-11-03 00:50–01:10 | **Đồng bộ lại** từ đĩa và bản ghi phiên (bản tóm tắt cũ hơn đĩa 2 cửa sổ); khôi phục nội dung process.md từ bản ghi; cập nhật tệp này (§0, §0.1, §0.2, §1, §7, §8 quy tắc 19–22, §9); sao lưu vào Project | process.md |")
out.append("| *(tiếp theo)* | **`AGENTS_RULES.md`** (RUL-nn; quyền ghi theo AREA ở PLAN §2.1) → `CODING_STANDARDS.md` → `03_TECHNICAL_SPECS.md` | — |")
out += old[i_next + 1:]

txt = "\n".join(out)
open("/home/claude/hanoi_city_os_spec/process.md", "w", encoding="utf-8").write(txt)
print("process.md bytes", len(txt.encode("utf-8")), "lines", txt.count("\n") + 1)
```
