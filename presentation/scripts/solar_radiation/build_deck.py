"""Build HEATREM_solar_radiation.pptx with the template of the evaporation deck.

Numbers come from verifica/radiazione_solare/results_summary.csv (commit 935fca4)
and from figs.py; text sources are given in the speaker notes.
"""
import copy, csv, io, os, sys
from xml.sax.saxutils import escape
from lxml import etree
from pptx import Presentation
from pptx.util import Inches, Emu
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt

# Usage: python build_deck.py <template deck .pptx> <HEATREM repo> [output .pptx]
# Run it in the folder that contains the figures written by figs.py.
SRC = sys.argv[1]   # HEATREM_evaporation_outdoor_pools_2026-11-25.pptx (template)
REPO = os.path.abspath(sys.argv[2])
OUT = sys.argv[3] if len(sys.argv) > 3 else 'HEATREM_solar_radiation.pptx'
WORK = os.getcwd() + os.sep
INK, ORANGE, GREY, BOX = '282D33', 'CF662A', '6E6E6E', 'F4F7F9'
NS = ('xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
      'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"')

prs = Presentation(SRC)
L_CONTENT = [l for l in prs.slide_layouts if l.name.startswith('02')][0]
L_DIVIDER = [l for l in prs.slide_layouts if l.name.startswith('11')][0]
n_orig = len(prs.slides)
emu = lambda v: int(round(v * 914400))


# ---------------------------------------------------------------- helpers
def _id(slide):
    return max([int(e.get('id')) for e in slide.shapes._spTree.iter()
                if e.tag.endswith('}cNvPr')] + [1]) + 1


def run(text, sz=12, b=False, i=False, color=INK, base=None):
    """One text run. base='sub' or 'sup'."""
    bl = {'sub': ' baseline="-25000"', 'sup': ' baseline="30000"'}.get(base, '')
    sp = ' xml:space="preserve"' if text != text.strip() else ''
    return (f'<a:r><a:rPr lang="en-US" sz="{int(sz*100)}" b="{int(b)}" i="{int(i)}"{bl} dirty="0">'
            f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill></a:rPr>'
            f'<a:t{sp}>{escape(text)}</a:t></a:r>')


def para(runs, after=400, algn='l'):
    return (f'<a:p><a:pPr algn="{algn}"><a:spcAft><a:spcPts val="{after}"/></a:spcAft></a:pPr>'
            + ''.join(runs) + '</a:p>')


def textbox(slide, x, y, w, h, paras, anchor='t', name='TextBox'):
    i = _id(slide)
    xml = (f'<p:sp {NS}><p:nvSpPr><p:cNvPr id="{i}" name="{name} {i}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>'
           f'<p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'
           f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>'
           f'<p:txBody><a:bodyPr wrap="square" lIns="0" rIns="0" tIns="0" bIns="0" anchor="{anchor}"><a:noAutofit/></a:bodyPr>'
           f'<a:lstStyle/>{"".join(paras)}</p:txBody></p:sp>')
    slide.shapes._spTree.append(etree.fromstring(xml))


def label(slide, x, y, w, text):
    textbox(slide, x, y, w, 0.30, [para([run(text, 13, b=True, color=ORANGE)], after=0)])


def footnote(slide, text, y=6.38):
    textbox(slide, 0.75, y, 11.8, 0.46, [para([run(text, 9.5, color=GREY)], after=0)], anchor='b')


def caption(slide, x, y, w, h, text):
    textbox(slide, x, y, w, h, [para([run(text, 10.5, i=True, color=GREY)])])


def rect(slide, x, y, w, h, fill=BOX):
    i = _id(slide)
    xml = (f'<p:sp {NS}><p:nvSpPr><p:cNvPr id="{i}" name="Rectangle {i}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
           f'<p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'
           f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>'
           f'<a:ln><a:noFill/></a:ln></p:spPr><p:txBody><a:bodyPr rtlCol="0" anchor="ctr"/><a:lstStyle/>'
           f'<a:p><a:pPr algn="ctr"/></a:p></p:txBody></p:sp>')
    slide.shapes._spTree.append(etree.fromstring(xml))


def callout(slide, x, y, w, h, head, body_runs, head_sz=22):
    rect(slide, x, y, w, h)
    textbox(slide, x + 0.16, y + 0.10, w - 0.32, h - 0.2,
            [para([run(head, head_sz, b=True, color=ORANGE)], after=200), para(body_runs, after=200)])


def oval(slide, x, y, n, fill=ORANGE):
    i = _id(slide)
    xml = (f'<p:sp {NS}><p:nvSpPr><p:cNvPr id="{i}" name="Oval {i}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
           f'<p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(.40)}" cy="{emu(.40)}"/></a:xfrm>'
           f'<a:prstGeom prst="ellipse"><a:avLst/></a:prstGeom><a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>'
           f'<a:ln><a:noFill/></a:ln></p:spPr><p:txBody><a:bodyPr lIns="0" rIns="0" tIns="0" bIns="0" anchor="ctr"/>'
           f'<a:lstStyle/><a:p><a:pPr algn="ctr"/>{run(str(n), 12, b=True, color="FFFFFF")}</a:p></p:txBody></p:sp>')
    slide.shapes._spTree.append(etree.fromstring(xml))


def table(slide, x, y, col_w, rows, row_h=0.30, sz=11, header=True, aligns=None, bold_rows=()):
    """rows: list of lists of cells; a cell is a str or a list of runs-args tuples."""
    i = _id(slide)
    ln = ''.join(f'<a:{s} w="9525"><a:solidFill><a:srgbClr val="BFC8D1"/></a:solidFill></a:{s}>'
                 for s in ('lnL', 'lnR', 'lnT', 'lnB'))
    aligns = aligns or ['l'] + ['ctr'] * (len(col_w) - 1)
    trs = []
    for r, row in enumerate(rows):
        hdr = header and r == 0
        tcs = []
        for c, cell in enumerate(row):
            b = hdr or r in bold_rows
            if isinstance(cell, str):
                runs = [run(cell, sz, b=b)]
            else:
                runs = [run(t, sz, b=b, i=it, base=bs) for t, it, bs in cell]
            fill = '<a:solidFill><a:srgbClr val="E7EEF3"/></a:solidFill>' if hdr else ''
            tcs.append(f'<a:tc><a:txBody><a:bodyPr/><a:lstStyle/><a:p><a:pPr algn="{aligns[c]}"/>{"".join(runs)}</a:p>'
                       f'</a:txBody><a:tcPr marL="64008" marR="64008" marT="27432" marB="27432" anchor="ctr">{ln}{fill}</a:tcPr></a:tc>')
        trs.append(f'<a:tr h="{emu(row_h)}">{"".join(tcs)}</a:tr>')
    grid = ''.join(f'<a:gridCol w="{emu(w)}"/>' for w in col_w)
    xml = (f'<p:graphicFrame {NS}><p:nvGraphicFramePr><p:cNvPr id="{i}" name="Table {i}"/><p:cNvGraphicFramePr>'
           f'<a:graphicFrameLocks noGrp="1"/></p:cNvGraphicFramePr><p:nvPr/></p:nvGraphicFramePr>'
           f'<p:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(sum(col_w))}" cy="{emu(row_h*len(rows))}"/></p:xfrm>'
           f'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/table"><a:tbl>'
           f'<a:tblPr firstRow="1" bandRow="1"/><a:tblGrid>{grid}</a:tblGrid>{"".join(trs)}</a:tbl></a:graphicData></a:graphic></p:graphicFrame>')
    slide.shapes._spTree.append(etree.fromstring(xml))


# ---------------------------------------------------------------- native equations (OMML) + image fallback
MF = ('<a:latin typeface="Cambria Math" panose="02040503050406030204" pitchFamily="18" charset="0"/>'
      '<a:cs typeface="Cambria Math" panose="02040503050406030204" pitchFamily="18" charset="0"/>')


def mr(t, ital=True, sz=14):
    sty = '' if ital else '<m:rPr><m:sty m:val="p"/></m:rPr>'
    return (f'<m:r>{sty}<a:rPr lang="en-US" sz="{sz*100}" b="0" i="{int(ital)}"><a:solidFill><a:srgbClr val="{INK}"/>'
            f'</a:solidFill>{MF}</a:rPr><m:t>{escape(t)}</m:t></m:r>')


def ctrl(sz=14):
    return f'<m:ctrlPr><a:rPr lang="en-US" sz="{sz*100}" i="1">{MF}</a:rPr></m:ctrlPr>'


def msub(base, sub):
    return f'<m:sSub><m:sSubPr>{ctrl()}</m:sSubPr><m:e>{base}</m:e><m:sub>{sub}</m:sub></m:sSub>'


def msubsup(base, sub, sup):
    return (f'<m:sSubSup><m:sSubSupPr>{ctrl()}</m:sSubSupPr><m:e>{base}</m:e><m:sub>{sub}</m:sub>'
            f'<m:sup>{sup}</m:sup></m:sSubSup>')


def mfrac(num, den):
    return f'<m:f><m:fPr>{ctrl()}</m:fPr><m:num>{num}</m:num><m:den>{den}</m:den></m:f>'


def equation(slide, x, y, w, h, omml, tex, key):
    # fallback picture rendered with matplotlib mathtext (shown by viewers without OMML support)
    fig = plt.figure(figsize=(w, h), dpi=300)
    fig.text(0, 0.5, f'${tex}$', fontsize=15, va='center', ha='left', color='#' + INK,
             math_fontfamily='stix')
    png = f'{WORK}eq_{key}.png'
    fig.savefig(png, dpi=300, transparent=True); plt.close(fig)
    pic = slide.shapes.add_picture(png, 0, 0)          # creates the image relationship
    rid = pic._element.blipFill.blip.rEmbed
    pic._element.getparent().remove(pic._element)
    i = _id(slide)
    geom = (f'<a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>')
    xml = (f'<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
           f'xmlns:a14="http://schemas.microsoft.com/office/drawing/2010/main" {NS}>'
           f'<mc:Choice Requires="a14"><p:sp><p:nvSpPr><p:cNvPr id="{i}" name="Equation {i}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>'
           f'<p:spPr>{geom}<a:noFill/></p:spPr><p:txBody><a:bodyPr wrap="none" lIns="0" tIns="0" rIns="0" bIns="0" rtlCol="0" anchor="ctr">'
           f'<a:noAutofit/></a:bodyPr><a:lstStyle/><a:p><a:pPr algn="l"/><a14:m>'
           f'<m:oMathPara xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"><m:oMathParaPr><m:jc m:val="left"/></m:oMathParaPr><m:oMath>{omml}</m:oMath></m:oMathPara>'
           f'</a14:m><a:endParaRPr lang="en-US" sz="1400" dirty="0"/></a:p></p:txBody></p:sp></mc:Choice>'
           f'<mc:Fallback><p:sp><p:nvSpPr><p:cNvPr id="{i}" name="Equation {i}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>'
           f'<p:spPr>{geom}<a:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></a:blipFill></p:spPr>'
           f'<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:rPr lang="en-US"><a:noFill/></a:rPr><a:t> </a:t></a:r></a:p></p:txBody></p:sp>'
           f'</mc:Fallback></mc:AlternateContent>')
    slide.shapes._spTree.append(etree.fromstring(xml))


Q, G, A, q, V, al, i_, t_ = '𝑄', '𝐺', '𝐴', '𝑞', '𝑉', '𝛼', '𝑖', '𝑡'
up = lambda s: mr(s, ital=False)
Qsol = msub(mr(Q), up('sol'))
aeff = msub(mr(al), up('eff'))
qsol = msubsup(mr(q), up('sol'), up('‴'))
Gt = mr(G) + up('(') + mr(t_) + up(')')
EQ_QSOL = Qsol + up('=') + aeff + mr(G) + mr(A)
EQ_Q3 = qsol + up('=') + mfrac(aeff + Gt + mr(A), msub(mr(V), up('w')))
EQ_QI = msub(mr(Q), up('sol,') + mr(i_)) + up('=') + qsol + msub(mr(V), mr(i_))
TEX_QSOL = r'Q_{\mathrm{sol}} = \alpha_{\mathrm{eff}}\, G\, A'
TEX_Q3 = r"q^{\prime\prime\prime}_{\mathrm{sol}} = \dfrac{\alpha_{\mathrm{eff}}\, G(t)\, A}{V_{\mathrm{w}}}"
TEX_QI = r"Q_{\mathrm{sol},i} = q^{\prime\prime\prime}_{\mathrm{sol}}\, V_i"


def new_slide(title, layout=L_CONTENT):
    s = prs.slides.add_slide(layout)
    for ph in list(s.placeholders):
        if ph.placeholder_format.idx != 0:
            ph._element.getparent().remove(ph._element)
    s.shapes.title.text_frame.text = title
    return s


def notes(s, text):
    s.notes_slide.notes_text_frame.text = text


def sym(sym_runs, desc):
    """Symbol line in the style of the Shah slide."""
    return para(sym_runs + [run('   ' + desc, 12)], after=300)


# ================================================================ data
rows = list(csv.DictReader(open(os.path.join(REPO, 'verifica', 'radiazione_solare', 'results_summary.csv'))))
REFS = {
    25: 'T. Auer, TRNSYS-Type 144: Assessment of an indoor or outdoor swimming pool, TRANSSOLAR Energietechnik GmbH (1996)',
    26: 'EnergyPlus Engineering Reference, version 26.2, Plant Loop Pond-To-Water Heat Exchanger',
    27: 'M.R. Hipsey et al., Geosci. Model Dev. 12 (2019) 473–523',
    28: 'H. Wu, R. Tang, Z. Li, H. Zhong, Energy Convers. Manage. 50 (2009) 1828–1833',
}
ref = lambda *ks: ';  '.join(f'[{k}] {REFS[k]}' for k in ks)

# ================================================================ 1. divider
s = prs.slides.add_slide(L_DIVIDER)
s.placeholders[0].text_frame.text = 'Solar Radiation in the Pool'
s.placeholders[1].text_frame.text = 'Shortwave heat input: candidate models, preliminary sensitivity study and proposed model'
notes(s, 'Second part of the update: the shortwave solar term, first next step of the evaporation study. '
         'Source: HEATREM_Studio_Radiazione_Solare_rev2.docx (25/11/2026) and verifica/radiazione_solare/ (commit 935fca4).')

# ================================================================ 2. problem and candidate models
s = new_slide('Shortwave Radiation: Candidate Models')
label(s, 0.75, 1.32, 5.7, 'CURRENT POOL MODEL')
textbox(s, 0.75, 1.68, 5.7, 0.70, [para([run('The pool surface balance includes evaporation (Shah), convection and longwave '
                                            'exchange. The shortwave solar input is not yet modelled.', 12)])])
label(s, 0.75, 2.45, 5.7, 'TREATMENT IN THE LITERATURE')
Y, N_ = '✓', '–'
table(s, 0.75, 2.81, [1.62, 1.02, 1.02, 1.02, 1.02], [
    ['', 'TRNSYS 144 [25]', 'EnergyPlus [26]', 'GLM 3.0 [27]', 'Wu et al. [28]'],
    ['Surface reflection', Y, Y, Y, Y],
    ['Attenuation with depth', N_, Y, Y, Y],
    ['Spectral bands', N_, N_, 'option', Y],
    ['Floor reflection', N_, N_, 'option', Y],
    ['Water temperature', '1 node', '1 node', 'layers', 'none'],
], row_h=0.32, sz=10.5, aligns=['l', 'ctr', 'ctr', 'ctr', 'ctr'])
textbox(s, 0.75, 4.98, 5.7, 0.45, [para([run('TRNSYS: one factor, the water emissivity 0.9. GLM single band: 55 % absorbed in the '
                                            'top layer, 45 % attenuated with depth.', 10, i=True, color=GREY)], after=0)])


label(s, 6.95, 1.32, 5.6, 'SAME TOTAL POWER, FIVE DISTRIBUTIONS')
equation(s, 6.95, 1.72, 1.9, 0.34, EQ_QSOL, TEX_QSOL, 'qsol')
textbox(s, 6.95, 2.16, 5.6, 0.62, [
    para([run('G', 11.5, i=True), run('  global horizontal irradiance [W/m²];  ', 11.5),
          run('A', 11.5, i=True), run('  free-surface area, 8 m²', 11.5)], after=200),
    para([run('α', 11.5, i=True), run('eff', 11.5, base='sub'),
          run('  effective absorbed fraction [–], assumed 0.85', 11.5)], after=0)])
s.shapes.add_picture(WORK + 'fig_solar_distributions.png', Inches(6.95), Inches(2.90), Inches(5.6), Inches(2.75))
caption(s, 6.95, 5.72, 5.6, 0.55, 'Six layers: four 12.5 mm layers below the coil, the coil band and the top layer. '
        'M2: by liquid volume; M3: 50 % M1 + 50 % M2; M4: limit case.')
footnote(s, ref(25, 26, 27, 28))
notes(s, 'TRNSYS Type 144 manual (Auer 1996), Sect. 1.5, Eq. 13: outdoor uncovered pool, Q_Sol = eps_w x A_total x '
         'E_Glob,H, with eps_w = 0.9 the water emissivity (Sect. 1.3, Kirchhoff); no separate reflection coefficient. '
         'EnergyPlus 26.2 Eng. Ref., Plant Loop Pond-To-Water HX: reflectance from refraction angle, Beer law with '
         'extinction coefficient over the pond depth, lumped single node. GLM 3.0 (Hipsey et al. 2019), Sect. 2.3.1, '
         'p. 479: albedo Eq. 13a-d; single band Eq. 14: 45 % (PAR) Beer-Lambert with Kw, 55 % absorbed in the surface '
         'layer; multi-band option Eq. 15 (Cengel and Ozisik 1984): Fresnel transmission and bottom reflection with '
         'sediment reflectivity; Lagrangian layers 0.5-1.5 m. Wu et al. 2009 (abstract): multiple reflection and '
         'selective absorption; absorptance depends on floor reflectivity, spectrum and depth; validated on a 3 x 3 x '
         '0.24 m concrete pond; 6 bands agree with 20; computes absorptance only. alpha_eff = 0.85 is an assumption. '
         'Figure: work/figs.py, layer thicknesses from solar_sensitivity.py.')

# ================================================================ 3. sensitivity
s = new_slide('Sensitivity to Solar Heat Deposition')
s.shapes.add_picture(WORK + 'fig_solar_sensitivity.png', Inches(0.75), Inches(1.32), Inches(5.9), Inches(4.55))
textbox(s, 0.75, 5.95, 5.9, 0.40, [para([run('Change with respect to M0 (no sun, ', 10.5, i=True, color=GREY), run('m', 10.5, i=True, color=GREY), run('ev,M0', 10.5, i=True, color=GREY, base='sub'), run(' = 306.8 kg) after 8 h; ', 10.5, i=True, color=GREY), run('α', 10.5, i=True, color=GREY), run('eff', 10.5, i=True, color=GREY, base='sub'), run(' = 0.85, constant ', 10.5, i=True, color=GREY), run('G', 10.5, i=True, color=GREY), run('.', 10.5, i=True, color=GREY)])])
label(s, 6.95, 1.32, 5.6, 'SETUP (REDUCED MODEL)')
textbox(s, 6.95, 1.62, 5.6, 0.95, [
    para([run('Six-layer pool with the coil power ', 12), run('Q', 12, i=True), run('p', 12, base='sub'),
          run('(', 12), run('t', 12, i=True), run(') imposed from the 50 kW, 12 m HEATREM case; air and surroundings at 20 °C, ', 12),
          run('φ', 12, i=True), run(' = 0.50, ', 12), run('u', 12, i=True), run(' = 0; evaporation with Shah. ', 12),
          run('G', 12, i=True), run(' constant for 8 h, not measured weather.', 12)])])
callout(s, 6.95, 2.55, 5.6, 1.00, '+7.9 %',
        [run('extra evaporated mass with M2 at ', 12), run('G', 12, i=True),
         run(' = 400 W/m² (+24.3 kg in 8 h): the sun is not negligible.', 12)])
callout(s, 6.95, 3.65, 5.6, 1.00, '0.35–1.28 %',
        [run('evaporated-mass difference M1–M2 (level 0.19–0.79 mm); the bottom temperature differs by 2.2–8.7 °C.', 12)])
callout(s, 6.95, 4.75, 5.6, 1.24, '3.5 % vs 0.7 %',
        [run('evaporated-mass change at ', 12), run('G', 12, i=True), run(' = 400 W/m² for ', 12),
         run('α', 12, i=True), run('eff', 12, base='sub'), run(' from 0.60 to 1.00 vs M1–M2: evaporation is about '
         'five times more sensitive to ', 12), run('α', 12, i=True), run('eff', 12, base='sub'),
         run(' than to the distribution model.', 12)])
notes(s, 'All numbers from results_summary.csv (solar_sensitivity.py, commit 935fca4), checked with work/figs.py. '
         'M2 vs M0 at 400 W/m2: 331.11 - 306.80 = 24.31 kg (7.92 %). M1-M2: 1.12/2.24/4.54 kg = 0.35/0.68/1.28 % of M2; '
         'level 0.19/0.39/0.79 mm; T bottom 2.15/4.31/8.66 C; T surface 0.03-0.10 C. alpha 0.60-1.00 (M2, 400 W/m2): '
         '323.92-335.44 kg, range 11.51 kg = 3.5 % of M2 (331.11 kg) vs M1-M2 2.24 kg = 0.68 %; ratio 5.1. M4 at 400-800 W/m2 mixes the whole pool (limit case). '
         'Evaporation: SR-q at u = 0, identical to Shah (correlations.py). Doc rev2 sec. 5-6. '
         'Top panel: (m_ev - m_ev,M0)/m_ev,M0 with m_ev,M0 = 306.80 kg (no sun, 8 h).')

# ================================================================ 4. proposed model
s = new_slide('Proposed Model, Limits and Next Steps')
label(s, 0.75, 1.32, 5.9, 'PROPOSED SOURCE: UNIFORM IN THE LIQUID (M2)')
equation(s, 0.75, 1.74, 2.6, 0.62, EQ_Q3, TEX_Q3, 'q3')
equation(s, 0.75, 2.50, 2.2, 0.34, EQ_QI, TEX_QI, 'qi')
textbox(s, 0.75, 3.02, 5.9, 1.45, [
    sym([run('q', 12, i=True), run('‴', 12, i=True), run('sol', 12, base='sub')], 'volumetric solar source [W/m³]'),
    sym([run('G', 12, i=True), run('(', 12), run('t', 12, i=True), run(')', 12)],
        'global horizontal irradiance from weather data [W/m²]'),
    sym([run('V', 12, i=True), run('w', 12, base='sub')], 'liquid volume, coil excluded [m³]'),
    para([run('V', 12, i=True), run('i', 12, i=True, base='sub'), run('   liquid volume of layer ', 12), run('i', 12, i=True), run(' [m³]', 12)], after=300)])
callout(s, 0.75, 4.45, 5.9, 1.05, 'Example',
        [run('H', 12, i=True), run(' = 0.30 m, coil ', 12), run('L', 12, i=True), run(' = 12 m: ', 12),
         run('V', 12, i=True), run('w', 12, base='sub'), run(' ≈ 2.37 m³. At ', 12), run('G', 12, i=True),
         run(' = 400 W/m²: ', 12), run('q', 12, i=True), run('‴', 12, i=True), run('sol', 12, base='sub'),
         run(' ≈ 1150 W/m³ (2.72 kW in total).', 12)], head_sz=12)
textbox(s, 0.75, 5.70, 5.9, 0.50, [para([run('Two inputs only, ', 12), run('G', 12, i=True), run(' and ', 12),
                                         run('α', 12, i=True), run('eff', 12, base='sub'),
                                         run('; no new state variable or optical property.', 12)])])

label(s, 6.95, 1.32, 5.6, 'LIMITS')
textbox(s, 6.95, 1.68, 5.6, 2.10, [
    para([run('α', 12, i=True), run('eff', 12, base='sub'),
          run(' = 0.85 is assumed, not measured; it lumps optical losses and shading.', 12)], after=500),
    para([run('The freeboard of the provisional geometry may shade the water surface.', 12)], after=500),
    para([run('The bottom temperature is not reliable.', 12)], after=500),
    para([run('Reduced model: coil power imposed, no circuit coupling, one 50 kW case, no wind.', 12)], after=0)])
label(s, 6.95, 3.35, 5.6, 'NEXT STEPS')
steps = ['Implement M2 in the coupled solver.',
         'Impose hourly G from weather data; check the global energy balance.',
         'Estimate α_eff and the actual shading of the rooftop pool.']
for k, txt in enumerate(steps):
    y = 3.75 + k * 0.66
    oval(s, 6.95, y + 0.02, k + 1)
    if 'α_eff' in txt:
        rr = [run('Estimate ', 12), run('α', 12, i=True), run('eff', 12, base='sub'),
              run(' and the actual shading of the rooftop pool.', 12)]
    elif 'hourly G' in txt:
        rr = [run('Impose hourly ', 12), run('G', 12, i=True), run(' from weather data; check the global energy balance.', 12)]
    else:
        rr = [run(txt, 12)]
    textbox(s, 7.52, y + 0.02, 5.0, 0.40, [para(rr, after=0)], anchor='ctr')
notes(s, 'Doc rev2 sec. 7-8. Vw = 8 x 0.30 - pi/4 x 0.0603^2 x 12 = 2.3657 m3; q = 0.85 x 400 x 8 / 2.3657 = 1149.8 W/m3; '
         'Qsol = 2.72 kW. M2 is a candidate: M0/M1 kept for comparison. Multiband optics, direct/diffuse split and ray '
         'tracing postponed. No change to the HEATREM solver so far.')

# ================================================================ 5. backup: reduced model and check
s = new_slide('Backup – Solar Study: Reduced Model and Check')
label(s, 0.75, 1.32, 5.7, 'REDUCED MODEL')
table(s, 0.75, 1.68, [2.55, 3.15], [
    ['Parameter', 'Value'],
    ['Free-surface area', '8 m² (4 × 2 m)'],
    ['Initial water depth', '0.30 m'],
    ['Coil', 'length 12 m, outer diameter 60.3 mm, 50 mm above floor'],
    ['Layers', '4 × 12.5 mm, coil band, top layer'],
    [[('Coil power ', False, None), ('Q', True, None), ('p', False, 'sub'), ('(', False, None), ('t', True, None), (')', False, None)], 'imposed from the 50 kW HEATREM run'],
    ['Air, surroundings, initial water', '20 °C'],
    [[('Relative humidity ', False, None), ('φ', True, None), (', wind ', False, None), ('u', True, None)], '0.50, 0 m/s'],
    ['Pressure', '101 325 Pa'],
    ['Duration, time step', '8 h, 2 s (check with 1 s)'],
], row_h=0.32, sz=10.5, aligns=['l', 'l'])
textbox(s, 0.75, 5.20, 5.7, 1.0, [para([run('Evaporation: Shah in quiet air with a small correction factor interpolated from the reference run. '
                                            'Convection interpolated from the same run; longwave emissivity 0.96. '
                                            'Thermally inverted layers are mixed.', 11.5)])])
label(s, 6.82, 1.32, 5.72, 'CHECK WITHOUT SUN (M0), AFTER 8 H')
table(s, 6.82, 1.68, [1.85, 1.29, 1.29, 1.29], [
    ['Quantity', 'Full solver', 'Reduced', 'Difference'],
    ['Mean temperature [°C]', '75.364', '75.303', '−0.061'],
    ['Surface temperature [°C]', '78.289', '78.253', '−0.035'],
    ['Bottom temperature [°C]', '60.163', '59.975', '−0.188'],
    ['Evaporated mass [kg]', '307.446', '306.804', '−0.642'],
    ['Water level [cm]', '26.775', '26.784', '+0.009'],
], row_h=0.30, sz=10.5)
caption(s, 6.82, 3.55, 5.72, 0.55, 'Consistency check of the surrogate, not an independent validation: '
        'convection and the evaporation factor come from the same reference run.')
rect(s, 6.82, 4.25, 5.72, 1.80)
textbox(s, 7.0, 4.37, 5.36, 1.6, [
    para([run('Reproducibility', 12, b=True, color=ORANGE)], after=300),
    para([run('python verifica/radiazione_solare/solar_sensitivity.py (commit 935fca4): 19 cases in 3.5 s, '
              'identical to results_summary.csv.', 11.5)], after=300),
    para([run('Input baseline_L12.csv from transient_L12m.csv (commit e1bcf2c); numerical results, not measurements.', 11.5)], after=300),
    para([run('Halving the time step changes the evaporated mass by less than 0.015 kg.', 11.5)], after=0)])
notes(s, 'Doc rev2 sec. 4 and sec. 9; README verifica/radiazione_solare. Rerun on 25/11/2026: max difference 0 with the '
         'committed results_summary.csv. Time-step check: max 0.014 kg (M1/M2, 400 W/m2).')

# ================================================================ 6. backup: all results
s = new_slide('Backup – Solar Study: Results after 8 Hours')
name = {'uniform': 'M2 uniform', 'surface': 'M1 surface', 'half': 'M3 hybrid', 'bottom': 'M4 bottom'}
order = []
order.append(('0', '0.85', 'uniform', '2'))
for g in ('200', '400', '800'):
    for m in ('surface', 'uniform', 'half', 'bottom'):
        order.append((g, '0.85', m, '2'))
for a in ('0.6', '1.0'):
    for m in ('surface', 'uniform'):
        order.append(('400', a, m, '2'))
for m in ('surface', 'uniform'):
    order.append(('400', '0.85', m, '1'))
look = {(str(int(float(r['G_W_m2']))), f"{float(r['alpha']):.2f}", r['mode'], str(int(float(r['dt_s'])))): r for r in rows}
body = [['G [W/m²]', [('α', False, None), ('eff', False, 'sub')], 'Distribution', 'Δt [s]', 'T mean [°C]',
         'T surface [°C]', 'T bottom [°C]', 'Evaporated [kg]', 'Level [cm]']]
for g, a, m, dt in order:
    r = look[(g, f'{float(a):.2f}', m, dt)]
    body.append([g, f'{float(a):.2f}', 'M0 no sun' if g == '0' else name[m], dt,
                 f"{float(r['T_mean_C']):.2f}", f"{float(r['T_surface_C']):.2f}", f"{float(r['T_bottom_C']):.2f}",
                 f"{float(r['evaporated_kg']):.2f}", f"{float(r['level_cm']):.3f}"])
table(s, 0.75, 1.32, [1.05, 0.85, 1.55, 0.85, 1.35, 1.45, 1.45, 1.6, 1.25], body, row_h=0.232, sz=10,
      aligns=['ctr', 'ctr', 'l'] + ['ctr'] * 6)
caption(s, 0.75, 6.05, 11.8, 0.30, 'Reduced-model results, not measurements. T bottom: lowest layer; Δt: time step (the 1 s rows check it).')
notes(s, 'results_summary.csv, 19 cases, rounded. Same values as table in doc rev2 sec. 5-6 and README.')

# ================================================================ 7. backup: references
s = new_slide('Backup – References (Solar Radiation)')
textbox(s, 0.75, 1.32, 11.8, 2.0, [para([run(f'[{k}] {v}', 11)], after=500) for k, v in REFS.items()])
textbox(s, 0.75, 2.75, 11.8, 0.4, [para([run('Numbering continues from the evaporation deck ([1]–[24]).', 10.5, i=True, color=GREY)])])

# ================================================================ drop the original slides
sldIdLst = prs.slides._sldIdLst
for sid in list(sldIdLst)[:n_orig]:
    prs.part.drop_rel(sid.rId)
    sldIdLst.remove(sid)
prs.save(OUT)
print('saved', OUT, len(prs.slides), 'slides')
