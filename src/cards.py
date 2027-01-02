#!/usr/bin/env python3
"""Membuat gambar berbagi 1200x630 (img/og/*.jpg) dari halaman hasil build. Perlu: pip install playwright, dan Google Chrome.

Urutan: illustrations.py, build.py, lalu cards.py. Jalankan ulang bila judul, ringkasan, atau ilustrasi berubah.
"""
import base64, html, re, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'img/og'
OUT.mkdir(parents=True, exist_ok=True)
css = urllib.request.urlopen('https://fonts.googleapis.com/css2?family=Instrument+Sans:wght@400;600&family=Newsreader:opsz,wght@6..72,600').read().decode()
css = re.sub(r'url\((https:[^)]+)\)', lambda m: 'url(data:font/ttf;base64,' + base64.b64encode(urllib.request.urlopen(m[1]).read()).decode() + ')', css)
STYLE = css + '''*{box-sizing:border-box;margin:0}body{width:1200px;height:630px;display:grid;grid-template-columns:640px 560px;background:#fff;color:#10264a;font-family:"Instrument Sans"}
.t{height:630px;padding:52px 48px 44px 60px;display:flex;flex-direction:column;border-left:14px solid #7f1230}h1{font:600 60px/1.08 Newsreader;letter-spacing:-.015em;text-wrap:balance}
p{font-size:26px;line-height:1.42;color:#14223a;margin-top:24px}.k{font-size:22px;font-weight:600;color:#7f1230;margin-bottom:20px}.f{margin-top:auto;padding-top:20px;font-size:23px;font-weight:600;display:flex;justify-content:space-between}.f span{font-weight:400;color:#2c5684}
.a{height:630px;background:center/cover}.a svg{width:100%;height:100%;display:block}'''
meta = lambda s, n: html.unescape(re.search(rf'<meta (?:name|property)="{n}" content="([^"]*)"', s)[1])
KIND = {'id': ('Tulisan', 'Tesis'), 'en': ('Writing', 'Thesis')}
with sync_playwright() as p:
    g = p.chromium.launch(channel='chrome').new_page(viewport={'width': 1200, 'height': 630})
    for f in [ROOT / 'index.html', ROOT / 'en/index.html', ROOT / 'tentang-saya/index.html', ROOT / 'en/about-me/index.html', ROOT / 'seri-demokrasi-elektoral/index.html', ROOT / 'en/electoral-democracy-series/index.html', ROOT / 'di-media/index.html', ROOT / 'en/in-the-media/index.html', *sorted(ROOT.glob('tulisan/*/index.html')), *sorted(ROOT.glob('en/writing/*/index.html'))]:
        s = f.read_text(); k = f.parent.name; lang = re.search(r'<html lang="(\w+)"', s)[1]
        home = f.parent in (ROOT, ROOT / 'en'); k = 'home' if home else k
        title, desc = meta(s, 'og:title'), meta(s, 'description')
        if home:
            kind, title = {'id': 'Situs pribadi', 'en': 'Personal website'}[lang], 'Agung Wasono'
            desc = html.unescape(re.sub('<[^>]+>', '', re.search(r'<h1>Agung Wasono</h1>\s*<p>(.*?)</p>', s, re.S)[1]))
            art = re.search(r'<svg viewBox="0 0 1440 720".*?</svg>', s, re.S)[0].replace('viewBox="0 0 1440 720"', 'viewBox="700 20 640 720"').replace('xMaxYMax', 'xMidYMid')
            art = f'<div class="a" style="background:#bfe0f4">{art}</div>'
        else:
            kind, title = KIND[lang][k.startswith('tesis')], title.removesuffix(' | Agung Wasono')
            cov = ROOT / f'img/cover/{k}-{lang}.webp'  # sampul buku ditampilkan utuh
            if k in ('tentang-saya', 'about-me'):
                kind = {'id': 'Profil', 'en': 'Profile'}[lang]
                art = f'<div class="a" style="background:#10264a center/contain no-repeat;background-image:url(data:image/jpeg;base64,{base64.b64encode((ROOT / "agung-wasono.jpg").read_bytes()).decode()})"></div>'
            elif k in ('seri-demokrasi-elektoral', 'electoral-democracy-series'):
                kind = {'id': 'Seri buku', 'en': 'Book series'}[lang]
                art = '<div class="a" style="background:#bfe0f4;display:grid;grid-template-columns:auto auto;place-content:center;gap:26px">' + ''.join(f'<img style="height:250px;border-radius:5px;box-shadow:0 8px 22px #10264a66" src="data:image/webp;base64,{base64.b64encode((ROOT / f"img/cover/seri-{n}.webp").read_bytes()).decode()}">' for n in (1, 9, 15, 4)) + '</div>'
            elif k in ('di-media', 'in-the-media'):
                kind = {'id': 'Liputan media', 'en': 'Press coverage'}[lang]
                art = '<div class="a" style="background:#bfe0f4;display:grid;place-content:center;gap:20px">' + ''.join(f'<img style="width:330px;border-radius:10px;box-shadow:0 6px 18px #10264a4d" src="data:image/svg+xml;base64,{base64.b64encode((ROOT / f"img/media-{n}.svg").read_bytes()).decode()}">' for n in ('taksi', 'transparansi-kpu', 'polri-mudik')) + '</div>'
            elif cov.exists():
                art = f'<div class="a" style="background:#bfe0f4;display:grid;place-items:center"><img style="height:540px;border-radius:6px;box-shadow:0 10px 30px #10264a66" src="data:image/webp;base64,{base64.b64encode(cov.read_bytes()).decode()}"></div>'
            else:
                art = f'<div class="a" style="background-image:url(data:image/svg+xml;base64,{base64.b64encode((ROOT / f"img/{k}.svg").read_bytes()).decode()})"></div>'
        esc = html.escape
        g.set_content(f'<html lang="{lang}"><style>{STYLE}</style><body><div class="t"><div class="k">{kind}</div><h1>{esc(title)}</h1><p>{esc(desc)}</p><div class="f">{"" if home else "Agung Wasono"}<span>agungwsn.github.io</span></div></div>{art}')
        g.evaluate('document.fonts.ready')
        # Kecilkan judul, lalu ringkasan, sampai semuanya muat.
        ok = g.evaluate('''()=>{const T=document.querySelector('.t'),h=document.querySelector('h1'),p=document.querySelector('p');let a=60,b=26;
          while(document.querySelector('.f').getBoundingClientRect().bottom>588||h.scrollWidth>h.clientWidth){if(a>34)a-=2;else if(b>20)b-=1;else return false;h.style.fontSize=a+'px';p.style.fontSize=b+'px'}return a+'/'+b}''')
        g.screenshot(path=OUT / f'{lang}-{k}.jpg', type='jpeg', quality=86)
        print(lang, k, ok)
