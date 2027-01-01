#!/usr/bin/env python3
"""Membangun situs dari src/site.html. Edit src/site.html, lalu jalankan: python3 src/build.py

Hasil: index.html, en/index.html, satu halaman per tulisan per bahasa, style.css, sitemap.xml, robots.txt.
"""
import datetime, hashlib, html, json, re, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = 'https://agungwsn.github.io'
S = (ROOT / 'src/site.html').read_text()
# Tanggal terbit per tulisan. Bila hanya bulan atau tahun yang diketahui, tulis sebatas itu.
DATES = {'tarif-trump': '2025-04', 'think-globally': '2024', 'risiko-iklim': '2026-09-08', 'dana-pensiun': '2026-05-22', 'pension-for-all': '2026',
 'asuransi-huru-hara': '2025-10-24', 'reasuransi-brics': '2025-07-28', 'peta-jalan-penjaminan': '2024-10-14',
 'ekosistem-penjaminan': '2024-06-29', 'asuransi-wajib': '2023-04-04', 'mandatory-insurance': '2023-04-03',
 'literasi-unit-link': '2023-02-24', 'causindy-perceptions': '2017', 'sby-growth': '2014-09-11', 'pasca-mdgs': '2014', 'anggota-dpr': '2013-12', 'anggaran-magelang': '2005-03-02',
 'decentralising-education': '2015-02-23', 'evidence-policy': '2015-03-18', 'imf-governance': '2016-10-30', 'r2p-sovereignty': '2016-05-27', 'ngo-corruption': '2016-05-05', 'aid-worker-pay-gap': '2016-04-22', 'capacity-building': '2016-04-07', 'plain-packaging': '2015-10-31', 'kampung-pulo': '2015-09-08', 'death-penalty-campaign': '2015-09-01', 'refugees-norway': '2015-06-07', 'climate-policy': '2015-06-03', 'mdgs-post-2015': '2015-06-01', 'does-aid-work': '2015-03-30', 'principals-dilemma': '2015-03-25', 'science-politics-policy': '2015-04-23', 'rct-gold-standard': '2015-04-04', 'tesis-unsw': '2016-11', 'tesis-ui': '2012'}
HOME = {'id': ('Agung Wasono | Kebijakan Publik, Sektor Keuangan, dan Kerja Sama Internasional',
               'Situs pribadi Agung Wasono, Senior Deputy Director di OJK: profil, karier, opini, buku, dan tesis tentang kebijakan publik, asuransi, dana pensiun, dan pembangunan.'),
        'en': ('Agung Wasono | Public Policy, Financial Sector and International Cooperation',
               'Personal website of Agung Wasono, Senior Deputy Director at Indonesia’s OJK: profile, career, opinion, books and theses on public policy, insurance, pensions and development.')}
BASE = {'id': '/', 'en': '/en/'}
ABOUT = 'tentang-saya'
ABOUT_URL = {'id': '/tentang-saya/', 'en': '/en/about-me/'}
ABOUT_META = {'id': ('Tentang Saya | Agung Wasono', 'Profil Agung Wasono, Senior Deputy Director di OJK: bidang pekerjaan, perjalanan karier, pendidikan, dan organisasi.'),
              'en': ('About Me | Agung Wasono', 'Profile of Agung Wasono, Senior Deputy Director at Indonesia’s OJK: areas of work, career path, education and organisations.')}
# Halaman tersendiri di menu. Buku-bukunya hanya berbahasa Indonesia, tetapi halamannya dwibahasa.
SERI = 'seri-demokrasi-elektoral'
SERI_URL = {'id': '/seri-demokrasi-elektoral/', 'en': '/en/electoral-democracy-series/'}
SERI_META = {'id': ('Seri Demokrasi Elektoral | Agung Wasono', 'Enam belas buku Kemitraan tentang sistem pemilu, manajemen pemilu, dan penegakan hukum pemilu di Indonesia. Tersedia dalam bahasa Indonesia, lengkap dengan tautan unduh.'),
             'en': ('Electoral Democracy Series | Agung Wasono', 'Sixteen Kemitraan books on Indonesia’s electoral system, election management and election law enforcement, with download links. Books in Indonesian only.')}

MEDIA_URL = {'id': '/di-media/', 'en': '/en/in-the-media/'}
MEDIA_META = {'id': ('Di Media | Agung Wasono', 'Komentar ahli Agung Wasono di media massa tentang pemilu, tata kelola, ekonomi, dan layanan publik, beserta kutipan langsungnya.'),
              'en': ('In the Media | Agung Wasono', 'Agung Wasono’s expert commentary in the press on elections, governance, the economy and public services, with direct quotes.')}


def pick(t, lang):
    """Sisakan satu bahasa: buang elemen kelas bahasa lain, lepas penanda kelas bahasa ini."""
    drop, keep = ('e', 'i') if lang == 'id' else ('i', 'e')
    def close(m):
        tag, depth = m[1], 1
        for x in re.compile(rf'<(/?){tag}\b[^>]*>').finditer(t, m.end()):
            depth += -1 if x[1] else 1
            if not depth:
                return x
        raise ValueError(m[0])
    while m := re.search(rf'<(\w+)(?=[^>]* class="{drop}")[^>]*>', t):
        t = t[:m.start()] + t[close(m).end():]
    while m := re.search(rf'<(\w+)(?=[^>]* class="{keep}")[^>]*>', t):
        c, inner = close(m), None
        inner = t[m.end():c.start()]
        t = t[:m.start()] + (inner if m[1] == 'span' else m[0].replace(f' class="{keep}"', '') + inner + c[0]) + t[c.end():]
    return t


text = lambda h: html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', h))).strip()
esc = lambda s: html.escape(s, quote=True)
ARTS = {m[1]: m[0] for m in re.finditer(r'<article class="read" id="([^"]+)".*?</article>', S, re.S)}
assert set(ARTS) == set(DATES), set(ARTS) ^ set(DATES)
langs = lambda k: ('en',) if ' class="i" lang="id"' not in ARTS[k] else ('id', 'en')
url = lambda k, l: f'/en/writing/{k}/' if l == 'en' else f'/tulisan/{k}/'

svg_free = re.sub(r'<svg.*?</svg>', '', S, flags=re.S)
css = '\n'.join(re.findall(r'<style>(.*?)</style>', svg_free, re.S)).replace('[data-l=id] .e,[data-l=en] .i{display:none}', '')
css = css.replace('.lang button', '.lang a').replace('[aria-pressed=true]', '[aria-current]')
css += '\n.lang a{display:grid;place-items:center;text-decoration:none}\n'
VER = hashlib.sha256(css.encode()).hexdigest()[:8]  # agar browser tidak memakai gaya lama
# GitHub Pages menyimpan laman 10 menit di browser. Bila versi di server lebih baru, muat ulang sekali.
FRESH = """<script>fetch(location.pathname,{method:'HEAD',cache:'no-store'}).then(r=>{const m=r.headers.get('last-modified');if(!r.ok||!m||Date.parse(m)<=Date.parse(document.lastModified)||sessionStorage.fresh===m)return;sessionStorage.fresh=m;return fetch(location.href,{cache:'reload'}).then(()=>location.reload())}).catch(()=>{})</script>"""
# Ilustrasi bergantian (<figure class="clip sld">): ganti tiap 5 detik, berhenti saat dipilih, disorot, atau pengguna meminta gerak dikurangi
SLIDES = """<script>for(const f of document.querySelectorAll('.sld')){const S=[...f.querySelectorAll('.st>div')],B=[...f.querySelectorAll('.ct button:not(.pp)')],p=f.querySelector('.pp'),[ps,pl]=p.dataset.t.split('|');let n=0,run=!matchMedia('(prefers-reduced-motion:reduce)').matches,hold=false;const show=k=>{n=k;S.forEach((s,i)=>s.classList.toggle('on',i===k));B.forEach((b,i)=>b.setAttribute('aria-pressed',i===k))},set=v=>{run=v;p.textContent=v?ps:pl};set(run);f.classList.add('js');B.forEach((b,i)=>b.onclick=()=>{set(false);show(i)});p.onclick=()=>set(!run);const st=f.querySelector('.st');for(const[e,v]of[["mouseenter",true],["focusin",true],["mouseleave",false],["focusout",false]])st.addEventListener(e,()=>hold=v);setInterval(()=>{if(run&&!hold&&!document.hidden)show((n+1)%S.length)},5000)}</script>"""
header = re.search(r'<header>.*?</header>', S, re.S)[0]
footer = re.search(r'<footer>.*?</footer>', S, re.S)[0]
contact = re.search(r'<section class="band contact" id="kontak">.*?</section>', S, re.S)[0]  # tampil di bawah semua halaman
main = re.search(r'<main id="top">.*?</main>', S, re.S)[0]
main = re.sub(r'<style>.*?</style>\n?', '', main, flags=re.S)
fonts = re.search(r'<link rel="stylesheet" href="https://fonts[^>]*>', S)[0]
person = {'@type': 'Person', '@id': SITE + '/#person', 'name': 'Agung Wasono', 'url': SITE + '/', 'image': SITE + '/agung-wasono.jpg',
          'jobTitle': 'Senior Deputy Director', 'worksFor': {'@type': 'Organization', 'name': 'Otoritas Jasa Keuangan (OJK)', 'url': 'https://ojk.go.id'},
          'alumniOf': [{'@type': 'CollegeOrUniversity', 'name': n} for n in ('UNSW Sydney', 'Universitas Indonesia', 'UIN Sunan Kalijaga Yogyakarta')],
          'knowsAbout': ['Public policy', 'Financial sector policy', 'Insurance', 'Pension funds', 'Credit guarantees', 'International development', 'Governance'],
          'sameAs': ['https://www.linkedin.com/in/agungwasono/', 'https://unsw.academia.edu/AgungWasono', 'https://scholar.google.com/citations?user=1IiZBA0AAAAJ']}


def card(path, lang):
    """Gambar saat tautan dibagikan, dibuat oleh src/cards.py."""
    f = f'/img/og/{lang}-{"home" if path == BASE[lang] else path.strip("/").split("/")[-1]}.jpg'
    if not (ROOT / f[1:]).exists():
        print('Belum ada', f, '- jalankan src/cards.py')
    return f


def page(lang, path, alts, title, desc, body, ld, kind, extra=''):
    links = ''.join(f'<link rel="alternate" hreflang="{l}" href="{SITE}{u}">\n' for l, u in alts.items())
    if len(alts) > 1:
        links += f'<link rel="alternate" hreflang="x-default" href="{SITE}{alts["id"]}">\n'
    head = pick(header, lang)
    home = path == BASE[lang]
    for k, u in ((SERI, SERI_URL), (ABOUT, ABOUT_URL), ('media', MEDIA_URL)):
        head = head.replace(f'href="#{k}"', f'href="{u[lang]}"' + (' aria-current="page"' if path == u[lang] else ''))
    head = head.replace('href="#seri-bagian-', f'href="{SERI_URL[lang]}#seri-bagian-')
    head = head.replace('href="#top"', f'href="{BASE[lang]}"')
    if not home:
        head = re.sub(r'href="#(?!kontak")', f'href="{BASE[lang]}#', head)
        body += '\n' + pick(contact, lang)
    other = lambda l: alts.get(l, BASE[l] + '#tulisan')
    toggle = ''.join(f'<a href="{other(l)}" hreflang="{l}" lang="{l}" aria-label="{n}"{" aria-current=true" if l == lang else ""}>{l.upper()}</a>'
                     for l, n in (('id', 'Bahasa Indonesia'), ('en', 'English')))
    head = re.sub(r'(<div class="lang"[^>]*>).*?</div>', lambda m: m[1] + toggle + '</div>', head, flags=re.S)
    out = f'''<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="author" content="Agung Wasono">
<link rel="canonical" href="{SITE}{path}">
{links}<meta property="og:site_name" content="Agung Wasono">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="{kind}">
<meta property="og:url" content="{SITE}{path}">
<meta property="og:locale" content="{'id_ID' if lang == 'id' else 'en_US'}">
<meta property="og:image" content="{SITE}{card(path, lang)}">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(title)}">
<meta name="twitter:card" content="summary_large_image">
{extra}<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
{fonts}
<link rel="stylesheet" href="/style.css?v={VER}">
{FRESH}
<script type="application/ld+json">{json.dumps({'@context': 'https://schema.org', '@graph': ld}, ensure_ascii=False).replace('</', '<\\/')}</script>
</head>
<body>
{head}
{body}
{pick(footer, lang)}{chr(10) + SLIDES if 'clip sld' in body else ''}
</body>
</html>
'''
    f = ROOT / path.strip('/') / 'index.html'
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(out)
    PAGES.append((path, alts))


def relink(t, lang):
    for k in ARTS:
        t = t.replace(f'href="#{k}"', f'href="{url(k, lang if lang in langs(k) else "en")}"')
    return t


PAGES = []
for d in ('tulisan', 'en', SERI, ABOUT, 'di-media'):
    shutil.rmtree(ROOT / d, ignore_errors=True)
for lang in ('id', 'en'):
    moved = {k: url(k, lang if lang in langs(k) else 'en') for k in ARTS} | {SERI: SERI_URL[lang], ABOUT: ABOUT_URL[lang], 'tentang': ABOUT_URL[lang], 'media': MEDIA_URL[lang]} | {k: f'{ABOUT_URL[lang]}#{k}' for k in ('pekerjaan', 'perjalanan', 'organisasi')}
    redirect = f'<script>{{const u={json.dumps(moved)}[location.hash.slice(1)];if(u)location.replace(u)}}</script>\n'  # tautan lama #slug
    site = {'@type': 'WebSite', '@id': SITE + '/#website', 'url': SITE + '/', 'name': 'Agung Wasono', 'inLanguage': ['id', 'en'], 'publisher': {'@id': SITE + '/#person'}}
    prof = {'@type': 'WebPage', 'url': SITE + BASE[lang], 'inLanguage': lang, 'about': {'@id': SITE + '/#person'}, 'isPartOf': {'@id': SITE + '/#website'}}
    about = re.search(r'<div class="abt"[^>]*>(.*?)\n</div>\n', S, re.S)[1]
    ld = {'@type': 'ProfilePage', 'url': SITE + ABOUT_URL[lang], 'inLanguage': lang, 'mainEntity': {'@id': SITE + '/#person'}, 'isPartOf': {'@id': SITE + '/#website'}}
    page(lang, ABOUT_URL[lang], ABOUT_URL, *ABOUT_META[lang], '<main id="top">' + pick(about, lang) + '\n</main>', [person, ld], 'profile')
    page(lang, BASE[lang], BASE, *HOME[lang], relink(pick(main, lang), lang), [person, site, prof], 'profile', redirect)
seri = re.search(r'<article class="sde".*?</article>', S, re.S)[0]
for lang in ('id', 'en'):
    t, d = SERI_META[lang]
    body = pick(seri, lang).replace(' hidden>', '>', 1)
    books = [{'@type': 'ListItem', 'position': n, 'item': {'@type': 'Book', 'name': text(m[1]), 'inLanguage': 'id', 'publisher': {'@type': 'Organization', 'name': 'Kemitraan'}}}
             for n, m in enumerate(re.finditer(r'<h3[^>]*>(.*?)</h3>', body), 1)]
    ld = {'@type': 'CollectionPage', 'name': t.split(' | ')[0], 'description': d, 'url': SITE + SERI_URL[lang], 'inLanguage': lang, 'isPartOf': {'@id': SITE + '/#website'},
          'mainEntity': {'@type': 'ItemList', 'numberOfItems': len(books), 'itemListElement': books}}
    page(lang, SERI_URL[lang], SERI_URL, t, d, '<main id="top">\n' + body + '\n</main>', [ld], 'website')
media = re.search(r'<article class="mda".*?</article>', S, re.S)[0]
for lang in ('id', 'en'):
    ld = {'@type': 'CollectionPage', 'name': MEDIA_META[lang][0].split(' | ')[0], 'description': MEDIA_META[lang][1], 'url': SITE + MEDIA_URL[lang], 'inLanguage': lang,
          'about': {'@id': SITE + '/#person'}, 'isPartOf': {'@id': SITE + '/#website'}}
    page(lang, MEDIA_URL[lang], MEDIA_URL, *MEDIA_META[lang], '<main id="top">\n' + pick(media, lang).replace(' hidden>', '>', 1) + '\n</main>', [person, ld], 'website')
for k, a in ARTS.items():
    for lang in langs(k):
        body = pick(a, lang).replace(' hidden>', '>', 1)
        body = relink(body, lang).replace('href="#', f'href="{BASE[lang]}#')
        h1 = text(re.search(r'<h1[^>]*>(.*?)</h1>', body, re.S)[1])
        item = next(x for x in re.findall(r'<li[^>]*>.*?</li>', main, re.S) if f'href="#{k}"' in x)
        desc = text(pick(re.search(r'<p>.*?</p>', item, re.S)[0], lang))
        by = re.search(r'class="by">([^<]*)', body)
        authors = [{'@id': SITE + '/#person', '@type': 'Person', 'name': 'Agung Wasono', 'url': SITE + '/'}]
        if by and 'Djonieri' in by[1]:
            authors.insert(0, {'@type': 'Person', 'name': 'Djonieri'})
        ld = {'@type': 'Thesis' if k.startswith('tesis') else 'Article', 'headline': h1, 'description': desc, 'inLanguage': lang, 'author': authors,
              'datePublished': DATES[k], 'image': SITE + card(url(k, lang), lang), 'mainEntityOfPage': SITE + url(k, lang), 'isPartOf': {'@id': SITE + '/#website'}}
        if ld['datePublished'] is None:
            del ld['datePublished']
        crumbs = {'@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': 1, 'name': 'Agung Wasono', 'item': SITE + BASE[lang]},
                                                                {'@type': 'ListItem', 'position': 2, 'name': h1}]}
        page(lang, url(k, lang), {l: url(k, l) for l in langs(k)}, h1 + ' | Agung Wasono', desc, '<main id="top">\n' + body + '\n</main>', [ld, crumbs], 'article')

(ROOT / 'style.css').write_text(css.strip() + '\n')
today = datetime.date.today().isoformat()
rows = ''.join(f'<url><loc>{SITE}{p}</loc><lastmod>{today}</lastmod>' + ''.join(f'<xhtml:link rel="alternate" hreflang="{l}" href="{SITE}{u}"/>' for l, u in al.items()) + '</url>\n'
               for p, al in PAGES)
(ROOT / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + rows + '</urlset>\n')
(ROOT / 'robots.txt').write_text(f'User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n')
print(len(PAGES), 'halaman')
