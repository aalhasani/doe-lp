"""Make the 'Highlighted PDF': yellow highlight annotations on every word of the revised PDF that
is not part of an unchanged passage of the original PDF (word-level diff, difflib).
Usage: python highlight.py ORIGINAL.pdf REVISED.pdf OUT.pdf"""
import difflib, re, sys
import pymupdf

old_pdf, new_pdf, out = sys.argv[1:4]
norm = lambda w: re.sub(r"[^\w]", "", w.lower())


def words(doc):
    W = []
    for pno, page in enumerate(doc):
        for x0, y0, x1, y1, w, b, l, k in page.get_text("words", sort=True):
            W.append((pno, pymupdf.Rect(x0, y0, x1, y1), w))
    return W


old = words(pymupdf.open(old_pdf))
doc = pymupdf.open(new_pdf)
new = words(doc)
a = [norm(w) for _, _, w in old]
b = [norm(w) for _, _, w in new]
sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
keep = [False] * len(b)
for blk in sm.get_matching_blocks():
    if blk.size >= 4:                       # short coincidental matches count as changed
        for j in range(blk.b, blk.b + blk.size):
            keep[j] = True
# running headers/footers and page furniture are not changes
furniture = {"volume", "xx", "2026", "ieee", "access", "alhasani", "a", "s"}
n_hl = 0
for (pno, rect, w), k in zip(new, keep):
    if k or not norm(w):
        continue
    page = doc[pno]
    if rect.y0 < 45 or rect.y1 > page.rect.height - 40:   # header / footer band
        continue
    annot = page.add_highlight_annot(rect)
    annot.set_colors(stroke=(1, 1, 0)); annot.update()
    n_hl += 1
doc.save(out, garbage=3, deflate=True)
print(f"highlighted {n_hl} of {len(b)} words ({100 * n_hl / len(b):.0f}%)")
