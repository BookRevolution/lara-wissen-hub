#!/usr/bin/env python3
"""Baut einen Lara-Guide aus guides/<slug>/ und trägt ihn in den Hub ein.

Eingaben in guides/<slug>/:
  guide.json    Metadaten (Titel, Keyword, Navigation, Hub-Karte, ...)
  content.html  Inhaltsabschnitte (Hero bis Quellen) im Template-Stil
  hero-src.*    Hero-Foto (beliebiges Format, wird zu hero.webp / og.jpg / Hub-Thumb)
  sec-src.*     optional: Abschnittsbild (wird zu sec.webp)

Ausgabe: guides/<slug>/dist/  (deploybarer Ordner)  +  aktualisierter Hub in hub/
Aufruf:  python3 build.py <slug> [--hub PFAD]
"""
import json, re, sys, shutil, html, glob, os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parent
TPL = ROOT / "_template"
FONTS = TPL / "fonts"


def font(name, size, wght):
    f = ImageFont.truetype(str(FONTS / name), size)
    try:
        f.set_variation_by_axes([v for v in _axes(f, wght)])
    except Exception:
        pass
    return f


def _axes(f, wght):
    out = []
    for ax in f.get_variation_axes():
        tag = ax.get("name", b"")
        tag = tag.decode() if isinstance(tag, bytes) else str(tag)
        if "eight" in tag:
            out.append(wght)
        elif "ptical" in tag:
            out.append(min(max(72, ax["minimum"]), ax["maximum"]))
        else:
            out.append(ax["default"])
    return out


def cover(img, w, h, focus_y=0.5):
    r = max(w / img.width, h / img.height)
    img = img.resize((round(img.width * r), round(img.height * r)), Image.LANCZOS)
    x = (img.width - w) // 2
    y = int((img.height - h) * focus_y)
    return img.crop((x, y, x + w, y + h))


def make_og(hero, g, out):
    W, H = 1200, 630
    base = cover(hero.convert("RGB"), W, H)
    # dunkler Verlauf von links, wie bei den bestehenden Guides
    shade = Image.new("L", (W, 1))
    for x in range(W):
        shade.putpixel((x, 0), int(235 - 150 * min(1, x / (W * 0.85))))
    shade = shade.resize((W, H))
    navy = Image.new("RGB", (W, H), (13, 19, 30))
    img = Image.composite(navy, base, shade)
    d = ImageDraw.Draw(img)
    gold, gold_soft, muted = (212, 175, 55), (230, 200, 107), (200, 207, 220)
    d.text((70, 82), "DR. LARA VADLAU · LONGEVITY MEDICINE", font=font("Inter.ttf", 20, 700), fill=gold)
    t1, t2 = g["og_title"]
    ft = font("Fraunces-Italic.ttf", 64, 400)
    d.text((70, 166), t1, font=ft, fill=(255, 255, 255))
    d.text((70, 250), t2, font=ft, fill=gold_soft)
    d.rectangle((70, 372, 240, 377), fill=gold)
    fs = font("Inter.ttf", 23, 600)
    for i, line in enumerate(g["og_sub"]):
        d.text((70, 404 + i * 32), line, font=fs, fill=muted)
    av = Image.open(TPL / "lara-avatar.jpg").convert("RGB")
    av = cover(av, 104, 104, 0.25)
    m = Image.new("L", (104, 104), 0)
    ImageDraw.Draw(m).ellipse((0, 0, 103, 103), fill=255)
    d.ellipse((72, 492, 186, 606), fill=gold)
    img.paste(av, (77, 497), m)
    img.save(out, "JPEG", quality=86, optimize=True)


def label_tables(page):
    """Setzt data-label aus den Spaltenköpfen auf jede Zelle, damit Tabellen am Handy als Karten lesbar sind."""
    def one(m):
        tbl = m.group(0)
        heads = [re.sub(r"<[^>]+>", "", h).strip() for h in re.findall(r"<th[^>]*>(.*?)</th>", tbl, re.S)]
        if not heads:
            return tbl
        def row(r):
            i = [0]
            def cell(c):
                lab = heads[i[0]] if i[0] < len(heads) else ""
                i[0] += 1
                attrs = c.group(1) or ""
                if "data-label" in attrs or not lab:
                    return c.group(0)
                return f'<td{attrs} data-label="{html.escape(lab, quote=True)}">'
            return re.sub(r"<td([^>]*)>", cell, r.group(0))
        return re.sub(r"<tr[^>]*>.*?</tr>", row, tbl, flags=re.S)
    return re.sub(r'<table class="tbl">.*?</table>', one, page, flags=re.S)


def card_index(hub_html):
    """slug -> (Stichwort, Kurzbeschreibung) aus den Hub-Karten."""
    out = {}
    for m in re.finditer(r'href="https://lara-([a-z0-9-]+)\.vercel\.app">(?:(?!</a>).)*?<span class="kw">(.*?)</span><h2>(.*?)</h2>', hub_html, re.S):
        out[m.group(1)] = (m.group(2), m.group(3))
    return out


def build(slug, hub_dir):
    src = ROOT / "guides" / slug
    g = json.loads((src / "guide.json").read_text())
    dist = src / "dist"
    if dist.exists():
        shutil.rmtree(dist)
    dist.mkdir()
    hub_html = (hub_dir / "index.html").read_text()
    cards = card_index(hub_html)

    more = []
    for s in g["more"]:
        if s not in cards:
            print(f"  Hinweis: Guide '{s}' nicht im Hub gefunden, übersprungen")
            continue
        kw, desc = cards[s]
        more.append(f'      <a href="https://lara-{s}.vercel.app"><span class="t">{kw}</span><span class="d">{desc}</span><span class="go">Ansehen &rarr;</span></a>')
    nav = "\n".join(f'      <a href="{h}">{t}</a>' for h, t in g["nav"])

    page = (TPL / "template.html").read_text()
    for k, v in {
        "TITLE": html.escape(g["title"], quote=True), "SUBTITLE": html.escape(g["subtitle"], quote=True),
        "DESCRIPTION": html.escape(g["description"], quote=True), "SLUG": slug,
        "KEYWORD": g["keyword"], "NAV": nav, "MORE": "\n".join(more),
        "DISCLAIMER": g["disclaimer"], "CTA_TITLE": g["cta_title"], "CTA_TEXT": g["cta_text"],
        "CONTENT": (src / "content.html").read_text().strip(),
    }.items():
        page = page.replace("{{" + k + "}}", v)
    page = label_tables(page)
    left = re.findall(r"\{\{[A-Z_]+\}\}", page)
    assert not left, f"offene Platzhalter: {left}"
    (dist / "index.html").write_text(page)
    for f in ("lara-avatar.jpg", "lara-portrait.jpg", "vercel.json"):
        shutil.copy(TPL / f, dist / f)

    fetch_images(src, g)
    hero_src = sorted(glob.glob(str(src / "hero-src.*")))
    if hero_src:
        hero = Image.open(hero_src[0]).convert("RGB")
        cover(hero, 1600, 893).save(dist / "hero.webp", "WEBP", quality=82)
        make_og(hero, g, dist / "og.jpg")
        cover(hero, 640, 360).save(hub_dir / f"thumb-{slug}.webp", "WEBP", quality=80)
    for name in g.get("images", {}):
        extra = sorted(glob.glob(str(src / f"{name}-src.*")))
        if extra:
            im = Image.open(extra[0]).convert("RGB")
            im.thumbnail((900, 900), Image.LANCZOS)
            im.save(dist / f"{name}.webp", "WEBP", quality=85)
    sec_src = sorted(glob.glob(str(src / "sec-src.*")))
    if sec_src:
        cover(Image.open(sec_src[0]).convert("RGB"), 1600, 686).save(dist / "sec.webp", "WEBP", quality=80)

    update_hub(hub_dir, slug, g, hub_html)
    print(f"  fertig: {dist}")


def fetch_images(src, g):
    """Lädt hero_url / sec_url aus guide.json, falls noch keine lokale Datei da ist."""
    import urllib.request
    pairs = [("hero_url", "hero-src"), ("sec_url", "sec-src")]
    for n, url in g.get("images", {}).items():
        g[f"_img_{n}"] = url
        pairs.append((f"_img_{n}", f"{n}-src"))
    for key, name in pairs:
        if g.get(key) and not glob.glob(str(src / f"{name}.*")):
            try:
                urllib.request.urlretrieve(g[key], src / f"{name}.png")
                print(f"  Bild geladen: {name}")
            except Exception as e:
                print(f"  Bild {name} nicht ladbar ({e}), Seite wird ohne gebaut")


def update_hub(hub_dir, slug, g, hub_html):
    h = g["hub"]
    if f"https://lara-{slug}.vercel.app" in hub_html:
        print("  Hub: Karte existiert schon, nichts geändert")
        return
    card = (f'      <a class="card reveal" href="https://lara-{slug}.vercel.app">\n'
            f'        <div class="thumb"><img src="thumb-{slug}.webp" alt="{html.escape(h["h2"], quote=True)}" loading="lazy"></div>\n'
            f'        <div class="body"><span class="kw">{h["kw"]}</span><h2>{h["h2"]}</h2><p>{h["p"]}</p><span class="go">Guide öffnen &rarr;</span></div>\n'
            f'      </a>\n')
    hub_html = hub_html.replace('<div class="grid">\n', '<div class="grid">\n' + card, 1)
    m = re.search(r"(\d+) Guides · laufend erweitert", hub_html)
    if m:
        hub_html = hub_html.replace(m.group(0), f"{int(m.group(1)) + 1} Guides · laufend erweitert")
    hub_html = re.sub(r'(<meta name="description" content="Alle Guides von Dr\. Lara Vadlau an einem Ort: )',
                      r"\g<1>" + h["name"] + ", ", hub_html, count=1)
    (hub_dir / "index.html").write_text(hub_html)
    print("  Hub: Karte ergänzt, Zähler erhöht")


if __name__ == "__main__":
    args = sys.argv[1:]
    hub = ROOT / "hub"
    if "--hub" in args:
        i = args.index("--hub"); hub = Path(args[i + 1]); del args[i:i + 2]
    for s in args:
        build(s, hub)
