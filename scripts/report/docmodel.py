"""Tiny document model with two renderers (Markdown and self-contained HTML).

Nodes are tuples so that the same content is written once:
  ("h", level, text)            heading (level 2..5); level 2/3 go to the HTML sidebar
  ("p", text)                   paragraph; inline `code`, **bold**, *italic* are understood by both renderers
  ("ul", [text, ...])           bullet list
  ("ol", [text, ...])           numbered list
  ("table", [header...], [[cell...], ...])
  ("code", lang, text, summary) code block; summary != None -> collapsible
  ("math", tex)                 display formula (LaTeX): `$$ ... $$` in MD, KaTeX in HTML (falls back to the raw TeX offline)
  ("diagram", id)               a mermaid diagram (fenced ```mermaid in MD, pre-rendered SVG in HTML)
  ("note", kind, text)          call-out: kind in {"info", "warn", "honest"}
  ("img", path, caption)        screenshot (relative link in MD, base64 in HTML)
  ("raw", html)                 only for HTML output (ignored in MD)
"""
from __future__ import annotations

import base64
import html as _html
import re
from pathlib import Path

from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name, TextLexer

Node = tuple


def slug(text: str) -> str:
    s = re.sub(r"[`*_]", "", text).lower()
    s = re.sub(r"[^0-9a-zà-ỹ]+", "-", s, flags=re.I).strip("-")
    return s[:80] or "x"


class Doc:
    def __init__(self, title: str) -> None:
        self.title = title
        self.nodes: list[Node] = []
        self._ids: dict[str, int] = {}

    # --- builders -------------------------------------------------------------------------------------------------------------
    def h(self, level: int, text: str) -> None:
        self.nodes.append(("h", level, text))

    def p(self, text: str) -> None:
        self.nodes.append(("p", text))

    def ul(self, items: list[str]) -> None:
        self.nodes.append(("ul", items))

    def ol(self, items: list[str]) -> None:
        self.nodes.append(("ol", items))

    def table(self, header: list[str], rows: list[list[str]]) -> None:
        self.nodes.append(("table", header, rows))

    def code(self, lang: str, text: str, summary: str | None = None) -> None:
        self.nodes.append(("code", lang, text.rstrip("\n"), summary))

    def math(self, tex: str) -> None:
        self.nodes.append(("math", tex.strip()))

    def diagram(self, i: str) -> None:
        self.nodes.append(("diagram", i))

    def note(self, kind: str, text: str) -> None:
        self.nodes.append(("note", kind, text))

    def img(self, path: str, caption: str) -> None:
        self.nodes.append(("img", path, caption))

    def raw(self, html: str) -> None:
        self.nodes.append(("raw", html))

    def uid(self, text: str) -> str:
        s = slug(text)
        n = self._ids.get(s, 0)
        self._ids[s] = n + 1
        return s if n == 0 else f"{s}-{n}"


# --- Markdown renderer ------------------------------------------------------------------------------------------------------------
def _cell_md(c: str) -> str:
    return str(c).replace("|", "\\|").replace("\n", " ")


def render_md(doc: Doc, diagrams: dict[str, tuple[str, str, str]]) -> str:
    out: list[str] = [f"# {doc.title}", ""]
    for n in doc.nodes:
        k = n[0]
        if k == "h":
            out += ["", "#" * n[1] + " " + n[2], ""]
        elif k == "p":
            out += [n[1], ""]
        elif k in ("ul", "ol"):
            for i, it in enumerate(n[1], 1):
                out.append(("- " if k == "ul" else f"{i}. ") + it.replace("\n", " "))
            out.append("")
        elif k == "table":
            out.append("| " + " | ".join(_cell_md(c) for c in n[1]) + " |")
            out.append("|" + "|".join("---" for _ in n[1]) + "|")
            for r in n[2]:
                out.append("| " + " | ".join(_cell_md(c) for c in r) + " |")
            out.append("")
        elif k == "code":
            fence = "````" if "```" in n[2] else "```"
            if n[3]:
                out += [f"<details><summary>{_html.escape(n[3])}</summary>", "", f"{fence}{n[1]}", n[2], fence, "", "</details>", ""]
            else:
                out += [f"{fence}{n[1]}", n[2], fence, ""]
        elif k == "math":
            out += ["$$", n[1], "$$", ""]
        elif k == "diagram":
            title, caption, src = diagrams[n[1]]
            out += [f"**{n[1]} — {title}**", "", "```mermaid", src, "```", "", f"*{caption}*", ""]
        elif k == "note":
            label = {"info": "Ghi chú", "warn": "Lưu ý", "honest": "Trung thực"}[n[1]]
            out += [f"> **{label}.** " + n[2].replace("\n", "\n> "), ""]
        elif k == "img":
            out += [f"![{n[2]}]({n[1]})", "", f"*{n[2]}*", ""]
    return "\n".join(out).rstrip() + "\n"


# --- HTML renderer ----------------------------------------------------------------------------------------------------------------
def _inline(text: str) -> str:
    t = _html.escape(text, quote=False)
    t = re.sub(r"`([^`]+)`", lambda m: f"<code>{m.group(1)}</code>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![*\w])\*([^*\n]+)\*(?![*\w])", r"<em>\1</em>", t)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2" target="_blank" rel="noopener">\1</a>', t)
    return t


_LEX = {"ts": "typescript", "tsx": "tsx", "js": "javascript", "mjs": "javascript", "py": "python", "python": "python", "css": "css", "html": "html", "bash": "bash", "json": "json", "text": "text", "typescript": "typescript"}


def _hl(lang: str, code: str) -> str:
    try:
        lexer = get_lexer_by_name(_LEX.get(lang, lang))
    except Exception:
        lexer = TextLexer()
    return highlight(code, lexer, HtmlFormatter(nowrap=True))


CSS = """
:root{--bg:#fafaf8;--panel:#ffffff;--ink:#1c1d1f;--mute:#5d6168;--line:#dcdcd6;--acc:#0b5ed7;--acc2:#7a3ee0;--code:#f3f3ef;--ok:#157347;--warn:#b35c00;--hon:#8a2be2;--card:#ffffff}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#15171a;--panel:#1c1f23;--ink:#e8e8e4;--mute:#a3a7ad;--line:#33373d;--acc:#6ea8fe;--acc2:#b197fc;--code:#23272c;--ok:#5bd68a;--warn:#ffb454;--hon:#c9a7ff;--card:#ffffff}}
:root[data-theme="dark"]{--bg:#15171a;--panel:#1c1f23;--ink:#e8e8e4;--mute:#a3a7ad;--line:#33373d;--acc:#6ea8fe;--acc2:#b197fc;--code:#23272c;--ok:#5bd68a;--warn:#ffb454;--hon:#c9a7ff;--card:#ffffff}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.6 system-ui,-apple-system,"Segoe UI",Roboto,"Noto Sans",sans-serif}
.layout{display:grid;grid-template-columns:310px minmax(0,1fr);min-height:100vh}
nav.side{position:sticky;top:0;height:100vh;overflow:auto;background:var(--panel);border-right:1px solid var(--line);padding:14px 12px 40px}
nav.side h1{font-size:15px;margin:0 0 8px}
nav.side input{width:100%;padding:7px 9px;border:1px solid var(--line);border-radius:6px;background:var(--bg);color:var(--ink);margin-bottom:10px}
nav.side a{display:block;color:var(--ink);text-decoration:none;padding:3px 6px;border-radius:5px;font-size:13px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
nav.side a:hover{background:var(--code)}nav.side a.l2{font-weight:600;margin-top:8px}nav.side a.l3{padding-left:18px;color:var(--mute)}
main{padding:28px min(5vw,56px) 80px;max-width:1180px}
h1.title{font-size:30px;margin:0 0 6px}h2{font-size:24px;margin:46px 0 10px;border-bottom:2px solid var(--line);padding-bottom:6px}
h3{font-size:19px;margin:34px 0 8px}h4{font-size:16px;margin:22px 0 6px}h5{font-size:14px;margin:16px 0 4px;color:var(--mute)}
code{background:var(--code);padding:1px 5px;border-radius:4px;font:13px ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
pre{background:var(--code);border:1px solid var(--line);border-radius:8px;padding:12px 14px;overflow:auto;font:12.5px/1.5 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;margin:8px 0}
pre code{background:none;padding:0}
table{border-collapse:collapse;margin:10px 0;display:block;overflow:auto;max-width:100%}th,td{border:1px solid var(--line);padding:5px 9px;text-align:left;vertical-align:top;font-size:13.5px}th{background:var(--code)}
details{margin:6px 0}details>summary{cursor:pointer;color:var(--acc);font-size:13px}
.note{border-left:4px solid var(--acc);background:var(--panel);padding:8px 14px;margin:12px 0;border-radius:0 8px 8px 0}.note.warn{border-color:var(--warn)}.note.honest{border-color:var(--hon)}
.note b.lbl{margin-right:6px}
figure.dg{background:var(--card);border:1px solid var(--line);border-radius:10px;margin:18px 0;padding:12px;overflow:auto}
figure.dg svg{max-width:100%;height:auto;display:block;margin:0 auto}figure.dg figcaption{font-size:13px;color:#444;margin-top:8px}figure.dg{cursor:zoom-in}figure.dg.zoom{cursor:zoom-out}figure.dg.zoom svg{max-width:none;width:auto}
figure.shot{margin:16px 0}figure.shot img{max-width:100%;border:1px solid var(--line);border-radius:8px}figure.shot figcaption{font-size:13px;color:var(--mute)}
.math{overflow:auto;margin:10px 0;padding:6px 10px;background:var(--panel);border:1px solid var(--line);border-radius:8px}
.sym{border-top:1px dashed var(--line);margin-top:10px;padding-top:4px}
.badge{display:inline-block;font-size:11px;border:1px solid var(--line);border-radius:10px;padding:0 7px;color:var(--mute);margin-right:6px}
@media (max-width:900px){.layout{grid-template-columns:1fr}nav.side{position:static;height:auto;max-height:50vh}}
@media print{nav.side{display:none}.layout{display:block}details>*{display:block}}
"""


def render_html(doc: Doc, diagrams: dict[str, tuple[str, str, str]], svgs: dict[str, str], base: Path) -> str:
    body: list[str] = []
    toc: list[tuple[int, str, str]] = []
    for n in doc.nodes:
        k = n[0]
        if k == "h":
            lvl, text = n[1], n[2]
            i = doc.uid(text)
            if lvl <= 3:
                toc.append((lvl, text, i))
            body.append(f'<h{lvl} id="{i}">{_inline(text)}</h{lvl}>')
        elif k == "p":
            body.append(f"<p>{_inline(n[1])}</p>")
        elif k in ("ul", "ol"):
            body.append(f"<{k}>" + "".join(f"<li>{_inline(x)}</li>" for x in n[1]) + f"</{k}>")
        elif k == "table":
            h = "".join(f"<th>{_inline(c)}</th>" for c in n[1])
            rows = "".join("<tr>" + "".join(f"<td>{_inline(str(c))}</td>" for c in r) + "</tr>" for r in n[2])
            body.append(f"<table><thead><tr>{h}</tr></thead><tbody>{rows}</tbody></table>")
        elif k == "code":
            pre = f'<pre class="hl"><code>{_hl(n[1], n[2])}</code></pre>'
            if n[3]:
                body.append(f"<details><summary>{_html.escape(n[3])}</summary>{pre}</details>")
            else:
                body.append(pre)
        elif k == "math":
            body.append(f'<div class="math">\\[{_html.escape(n[1], quote=False)}\\]</div>')
        elif k == "diagram":
            title, caption, _src = diagrams[n[1]]
            svg = svgs.get(n[1], "")
            fb = f'<pre>{_html.escape(diagrams[n[1]][2])}</pre>' if not svg else svg
            body.append(f'<figure class="dg" id="{n[1].lower()}"><b>{n[1]} — {_html.escape(title)}</b>{fb}<figcaption>{_inline(caption)} <em>(bấm vào hình để phóng to / thu nhỏ)</em></figcaption></figure>')
        elif k == "note":
            label = {"info": "Ghi chú", "warn": "Lưu ý", "honest": "Trung thực"}[n[1]]
            body.append(f'<div class="note {n[1]}"><b class="lbl">{label}.</b>{_inline(n[2])}</div>')
        elif k == "img":
            p = base / n[1]
            if p.exists():
                b64 = base64.b64encode(p.read_bytes()).decode()
                mime = "image/jpeg" if p.suffix.lower() in (".jpg", ".jpeg") else "image/png"
                body.append(f'<figure class="shot"><img alt="{_html.escape(n[2])}" src="data:{mime};base64,{b64}"><figcaption>{_inline(n[2])}</figcaption></figure>')
        elif k == "raw":
            body.append(n[1])
    nav = "".join(f'<a class="l{l}" href="#{i}" data-t="{_html.escape(t.lower())}">{_html.escape(re.sub(r"[`*]", "", t))}</a>' for l, t, i in toc)
    light = HtmlFormatter(style="default").get_style_defs(".hl")
    dark = HtmlFormatter(style="monokai").get_style_defs(".hl")
    css = CSS + light + "\n@media (prefers-color-scheme:dark){" + dark + ".hl{background:var(--code)}}\n"
    script = """
document.querySelectorAll('figure.dg').forEach(f=>f.addEventListener('click',()=>f.classList.toggle('zoom')));
const q=document.getElementById('q');q.addEventListener('input',()=>{const v=q.value.trim().toLowerCase();document.querySelectorAll('nav.side a').forEach(a=>{a.style.display=!v||a.dataset.t.includes(v)?'':'none'})});
document.addEventListener('DOMContentLoaded',()=>{if(window.renderMathInElement)renderMathInElement(document.body,{delimiters:[{left:'\\\\[',right:'\\\\]',display:true},{left:'$',right:'$',display:false}],throwOnError:false})});
"""
    return (
        '<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>{_html.escape(doc.title)}</title><style>{css}</style>"
        '<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">'
        '<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>'
        '<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js"></script>'
        f'</head><body><div class="layout"><nav class="side"><h1>{_html.escape(doc.title)}</h1><input id="q" placeholder="Lọc mục lục / tên tệp…" autocomplete="off">{nav}</nav>'
        f'<main><h1 class="title">{_html.escape(doc.title)}</h1>{"".join(body)}</main></div><script>{script}</script></body></html>'
    )
