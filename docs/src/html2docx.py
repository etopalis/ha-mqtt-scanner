# Μετατρέπει τους οδηγούς HTML σε αρχεία Word (.docx).
# Χρήση: python html2docx.py <in.html> <out.docx>
# Θέλει: pip install python-docx beautifulsoup4 lxml pillow   και έναν Chromium browser για τα σχήματα.
import os, re, subprocess, sys, tempfile
from bs4 import BeautifulSoup, NavigableString, Tag
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image, ImageChops

BROWSER = os.environ.get("BROWSER_BIN", "/Applications/Helium.app/Contents/MacOS/Helium")
MONO, SANS = "Consolas", "Arial"
PAGE_W_CM = 17.0
BLOCKS = {"p", "div", "pre", "table", "ul", "ol", "figure", "svg", "h1", "h2", "h3", "h4"}
PRE_COLORS = {"c": "9AA5B1", "p": "F9F1A5", "o": "B8C7D6", "g": "7EE787", "y": "F2CC60"}
BOX = {"note": ("FFF4D6", "E0A100"), "ok": ("E3F6EA", "2E9E5B"), "warn": ("FDE8E8", "C0392B")}


def shade(p, fill, border=None):
    pPr = p._p.get_or_add_pPr()
    if border:
        bd = OxmlElement("w:pBdr"); left = OxmlElement("w:left")
        for k, v in (("val", "single"), ("sz", "24"), ("space", "6"), ("color", border)):
            left.set(qn("w:" + k), v)
        bd.append(left); pPr.append(bd)
    shd = OxmlElement("w:shd")
    for k, v in (("val", "clear"), ("color", "auto"), ("fill", fill)):
        shd.set(qn("w:" + k), v)
    pPr.append(shd)


def cell_shade(cell, fill):
    shd = OxmlElement("w:shd")
    for k, v in (("val", "clear"), ("color", "auto"), ("fill", fill)):
        shd.set(qn("w:" + k), v)
    cell._tc.get_or_add_tcPr().append(shd)


def set_font(run, name, size=None, color=None):
    run.font.name = name
    rPr = run._r.get_or_add_rPr()
    rf = rPr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts"); rPr.insert(0, rf)
    for a in ("ascii", "hAnsi", "cs", "eastAsia"):
        rf.set(qn("w:" + a), name)
    if size: run.font.size = Pt(size)
    if color: run.font.color.rgb = RGBColor.from_string(color)


def inline(p, node, st=None, pre=False):
    """Γράφει τα inline παιδιά του node ως runs στην παράγραφο p."""
    st = dict(st or {})
    for ch in node.children:
        if isinstance(ch, NavigableString):
            txt = str(ch)
            if not pre:
                txt = re.sub(r"\s+", " ", txt)
                if not p.runs: txt = txt.lstrip()
            if not txt: continue
            parts = txt.split("\n") if pre else [txt]
            for i, part in enumerate(parts):
                if i: p.add_run().add_break()
                if not part: continue
                r = p.add_run(part)
                r.bold = st.get("b") or None
                if st.get("code") or pre:
                    set_font(r, MONO, st.get("size") or 9, st.get("color"))
                    if st.get("code") and not pre:
                        sh = OxmlElement("w:shd")
                        for k, v in (("val", "clear"), ("color", "auto"), ("fill", "EEF2F7")):
                            sh.set(qn("w:" + k), v)
                        r._r.get_or_add_rPr().append(sh)
                else:
                    if st.get("size"): r.font.size = Pt(st["size"])
                    if st.get("color"): r.font.color.rgb = RGBColor.from_string(st["color"])
        elif isinstance(ch, Tag):
            if ch.name in BLOCKS: continue
            s2 = dict(st)
            if ch.name == "br":
                p.add_run().add_break(); continue
            if ch.name in ("b", "strong"): s2["b"] = True
            if ch.name == "code": s2["code"] = True
            cls = ch.get("class") or []
            if pre:
                for c in cls:
                    if c in PRE_COLORS: s2["color"] = PRE_COLORS[c]
            if "step" in cls: s2["b"] = True; s2["color"] = "2F6FB5"
            m = re.search(r"color:\s*#([0-9a-fA-F]{6})", ch.get("style") or "")
            if m: s2["color"] = m.group(1).upper()
            if "font-weight:700" in (ch.get("style") or ""): s2["b"] = True
            inline(p, ch, s2, pre)


def has_blocks(el):
    return any(isinstance(c, Tag) and c.name in BLOCKS for c in el.children)


def new_doc():
    d = Document()
    s = d.sections[0]
    s.page_width, s.page_height = Cm(21), Cm(29.7)
    s.left_margin = s.right_margin = Cm(2); s.top_margin = s.bottom_margin = Cm(2)
    n = d.styles["Normal"]; n.font.name = SANS; n.font.size = Pt(10.5)
    n.element.rPr.rFonts.set(qn("w:cs"), SANS)
    n.paragraph_format.space_after = Pt(5)
    for name, size, col in (("Title", 22, "1F2933"), ("Heading 1", 15, "2F6FB5"),
                            ("Heading 2", 12, "1F2933"), ("Heading 3", 10.5, "52606D")):
        st = d.styles[name]; st.font.name = SANS; st.font.size = Pt(size); st.font.bold = True
        st.font.color.rgb = RGBColor.from_string(col)
        rf = st.element.get_or_add_rPr().find(qn("w:rFonts"))
        if rf is None:
            rf = OxmlElement("w:rFonts"); st.element.rPr.append(rf)
        for a in ("ascii", "hAnsi", "cs", "eastAsia"):
            rf.set(qn("w:" + a), SANS)
            for t in ("asciiTheme", "hAnsiTheme", "cstheme", "eastAsiaTheme"):
                rf.attrib.pop(qn("w:" + t), None)
        st.paragraph_format.keep_with_next = True
        st.paragraph_format.space_before = Pt(14 if name == "Heading 1" else 9)
        st.paragraph_format.space_after = Pt(5)
    return d


class Conv:
    def __init__(self, html_path):
        self.soup = BeautifulSoup(open(html_path, encoding="utf-8").read(), "lxml")
        self.css = str(self.soup.find("style"))
        self.tmp = tempfile.mkdtemp()
        self.n = 0
        self.web_mock = "σχηματικό παράθυρο" in self.css
        self.doc = new_doc()

    # ---- εικόνες (σχήματα SVG, σχηματικά παράθυρα) ----
    def picture(self, c, el, width_cm=PAGE_W_CM):
        self.n += 1
        h = os.path.join(self.tmp, "f%d.html" % self.n); png = os.path.join(self.tmp, "f%d.png" % self.n)
        open(h, "w", encoding="utf-8").write(
            '<!doctype html><html><head><meta charset="utf-8">%s</head><body style="background:#fff">'
            '<div style="width:700px;padding:6px">%s</div></body></html>' % (self.css, str(el)))
        subprocess.run([BROWSER, "--headless=new", "--hide-scrollbars", "--force-device-scale-factor=2",
                        "--window-size=712,1400", "--screenshot=" + png, "file://" + h],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90)
        im = Image.open(png).convert("RGB")
        bb = ImageChops.difference(im, Image.new("RGB", im.size, (255, 255, 255))).getbbox()
        if bb: im = im.crop((max(bb[0] - 6, 0), max(bb[1] - 6, 0), min(bb[2] + 6, im.width), min(bb[3] + 6, im.height)))
        im.save(png)
        p = c.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(png, width=Cm(width_cm))
        p.paragraph_format.keep_with_next = True
        return p

    def small(self, c, el, center=False):
        p = c.add_paragraph(); inline(p, el, {"size": 9, "color": "52606D"})
        if center: p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        return p

    def pre(self, c, el, fill="1F2933", base="E4E7EB"):
        p = c.add_paragraph(); shade(p, fill)
        inline(p, el, {"color": base, "size": 8.5}, pre=True)
        p.paragraph_format.space_after = Pt(6); p.paragraph_format.line_spacing = 1.0
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        return p

    def lst(self, c, el, level=0):
        k = 0
        for li in el.find_all("li", recursive=False):
            k += 1
            p = c.add_paragraph()
            pf = p.paragraph_format
            pf.left_indent = Cm(0.9 + 0.7 * level); pf.first_line_indent = Cm(-0.5); pf.space_after = Pt(2)
            p.add_run(("%d.  " % k) if el.name == "ol" else "•  ")
            inline(p, li)
            for ch in li.children:
                if isinstance(ch, Tag) and ch.name in BLOCKS:
                    if ch.name in ("ul", "ol"): self.lst(c, ch, level + 1)
                    else: self.block(c, ch)

    def table(self, c, el, width_cm):
        rows = el.find_all("tr")
        ncol = max(len(r.find_all(["td", "th"], recursive=False)) for r in rows)
        t = c.add_table(rows=len(rows), cols=ncol)
        toc = "toc" in (el.get("class") or [])
        if not toc: t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        # πλάτη στηλών ανάλογα με το μήκος του κειμένου
        lens = [1] * ncol
        for r in rows:
            for i, cell in enumerate(r.find_all(["td", "th"], recursive=False)):
                lens[i] = max(lens[i], min(len(cell.get_text()), 60))
        lens = [max(l, 8) for l in lens]; tot = float(sum(lens))
        widths = [Cm(width_cm * l / tot) for l in lens]
        for ri, r in enumerate(rows):
            for ci, cell in enumerate(r.find_all(["td", "th"], recursive=False)):
                dc = t.cell(ri, ci); dc.width = widths[ci]
                p = dc.paragraphs[0]; p.paragraph_format.space_after = Pt(1)
                st = {"size": 9.5}
                if cell.name == "th": st["b"] = True; cell_shade(dc, "EEF2F7")
                inline(p, cell, st)
                for ch in cell.children:
                    if isinstance(ch, Tag) and ch.name in BLOCKS: self.block(dc, ch, width_cm * lens[ci] / tot - 0.4)
        c.add_paragraph().paragraph_format.space_after = Pt(2)

    def block(self, c, el, width_cm=PAGE_W_CM):
        cls = el.get("class") or []
        n = el.name
        if n == "h1": c.add_paragraph(style="Title").add_run(el.get_text(" ", strip=True))
        elif n in ("h2", "h3", "h4"):
            p = c.add_paragraph(style={"h2": "Heading 1", "h3": "Heading 2", "h4": "Heading 3"}[n])
            inline(p, el)
        elif n == "p":
            if "sub" in cls: inline(c.add_paragraph(), el, {"size": 12, "color": "52606D"})
            elif "cap" in cls: self.small(c, el)
            else: inline(c.add_paragraph(), el)
        elif n == "pre": self.pre(c, el)
        elif n in ("ul", "ol"): self.lst(c, el)
        elif n == "table": self.table(c, el, width_cm)
        elif n == "svg": self.picture(c, el, width_cm)
        elif n == "figure":
            cap = el.find("figcaption")
            if cap: cap.extract()
            self.picture(c, el, width_cm)
            if cap: self.small(c, cap, center=True)
        elif n == "div":
            kind = next((k for k in BOX if k in cls), None)
            if kind:
                fill, bd = BOX[kind]
                if has_blocks(el):
                    for ch in el.find_all(recursive=False):
                        p = c.add_paragraph(); shade(p, fill, bd); inline(p, ch)
                else:
                    p = c.add_paragraph(); shade(p, fill, bd); inline(p, el)
            elif "term" in cls:
                bar = el.find(class_="bar")
                p = c.add_paragraph(); shade(p, "E9EEF3")
                r = p.add_run(bar.find("b").get_text() if bar and bar.find("b") else "PowerShell")
                r.bold = True; r.font.size = Pt(8.5)
                p.paragraph_format.space_after = Pt(0); p.paragraph_format.keep_with_next = True
                self.pre(c, el.find("pre"), fill="012456", base="EAEAEA")
            elif "win" in cls and self.web_mock: self.picture(c, el, width_cm)
            elif "os" in cls:
                kids = el.find_all("div", recursive=False)
                t = c.add_table(rows=1, cols=len(kids)); t.style = "Table Grid"
                for i, k in enumerate(kids):
                    dc = t.cell(0, i); dc.width = Cm(width_cm / len(kids))
                    first = True
                    for ch in k.find_all(recursive=False):
                        if first and ch.name == "h4":
                            p = dc.paragraphs[0]; r = p.add_run(ch.get_text()); r.bold = True
                            r.font.color.rgb = RGBColor.from_string("1D6FB8" if "mac" in (k.get("class") or []) else "7A3FB0")
                        else: self.block(dc, ch, width_cm / len(kids) - 0.4)
                        first = False
                c.add_paragraph().paragraph_format.space_after = Pt(2)
            else:
                for ch in el.find_all(recursive=False): self.block(c, ch, width_cm)

    def run(self, out):
        for el in self.soup.body.find_all(recursive=False):
            self.block(self.doc, el)
        self.doc.core_properties.title = self.soup.title.get_text() if self.soup.title else ""
        self.doc.save(out)


if __name__ == "__main__":
    Conv(sys.argv[1]).run(sys.argv[2])
    print("ok:", sys.argv[2])
