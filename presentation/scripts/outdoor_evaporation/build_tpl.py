"""Build the weekly deck on the HEATREM template. python -I build_tpl.py <template.pptx> <outdir> <out.pptx>"""
import sys, os, json, re, copy, csv
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml import parse_xml
from pptx.oxml.ns import qn
from PIL import Image
TPL, OUT, DST = sys.argv[1:4]
R = json.load(open(os.path.join(OUT, 'results.json')))
EQ = json.load(open(os.path.join(OUT, 'eq', 'equations.json')))
T3 = json.load(open(os.path.join(OUT, 'table3.json'))); T3B = json.load(open(os.path.join(OUT, 'table3_bias.json')))
TXT, ORG, BLU, GRY, NOTE, BOX, HDRF, BRD = '282D33', 'CF662A', '17668A', '6B7A86', '6E6E6E', 'F4F7F9', 'E7EEF3', 'BFC8D1'
f1 = lambda x: f'{x:.1f}'
sg = lambda x: ('+' if x >= 0 else '−') + f'{abs(x):.1f}'
prs = Presentation(TPL)
SW, SH = prs.slide_width, prs.slide_height

# ---------- references (numbered by first appearance) ----------
REF = {
 'shah2023': 'M.M. Shah, Sci. Technol. Built Environ. 29 (2023) 75–85', 'shah2018': 'M.M. Shah, Sci. Technol. Built Environ. 24 (2018) 1064–1074',
 'asdrubali': 'F. Asdrubali, Energy Build. 41 (2009) 311–319', 'bernhardA': 'M. Bernhard et al., Congrès Français de Thermique SFT 2019, Nantes (2019)',
 'bernhardB': 'M. Bernhard et al., Procedia Manuf. 35 (2019) 124–129', 'rohwer': 'C. Rohwer, USDA Technical Bulletin 271 (1931)',
 'ryan': 'P.J. Ryan, D.R.F. Harleman, K.D. Stolzenbach, Water Resour. Res. 10 (1974) 930–938',
 'adams': 'E.E. Adams, D.J. Cosler, K.R. Helfrich, Water Resour. Res. 26 (1990) 425–435', 'shah2022': 'M.M. Shah, J. Build. Phys. 45 (2022) 629–648',
 'habib': 'A. Habib, B. Schalau, Chem. Eng. Technol. 42 (2019) 2450–2457',
 'hjelmfelt': 'A.T. Hjelmfelt, J.J. Cassidy, Hydrology for Engineers and Planners, Iowa State Univ. Press (1975)',
 'as3634': 'Standards Australia, AS 3634-1989, Solar heating systems for swimming pools (as quoted in [1])',
 'delgado': 'A. Delgado et al., AIP Conf. Proc. 1734 (2016) 030011', 'smith1994': 'C.C. Smith, R. Jones, G. Löf, Sol. Energy 53 (1994) 3–7', 'sharpley': 'H. Sharpley, L.M.K. Boelter, Ind. Eng. Chem. 30 (1938) 1125–1131',
 'boelter': 'L.M.K. Boelter, H.S. Gordon, J.R. Griffin, Ind. Eng. Chem. 38 (1946) 596–600', 'yen': 'Y.-C. Yen, G. Landvatter, Water Resour. Res. 6 (1970), no. 2',
 'foncubierta': 'J.A. Foncubierta Blázquez et al., Case Stud. Therm. Eng. 41 (2023) 102665', 'inan': 'M. İnan, Ş.Ö. Atayılmaz, Sigma J. Eng. Nat. Sci. 35 (2017), no. 1',
 'varju': 'E. Varju, T. Poós, Int. J. Heat Mass Transfer 227 (2024) 125522', 'poos2020': 'T. Poós, E. Varju, Int. J. Heat Mass Transfer 153 (2020) 119500',
 'poos2016': 'T. Poós, E. Varju, Determination of evaporation rate at free water surface, EXPRES 2016', 'raimundo': 'A.M. Raimundo et al., Int. J. Therm. Sci. 86 (2014) 28–40',
 'orvos': 'M. Örvös, V. Szabó, T. Poós, J. Appl. Mech. Tech. Phys. 57 (2016) 1108–1117'}
ORDER = []
def num(k):
    if k not in ORDER: ORDER.append(k)
    return ORDER.index(k) + 1
def c(*ks): return '[' + ', '.join(str(num(k)) for k in ks) + ']'

# ---------- keep template slides 1, 2, 19; drop the others ----------
sldIdLst = prs.slides._sldIdLst
ids = list(sldIdLst)
keep = {0: 'title', 1: 'outline', 18: 'backup'}
kept = {}
for i, sid in enumerate(ids):
    if i in keep: kept[keep[i]] = sid
    else:
        prs.part.drop_rel(sid.get(qn('r:id'))); sldIdLst.remove(sid)
from pptx.opc.packuri import PackURI
for i, sl in enumerate(prs.slides): sl.part.partname = PackURI(f'/ppt/slides/slide{i + 1}.xml')
slides_by_id = {s.slide_id: s for s in prs.slides}
LAY = {l.name: l for l in prs.slide_layouts}
L_CONTENT = LAY['02 · Title and Content']
order = [kept['title'], kept['outline']]

def setruns(shape, texts):
    """Replace run texts paragraph by paragraph, keeping formatting (first run of each paragraph)."""
    paras = shape.text_frame.paragraphs
    for p, t in zip(paras, texts):
        runs = p.runs
        if not runs: continue
        runs[0].text = t
        for r in runs[1:]: r._r.getparent().remove(r._r)

# ---------- helpers ----------
def rgb(h): return RGBColor.from_string(h)
def _runs(p, t, size, color, bold=False, italic=False, link=None):
    for m in re.finditer(r'([_^])\{([^}]*)\}|([^_^]+|[_^])', t):
        txt = m.group(2) if m.group(1) else m.group(3)
        r = p.add_run(); r.text = txt; f = r.font; f.size = Pt(size); f.bold = bold; f.italic = italic; f.color.rgb = rgb(color)
        if link: r.hyperlink.address = link
        if m.group(1): r._r.get_or_add_rPr().set('baseline', '-25000' if m.group(1) == '_' else '30000')
def tb(s, x, y, w, h, paras, size=13, color=TXT, bold=False, italic=False, align='l', anchor='t', aft=4, name=None):
    sh = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tf = sh.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = {'t': MSO_ANCHOR.TOP, 'm': MSO_ANCHOR.MIDDLE, 'b': MSO_ANCHOR.BOTTOM}[anchor]
    if isinstance(paras, str): paras = [paras]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = {'l': PP_ALIGN.LEFT, 'c': PP_ALIGN.CENTER, 'r': PP_ALIGN.RIGHT}[align]; p.space_after = Pt(aft)
        segs = para if isinstance(para, list) else [(para, {})]
        for t, o in segs: _runs(p, t, o.get('size', size), o.get('color', color), o.get('bold', bold), o.get('italic', italic), o.get('link'))
    if name: sh.name = name
    return sh
def header(s, t, x, y, w, size=13): return tb(s, x, y, w, 0.3, t.upper() if not t.startswith('[') else t, size=size, color=ORG, bold=True)
def node(s, n, x, y, col=ORG):
    o = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(0.46), Inches(0.46))
    o.fill.solid(); o.fill.fore_color.rgb = rgb(col); o.line.fill.background(); o.shadow.inherit = False
    tf = o.text_frame; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER; r = p.add_run(); r.text = str(n); r.font.size = Pt(14); r.font.bold = True; r.font.color.rgb = rgb('FFFFFF')
def box(s, x, y, w, h, fill=BOX):
    b = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    b.fill.solid(); b.fill.fore_color.rgb = rgb(fill); b.line.fill.background(); b.shadow.inherit = False; return b
def callout(s, big, small, x, y, w, h, bigcol=ORG):
    box(s, x, y, w, h); tb(s, x + 0.16, y + 0.1, w - 0.32, h - 0.2, [[(big, {'size': 22, 'color': bigcol, 'bold': True})], small], size=12, aft=2)
def note_box(s, title, body, x, y, w, h, fill=BOX, tcol=ORG):
    box(s, x, y, w, h, fill); tb(s, x + 0.18, y + 0.12, w - 0.36, h - 0.2, [[(title, {'bold': True, 'color': tcol})]] + (body if isinstance(body, list) else [body]), size=12, aft=3)
def caption(s, t, x, y, w, h=0.3): return tb(s, x, y, w, h, t, size=10.5, color=NOTE, italic=True)
def refs(s, keys, extra=None):
    t = ';  '.join(f'[{num(k)}] {REF[k]}' for k in keys)
    if extra: t = extra + ('   ' + t if t else '')
    tb(s, 0.75, 6.38, 11.8, 0.46, t, size=9.5, color=NOTE, anchor='b', aft=0)
def fig(s, name, x, y, w=None, h=None):
    p = os.path.join(OUT, name); iw, ih = Image.open(p).size; ar = iw / ih
    if w and h: w, h = (w, w / ar) if w / h <= ar else (h * ar, h)
    elif w: h = w / ar
    else: w = h * ar
    s.shapes.add_picture(p, Inches(x), Inches(y), Inches(w), Inches(h)); return w, h
_id = [5000]
def eq(s, key, x, y):
    m = EQ[key]; png = os.path.join(OUT, 'eq', f'eq_{key}.png'); _, rId = s.part.get_or_add_image_part(png)
    _id[0] += 1; i = _id[0]; X, Y, W, H = (int(Inches(v)) for v in (x, y, m['w_in'], m['h_in']))
    om = m['omml'].replace('<m:oMathPara>', '<m:oMathPara xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">', 1)
    xml = (f'<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" xmlns:a14="http://schemas.microsoft.com/office/drawing/2010/main" '
      f'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
      f'<mc:Choice Requires="a14"><p:sp><p:nvSpPr><p:cNvPr id="{i}" name="Equation {i}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="{X}" y="{Y}"/><a:ext cx="{W}" cy="{H}"/></a:xfrm>'
      f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr><p:txBody><a:bodyPr wrap="none" lIns="0" tIns="0" rIns="0" bIns="0" rtlCol="0" anchor="ctr"><a:noAutofit/></a:bodyPr><a:lstStyle/>'
      f'<a:p><a:pPr algn="l"/><a14:m>{om}</a14:m><a:endParaRPr lang="en-US" sz="1300" dirty="0"/></a:p></p:txBody></p:sp></mc:Choice>'
      f'<mc:Fallback><p:sp><p:nvSpPr><p:cNvPr id="{i}" name="Equation {i}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="{X}" y="{Y}"/><a:ext cx="{W}" cy="{H}"/></a:xfrm>'
      f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:blipFill><a:blip r:embed="{rId}"/><a:stretch><a:fillRect/></a:stretch></a:blipFill></p:spPr>'
      f'<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:rPr lang="en-US"><a:noFill/></a:rPr><a:t> </a:t></a:r></a:p></p:txBody></p:sp></mc:Fallback></mc:AlternateContent>')
    s.shapes._spTree.append(parse_xml(xml)); return m['w_in'], m['h_in']
def table(s, rows, x, y, colw, rowh=0.27, size=11, hl=(), bold_rows=(), left_cols=(0,), header_rows=1, merges=()):
    nr, nc = len(rows), len(colw)
    gf = s.shapes.add_table(nr, nc, Inches(x), Inches(y), Inches(sum(colw)), Inches(rowh * nr)); tbl = gf.table
    tblPr = tbl._tbl.tblPr
    for ch in list(tblPr): tblPr.remove(ch)
    tblPr.set('firstRow', '1'); tblPr.set('bandRow', '1')
    for j, w in enumerate(colw): tbl.columns[j].width = Inches(w)
    for i in range(nr): tbl.rows[i].height = Inches(rowh)
    for (r0, c0, r1, c1) in merges: tbl.cell(r0, c0).merge(tbl.cell(r1, c1))
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            if val is None: continue
            cell = tbl.cell(i, j); tf = cell.text_frame; p = tf.paragraphs[0]
            for r in list(p.runs): r._r.getparent().remove(r._r)
            p.alignment = PP_ALIGN.LEFT if j in left_cols else PP_ALIGN.CENTER
            isH = i < header_rows; col = ORG if i in hl else TXT
            _runs(p, str(val), size, col, bold=isH or i in bold_rows or i in hl)
            cell.margin_left = cell.margin_right = Emu(64008); cell.margin_top = cell.margin_bottom = Emu(27432); cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            tcPr = cell._tc.get_or_add_tcPr()
            for tag in ('a:lnL', 'a:lnR', 'a:lnT', 'a:lnB', 'a:solidFill', 'a:noFill'):
                for e in tcPr.findall(qn(tag)): tcPr.remove(e)
            for tag in ('lnL', 'lnR', 'lnT', 'lnB'):
                tcPr.append(parse_xml(f'<a:{tag} xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" w="9525"><a:solidFill><a:srgbClr val="{BRD}"/></a:solidFill></a:{tag}>'))
            tcPr.append(parse_xml(f'<a:solidFill xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:srgbClr val="{HDRF if isH else "FFFFFF"}"/></a:solidFill>'))
    return gf
def new(title):
    s = prs.slides.add_slide(L_CONTENT)
    for ph in list(s.placeholders):
        if ph.placeholder_format.type != 1: ph._element.getparent().remove(ph._element)
    s.shapes.title.text = title
    order.append(s._element.getparent() if False else None)  # placeholder, replaced below
    order[-1] = prs.slides._sldIdLst[-1]
    return s
def notes(s, t): s.notes_slide.notes_text_frame.text = t

B, SR, BAM, SENS, BC = R['bench'], R['shah_regimes'], R['bam_shah_eq8'], R['bam_wind_sensitivity'], R['by_class']
q, wd = B['Quiet air (u = 0)'], B['Wind (u > 0)']

# ===== 1 TITLE (template slide 1) =====
t = slides_by_id[int(kept['title'].get('id'))]
for sh in t.shapes:
    if sh.name == 'Title 1': setruns(sh, ['Evaporation from Outdoor Water Pools'])
for sh in L_CONTENT.slide_master.slide_layouts[0].shapes if False else []: pass
lay1 = prs.slide_layouts[0]
for sh in lay1.shapes:
    if sh.has_text_frame and '17 November 2026' in sh.text_frame.text:
        for p in sh.text_frame.paragraphs:
            for r in p.runs:
                if '17 November 2026' in r.text: r.text = r.text.replace('17 November 2026', '25 November 2026')

# ===== 2 OUTLINE (template slide 2) =====
o = slides_by_id[int(kept['outline'].get('id'))]
OUTL = {'Text 5': ['Objective', 'Role of evaporation in HEATREM and aim of the analysis'],
        'Text 7': ['Literature Benchmark', 'Shah model, published comparison of 21 methods, outdoor data'],
        'Text 9': ['Independent Evaluation', 'Internal benchmark and heated outdoor data (BAM)'],
        'Text 11': ['Wind Velocity', 'Reference height of the wind and its effect on the predictions'],
        'Text 13': ['Experimental Opportunity and Conclusions'],
        'Text 15': ['Backup', 'Overlap with Shah’s database, published table, results by series, uncertainty of Shah, BAM data, correlations']}
for sh in o.shapes:
    if sh.name in OUTL: setruns(sh, OUTL[sh.name])

# ===== 3 OBJECTIVE =====
s = new('Objective of the Analysis')
header(s, 'Objective', 0.75, 1.32, 5.7)
tb(s, 0.75, 1.68, 5.6, 0.9, [[('Assess how the Shah correlation, adopted in HEATREM, performs against experimental evaporation data and against other correlations.', {'bold': True})]], size=14)
header(s, 'Why it matters', 0.75, 2.85, 5.7)
tb(s, 0.75, 3.21, 5.6, 2.4, ['Evaporation is a large share of the heat and water removed at the pool surface.',
   'The pool is outdoors and heated: high water temperature and natural wind act together.',
   'Every evaporation correlation needs an air velocity, whose reference height must be chosen.'], size=13, aft=8)
header(s, 'Data sets used', 6.95, 1.32, 5.6)
STEPS = [('Published comparison', f'Shah (2023): 21 methods on 537 points from 29 sources {c("shah2023")}.'),
         ('Internal benchmark', '401 points from 13 experimental series, quiet air and wind separated.'),
         ('Heated outdoor data', f'BAM experiments {c("habib")} with hot water and natural wind, and the effect of the wind reference height.')]
for i, (a_, b_) in enumerate(STEPS):
    y = 1.85 + i * 1.3; node(s, i + 1, 6.95, y + 0.05, BLU)
    tb(s, 7.57, y - 0.02, 4.95, 1.1, [[(a_, {'bold': True, 'size': 14})], b_], size=13, aft=3)
refs(s, ['shah2023', 'habib'])
notes(s, 'Aim: check Shah against experimental data sets and other correlations. Shah 2023, abstract and Table 2, p. 77: 537 points, 29 sources, 21 methods.')

# ===== 4 SHAH MODEL =====
s = new('The Shah Model')
header(s, f'Evaporation — Shah correlation {c("shah2023", "shah2018")}', 0.75, 1.32, 5.9)
eq(s, 'shah_e', 0.75, 1.72); eq(s, 'shah_nc', 0.75, 2.08); eq(s, 'shah_fc', 0.75, 2.45)
tb(s, 0.75, 3.0, 5.9, 0.3, 'e in kg/(m² h); u = 0.12 m/s is used when u < 0.12 m/s; the larger term is taken.', size=11.5)
header(s, 'Symbols', 0.75, 3.5, 5.9)
GH = 'https://github.com/SimoneFugazzotto/HEATREM/blob/21cd271a8d78f596203ac5a1df6a7a8c61ceb7a7/docs/'
SYM = [('ρ_{d}', 'dry-air-component density [kg/m³]', GH + 'SYMBOLS.md?plain=1#L16'),
       ('ω', 'water vapor mass per unit mass of dry air [kg/kg]', GH + 'SYMBOLS.md?plain=1#L17'),
       ('p_{v}', 'vapor partial pressure [Pa]', GH + 'SYMBOLS.md?plain=1#L12-L13'),
       ('u', 'wind speed [m/s]; outdoors, at 0.3 m above the water', GH + 'model/06-atmosphere.md?plain=1#L5'),
       ('s, a', 'surface, at the bulk water temperature; ambient air', GH + 'SYMBOLS.md?plain=1#L7-L8')]
tb(s, 0.75, 3.86, 5.9, 2.1, [[(a, {'italic': a != 's, a', 'link': l}), ('   ' + b, {})] for a, b, l in SYM], size=12.5, aft=4)
header(s, f'Accuracy by regime {c("shah2023")}, Table 4', 6.82, 1.32, 5.72)
table(s, [['Regime', 'Condition', 'N', 'MAD [%]', 'd_{avg} [%]'],
          ['Natural convection dominant', 'ρ_{d,a} > ρ_{d,s}, e_{nat} > e_{forced}', '184', '13.7', '−2.5'],
          ['Forced convection dominant', 'ρ_{d,a} > ρ_{d,s}, e_{forced} > e_{nat}', '219', '17.0', '−4.2'],
          ['Forced convection only', 'ρ_{d,s} ≥ ρ_{d,a}', '134', '17.1', '−7.6'],
          ['All regimes', '', '537', '15.9', '−4.5']], 6.82, 1.68, [1.9, 1.75, 0.5, 0.8, 0.77], rowh=0.38, size=10.5, hl=(4,), left_cols=(0, 1))
tb(s, 6.82, 3.66, 5.72, 0.55, 'ρ_{d,a} > ρ_{d,s}: the air at the surface is lighter than ambient air, so both mechanisms act and the larger term governs. Otherwise natural convection cannot start and only e_{forced} applies.', size=10.5, color=NOTE, italic=True)
header(s, 'Outdoor wind at 0.3 m — Shah (2023), Eq. (8)', 6.82, 4.3, 5.72)
eq(s, 'eq8', 6.82, 4.66)
tb(s, 8.3, 4.64, 4.25, 0.62, f'Power law for turbulent boundary layers, taken by Shah from Hjelmfelt and Cassidy {c("hjelmfelt")}.', size=11.5)
tb(s, 6.82, 5.3, 5.72, 0.5, f'u_{{ref}}: wind measured at height H_{{ref}}; u: wind at H = 0.3 m. The 0.3 m height follows Smith et al. {c("smith1994")}, who measured it on an outdoor pool.', size=11.5)
tb(s, 0.75, 5.5, 5.9, 0.5, [[('Water temperature: bulk temperature, as required by Shah [1].', {})]], size=12)
refs(s, ['shah2023', 'shah2018', 'hjelmfelt', 'smith1994'])
notes(s, 'Eq. (1)-(3) of Shah 2023, first in Shah 2018. Regime table: Shah 2023, Table 4 (Shah 2018 column). Notation e_nat / e_forced as in the HEATREM code and previous deck.')

# ===== 5 PUBLISHED BENCHMARK =====
s = new('Published Benchmark: Overall Accuracy')
header(s, 'MAD of 19 published methods', 0.75, 1.32, 5.9)
fig(s, 'fig_mad_all.png', 0.75, 1.68, w=5.75, h=4.3)
caption(s, f'Data: {c("shah2023")}, Table 3, p. 78; values as published, not recalculated.', 0.75, 6.02, 5.9)
header(s, 'Error metrics', 6.95, 1.32, 5.6)
eq(s, 'mad', 6.95, 1.7); eq(s, 'davg', 6.95, 2.3)
tb(s, 6.95, 2.95, 5.6, 0.55, 'e_{pred}, e_{meas}: predicted and measured evaporation; N: number of points. MAD is the mean absolute percentage error (MAPE).', size=11.5)
callout(s, 'MAD_{Shah} = 15.9 %', 'on all 537 points: the lowest of the table; next best is the modified Jodat et al. correlation (24.4 %).', 6.95, 3.7, 5.6, 1.05)
note_box(s, 'Composition of the 537 points', ['439 measured points, from 28 sources.', f'98 predictions of Asdrubali’s model, obtained from scale-model tests of an indoor pool {c("asdrubali")}.'], 6.95, 4.95, 5.6, 1.15)
refs(s, ['shah2023', 'asdrubali'])
notes(s, 'Shah 2023 Table 3 row "All data"; Eq. (11)-(13) p. 79.')

# ===== 6 OUTDOOR GAP =====
s = new('Outdoor Pools in the Published Database')
header(s, 'Coverage', 0.75, 1.32, 5.7)
callout(s, '9 of 537 points (1.7 %)', f'come from a single outdoor swimming pool, in two datasets {c("bernhardA", "bernhardB")}; every other point is laboratory, indoor pool or spent fuel pool.', 0.75, 1.68, 5.7, 1.15)
header(s, f'Outdoor campaign {c("shah2023")}, p. 79', 0.75, 3.1, 5.7)
table(s, [['Parameter', 'Range'], ['Pool dimensions', '25 × 25 m'], ['Bulk water temperature', '25.8–29.1 °C'], ['Air temperature', '17.2–19.8 °C'],
          ['Relative humidity φ', '0.63–0.82'], ['Wind velocity at 3 m', '0.90–1.49 m/s']], 0.75, 3.46, [3.2, 2.5], rowh=0.29)
tb(s, 0.75, 5.35, 5.7, 0.7, 'Whole database: water 7.1–94.2 °C, air velocity 0–8.5 m/s [1, Table 2]. Shah scaled the 3 m wind to 0.3 m with Eq. (8).', size=11.5)
header(s, 'MAD on the outdoor pool only', 6.82, 1.32, 5.72)
fig(s, 'fig_mad_outdoor.png', 6.82, 1.68, w=5.72, h=4.15)
caption(s, 'Shah is close to the 2019a data, but several methods do better on 2019b: nine low-temperature points cannot rank the correlations for HEATREM.', 6.82, 5.88, 5.72, 0.45)
refs(s, ['bernhardA', 'bernhardB', 'shah2023'])
notes(s, 'Shah 2023 Table 3 rows Bernhard 2019a (N = 5) and 2019b (N = 4). 9/537 = 1.7 %; 9/439 measured = 2.1 %.')

# ===== 7 PARITY BERNHARD =====
s = new('Measured versus Predicted: Outdoor Pool')
fig(s, 'fig_parity_bernhard.png', 0.75, 1.32, w=5.75, h=4.7)
caption(s, f'Points digitized from {c("shah2023")}, Fig. 1, p. 79; the four 2019b points are not shown there.', 0.75, 6.05, 5.9)
header(s, f'Error on the five nights {c("shah2023")}, Table 3', 6.95, 1.32, 5.6)
P7 = [('Shah 2018', 'Shah 2018'), ('Smith et al. 1993/94', 'Smith et al. 1993/94'), ('İnan et al. 2017', 'İnan 2017'), ('ASHRAE 2019', 'ASHRAE 2019'), ('Hens 2009', 'Hens 2009')]
table(s, [['Correlation', 'MAD [%]', 'd_{avg} [%]']] + [[l, f1(T3[k]['BER_A']), f1(T3B[k]['BER_A']).replace('-', '−')] for l, k in P7],
      6.95, 1.68, [3.0, 1.3, 1.3], rowh=0.32, hl=(1,))
tb(s, 6.95, 3.75, 5.6, 0.55, 'Solid line: prediction equal to measurement; dashed lines: ±20 %.', size=11.5, color=NOTE, italic=True)
callout(s, 'Only Shah within ±20 %', 'The other four methods underpredict on every night (d_{avg} = −MAD).', 6.95, 4.35, 5.6, 0.95)
refs(s, ['shah2023'])
notes(s, 'MAD and d_avg from Shah 2023 Table 3, row Bernhard 2019a. Points digitized from Fig. 1. Rohwer is not in Fig. 1 and cannot be added: the per-night inputs (water and air temperature, humidity, wind) are not published.')

# ===== 8 INTERNAL BENCHMARK =====
s = new('Internal Benchmark: 401 Points, 13 Series')
fig(s, 'fig_bench_regimes.png', 0.75, 1.32, w=5.8, h=4.6)
caption(s, 'MAD per point; quiet air and wind separated.', 0.75, 6.0, 5.9)
header(s, 'Database and method', 6.95, 1.32, 5.6)
tb(s, 6.95, 1.68, 5.6, 2.4, [f'13 series, 401 points: laboratory vessels, wind tunnels, outdoor pans; water {f1(R["ranges"]["Ts"][0])}–{f1(R["ranges"]["Ts"][1])} °C, u = 0–{f1(R["ranges"]["u"][1])} m/s.',
   'Bulk water temperature; BAM outdoor wind scaled from 10 m to 0.3 m with Eq. (8).',
   f'Compared with Rohwer {c("rohwer")}, Ryan–Harleman {c("ryan")} and Adams* {c("adams")}; equations in Backup.'], size=12.5, aft=7)
callout(s, f'{f1(q["Shah"]["MAD"])} %  /  {f1(wd["Shah"]["MAD"])} %', f'Shah in quiet air (N = {q["Shah"]["N"]}) and with wind (N = {wd["Shah"]["N"]}); with wind Rohwer gives {f1(wd["Rohwer"]["MAD"])} %.', 6.95, 3.95, 5.6, 1.05)
tb(s, 6.95, 5.2, 5.6, 0.4, 'Most series are also in Shah’s database.', size=12.5)
refs(s, ['rohwer', 'ryan', 'adams'], 'Adams*: Ryan–Harleman coefficients in quadrature (simplified form).')
notes(s, f'analysis.py on HEATREM_benchmark_evaporazione.xlsx (Dati, Includi = 1); code equal to the workbook to 1e-15. BAM outdoor wind x0.606 (Shah Eq. 8) instead of log profile z0 = 0.03 m: Shah all points {f1(B["All points"]["Shah"]["MAD"])} % instead of 18.4 %.')

# ===== 10 BAM =====
s = new('Heated Outdoor Data: BAM Experiments')
fig(s, 'fig_parity_bam.png', 0.75, 1.32, w=5.75, h=4.7)
caption(s, 'Calculation from the Supporting Information, Table S1 (17 water tests).', 0.75, 6.05, 5.9)
header(s, f'Setup {c("habib")}', 6.95, 1.32, 5.6)
rg = R['bam_ranges']
tb(s, 6.95, 1.68, 5.6, 1.0, ['Pan of 0.88 m diameter, heated water, evaporation from mass loss.',
   f'Water {f1(rg["Tw"][0])}–{f1(rg["Tw"][1])} °C, air {rg["Ta"][0]:.0f}–{rg["Ta"][1]:.0f} °C, φ = {rg["phi"][0]:.2f}–{rg["phi"][1]:.2f}, wind {f1(rg["u10"][0])}–{f1(rg["u10"][1])} m/s at 10 m.'], size=12.5, aft=5)
BM = R['bam_E_bam1000']
callout(s, f'MAD_{{Shah}} = {f1(BAM["MAD"])} %', f'd_{{avg}} = {sg(BAM["bias"])} %: Shah overpredicts all 17 tests, with the wind scaled from 10 m to 0.3 m by Eq. (8).', 6.95, 2.6, 5.6, 1.1)
callout(s, f'MAD_{{BAM×1000}} = {f1(BM["MAD"])} %', f'd_{{avg}} = {sg(BM["bias"])} %: BAM model {c("habib")}, Eq. (6)–(7), with the wind at 10 m.', 6.95, 3.83, 5.6, 1.0, bigcol=BLU)
note_box(s, 'BAM model multiplied by 1000', 'As published, Eq. (6)–(7) give values about 1000 times lower than the measurements (MAD 99.9 %), probably a typo in the paper. The model is calibrated on these same data.', 6.95, 5.0, 5.6, 1.2)
refs(s, ['habib', 'shah2023'])
notes(s, f'BAM model values from HEATREM_BAM_Shah_30_prove.xlsx (sheet Calcoli, BAM x1000; diagnostic variant, not an official correction). Delta p uses the saturation pressure at the liquid temperature as a proxy for the interface. Shah MAD {f1(BAM["MAD"])} % (analysis.py; workbook 59.7 %). With u <= 0.12 m/s Shah gives MAD {f1(R["bam_shah_quiet_floor"]["MAD"])} %, d_avg {sg(R["bam_shah_quiet_floor"]["bias"])} %.')

# ===== 11 WIND =====
s = new('Wind Velocity as a Source of Uncertainty')
header(s, f'Scaling to 0.3 m proposed by Shah {c("shah2023")}', 0.75, 1.32, 5.9)
eq(s, 'eq8', 0.75, 1.72)
tb(s, 2.25, 1.8, 4.3, 0.4, f'Eq. (8), turbulent boundary layer {c("hjelmfelt")}; from 10 m to 0.3 m:', size=12)
eq(s, 'factor', 2.25, 2.12)
header(s, 'Alternatives quoted in [1]', 0.75, 2.9, 5.9)
eq(s, 'as3634', 0.75, 3.32)
tb(s, 2.0, 3.3, 4.6, 0.35, f'AS 3634 {c("as3634")}: u_{{10}} from the Bureau of Meteorology at 10 m', size=12)
eq(s, 'delgado', 0.75, 3.75)
tb(s, 2.0, 3.82, 4.6, 0.5, f'Delgado et al. {c("delgado")}: n from 0.10 (open water) to 0.43 (evergreen forest)', size=12)
note_box(s, 'Limits of Eq. (8)', 'Verified on one outdoor pool, with the wind measured at the same site [1, p. 80]. It cannot capture rooftop flow, shielding, turbulence, or a water surface at a different height from the ground.', 0.75, 4.55, 5.8, 1.35)
fig(s, 'fig_wind_sens.png', 6.82, 1.85, w=5.72, h=4.0)
refs(s, ['shah2023', 'hjelmfelt', 'as3634', 'delgado'])
notes(s, 'Factors applied to the 10 m wind: 1.0; n = 0.10 -> 0.704; Eq. (8) -> 0.606; n = 0.43 -> 0.221; AS 3634 -> 0.15. Shah 2023 Eq. (8)-(10), p. 77-79. Tests 4 and 5 of Table S1.')

# ===== 12 EXPERIMENTAL OPPORTUNITY =====
s = new('Experimental Opportunity for HEATREM')
header(s, 'Purpose', 0.75, 1.32, 5.7)
tb(s, 0.75, 1.68, 5.6, 1.4, ['Validate predictions for heated outdoor water pools.', 'Quantify the uncertainty of the local air velocity.', 'Improve evaporation and heat-rejection estimates for design and operation.'], size=13, aft=6)
header(s, 'Test matrix', 0.75, 3.2, 5.7)
tb(s, 0.75, 3.56, 5.6, 2.0, ['Vary water temperature and meteorological conditions; repeat tests with uncertainty estimates.',
   'Compare all correlations on the same accepted observations, overall and by wind and temperature range.',
   'Parity plots, MAD and d_{avg} to separate underprediction from overprediction.'], size=13, aft=6)
header(s, 'Measurements', 6.82, 1.32, 5.72)
table(s, [['Measurement', 'Purpose'], ['Bulk and surface water temperatures', 'Stratification; match correlation definitions'], ['Air temperature and humidity', 'Vapour-pressure driving force'],
          ['Wind speed and direction at several heights, incl. 0.3 m', 'Local airflow; test of the height conversion'], ['Water mass or level; make-up and precipitation', 'Evaporation independent of other losses'],
          ['Transferred thermal power and solar radiation', 'Close the pool energy balance']], 6.82, 1.68, [2.95, 2.77], rowh=0.44, left_cols=(0, 1))
note_box(s, 'Question', [[('Is an anemometer already installed at the Politecnico, ideally near the DENERG rooftop pool, whose data could be used?', {'size': 13})]], 6.82, 4.65, 5.72, 1.1, fill='FBEDE5')
notes(s, 'From the benchmark report, Sect. 7 and its measurement table.')

# ===== 13 CONCLUSIONS (template slide 18 style) =====
s = new('Conclusions and Next Steps')
header(s, 'Conclusions', 0.75, 1.32, 5.6, size=15); header(s, 'Next steps', 6.95, 1.32, 5.6, size=15)
CON = [f'Shah is the most defensible baseline: lowest MAD in the published benchmark (15.9 %, 537 points) and in quiet air in the internal benchmark ({f1(q["Shah"]["MAD"])} %).',
       'Outdoor validation is thin: one pool, 9 points, water below 30 °C.',
       f'On independent and heated outdoor data Shah overpredicts with wind (BAM: {f1(BAM["MAD"])} %); the result depends on the wind reference height.',
       'Modifying Shah’s forced-convection term (SR-q) shows no demonstrated improvement outdoors: Shah stays the default, SR-q a selectable variant.']
NXT = ['Solar radiation model for the pool surface balance.', 'Wind on the pool from ARPA Piemonte data, scaled to 0.3 m with Eq. (8); anemometer height to be confirmed.',
       'Sensitivity to ambient conditions (summer and winter).', 'Outdoor validation campaign on the rooftop pool.']
for i, t in enumerate(CON):
    y = 1.99 + i * 1.08; node(s, i + 1, 0.75, y, ORG); tb(s, 1.37, y - 0.25, 4.95, 0.95, t, size=13, anchor='m')
for i, t in enumerate(NXT):
    y = 1.99 + i * 1.08; node(s, i + 1, 6.95, y, BLU); tb(s, 7.57, y - 0.25, 4.95, 0.95, t, size=13, anchor='m')

# ===== BACKUP divider (template slide 19) =====
bk = slides_by_id[int(kept['backup'].get('id'))]
for sh in bk.shapes:
    if sh.name == 'Subtitle 2': setruns(sh, ['Overlap with Shah’s database, published table, results by series, uncertainty of Shah, BAM data, correlations, data choices'])
order.append(kept['backup'])

# ===== 9 OVERLAP =====
s = new('Backup – Overlap with Shah’s Database')
fig(s, 'fig_overlap.png', 0.75, 1.32, w=5.8, h=4.7)
caption(s, f'Overlap judged from source and condition ranges in Shah (2022), Table 1 {c("shah2022")}; to be confirmed point by point.', 0.75, 6.02, 5.9)
header(s, 'Shah on data in and out of its database', 6.95, 1.32, 5.6)
callout(s, f1(BC['In Shah database']['All points']['Shah']['MAD']) + ' %', f'on the {R["overlap_counts"]["In Shah database"]} points also in Shah’s database: consistent with the published 15.9 %.', 6.95, 1.68, 5.6, 1.05, bigcol=GRY)
callout(s, f1(BC['Not in Shah database']['All points']['Shah']['MAD']) + ' %', f'on the {R["overlap_counts"]["Not in Shah database"]} points not in the database; {f1(R["indep_without_bam_out"]["Shah"]["MAD"])} % without BAM outdoor ({R["indep_without_bam_out"]["Shah"]["N"]} points).', 6.95, 2.88, 5.6, 1.05, bigcol=ORG)
note_box(s, f'{R["overlap_counts"]["Uncertain"]} points uncertain', 'Rohwer (1931): Shah’s subset has different condition ranges. Poós–Varju (2016): ranges similar to a 2017 dataset of the same group.', 6.95, 4.13, 5.6, 1.1)
tb(s, 6.95, 5.4, 5.6, 0.7, [[('Shah reproduces its published accuracy on its own data, not on independent data.', {'bold': True})]], size=12.5)
refs(s, ['shah2022'])
notes(s, 'In database: Sharpley-Boelter, Boelter 1946, Inan, Poos-Varju 2020, Raimundo, Foncubierta 2023 (= Gallero et al. 2020 ranges), Orvos 2016 (= Poos & Szabo 2014 ranges). Not in database: Yen-Landvatter, Varju-Poos 2024, BAM indoor/outdoor.')

# B1 Table 3
s = new('Backup – Published Results by Method')
rows = [['Method', 'Bernhard 2019a, N = 5', None, 'Bernhard 2019b, N = 4', None, 'All data, N = 537', None], [None, 'MAD', 'd_{avg}', 'MAD', 'd_{avg}', 'MAD', 'd_{avg}']]
hl = ()
for k, (m, v) in enumerate(sorted(T3.items(), key=lambda kv: kv[1]['TOTALE'])):
    b = T3B[m]; rows.append([m] + [f1(v['BER_A']).replace('-', '−'), f1(b['BER_A']).replace('-', '−'), f1(v['BER_B']).replace('-', '−'), f1(b['BER_B']).replace('-', '−'), f1(v['TOTALE']).replace('-', '−'), f1(b['TOTALE']).replace('-', '−')])
    if m.startswith('Shah'): hl = (k + 2,)
table(s, rows, 0.75, 1.32, [2.6, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0], rowh=0.235, size=10, hl=hl, header_rows=2, merges=[(0, 0, 1, 0), (0, 1, 0, 2), (0, 3, 0, 4), (0, 5, 0, 6)])
tb(s, 9.6, 1.36, 2.95, 3.0, [[('Values in %, as published.', {'bold': True})], 'Sorted by MAD on all data; d_{avg} < 0: underprediction.', 'Mod. Jodat: C = 6.9×10⁻⁵ as corrected by Shah.', 'All data include 98 model outputs (Asdrubali).'], size=11.5, aft=5)
refs(s, ['shah2023'], 'Shah (2023), Table 3, p. 78.')

# B2 per series
s = new('Backup – Internal Benchmark by Series')
SER = [('Sharpley-Boelter 1938', 'Sharpley–Boelter 1938', 'sharpley'), ('Boelter et al. 1946', 'Boelter et al. 1946', 'boelter'), ('Rohwer 1931', 'Rohwer 1931, Tab. 6', 'rohwer'),
       ('Yen-Landvatter 1970', 'Yen–Landvatter 1970', 'yen'), ('Foncubierta Blázquez et al. 2023', 'Foncubierta Blázquez 2023', 'foncubierta'), ('Inan-Atayilmaz 2017', 'İnan–Atayılmaz 2017', 'inan'),
       ('Varju-Poós 2024', 'Varju–Poós 2024', 'varju'), ('Poós-Varju 2020', 'Poós–Varju 2020', 'poos2020'), ('Poós-Varju 2016 (EXPRES)', 'Poós–Varju 2016', 'poos2016'),
       ('Raimundo et al. 2014', 'Raimundo et al. 2014', 'raimundo'), ('Örvös-Szabó-Poós 2016', 'Örvös et al. 2016', 'orvos'), ('Habib-Schalau 2019 indoor', 'BAM 2019, indoor', 'habib'), ('Habib-Schalau 2019 outdoor', 'BAM 2019, outdoor', 'habib')]
CL = {'In Shah database': 'yes', 'Uncertain': 'uncertain', 'Not in Shah database': 'no'}
rows = [['Series', 'N', 'T_{w} [°C]', 'u [m/s]', 'Shah', 'Rohwer', 'R–H', 'Adams*', f'In {c("shah2022")}']]
for k, l, rf in SER:
    p = R['per_series'][k]
    rows.append([f'{l} [{num(rf)}]', p['Shah']['N'], f"{f1(p['Ts_min'])}–{f1(p['Ts_max'])}", f"{p['u_min']:.2f}–{p['u_max']:.2f}", f1(p['Shah']['MAD']), f1(p['Rohwer']['MAD']), f1(p['Ryan–Harleman']['MAD']), f1(p['Adams*']['MAD']), CL[R['overlap'][k][0]]])
A = B['All points']; rows.append(['All, per point', R['n_points'], '', '', f1(A['Shah']['MAD']), f1(A['Rohwer']['MAD']), f1(A['Ryan–Harleman']['MAD']), f1(A['Adams*']['MAD']), ''])
table(s, rows, 0.75, 1.32, [3.05, 0.6, 1.35, 1.35, 1.0, 1.0, 1.0, 1.0, 1.45], rowh=0.265, size=10.5, bold_rows=(len(rows) - 1,))
tb(s, 0.75, 5.62, 11.8, 0.5, 'MAD per series in %. BAM outdoor: wind at 10 m scaled to 0.3 m with Eq. (8); u is the value used. Rohwer 1931 is not independent for the Rohwer correlation.', size=11)
refs(s, ['sharpley', 'boelter', 'rohwer', 'yen', 'foncubierta', 'inan', 'varju', 'poos2020', 'poos2016', 'raimundo', 'orvos', 'habib'])

# B3 regimes
s = new('Backup – Uncertainty of Shah by Regime (Internal Data)')
header(s, 'Shah on the 401 internal points', 0.75, 1.32, 8)
RG = [('All', 'All'), ('Quiet air', 'Quiet air (u = 0)'), ('Wind 0–2 m/s', 'Wind 0 < u ≤ 2 m/s'), ('Wind > 2 m/s', 'Wind u > 2 m/s'), ('Tw > 50 °C, quiet', 'T_{w} > 50 °C, quiet air'), ('Tw > 50 °C, wind', 'T_{w} > 50 °C, wind')]
rows = [['Subset', 'N', 'MAD [%]', 'd_{avg} [%]', 'e_{pred}/e_{meas}, P10–P90', 'Within ±30 %']]
for k, l in RG:
    v = SR[k]; rows.append([l, v['N'], f1(v['MAD']), sg(v['bias']), f"{v['P10']:.2f}–{v['P90']:.2f}", f"{round(v['within30'])} %"])
table(s, rows, 0.75, 1.68, [2.7, 0.8, 1.1, 1.1, 2.1, 1.3], rowh=0.32)
tb(s, 0.75, 4.15, 9.1, 0.9, ['P10–P90: range of the ratio of predicted to measured evaporation containing the central 80 % of the points; errors include the uncertainty of the measurements.',
   'Wind > 2 m/s: Varju–Poós 2024, Poós–Varju 2020, Rohwer 1931 and BAM outdoor after the Eq. (8) scaling.'], size=11.5, aft=5)
callout(s, sg(SR['Wind > 2 m/s']['bias']) + ' %', f"mean deviation of Shah above 2 m/s ({SR['Wind > 2 m/s']['N']} points): systematic overprediction. Up to 2 m/s: {sg(SR['Wind 0–2 m/s']['bias'])} %.", 10.1, 1.68, 2.45, 2.3)

# B4 BAM data
s = new('Backup – BAM Outdoor Data and Shah Predictions')
bp = list(csv.DictReader(open(os.path.join(OUT, 'bam_points.csv'))))
rows = [['#', 'T_{w} [°C]', 'T_{a} [°C]', 'φ [–]', 'u_{10} [m/s]', 'u_{0.3} [m/s]', 'e_{meas}', 'e_{nat}', 'e_{forced}', 'e_{Shah}', 'Dev. [%]']]
for i, r in enumerate(bp):
    g = lambda k: float(r[k]); rows.append([i + 1, f1(g('Tw')), f1(g('Ta')), f"{g('phi'):.2f}", f1(g('u10')), f"{g('u03'):.2f}", f"{g('E_meas'):.2f}", f"{g('E_shah_nc'):.2f}", f"{g('E_shah_fc'):.2f}", f"{g('E_shah'):.2f}", sg(100 * (g('E_shah') - g('E_meas')) / g('E_meas'))])
table(s, rows, 0.75, 1.32, [0.45, 0.85, 0.85, 0.7, 0.95, 0.95, 0.9, 0.85, 0.95, 0.85, 0.95], rowh=0.265, size=10)
tb(s, 10.25, 1.36, 2.3, 4.6, [[('Notes', {'bold': True})], 'Fluxes e in kg/(m² h).', 'Measured mass flow converted with 3600/A.', 'φ from the partial pressure in the notes of Table S1.',
   'u_{0.3} = 0.606 u_{10} (Eq. 8).', 'e = max(e_{nat}, e_{forced}); e_{forced} governs all 17 tests.'], size=11, aft=5)
refs(s, ['habib'], 'Supporting Information, Table S1, 17 rows “Water, Ø 0.88 m”.')

# B5 correlations
s = new('Backup – Correlations of the Internal Benchmark')
CORR = [('Rohwer', 'rohwer', f'Wind-tunnel slopes, outdoor verification {c("rohwer")}; coefficients as in the HEATREM code.'),
        ('Ryan–Harleman', 'rh', f'Cooling ponds and heated lakes {c("ryan")}; coefficients as in {c("adams")}, Eq. (27).'),
        ('Adams*', 'adams', f'Same coefficients in quadrature; the complete, fetch-dependent equations of {c("adams")} are not implemented.')]
for i, (n_, k, d) in enumerate(CORR):
    y = 1.32 + i * 1.2; header(s, n_, 0.75, y, 5); eq(s, k, 0.75, y + 0.38); tb(s, 6.82, y + 0.4, 5.72, 0.6, d, size=12)
header(s, 'Symbols', 0.75, 5.0, 5)
tb(s, 0.75, 5.36, 11.8, 0.8, 'Δp = p_{v,s} − p_{v,a} [Pa];  u: air velocity [m/s];  ΔT_{v}: virtual-temperature difference between saturated surface air and ambient air [K];  h_{fg} = 2.501×10⁶ − 2361 T_{w} [J/kg];  e in kg/(m² h).', size=12)
refs(s, ['rohwer', 'ryan', 'adams'])

# B6 choices
s = new('Backup – Data Choices and Reproducibility')
header(s, 'Choices', 0.75, 1.32, 5.7)
tb(s, 0.75, 1.68, 5.7, 3.6, ['Water temperature: bulk, as required by Shah [1, p. 75].', 'Outdoor wind at 0.3 m with Eq. (8) [1]; BAM from 10 m (factor 0.606).', 'p = 101 325 Pa where pressure is not reported.',
   'Rohwer 1931: 12 days with precipitation excluded (40 points).', '41 points with water temperature outside 7.1–94.2 °C: included.', 'Six indoor-pool points quoted by Shah (2014) excluded: secondary source.'], size=12.5, aft=7)
header(s, 'Reproducibility', 6.82, 1.32, 5.72)
tb(s, 6.82, 1.68, 5.72, 1.7, ['analysis.py: all numbers of slides 8–11 and Backup; figures.py: all figures.', 'evap.py: correlations, equal to the workbook to 10⁻¹⁵.',
   'Inputs: HEATREM_benchmark_evaporazione.xlsx (Dati) and HEATREM_Shah_dataset_pubblicato.xlsx.'], size=12.5, aft=7)
note_box(s, 'Open points', ['Row-by-row check against the original tables pending for eight series (Sharpley, Boelter, Rohwer, Yen, Poós 2020, Raimundo, Örvös, BAM).',
   'Overlap with Shah’s database to be confirmed point by point.', 'BAM: check whether the 2 m wind is reported; recheck the S1 inputs.'], 6.82, 3.6, 5.72, 2.0, fill='FBEDE5')
refs(s, ['shah2023'])

# References
s = new('Backup – References')
half = (len(ORDER) + 1) // 2
for j, lst in enumerate([ORDER[:half], ORDER[half:]]):
    tb(s, 0.75 + j * 6.07, 1.32, 5.75, 4.9, [f'[{num(k)}] {REF[k]}' for k in lst], size=10.5, aft=5)

# ---------- order slides ----------
for e in list(sldIdLst): sldIdLst.remove(e)
for e in order: sldIdLst.append(e)
prs.save(DST)
print('saved', DST, len(order), 'slides', len(ORDER), 'refs')
