"""ملف Word بسيط لنسخ الدفتر باليد: كل يوم بتاريخه، بنوده وأسعارها، ومجموع اليوم.
التشغيل: npx tsx scripts/export-items.ts > items.json && python3 scripts/make-word.py items.json reports/الدفتر-للنسخ.docx
"""
import json, sys, datetime
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor, Cm

data = json.load(open(sys.argv[1], encoding='utf-8'))
out = sys.argv[2]
MONTHS = ['يناير','فبراير','مارس','أبريل','مايو','يونيو','يوليو','أغسطس','سبتمبر','أكتوبر','نوفمبر','ديسمبر']
DAYS = ['الإثنين','الثلاثاء','الأربعاء','الخميس','الجمعة','السبت','الأحد']
BROWN = RGBColor(0x3B, 0x26, 0x1C)
FONT = 'Arial'

def money(h):
    v = h / 100
    return f'{v:,.0f}' if h % 100 == 0 else f'{v:,.2f}'

def rtl_par(p):
    pPr = p._p.get_or_add_pPr()
    b = OxmlElement('w:bidi'); pPr.append(b)

def run(p, text, size=14, bold=False, color=None):
    r = p.add_run(text)
    r.font.name = FONT; r.font.size = Pt(size); r.bold = bold
    rPr = r._r.get_or_add_rPr()
    rf = rPr.find(qn('w:rFonts'))
    if rf is None:
        rf = OxmlElement('w:rFonts'); rPr.append(rf)
    for a in ('w:ascii', 'w:hAnsi', 'w:cs'):
        rf.set(qn(a), FONT)
    rtl = OxmlElement('w:rtl'); rPr.append(rtl)
    sz = OxmlElement('w:szCs'); sz.set(qn('w:val'), str(size * 2)); rPr.append(sz)
    if bold:
        bc = OxmlElement('w:bCs'); rPr.append(bc)
    if color:
        r.font.color.rgb = color
    return r

def para(doc_or_cell, text='', size=14, bold=False, color=None, align=WD_ALIGN_PARAGRAPH.RIGHT, space=4):
    p = doc_or_cell.add_paragraph()
    rtl_par(p); p.alignment = align
    p.paragraph_format.space_after = Pt(space); p.paragraph_format.space_before = Pt(0)
    if text:
        run(p, text, size, bold, color)
    return p

def shade(cell, hex_):
    tcPr = cell._tc.get_or_add_tcPr()
    s = OxmlElement('w:shd'); s.set(qn('w:val'), 'clear'); s.set(qn('w:color'), 'auto'); s.set(qn('w:fill'), hex_)
    tcPr.append(s)

def cell_text(cell, text, size=13, bold=False, align=WD_ALIGN_PARAGRAPH.RIGHT):
    cell.paragraphs[0].text = ''
    p = cell.paragraphs[0]; rtl_par(p); p.alignment = align
    p.paragraph_format.space_after = Pt(0)
    run(p, text, size, bold)

def rtl_table(t):
    tblPr = t._tbl.tblPr
    b = OxmlElement('w:bidiVisual'); tblPr.append(b)

doc = Document()
sec = doc.sections[0]
sec.page_height = Cm(29.7); sec.page_width = Cm(21)
sec.left_margin = sec.right_margin = Cm(1.8); sec.top_margin = sec.bottom_margin = Cm(1.6)
st = doc.styles['Normal']; st.font.name = FONT; st.font.size = Pt(13)

items = data['items']
dates = sorted({i['date'] for i in items})
def dobj(s): return datetime.date.fromisoformat(s)
def longd(s):
    d = dobj(s); return f'{DAYS[d.weekday()]} {d.day} {MONTHS[d.month-1]} {d.year}'

para(doc, 'دفتر اليومية — مشروع الحلال', 22, True, BROWN, space=2)
para(doc, f'كل العمليات حسب التاريخ · من {longd(dates[0])} إلى {longd(dates[-1])} · المبالغ بالريال', 11, color=RGBColor(0x8A,0x77,0x68), space=12)

run_total = 0
for date in dates:
    rows = [i for i in items if i['date'] == date]
    day_total = sum(i['amount'] for i in rows)
    run_total += day_total
    h = para(doc, '', space=3)
    run(h, f'التاريخ: {longd(date)}', 15, True, BROWN)
    t = doc.add_table(rows=1, cols=3)
    t.style = 'Table Grid'; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    rtl_table(t)
    hdr = t.rows[0].cells
    for c, txt in zip(hdr, ['البيان', 'النوع', 'المبلغ']):
        cell_text(c, txt, 12, True, WD_ALIGN_PARAGRAPH.CENTER if txt != 'البيان' else WD_ALIGN_PARAGRAPH.RIGHT); shade(c, 'EFE3D3')
    for i in rows:
        c = t.add_row().cells
        cell_text(c[0], i['label'])
        cell_text(c[1], i['cat'], 11, align=WD_ALIGN_PARAGRAPH.CENTER)
        cell_text(c[2], money(i['amount']), 13, align=WD_ALIGN_PARAGRAPH.CENTER)
    c = t.add_row().cells
    m = c[0].merge(c[1]); cell_text(m, 'مجموع اليوم', 13, True); shade(m, 'F3ECE2')
    cell_text(c[2], money(day_total), 13, True, WD_ALIGN_PARAGRAPH.CENTER); shade(c[2], 'F3ECE2')
    t.autofit = False
    tblPr = t._tbl.tblPr
    lay = OxmlElement('w:tblLayout'); lay.set(qn('w:type'), 'fixed'); tblPr.append(lay)
    widths = [Cm(11.2), Cm(2.8), Cm(3.4)]
    for gc, w in zip(t._tbl.tblGrid.findall(qn('w:gridCol')), widths):
        gc.set(qn('w:w'), str(int(w.twips)))
    for row in t.rows:
        for cell, w in zip(row.cells, widths):
            cell.width = w
    para(doc, f'المجموع من البداية حتى هذا اليوم: {money(run_total)}', 10, color=RGBColor(0x8A,0x77,0x68), space=12)

g = para(doc, '', space=6)
run(g, f'المجموع الكلي: {money(data["total"])} ريال', 18, True, BROWN)

doc.save(out)
print('saved', out, len(dates), 'days', len(items), 'items')
