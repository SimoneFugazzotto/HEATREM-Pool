"""Equations: OMML (native PowerPoint math) + PNG fallback rendered with matplotlib mathtext.
python -I eqs.py <outdir>  -> eq_<id>.png and equations.json {id: {omml, w_in, h_in}}"""
import sys, os, json
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
INK = '282D33'; PT = 13
plt.rcParams.update({'mathtext.fontset': 'stix', 'font.family': 'STIXGeneral'})
# ---------------- OMML builders ----------------
def esc(t): return t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def r(t, it=True, sz=None):
    sz = sz or PT
    sty = '' if it else '<m:rPr><m:sty m:val="p"/></m:rPr>'
    return (f'<m:r>{sty}<a:rPr lang="en-US" sz="{sz*100}" b="0" i="{1 if it else 0}"><a:solidFill><a:srgbClr val="{INK}"/></a:solidFill>'
            f'<a:latin typeface="Cambria Math" panose="02040503050406030204" pitchFamily="18" charset="0"/>'
            f'<a:cs typeface="Cambria Math" panose="02040503050406030204" pitchFamily="18" charset="0"/></a:rPr><m:t>{esc(t)}</m:t></m:r>')
MI = {**{chr(ord('a')+i): chr(0x1D44E+i) for i in range(26)}, **{chr(ord('A')+i): chr(0x1D434+i) for i in range(26)}, 'h': '\u210E',
      'ρ': '\U0001D70C', 'ω': '\U0001D714', 'φ': '\U0001D711'}
def v(t): return r(''.join(MI.get(ch, ch) for ch in t), True)          # italic variable (math italic, as PowerPoint writes it)
def n(t): return r(t, False)         # upright (numbers, operators, words)
def ctrl(): return f'<m:ctrlPr><a:rPr lang="en-US" sz="{PT*100}" i="1"><a:latin typeface="Cambria Math" panose="02040503050406030204" pitchFamily="18" charset="0"/></a:rPr></m:ctrlPr>'
def e(*xs): return ''.join(xs)
def sub(b, s): return f'<m:sSub><m:sSubPr>{ctrl()}</m:sSubPr><m:e>{b}</m:e><m:sub>{s}</m:sub></m:sSub>'
def sup(b, s): return f'<m:sSup><m:sSupPr>{ctrl()}</m:sSupPr><m:e>{b}</m:e><m:sup>{s}</m:sup></m:sSup>'
def subsup(b, s, p): return f'<m:sSubSup><m:sSubSupPr>{ctrl()}</m:sSubSupPr><m:e>{b}</m:e><m:sub>{s}</m:sub><m:sup>{p}</m:sup></m:sSubSup>'
def frac(a, b, lin=False):
    t = '<m:type m:val="lin"/>' if lin else ''
    return f'<m:f><m:fPr>{t}{ctrl()}</m:fPr><m:num>{a}</m:num><m:den>{b}</m:den></m:f>'
def paren(x, b='(', c=')'): return f'<m:d><m:dPr><m:begChr m:val="{esc(b)}"/><m:endChr m:val="{esc(c)}"/>{ctrl()}</m:dPr><m:e>{x}</m:e></m:d>'
def nary(op, lo, hi, body): return (f'<m:nary><m:naryPr><m:chr m:val="{op}"/>{ctrl()}</m:naryPr><m:sub>{lo}</m:sub><m:sup>{hi}</m:sup><m:e>{body}</m:e></m:nary>')
def rad(x): return f'<m:rad><m:radPr><m:degHide m:val="1"/>{ctrl()}</m:radPr><m:deg/><m:e>{x}</m:e></m:rad>'
def func(name, arg): return f'<m:func><m:funcPr>{ctrl()}</m:funcPr><m:fName>{n(name)}</m:fName><m:e>{arg}</m:e></m:func>'
S = lambda b, s: sub(v(b), n(s))           # variable with upright subscript
dp = lambda: e(S('p', 'v,s'), n('−'), S('p', 'v,a'))
EQ = {}
EQ['shah_e'] = (e(v('e'), n('='), func('max', paren(e(S('e', 'nat'), n(','), S('e', 'forced'))))),
                r'$e=\max\left(e_\mathrm{nat},\,e_\mathrm{forced}\right)$')
EQ['shah_nc'] = (e(S('e', 'nat'), n('='), n('35'), S('ρ', 'd,s'), sup(paren(e(S('ρ', 'd,a'), n('−'), S('ρ', 'd,s'))), e(n('1/3'))),
                   paren(e(S('ω', 's'), n('−'), S('ω', 'a')))),
                 r'$e_\mathrm{nat}=35\,\rho_\mathrm{d,s}\left(\rho_\mathrm{d,a}-\rho_\mathrm{d,s}\right)^{1/3}\left(\omega_\mathrm{s}-\omega_\mathrm{a}\right)$')
EQ['shah_fc'] = (e(S('e', 'forced'), n('='), n('5'), n('×'), sup(n('10'), n('−5')), paren(dp()), sup(paren(frac(v('u'), n('0.12'))), n('0.8'))),
                 r'$e_\mathrm{forced}=5\times10^{-5}\left(p_\mathrm{v,s}-p_\mathrm{v,a}\right)\left(\dfrac{u}{0.12}\right)^{0.8}$')
rel = frac(e(S('e', 'pred,i'), n('−'), S('e', 'meas,i')), S('e', 'meas,i'))
EQ['mad'] = (e(n('MAD'), n(' [%]'), n('='), frac(n('100'), v('N')), nary('∑', e(v('i'), n('=1')), v('N'), paren(rel, '|', '|'))),
             r'$\mathrm{MAD}\ [\%]=\dfrac{100}{N}\sum_{i=1}^{N}\left|\dfrac{e_{\mathrm{pred},i}-e_{\mathrm{meas},i}}{e_{\mathrm{meas},i}}\right|$')
EQ['davg'] = (e(S('d', 'avg'), n(' [%]'), n('='), frac(n('100'), v('N')), nary('∑', e(v('i'), n('=1')), v('N'), rel)),
              r'$d_\mathrm{avg}\ [\%]=\dfrac{100}{N}\sum_{i=1}^{N}\dfrac{e_{\mathrm{pred},i}-e_{\mathrm{meas},i}}{e_{\mathrm{meas},i}}$')
EQ['eq8'] = (e(frac(v('u'), S('u', 'ref')), n('='), sup(paren(frac(v('H'), S('H', 'ref'))), n('1/7'))),
             r'$\dfrac{u}{u_\mathrm{ref}}=\left(\dfrac{H}{H_\mathrm{ref}}\right)^{1/7}$')
EQ['as3634'] = (e(v('u'), n('='), n('0.15'), S('u', '10')), r'$u=0.15\,u_{10}$')
EQ['delgado'] = (e(frac(S('u', '1'), S('u', '2')), n('='), sup(paren(frac(S('H', '1'), S('H', '2'))), v('n'))),
                 r'$\dfrac{u_1}{u_2}=\left(\dfrac{H_1}{H_2}\right)^{n}$')
EQ['factor'] = (e(sup(paren(frac(n('0.3'), n('10'))), n('1/7')), n('='), n('0.606')), r'$\left(\dfrac{0.3}{10}\right)^{1/7}=0.606$')
EQ['rohwer'] = (e(v('e'), n('='), paren(e(n('1.375'), n('×'), sup(n('10'), n('−4')), n('+'), n('8.249'), n('×'), sup(n('10'), n('−5')), v('u'))), n('Δ'), v('p')),
                r'$e=\left(1.375\times10^{-4}+8.249\times10^{-5}\,u\right)\Delta p$')
tv = e(n('2.7'), sup(sub(e(n('Δ'), v('T')), n('v')), n('1/3')))
EQ['rh'] = (e(v('e'), n('='), frac(n('36'), S('h', 'fg')), paren(e(tv, n('+'), n('3.1'), v('u'))), n('Δ'), v('p')),
            r'$e=\dfrac{36}{h_\mathrm{fg}}\left(2.7\,\Delta T_\mathrm{v}^{1/3}+3.1\,u\right)\Delta p$')
EQ['adams'] = (e(v('e'), n('='), frac(n('36'), S('h', 'fg')), rad(e(sup(paren(tv), n('2')), n('+'), sup(paren(e(n('3.1'), v('u'))), n('2')))), n('Δ'), v('p')),
               r'$e=\dfrac{36}{h_\mathrm{fg}}\sqrt{\left(2.7\,\Delta T_\mathrm{v}^{1/3}\right)^{2}+\left(3.1\,u\right)^{2}}\;\Delta p$')
EQ['dp'] = (e(n('Δ'), v('p'), n('='), dp()), r'$\Delta p=p_\mathrm{v,s}-p_\mathrm{v,a}$')
EQ['dalton'] = (e(v('e'), n('='), paren(e(v('b'), n('+'), v('c'), sup(v('u'), v('n')))), sup(paren(dp()), v('m'))),
                r'$e=\left(b+c\,u^{n}\right)\left(p_\mathrm{v,s}-p_\mathrm{v,a}\right)^{m}$')
DPI = 300; meta = {}
for k, (om, tex) in EQ.items():
    fig = plt.figure(figsize=(0.01, 0.01)); fig.text(0, 0, tex, fontsize=PT, color='#' + INK)
    p = os.path.join(out, f'eq_{k}.png'); fig.savefig(p, dpi=DPI, bbox_inches='tight', pad_inches=0.03, transparent=True); plt.close(fig)
    from PIL import Image
    w, h = Image.open(p).size
    meta[k] = {'omml': f'<m:oMathPara><m:oMath>{om}</m:oMath></m:oMathPara>',
               'w_in': w/DPI, 'h_in': h/DPI, 'text': tex}
json.dump(meta, open(os.path.join(out, 'equations.json'), 'w'), ensure_ascii=False, indent=1)
print({k: (round(m['w_in'], 2), round(m['h_in'], 2)) for k, m in meta.items()})
