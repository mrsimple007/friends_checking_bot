"""
Promo pictures for release_broadcast.py (run once per text change; outputs are committed).

    python3 tools/build_release_promo.py --chrome "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

Writes assets/release_promo/{uz,ru,en}.jpg (1080x1350). Sky, tree and gift art come from build_tree_assets.py.
"""
import argparse
import html
import os
import subprocess
import tempfile

from PIL import Image

from build_tree_assets import H, W, background, defs, star, tree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = os.path.join(ROOT, "assets", "new_year_tree", "fonts", "Nunito-Variable.ttf")

TEXTS = {
    "uz": {"title": ["Bu maktublar", "1-yanvarda ochiladi"], "to": "Kimga:", "you": "Sizga", "from": "Kimdan:",
           "month": "YANVAR", "items": ["Archa tagiga\nsovg'alar", "Sevgilim, oila,\nhamkasb testlari", "Har kuni\nmarafon"]},
    "ru": {"title": ["Эти письма", "откроются 1 января"], "to": "Кому:", "you": "Тебе", "from": "От кого:",
           "month": "ЯНВАРЯ", "items": ["Подарки\nпод ёлку", "Тесты: любовь,\nсемья, работа", "Марафон\nкаждый день"]},
    "en": {"title": ["These letters open", "on January 1"], "to": "To:", "you": "You", "from": "From:",
           "month": "JANUARY", "items": ["Gifts under\nthe tree", "Tests for love,\nfamily and work", "A marathon\nevery day"]},
}

# 64x64 line icons, one stroke weight
ICONS = [
    '<rect x="9" y="28" width="46" height="28" rx="4"/><rect x="5" y="18" width="54" height="11" rx="3"/>'
    '<path d="M32 18v38M32 18c-5-13-19-13-17-4 1 4 9 4 17 4zM32 18c5-13 19-13 17-4-1 4-9 4-17 4z"/>',
    '<path d="M32 55C13 42 6 32 6 22 6 13 13 8 20 8c5 0 10 3 12 8 2-5 7-8 12-8 7 0 14 5 14 14 0 10-7 20-26 33z"/>',
    '<path d="M18 8h28v16c0 9-6 15-14 15s-14-6-14-15zM18 13H7c0 10 4 15 12 16M46 13h11c0 10-4 15-12 16M32 39v10M20 56h24M24 49h16v7H24z"/>',
]


def envelope(t):
    """Front of an airmail envelope, 720x430, origin at its top-left corner."""
    mini_tree = ('<path d="M52 22l20 28H62l17 24H66l19 27H19l19-27H25l17-24H32z" fill="#2f8a4c"/>'
                 '<rect x="46" y="101" width="12" height="12" fill="#6d4027"/>'
                 '<path d="M52 8l4 9 10 1-7 7 2 10-9-5-9 5 2-10-7-7 10-1z" fill="#ffc83d"/>')
    waves = "".join(f'<path d="M0 {y}q14-11 28 0t28 0 28 0 28 0" />' for y in (0, 15, 30, 45))
    return f'''
  <defs><pattern id="air" width="96" height="96" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
    <rect width="96" height="96" fill="#fffaf0"/><rect width="26" height="96" fill="#d64545"/><rect x="48" width="26" height="96" fill="#2f5fb3"/></pattern>
  <linearGradient id="paper" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fffdf7"/><stop offset="1" stop-color="#f6e8d0"/></linearGradient></defs>
  <g filter="url(#shadowG)"><rect width="720" height="430" rx="18" fill="#fffaf0"/></g>
  <rect width="720" height="430" rx="18" fill="url(#air)"/>
  <rect x="20" y="20" width="680" height="390" rx="8" fill="url(#paper)"/>
  <g transform="translate(560 42)"><rect width="112" height="136" rx="3" fill="#fff" stroke="#d9c7a6" stroke-width="3" stroke-dasharray="7 5"/>
    <rect x="9" y="9" width="94" height="118" fill="#dfe9fb"/><g transform="translate(4 6)">{mini_tree}</g></g>
  <g fill="none" stroke="#8c3b3b" stroke-width="4" opacity=".85" transform="rotate(-9 470 120)">
    <circle cx="470" cy="118" r="66"/><circle cx="470" cy="118" r="54" stroke-width="2"/>
    <g transform="translate(330 96)" stroke-width="3.5">{waves.replace("t28 0 28 0 28 0", "t28 0")}</g></g>
  <g transform="rotate(-9 470 120)" fill="#8c3b3b" text-anchor="middle">
    <text x="470" y="126" font-size="62" font-weight="900">1</text>
    <text x="470" y="148" font-size="17" font-weight="900">{t["month"]}</text></g>
  <g font-size="34" font-weight="700" fill="#8a7357">
    <text x="62" y="262">{t["to"]}</text><text x="62" y="350">{t["from"]}</text></g>
  <g stroke="#d9c7a6" stroke-width="3"><path d="M222 278H650M222 366H650"/></g>
  <text x="232" y="264" font-size="54" font-weight="900" fill="#2b1b0e">{t["you"]}</text>
  <text x="232" y="354" font-size="64" font-weight="900" fill="#c93a3a" letter-spacing="6">???</text>'''


def picture(t):
    # The moon moves down to clear the headline; the tree's own gift boxes would stick out under the envelope.
    sky = background("G").replace('cx="932" cy="232"', 'cx="952" cy="382"').replace('cx="905" cy="250"', 'cx="925" cy="400"')
    bare_tree = tree("G").split('<g filter="url(#shadowG)">')[0]
    title = "".join(f'<text x="540" y="{112 + i * 88}">{html.escape(line, quote=False)}</text>'
                    for i, line in enumerate(t["title"]))
    items = ""
    for i, (icon, label) in enumerate(zip(ICONS, t["items"])):
        x = 210 + i * 330
        a, b = label.split("\n")
        items += (f'<g transform="translate({x - 32} 1106)" fill="none" stroke="#c93a3a" stroke-width="5" '
                  f'stroke-linejoin="round" stroke-linecap="round">{icon}</g>'
                  f'<g text-anchor="middle" font-size="30" font-weight="800" fill="#2b1b0e">'
                  f'<text x="{x}" y="1216">{a}</text><text x="{x}" y="1252">{b}</text></g>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Nunito">
{defs("G")}{sky}
<g transform="translate(64 66) scale(.88)">{bare_tree}{star("G")}</g>
<g text-anchor="middle" font-size="84" font-weight="900" fill="#fff">{title}</g>
<g transform="translate(176 612) rotate(-4 360 215)">{envelope(t)}</g>
<g filter="url(#shadowG)"><rect x="40" y="1076" width="1000" height="206" rx="34" fill="url(#cardG)"/></g>
{items}
<text x="540" y="1327" text-anchor="middle" font-size="30" font-weight="800" fill="#ffd54f">@friend_checking_bot</text>
</svg>'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chrome", required=True)
    ap.add_argument("--out", default=os.path.join(ROOT, "assets", "release_promo"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    for lang, t in TEXTS.items():
        with tempfile.TemporaryDirectory() as tmp:
            page, shot = os.path.join(tmp, "p.html"), os.path.join(tmp, "p.png")
            with open(page, "w", encoding="utf-8") as f:
                f.write('<meta charset="utf-8"><style>@font-face{font-family:Nunito;font-weight:200 1000;'
                        f'src:url("file://{FONT.replace("#", "%23")}")}}body{{margin:0}}</style>' + picture(t))
            subprocess.run([a.chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
                            "--virtual-time-budget=3000", f"--window-size={W},{H}", f"--screenshot={shot}", "file://" + page],
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            Image.open(shot).convert("RGB").crop((0, 0, W, H)).save(os.path.join(a.out, f"{lang}.jpg"), quality=93)
    print("written to", a.out)


if __name__ == "__main__":
    main()
