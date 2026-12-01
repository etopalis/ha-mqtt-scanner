# Ενώνει: εξώφυλλο του βασικού οδηγού + ενότητα "Ενημέρωση" + υπόλοιπος οδηγός.
# Χρήση: python build_pdf.py <base.pdf> <update.pdf> <out.pdf>      (θέλει: pip install pypdf)
import sys
from pypdf import PdfReader, PdfWriter
base, upd, out = sys.argv[1:4]
b, u, w = PdfReader(base), PdfReader(upd), PdfWriter()
w.add_page(b.pages[0])
for p in u.pages: w.add_page(p)
for p in b.pages[1:]: w.add_page(p)
w.write(out); print("pages:", len(w.pages), "update pages:", len(u.pages))
