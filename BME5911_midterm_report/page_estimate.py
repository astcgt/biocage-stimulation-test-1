"""Page estimate of the 15-page report without a PDF renderer.

Wraps every string with real font advance widths (Carlito = Calibri metrics; Noto Sans TC for CJK), then lays the blocks
on US Letter pages with the margins, spacing and keep rules of build15.js. Usage:
  NODE_PATH=... node dump_blocks.js > /path/blocks.json ; python3 page_estimate.py /path/blocks.json en|zh
It ignores bold widths, hyphenation, widow control and Word's exact table autofit, so treat the result as +/- about half a page.
"""
import json, re, sys, os
from PIL import ImageFont

FONTS = os.path.expanduser('~/.fonts'); NOTO = os.path.expanduser('~/.local/share/fonts/noto/NotoSansTC-Regular.otf')
_cache = {}
def font(kind, size):
    k = (kind, size)
    if k not in _cache:
        _cache[k] = ImageFont.truetype(os.path.join(FONTS, 'Carlito-Regular.ttf') if kind == 'lat' else NOTO, size=int(size * 20))
    return _cache[k]
CJK = re.compile(r'[⺀-鿿＀-￯　-〿]')
def width(s, pt):
    w = 0.0
    for ch in s:
        f = font('cjk' if CJK.match(ch) else 'lat', pt); w += f.getlength(ch) / 20.0
    return w
def clean(s):
    s = s.replace('**', ''); s = re.sub(r'\[\[([^|\]]*)\|[^\]]*\]\]', r'\1', s); s = re.sub(r'\{\{([^}]*)\}\}', r'\1', s); return s
def nlines(s, pt, wpt):
    s = clean(s); toks = re.findall(r'[⺀-鿿＀-￯　-〿]|[^\s⺀-鿿＀-￯　-〿]+\s*|\s+', s)
    lines, cur = 1, 0.0; sp = width(' ', pt)
    for t in toks:
        tw = width(t.rstrip(), pt); tail = width(t, pt) - tw
        if cur > 0 and cur + tw > wpt: lines += 1; cur = 0.0
        while tw > wpt: lines += 1; tw -= wpt
        cur += tw + tail
    return lines

LANG = sys.argv[2] if len(sys.argv) > 2 else 'en'
blocks = json.load(open(sys.argv[1]))
TW, H, FW = 7.1 * 72, 9.6 * 72, 7.0 * 72
LH = 1.22 if LANG == 'en' else 1.36          # line height per em: Calibri; Microsoft JhengHei taller
def lh(pt, rule): return pt * LH * rule / 240
L = lambda o: o.get(LANG) or o.get('en') or '' if isinstance(o, dict) else o

items = []  # (height, keep_with_next, splittable)
for b in blocks:
    t = b['t']
    if t == 'linkbox':
        rows = -(-len(b['items']) // b['cols']); items.append((10 + rows * (lh(7.5, 228) + 3) + 3, False, False))
    elif t in ('h1', 'h2', 'h3', 'refshead'):
        pt, bef, aft = {'h1': (13, 8, 4), 'refshead': (13, 8, 4), 'h2': (11, 7, 2.5), 'h3': (10, 5, 2)}[t]
        items.append((bef + nlines(L(b), pt, TW) * lh(pt, 240) + aft, True, False))
    elif t == 'p': items.append((nlines(L(b), 10, TW) * lh(10, 244) + 3.5, False, True))
    elif t == 'status': items.append((nlines(L(b), 9, TW) * lh(9, 240) + 3, False, True))
    elif t == 'bullets':
        for it in b['items']: items.append((nlines(L(it), 10, TW - 18) * lh(10, 244) + 1.5, False, True))
    elif t == 'figure':
        w = FW * b.get('width', 1); h = b['px'][1] * w / b['px'][0]
        items.append((3 + h + 1 + 1 + nlines(L(b), 8.5, TW) * lh(8.5, 228) + 6, False, False))
    elif t == 'table':
        tot = sum(b['widths']); cw = [x * TW / tot - 6 for x in b['widths']]
        rowh = lambda r: max(nlines(L(o), 8, cw[i]) for i, o in enumerate(r)) * lh(8, 216) + 2.5 + 0.5
        items.append((5 + nlines(L(b['title']), 9, TW) * lh(9, 240) + 2 + rowh(b['header']), True, False))
        for r in b['rows']: items.append((rowh(r), False, False))
        items.append(((1 + nlines(L(b['note']), 7.5, TW) * lh(7.5, 216) + 5) if b.get('note') else 3, False, False))
    elif t == 'refs':
        colw = (TW - 18) / 2 - 18; hh = sum(nlines(r, 7.5, colw) * lh(7.5, 210) + 1 for r in b['items'])
        items.append((hh / 2 + 6, False, False))

page, y, waste = 1, 0.0, 0.0
i = 0
while i < len(items):
    h, keep, split = items[i]
    grp = h; j = i
    while items[j][1] and j + 1 < len(items): j += 1; grp += items[j][0] if not items[j][2] else min(items[j][0], 3 * lh(10, 244))
    if y + grp > H and y > 0 and not (split and not keep):
        waste += H - y; page += 1; y = 0.0
    if split and y + h > H:
        y = y + h - H; page += 1
        while y > H: y -= H; page += 1
    else: y += h
    i += 1
print(f'{LANG}: about {page - 1 + y / H:.1f} pages ({page} pages, last page {100 * y / H:.0f} % full; {waste / H:.1f} pages of break gaps)')
