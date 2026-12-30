#!/usr/bin/env python3
"""
build_doc.py - turns docs/design/text/*.txt and the SVG figures into the PDF design document.

Text format: "# " chapter, "## " section, "### " subsection, "- " list item, blank line = new
paragraph, `code`, **bold**, {F:name} {T:name} {S:name} references, and blocks:
  ::fig name [file, width%] | caption          ::table name [widths] | caption, then rows  a | b | c
  ::note text                                  ::code, then indented lines
Numbers of figures, tables and sections are given automatically. Paged.js makes the pages.
"""
import glob, html, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..", "..")
TITLE = "Sunskiff Detailed Design"
esc = lambda s: html.escape(s, quote=False)


class Doc:
    def __init__(self):
        self.o, self.toc, self.ref, self.n = [], [], {}, [0, 0, 0]
        self.f = self.t = 0; self.app = 0

    def inline(self, s):
        out = []
        for part in re.split(r"(`[^`]+`)", s):
            if part.startswith("`") and len(part) > 2: out.append("<code>" + esc(part[1:-1]).replace("_", "_<wbr>") + "</code>"); continue
            part = esc(part); part = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", part)
            out.append(re.sub(r"\{([FTS]):([\w-]+)\}", lambda m: f"@@{m[1]}:{m[2]}@@", part))
        return "".join(out)

    def head(self, level, s):
        m = re.search(r" *\{#([\w-]+)\}$", s); key = m[1] if m else None; s = s[:m.start()] if m else s
        if level == 0:
            if s.startswith("Appendix"): self.app += 1; num = f"Appendix {chr(64 + self.app)}."; s = s[9:].strip()
            else: self.n = [self.n[0] + 1, 0, 0]; num = f"Chapter {self.n[0]}."
        elif level == 1: self.n[1] += 1; self.n[2] = 0; num = f"{self.n[0]}.{self.n[1]}."
        else: self.n[2] += 1; num = f"{self.n[0]}.{self.n[1]}.{self.n[2]}."
        i = "s" + re.sub(r"\W+", "-", num.lower()) + str(len(self.toc)); full = f"{num} {s}"
        self.o.append(f'<h{level + 1} id="{i}">{self.inline(full)}</h{level + 1}>')
        if level < 2: self.toc.append((level, full, i))
        if key: self.ref["S:" + key] = (num.rstrip(".") if level == 0 else "Section " + num.rstrip("."), i)

    def parse(self, text):
        L = text.split("\n"); i = 0
        while i < len(L):
            l = L[i]
            if not l.strip(): i += 1; continue
            m = re.match(r"(#{1,3}) (.*)", l)
            if m: self.head(len(m[1]) - 1, m[2]); i += 1; continue
            if l.startswith("- "):
                self.o.append("<ul>")
                while i < len(L) and L[i].startswith("- "):
                    s = L[i][2:]; i += 1
                    while i < len(L) and L[i].startswith("  "): s += " " + L[i].strip(); i += 1
                    self.o.append(f"<li>{self.inline(s)}</li>")
                self.o.append("</ul>"); continue
            if l.startswith("::fig"):
                m = re.match(r"::fig ([\w-]+)(?: \[([^\]]*)\])? \| (.*)", l); self.f += 1; name, opt, cap = m[1], m[2] or "", m[3]
                o = [x.strip() for x in opt.split(",")] if opt else []; files = [x for x in o if x and not x.endswith("%")] or [f"figures/{name}.svg"]; w = next((x for x in o if x.endswith("%")), "100%")
                self.ref["F:" + name] = (f"Figure {self.f}", "f-" + name)
                body = f'<img src="{files[0]}" style="width:{w}">' if len(files) == 1 else '<div class="grid" style="grid-template-columns:repeat(%s,1fr)">' % (3 if len(files) in (3, 5, 6, 9) else 2) + "".join(f'<img src="{x}">' for x in files) + "</div>"
                self.o.append(f'<figure id="f-{name}"><figcaption>Figure {self.f}. {self.inline(cap)}</figcaption>{body}</figure>'); i += 1; continue
            if l.startswith("::table"):
                m = re.match(r"::table ([\w-]+)(?: \[([^\]]*)\])? \| (.*)", l); self.t += 1; name = m[1]; widths = (m[2] or "").split(); i += 1; rows = []
                while i < len(L) and L[i].strip():
                    if L[i].startswith("  ") and rows: rows[-1] += " " + L[i].strip()
                    else: rows.append(L[i])
                    i += 1
                self.ref["T:" + name] = (f"Table {self.t}", "t-" + name); c = lambda r: [x.strip() for x in re.split(r"(?<!\\)\|", r)]
                cg = "<colgroup>" + "".join(f'<col style="width:{w}%">' for w in widths) + "</colgroup>" if widths else ""
                cell = lambda x: self.inline(x.replace("\\|", "|"))
                self.o.append(f'<div class="tab" id="t-{name}"><div class="cap">Table {self.t}. {self.inline(m[3])}</div><table>{cg}<thead><tr>' + "".join(f"<th>{cell(x)}</th>" for x in c(rows[0])) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{cell(x)}</td>" for x in c(r)) + "</tr>" for r in rows[1:]) + "</tbody></table></div>"); continue
            if l.startswith("::note"):
                s = l[7:]; i += 1
                while i < len(L) and L[i].strip(): s += " " + L[i].strip(); i += 1
                self.o.append(f'<div class="note"><div class="nh"><span>i</span> NOTE</div><p>{self.inline(s)}</p></div>'); continue
            if l.startswith("::code"):
                i += 1; r = []
                while i < len(L) and (L[i].startswith("    ") or not L[i].strip()) and not (not L[i].strip() and not (i + 1 < len(L) and L[i + 1].startswith("    "))): r.append(L[i][4:]); i += 1
                self.o.append(f"<pre>{esc(chr(10).join(r))}</pre>"); continue
            if l.startswith("::html"): self.o.append(l[7:]); i += 1; continue
            s = l; i += 1
            while i < len(L) and L[i].strip() and not re.match(r"(#|- |::)", L[i]): s += " " + L[i].strip(); i += 1
            self.o.append(f"<p>{self.inline(s)}</p>")

    def html(self, front, date):
        body = "\n".join(self.o)
        def link(m):
            assert m[1] in self.ref, "unknown reference " + m[1]
            t, i = self.ref[m[1]]; return f'<a href="#{i}">{t}</a>'
        body = re.sub(r"@@([FTS]:[\w-]+)@@", link, body)
        toc = "".join(f'<div class="t{l}"><a href="#{i}"><span>{esc(t)}</span><b></b></a></div>' for l, t, i in self.toc)
        F = Doc(); F.parse(front); fr = re.sub(r"@@([FTS]:[\w-]+)@@", link, "\n".join(F.o))
        return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{TITLE}</title><style>{CSS}</style>
<script>window.PagedConfig = {{ auto: true, after: () => {{ window.done = true; }} }};</script><script src="paged.polyfill.js"></script></head><body>
<section class="cover"><div class="ct"><b>Sunskiff</b> An original racing game and its console</div><h1 class="big">{TITLE}</h1><div class="sub">An anti-gravity racing game<br>and the FPGA console<br>that draws it</div><div class="cb"><b>Sunskiff project</b><span>Design document · {date}</span></div></section>
<section class="front"><h1 class="ft">About this document</h1>{fr}</section>
<section class="front toc"><h1 class="ft">Table of contents</h1>{toc}</section>
<section class="body">{body}</section></body></html>"""


CSS = """
@page { size: A4; margin: 27mm 20mm 24mm 20mm;
  @top-left { content: "Sunskiff Detailed Design"; font: 400 8.2pt Roboto; color: #c0335a; vertical-align: bottom; padding-bottom: 2.6mm; width: 170mm; border-bottom: .7mm solid #c0436a; margin-bottom: 3mm; }
  @bottom-left { content: " "; font: 400 8.2pt Roboto; color: #c0335a; vertical-align: top; padding-top: 2.6mm; border-top: .7mm solid #c0436a; margin-top: 3mm; width: 150mm; }
  @bottom-right { content: counter(page); font: 700 8.2pt Roboto; color: #c0335a; vertical-align: top; padding-top: 2.6mm; border-top: .7mm solid #c0436a; margin-top: 3mm; width: 20mm; } }
@page cover { margin: 0; background: #c94f61; @top-left { content: none; border: 0; } @bottom-left { content: none; border: 0; } @bottom-right { content: none; border: 0; } }
@page front { @bottom-left { content: none; border: 0; } @bottom-right { content: none; border: 0; } }
* { box-sizing: border-box; }
body { margin: 0; font: 400 9.1pt/1.52 Roboto, sans-serif; color: #333; -webkit-print-color-adjust: exact; }
.cover { page: cover; position: relative; width: 210mm; height: 296.5mm; color: #fff; }
.ct { position: absolute; left: 14mm; top: 6mm; font-size: 8.4pt; } .big { position: absolute; left: 40mm; top: 28mm; font: 700 25pt/1.2 "Roboto Slab"; margin: 0; string-set: none; color: #fff; break-before: auto; }
.sub { position: absolute; left: 40mm; top: 43mm; font: 300 21pt/1.36 "Roboto Slab"; } .cb { position: absolute; left: 14mm; right: 14mm; bottom: 12mm; display: flex; justify-content: space-between; font-size: 8.4pt; }
.front { page: front; break-before: page; padding-left: 20mm; } .body { padding-left: 20mm; }
.body > h1 { string-set: sec content(text); break-before: page; } .ft { string-set: sec content(text); }
h1 { font: 700 18pt/1.25 "Roboto Slab"; margin: 3mm 0 8mm; color: #2d2d2d; }
h2 { font: 700 12.6pt/1.3 Roboto; margin: 7mm 0 3mm; color: #2d2d2d; string-set: sec content(text); break-after: avoid; } h3 { font: 700 10pt/1.3 Roboto; margin: 5mm 0 2mm; break-after: avoid; }
p { margin: 0 0 2.9mm; text-align: justify; hyphens: auto; } ul { margin: 0 0 3mm; padding-left: 7.5mm; } li { margin-bottom: 1.3mm; } li::marker { color: #555; font-size: 8pt; }
code { font: 400 8.1pt "Roboto Mono"; color: #c0335a; } a { color: #2a78b8; text-decoration: none; }
pre { font: 400 7.6pt/1.5 "Roboto Mono"; background: #f6f6f6; padding: 3mm 4mm; margin: 0 0 4mm; white-space: pre-wrap; break-inside: avoid; }
figure { position: relative; margin: 1.5mm 0 5mm; break-inside: avoid; } figure img { display: block; }
figcaption, .cap { position: absolute; left: -36mm; width: 32mm; font: italic 300 7.5pt/1.45 "Roboto Condensed"; color: #555; top: 0; } figcaption code, .cap code { font-size: 6.8pt; color: inherit; }
.grid { display: grid; gap: 1.6mm; } .grid img { width: 100%; }
.tab { position: relative; margin: 1.5mm 0 5.5mm; } table { width: 100%; border-collapse: collapse; font-size: 7.7pt; line-height: 1.42; table-layout: fixed; }
th { background: #c9c9c9; text-align: left; font-weight: 700; } th, td { border: .25mm solid #a5a5a5; padding: 1.35mm 1.9mm; vertical-align: top; overflow-wrap: anywhere; } tr { break-inside: avoid; } td code { font-size: 7pt; }
.note { margin: 1mm 0 5mm; break-inside: avoid; } .nh { font: 700 7.4pt Roboto; color: #c0335a; margin-bottom: 1.2mm; } .nh span { display: inline-block; width: 3.4mm; height: 3.4mm; line-height: 3.4mm; border-radius: 50%; background: #c0335a; color: #fff; text-align: center; font-size: 6.4pt; margin-right: .8mm; }
.note p { border: .4mm solid #c0436a; padding: 2.2mm 3mm; margin: 0; font-size: 8.6pt; }
.brk { break-after: page; height: 0; }
.toc a { display: flex; color: #333; align-items: baseline; font-size: 8.4pt; line-height: 1.75; } .toc a::before { content: ""; order: 2; flex: 1; border-bottom: .2mm dashed #888; margin: 0 1.5mm; transform: translateY(-1mm); } .toc a b { order: 3; font-weight: inherit; }
.t0 { margin-top: 2.6mm; break-after: avoid; } .t0 a { font-weight: 700; } .t0 a b { color: #c0335a; } .t1 { padding-left: 6mm; }
.kv { display: grid; grid-template-columns: 38mm 1fr; row-gap: 1.2mm; margin: 2mm 0 5mm; font-size: 8.8pt; }
"""

if __name__ == "__main__":
    from playwright.sync_api import sync_playwright
    d = Doc()
    for f in sorted(glob.glob(f"{HERE}/text/[0-9]*.txt")): d.parse(open(f).read())
    page = d.html(open(f"{HERE}/text/front.txt").read(), "30 December 2026")
    out = f"{HERE}/document.html"
    # Paged.js leaves three things to us: page numbers in the contents, the section name in
    # the footer (first heading of the page), and headings alone at the bottom of a page.
    FINISH = """() => {
      const pages = [...document.querySelectorAll('.pagedjs_page')], where = {}, lonely = []; let last = '';
      pages.forEach((p, k) => {
        const h = [...p.querySelectorAll('.body h1, .body h2')];
        p.querySelectorAll('.body [data-id]').forEach(e => { if (!e.id && !document.getElementById(e.dataset.id)) e.id = e.dataset.id; });
        p.querySelectorAll('.body [id]').forEach(e => { if (!(e.id in where)) where[e.id] = k + 1; });
        const f = p.querySelector('.pagedjs_margin-bottom-left .pagedjs_margin-content');
        if (h.length) { if (f) f.textContent = h[0].textContent; last = h[h.length - 1].textContent; } else if (f && p.querySelector('.body')) f.textContent = last;
        const e = [...p.querySelectorAll('.body h2, .body h3')].pop(), low = Math.max(0, ...[...p.querySelectorAll('.body p, .body li, .body figure, .body td, .body pre')].filter(x => x.offsetHeight > 2).map(x => x.getBoundingClientRect().bottom));
        if (e && e.getBoundingClientRect().top > low) lonely.push(e.id);
      });
      document.querySelectorAll('.toc a').forEach(a => { a.querySelector('b').textContent = where[a.getAttribute('href').slice(1)] || '?'; });
      return lonely; }"""
    with sync_playwright() as p:
        b = p.chromium.launch(); g = b.new_page(); g.on("pageerror", lambda e: print("page error:", e))
        for _ in range(8):
            open(out, "w").write(page)
            g.goto("file://" + out); g.wait_for_function("window.done === true", timeout=240000); g.wait_for_timeout(500)
            lonely = g.evaluate(FINISH)
            if not lonely: break
            page = page.replace(f'id="{lonely[0]}"', f'id="{lonely[0]}" style="break-before:page"')
        print(g.evaluate("document.querySelectorAll('.pagedjs_page').length"), "pages,", d.f, "figures,", d.t, "tables")
        g.pdf(path=sys.argv[1] if len(sys.argv) > 1 else f"{ROOT}/docs/Sunskiff_Detailed_Design.pdf", prefer_css_page_size=True, print_background=True, outline=True, tagged=True); b.close()
