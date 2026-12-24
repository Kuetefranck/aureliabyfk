"""Builds the translated brochures (brochures/<slug>-<language>.pdf) from the texts in tools/projects.py.

Run from the repository root:  python3 tools/brochures.py [language ...]
Needs Node with Playwright and ImageMagick. The English brochures are the original designs and are not built here.
"""
import html, json, pathlib, subprocess, sys, tempfile
from urllib.parse import quote
from projects import A, LANGS, P, T

ROOT = pathlib.Path('.').resolve()
E = html.escape
USD, EUR, DAY = 3.6725, 3.92, '2026-12-24'
PLANS = {  # caption: type, bedrooms, area
    'address-residences-al-maryah': [('A', 1, '98 m²'), ('A1', 2, '169 m²'), ('A', 3, '230 m²'), ('A1', 4, '273 m²')],
    'address-villas-tierra': [('', 4, '677 m²'), ('', 5, '878 m²'), ('', 6, '1,197 m²')],
}
FONT = {'ar': ('Amiri', 'Noto Naskh Arabic'), 'hi': ('Noto Serif Devanagari', 'Noto Sans Devanagari'), 'zh': ('Noto Serif SC', 'Noto Sans SC'), 'ja': ('Noto Serif JP', 'Noto Sans JP')}
CSS = '''@page{size:1280px 720px;margin:0}*{box-sizing:border-box;min-width:0}body{margin:0;font:17px/1.55 Manrope,BODY,sans-serif;color:#0D1B17;-webkit-print-color-adjust:exact;font-variant-ligatures:FLIG}
section{position:relative;width:1280px;height:720px;overflow:hidden;break-after:page;background:#F6F1E7}section:last-child{break-after:auto}
h1,h2,.s{font-family:"Cormorant Garamond",HEAD,serif;font-weight:400;font-variant-numeric:lining-nums;margin:0}h1{font-size:92px;line-height:1.05}h2{font-size:46px;line-height:LH;margin-bottom:22px;text-wrap:balance}
img{display:block;object-fit:cover}.d{background:#0D1B17;color:#F6F1E7}.pad{padding:52px 72px}p{margin:0 0 14px}
.full{position:absolute;inset:0;width:100%;height:100%}.sh{position:absolute;inset:0;background:linear-gradient(0deg,#0D1B17f0,#0D1B1799 35%,#0D1B1700 70%)}
ul{list-style:none;margin:0;padding:0}li{padding:9px 0;border-top:1px solid #C8A96A88;break-inside:avoid}
dl{display:grid;grid-template-columns:1fr 1fr;gap:0 28px;margin:22px 0 0}dl div{border-top:1px solid #C8A96A88;padding:10px 0}dt{font-size:14px;color:#4d5a55}dd{margin:0;font-weight:700}
table{width:100%;border-collapse:collapse;margin-bottom:22px}th{font-size:14px;font-weight:400;color:#cfc8b8;text-align:start;padding:0 0 10px;padding-inline-end:20px;vertical-align:bottom}td{border-top:1px solid #C8A96A88;padding:11px 0;padding-inline-end:20px;font-size:18px;font-weight:700;vertical-align:top}td small{display:block;font-size:14px;font-weight:400;color:#cfc8b8}td:first-child{font:500 27px/1.2 "Cormorant Garamond",HEAD,serif;font-variant-numeric:lining-nums;color:#E4CB94}
.n{font-size:14px;color:#4d5a55;margin:0 0 8px;max-width:110ch}.d .n{color:#cfc8b8}'''


def brochure(p, i, tmp):
    lang, slug = LANGS[i], p['slug']
    t = lambda k: E(T[k][i])
    pic = lambda n: f'file://{tmp}/{slug}-{n}.jpg'
    head, body = FONT.get(lang, ('Georgia', 'system-ui'))
    css = CSS.replace('HEAD', f'"{head}"').replace('BODY', f'"{body}"').replace('LH', '1.12' if lang not in FONT else '1.35').replace('padding:9px 0;border-top','padding:9px 0;border-top' if lang not in FONT else 'padding:6px 0;border-top').replace('FLIG', 'normal' if lang in ('ar', 'hi') else 'none')
    fam = ''.join(f'&family={f.replace(" ", "+")}:wght@400;700' for f in FONT.get(lang, ()))

    def cell(v):
        if isinstance(v, int):
            r = lambda x: f'{round(x / 10_000) * 10_000 if x > 1e6 else round(x / 1000) * 1000:,}'
            return f'<bdi>AED {v:,}</bdi><small><bdi>≈ USD {r(v / USD)}</bdi></small><small><bdi>≈ EUR {r(v / EUR)}</bdi></small>'
        a, _, b = v.partition('|')
        return f'<bdi>{E(a)}</bdi>' + (f'<small><bdi>{E(b)}</bdi></small>' if b else '')

    note = E(p['note'][i]) if p['note'] else t('req')
    facts = ''.join(f'<div><dt>{t(k)}</dt><dd><bdi>{E(v)}</bdi></dd></div>' for k, v in [('loc', p['place'])] + p['facts'])
    s = [f'<section class=d><img class=full src="{pic("hero")}"><div class=sh></div><div style="position:absolute;inset-inline:72px;bottom:56px"><p style="color:#E4CB94;font-weight:700;margin:0"><bdi>{E(p["place"])}</bdi></p><h1><bdi>{E(p["name"])}</bdi></h1><p class=s style="font-size:32px;line-height:1.3;margin:10px 0 0">{E(p["h"][i])}</p></div></section>',
         f'<section style="display:grid;grid-template-columns:520px 1fr"><img src="{pic(1)}" style="width:520px;height:720px"><div class=pad style="padding-inline:60px;align-self:center"><h2>{E(p["h"][i])}</h2><p>{E(p["p"][i])}</p><dl>{facts}</dl>' + ('' if p['table'] else f'<p class=n style="margin-top:18px">{note}</p>') + '</div></section>']
    if p['table']:
        rate = f'<p class=n>{t("fx")} · <bdi>1 USD = {USD} AED</bdi> · <bdi>1 EUR = {EUR} AED</bdi> · <bdi>{DAY}</bdi></p>' if p['table'] == 'prices' else ''
        pay = f'<p class=n>{t("pay")}</p>' if slug == 'address-villas-tierra' else ''
        s.append(f'<section class="d pad"><h2>{t(p["table"])}</h2><table><tr>' + ''.join(f'<th>{t(c)}</th>' for c in p['cols']) + '</tr>' + ''.join('<tr>' + ''.join(f'<td>{cell(v)}</td>' for v in r) + '</tr>' for r in p['rows']) + f'</table><p class=n>{note}</p>{pay}{rate}</section>')
    s.append(f'<section class=pad style="padding-block:40px"><h2 style="margin-bottom:16px">{t("pics")}</h2><div style="display:grid;grid-template-columns:1fr 1fr;gap:14px">' + ''.join(f'<img src="{pic(n)}" style="width:100%;height:270px">' for n in (2, 3, 4, 5)) + '</div></section>')
    plans = PLANS.get(slug)
    if plans:
        fig = ''.join(f'<div><img src="file://{ROOT}/img/projects/plans/{slug}-{n}.jpg" style="width:100%;height:{370 if len(plans) == 4 else 230}px;object-fit:contain;background:#fff"><p style="margin:12px 0 0">{t("beds")}: <b>{b}</b>' + (f'<br>{t("type")}: <b><bdi>{ty}</bdi></b>' if ty else '') + f'<br><b><bdi>{a}</bdi></b></p></div>' for n, (ty, b, a) in enumerate(plans, 1))
        s.append(f'<section class=pad><h2>{t("plans")}</h2><div style="display:grid;grid-template-columns:repeat({len(plans)},1fr);gap:20px">{fig}</div><p class=n style="margin-top:20px">{t("plann")}</p></section>')
    far = ''
    if p['far']:
        far = f'<div><h2>{t("far" if p["far"][0][0] else "near")}</h2><ul>' + ''.join('<li>' + (f'<b style="display:inline-block;min-width:92px;color:#7A5C22"><bdi>{m}</bdi> {t("min")}</b>' if m else '') + f'<bdi>{E(w)}</bdi>' + (f' · {t("walk")}' if k else '') + '</li>' for m, w, *k in p['far']) + '</ul></div>'
    s.append(f'<section class=pad style="display:grid;grid-template-columns:{"1fr 1fr" if far else "1fr"};gap:64px;align-content:center"><div><h2>{t("am")}</h2><ul' + ('' if far else ' style="columns:2;column-gap:64px"') + '>' + ''.join(f'<li>{E(A[a][i])}</li>' for a in p['amen']) + f'</ul></div>{far}</section>')
    wa = 'https://wa.me/971585776984?text=' + quote(f'Hello Franck, I would like to know more about {p["name"]}, {p["place"]}.')
    legal = t('legal') + (' ' + E(T['lic'][i].replace('{b}', p['lic'])) if p['lic'] else '')
    s.append(f'<section class="d pad" style="display:grid;grid-template-columns:1fr 400px;gap:72px;align-items:center"><div><h2>{t("meet")}</h2><p>{t("meetp")}</p><p style="margin-top:28px"><a href="{E(wa)}" style="background:#C8A96A;color:#0D1B17;font-weight:700;padding:14px 28px;text-decoration:none;display:inline-block">{t("ask")}</a></p><p style="font-size:12px;color:#cfc8b8;margin-top:80px">{legal}</p></div><div style="background:#F6F1E7;color:#0D1B17;border-top:3px solid #C8A96A;text-align:center;padding:28px"><img src="file://{ROOT}/img/franck-face.jpg" style="width:120px;height:120px;border-radius:50%;border:3px solid #C8A96A;margin:0 auto 12px"><div class=s style="font-size:36px;line-height:1.1">Franck Kuete</div><div style="color:#7A5C22;font-size:15px">{t("role")}<br><bdi>RERA BRN 78215</bdi></div><img src="file://{ROOT}/img/qr-chat.svg" style="width:200px;height:200px;margin:6px auto 0"><div style="font-size:14px">{t("scan")}</div><div class=s style="font-size:32px"><bdi>+971 58 577 6984</bdi></div><a href="https://aureliabyfk.com/" style="color:inherit">aureliabyfk.com</a></div></section>')
    return f'<!DOCTYPE html><html lang="{lang}" dir="{"rtl" if lang == "ar" else "ltr"}"><meta charset=utf-8><title>{E(p["name"])}, {E(p["place"])} — Franck Kuete</title><link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@400;500&family=Manrope:wght@400;700{fam}&display=block" rel=stylesheet><style>{css}</style>' + ''.join(s)


PRINT = '''const {chromium}=require('playwright');(async()=>{const jobs=JSON.parse(require('fs').readFileSync(process.argv[1]));const b=await chromium.launch();
await Promise.all([0,1,2,3].map(async()=>{const p=await b.newPage({viewport:{width:1280,height:720}});let j;while(j=jobs.shift()){await p.goto('file://'+j[0],{waitUntil:'load'});await p.evaluate(()=>document.fonts.ready);
const over=await p.evaluate(()=>[...document.querySelectorAll('section')].flatMap((s,i)=>s.scrollHeight>721||s.scrollWidth>1281||[...s.querySelectorAll('h1,h2,p,table,ul,dl')].some(e=>{const r=e.getBoundingClientRect(),q=s.getBoundingClientRect();return r.bottom>q.bottom-14||r.top<q.top+14||r.right>q.right-20||r.left<q.left+20})?[i+1]:[]));
if(over.length)console.log('TOO FULL',j[1],over.join());await p.pdf({path:j[1],preferCSSPageSize:true,printBackground:true})}}));await b.close()})()'''

if __name__ == '__main__':
    want = sys.argv[1:] or LANGS[1:]
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(f"cd {ROOT}/img/projects && ls *-hero.jpg | xargs -P4 -I@ convert @ -resize '1280x>' -quality 68 {tmp}/@ && ls *-[1-5].jpg | xargs -P4 -I@ convert @ -resize '960x>' -quality 68 {tmp}/@", shell=True, check=True)
        jobs = []
        for p in P:
            for l in want:
                f = pathlib.Path(tmp) / f'{p["slug"]}-{l}.html'
                f.write_text(brochure(p, LANGS.index(l), tmp), encoding='utf-8')
                jobs.append([str(f), str(ROOT / 'brochures' / f'{p["slug"]}-{l}.pdf')])
        (pathlib.Path(tmp) / 'jobs.json').write_text(json.dumps(jobs))
        subprocess.run(['node', '-e', PRINT, f'{tmp}/jobs.json'], check=True)
    print(len(jobs), 'brochures')
