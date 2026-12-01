# Ξαναχτίζει τον βασικό οδηγό (που υπάρχει μόνο ως PDF) σε αρχείο Word.
# Χρήση: python pdf2docx_guide.py <in.pdf> <out.docx>
# Θέλει: pip install pymupdf python-docx beautifulsoup4 lxml pillow
import os, re, sys, tempfile
import fitz
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt, RGBColor
from html2docx import new_doc, shade, cell_shade, set_font, MONO

W_CM = 17.0


def lum(c): return 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]
def inside(r, box, tol=2): return r.x0 >= box.x0 - tol and r.x1 <= box.x1 + tol and r.y0 >= box.y0 - tol and r.y1 <= box.y1 + tol
def hexc(i): return "%06X" % i


def merge(rects, gap=14):
    rects = [fitz.Rect(r) for r in rects]
    changed = True
    while changed:
        changed = False
        out = []
        for r in rects:
            for i, o in enumerate(out):
                if (o + (-gap, -gap, gap, gap)).intersects(r):
                    out[i] = o | r; changed = True; break
            else: out.append(r)
        rects = out
    return rects


def add_spans(p, spans, size=None, force_color=None, mono_shade=True):
    for s in spans:
        t = s["text"]
        if not t: continue
        r = p.add_run(t)
        mono = "Menlo" in s["font"]
        if "Bold" in s["font"] or "Medium" in s["font"]: r.bold = True
        if "Italic" in s["font"]: r.italic = True
        col = force_color or (hexc(s["color"]) if s["color"] not in (2236962, 2042163) else None)
        if mono: set_font(r, MONO, size or 9, col)
        else:
            if size: r.font.size = Pt(size)
            if col: r.font.color.rgb = RGBColor.from_string(col)


def line_spans(lines):
    """Ενώνει γραμμές μιας παραγράφου σε μία λίστα spans (με κενό ανάμεσα στις γραμμές)."""
    out = []
    for i, l in enumerate(lines):
        sp = [dict(s) for s in l["spans"]]
        if i and out and sp and not out[-1]["text"].endswith(" "): out[-1]["text"] += " "
        out += sp
    return out


def convert(src, dst):
    pdf = fitz.open(src); doc = new_doc(); tmp = tempfile.mkdtemp(); nimg = 0
    for pg in pdf:
        pw = pg.rect.width
        tabs = pg.find_tables().tables
        tboxes = [fitz.Rect(t.bbox) for t in tabs]
        code, notes, figparts = [], [], []
        for d in pg.get_drawings():
            r = fitz.Rect(d["rect"]); f = d.get("fill")
            if any(inside(r, tb, 3) for tb in tboxes): continue
            if d["type"] in ("s", "fs"):
                figparts.append(r); continue
            if not f or r.width < 0.55 * pw or r.height < 12: continue
            if lum(f) < 0.3: code.append(r)
            elif max(f) - min(f) > 0.05 and lum(f) > 0.8: notes.append((r, "%02X%02X%02X" % tuple(int(x * 255) for x in f)))
        lines = []
        for b in pg.get_text("dict")["blocks"]:
            if b["type"] != 0: continue
            for l in b["lines"]:
                if "".join(s["text"] for s in l["spans"]).strip():
                    l["blk"] = b["number"]; l["r"] = fitz.Rect(l["bbox"]); lines.append(l)
        # σχήματα: ένωσε τα κομμάτια και "άπλωσε" ώστε να πιάσουν ετικέτες και γεμίσματα
        fills = [fitz.Rect(d["rect"]) for d in pg.get_drawings() if d["type"] == "f"
                 and not any(inside(fitz.Rect(d["rect"]), tb, 3) for tb in tboxes)
                 and not any(inside(fitz.Rect(d["rect"]), c, 1) for c in code)
                 and fitz.Rect(d["rect"]).width < 0.55 * pw]
        figs = merge(figparts, gap=30)
        for _ in range(6):
            for f in figs:
                for l in lines:
                    if (f + (-5, -5, 5, 5)).intersects(l["r"]) and not any(inside(l["r"], c) for c in code) \
                            and not any(inside(l["r"], tb, 3) for tb in tboxes): f.include_rect(l["r"])
                for r in fills:
                    if (f + (-5, -5, 5, 5)).intersects(r): f.include_rect(r)
            figs = merge(figs, gap=6)
        figs = [f for f in figs if f.width > 120 and f.height > 40]
        # κάθε λεζάντα "Εικόνα N." παίρνει ΟΛΑ τα κομμάτια σχήματος από πάνω της ως μία εικόνα
        caps = sorted([l["r"] for l in lines if "".join(s["text"] for s in l["spans"]).strip().startswith("Εικόνα ")
                       and l["spans"][0]["size"] < 9.5], key=lambda r: r.y0)
        top = 0; grouped = []
        for cp in caps:
            parts = [f for f in figs if f.y0 >= top - 2 and f.y1 <= cp.y0 + 6]
            if parts:
                y0 = min(f.y0 for f in parts); y1 = cp.y0 - 1
                band = [l["r"] for l in lines if l["r"].y0 >= y0 - 2 and l["r"].y1 <= y1 + 1] + \
                       [r for r in fills + figparts if r.y0 >= y0 - 2 and r.y1 <= y1 + 1] + parts
                grouped.append(fitz.Rect(min(r.x0 for r in band), y0, max(r.x1 for r in band), max(r.y1 for r in band)))
                figs = [f for f in figs if f not in parts]
            top = cp.y1
        figs += grouped
        items = []
        used = set()
        for f in figs:
            for i, l in enumerate(lines):
                if inside(l["r"], f, 3): used.add(i)
            items.append((f.y0, "fig", f))
        for t, tb in zip(tabs, tboxes):
            for i, l in enumerate(lines):
                if inside(l["r"], tb, 3): used.add(i)
            items.append((tb.y0, "table", t))
        for c in code:
            ls = [l for i, l in enumerate(lines) if i not in used and inside(l["r"], c, 3)]
            for i, l in enumerate(lines):
                if inside(l["r"], c, 3): used.add(i)
            if ls: items.append((c.y0, "code", ls))
        # υπόλοιπο κείμενο: ομάδες ανά block
        groups = {}
        for i, l in enumerate(lines):
            if i in used: continue
            groups.setdefault(l["blk"], []).append(l)
        def txt(l): return "".join(s["text"] for s in l["spans"]).lstrip()
        def starts_item(l): return txt(l)[:1] in "•◦" or bool(re.match(r"\d{1,2}\. ", txt(l)))
        def is_head(l):
            sp = [s for s in l["spans"] if s["text"].strip()]
            return max(s["size"] for s in sp) >= 11 and all("Bold" in s["font"] for s in sp)
        glist = []
        for ls in groups.values():
            cur = []
            for l in sorted(ls, key=lambda l: (round(l["r"].y0), l["r"].x0)):
                if cur and abs(l["r"].y0 - cur[-1]["r"].y0) < 3:      # ίδια γραμμή (π.χ. κουκκίδα + κείμενο)
                    cur[-1]["spans"] = cur[-1]["spans"] + [dict(text=" ", font="HelveticaNeue", size=10, color=2236962)] + l["spans"]
                    cur[-1]["r"] |= l["r"]; continue
                cur.append(l)
            glist.append(cur)
        glist.sort(key=lambda g: g[0]["r"].y0)
        merged = []
        for g in glist:
            if merged:
                a, b = merged[-1][-1], g[0]
                if 0 <= b["r"].y0 - a["r"].y1 < 5 and not starts_item(b) and not is_head(a) and not is_head(b) \
                        and abs(a["spans"][0]["size"] - b["spans"][0]["size"]) < 1.2:
                    merged[-1] += g; continue
            merged.append(g)
        for cur in merged: items.append((cur[0]["r"].y0, "text", cur))
        for y, kind, obj in sorted(items, key=lambda x: x[0]):
            if kind == "fig":
                nimg += 1; png = os.path.join(tmp, "p%d.png" % nimg)
                pg.get_pixmap(matrix=fitz.Matrix(3, 3), clip=obj + (-3, -3, 3, 3)).save(png)
                p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.add_run().add_picture(png, width=Cm(min(W_CM, obj.width / pw * 21 * 1.05)))
                p.paragraph_format.keep_with_next = True
            elif kind == "table":
                grid = []
                for r in obj.rows:
                    row = []
                    for c in r.cells:
                        if not c: row.append(None); continue
                        cb = fitz.Rect(c)
                        cl = sorted([l for l in lines if inside(l["r"], cb, 2)], key=lambda l: (round(l["r"].y0), l["r"].x0))
                        row.append((cb, line_spans(cl)))
                    grid.append(row)
                ncol = max(len(r) for r in grid)
                grid = [r + [None] * (ncol - len(r)) for r in grid]
                keepc = [ci for ci in range(ncol) if any(r[ci] and r[ci][1] for r in grid)]
                grid = [[r[ci] for ci in keepc] for r in grid if any(r[ci] and r[ci][1] for ci in keepc)]
                if not grid: continue
                t = doc.add_table(rows=len(grid), cols=len(keepc)); t.style = "Table Grid"
                colw = [max([r[ci][0].width for r in grid if r[ci]] or [40]) for ci in range(len(keepc))]
                tot = sum(colw) or 1
                for ri, r in enumerate(grid):
                    for ci, c in enumerate(r):
                        dc = t.cell(ri, ci); dc.width = Cm(W_CM * colw[ci] / tot)
                        if not c: continue
                        sp = c[1]; p = dc.paragraphs[0]; p.paragraph_format.space_after = Pt(1)
                        head = ri == 0 and sp and all("Bold" in s["font"] for s in sp if s["text"].strip())
                        if head: cell_shade(dc, "EEF2F7")
                        add_spans(p, sp, size=9.5)
                doc.add_paragraph().paragraph_format.space_after = Pt(2)
            elif kind == "code":
                ls = sorted(obj, key=lambda l: (round(l["r"].y0), l["r"].x0))
                x0 = min(l["r"].x0 for l in ls); size = ls[0]["spans"][0]["size"]; cw = 0.602 * size
                p = doc.add_paragraph(); shade(p, "1F2933")
                p.paragraph_format.line_spacing = 1.0; p.paragraph_format.space_after = Pt(6)
                prev = None
                for l in ls:
                    if prev is not None:
                        if abs(l["r"].y0 - prev["r"].y0) < 3:             # συνέχεια της ίδιας γραμμής
                            gap = int(round((l["r"].x0 - prev["r"].x1) / cw))
                            if gap > 0: set_font(p.add_run(" " * gap), MONO, 8.5)
                            add_spans(p, l["spans"], size=8.5); prev = l; continue
                        p.add_run().add_break()
                        for _ in range(int(round((l["r"].y0 - prev["r"].y0) / (size * 1.45))) - 1): p.add_run().add_break()
                    ind = int(round((l["r"].x0 - x0) / cw))
                    if ind > 0: set_font(p.add_run(" " * ind), MONO, 8.5)
                    add_spans(p, l["spans"], size=8.5); prev = l
                for r in p.runs:
                    if r.font.color.rgb is None: r.font.color.rgb = RGBColor.from_string("E4E7EB")
            else:
                ls = obj; first = ls[0]; sp0 = [s for s in first["spans"] if s["text"].strip()]
                size = max(s["size"] for s in sp0); bold = all("Bold" in s["font"] for s in sp0)
                text = "".join(s["text"] for l in ls for s in l["spans"]).strip()
                style = None
                if size >= 18: style = "Title"
                elif size >= 12 and bold: style = "Heading 1"
                elif size >= 11 and bold: style = "Heading 2"
                if style:
                    doc.add_paragraph(style=style).add_run(" ".join(text.split())); continue
                note = next((n for n in notes if inside(first["r"], n[0], 3)), None)
                # χώρισε σε παραγράφους όπου αλλάζει πολύ το y ή αρχίζει κουκκίδα
                paras = [[ls[0]]]
                for l in ls[1:]:
                    t0 = "".join(s["text"] for s in l["spans"]).lstrip()
                    newp = t0[:1] in "•◦" or bool(re.match(r"\d{1,2}\. ", t0))
                    if newp or l["r"].y0 - paras[-1][-1]["r"].y1 > 5: paras.append([l])
                    else: paras[-1].append(l)
                for pl in paras:
                    p = doc.add_paragraph(); sp = line_spans(pl)
                    t0 = "".join(s["text"] for s in sp).lstrip()
                    if t0[:1] in "•◦" or re.match(r"\d{1,2}\. ", t0):
                        p.paragraph_format.left_indent = Cm(0.9); p.paragraph_format.first_line_indent = Cm(-0.5)
                        p.paragraph_format.space_after = Pt(2)
                    small = size < 9.2 and not note
                    add_spans(p, sp, size=9 if small else None)
                    if note: shade(p, note[1], "E0A100")
                    if small and abs((pl[0]["r"].x0 + pl[0]["r"].x1) / 2 - pw / 2) < 25 and pl[0]["r"].x0 > 90:
                        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.core_properties.title = "LoRa + Zigbee + MQTT + Home Assistant"
    doc.save(dst); print("ok:", dst, "εικόνες:", nimg)


if __name__ == "__main__":
    convert(sys.argv[1], sys.argv[2])
