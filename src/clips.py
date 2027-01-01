"""Potong halaman koran menjadi kliping (img/clip/). Pakai: python3 src/clips.py <slug> <gambar> x0 y0 x1 y1 [skala]"""
import sys
from pathlib import Path
from PIL import Image
OUT = Path(__file__).parent.parent / 'img/clip'


def clip(slug, src, box=None, scale=1):
    a = Image.open(src).convert('RGB')
    a = a.crop(box) if box else a
    if scale != 1:
        a = a.resize((round(a.width * scale), round(a.height * scale)), Image.LANCZOS)
    a.save(OUT / f'{slug}.webp', quality=82, method=6)
    w, h = a.size
    a.resize((560, round(560 * h / w)), Image.LANCZOS).save(OUT / f'{slug}-kecil.webp', quality=80, method=6)
    t = a.crop((0, 0, w, min(h, round(w * 4 / 3))))  # bagian atas: judul dan foto
    t.resize((240, round(240 * t.height / w)), Image.LANCZOS).save(OUT / f'{slug}-ikon.webp', quality=82, method=6)
    return w, h


if __name__ == '__main__':
    s, f, *n = sys.argv[1:]
    print(clip(s, f, tuple(map(int, n[:4])) or None, float(n[4]) if len(n) > 4 else 1))
