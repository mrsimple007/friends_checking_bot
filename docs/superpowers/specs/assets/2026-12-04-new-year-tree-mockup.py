"""Professional-style shared tree mockup (1080x1350) for the visual companion."""
import random
import sys

W, H = 1080, 1350
CX = 540
APEX, BASE = 330, 1050
TOP = ("Ali", 15)
FRIENDS = [("Dilnoza", 13), ("Jamshid", 11), ("You", 9), ("Sardor", 7), ("Aziza", 4), ("Timur", 2)]
BALL_COLORS = [("#ff6b6b", "#b71c1c"), ("#6ec6ff", "#0d47a1"), ("#ffe082", "#e6a100"),
               ("#ce93d8", "#6a1b9a"), ("#80cbc4", "#00695c"), ("#ffab91", "#bf360c")]
FONT = "'Nunito','Trebuchet MS','Segoe UI',sans-serif"


def half_w(y):
    return max(0.0, (y - APEX) / (BASE - APEX) * 385)


def level_y(lv):
    return 1035 - (lv - 1) * (1035 - 420) / 13


def defs(uid):
    return f'''<defs>
  <radialGradient id="sky{uid}" cx="50%" cy="35%" r="80%">
    <stop offset="0" stop-color="#2a4380"/><stop offset="0.6" stop-color="#14254f"/><stop offset="1" stop-color="#070f26"/>
  </radialGradient>
  <linearGradient id="leaf{uid}" x1="0" x2="1">
    <stop offset="0" stop-color="#4caf6a"/><stop offset="0.5" stop-color="#2f8a4c"/><stop offset="1" stop-color="#1b5e34"/>
  </linearGradient>
  <linearGradient id="gold{uid}" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#fff3b0"/><stop offset="0.5" stop-color="#ffc83d"/><stop offset="1" stop-color="#d48a00"/>
  </linearGradient>
  <linearGradient id="card{uid}" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#fffaf0"/><stop offset="1" stop-color="#fbeedb"/>
  </linearGradient>
  <radialGradient id="snow{uid}" cx="50%" cy="40%" r="60%">
    <stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#c9d6ee"/>
  </radialGradient>
  <filter id="glow{uid}" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="6"/></filter>
  <filter id="soft{uid}" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="2.5"/></filter>
  <filter id="shadow{uid}" x="-20%" y="-20%" width="140%" height="160%"><feDropShadow dx="0" dy="8" stdDeviation="10" flood-color="#000" flood-opacity="0.35"/></filter>
</defs>'''


def background(uid):
    rnd = random.Random(11)
    s = [f'<rect width="{W}" height="{H}" fill="url(#sky{uid})"/>']
    for _ in range(90):
        x, y = rnd.randint(0, W), rnd.randint(0, 1000)
        s.append(f'<circle cx="{x}" cy="{y}" r="{rnd.choice([1.2, 1.6, 2.2])}" fill="#fff" opacity="{rnd.uniform(0.3, 0.9):.2f}"/>')
    # moon
    s.append(f'<mask id="moon{uid}"><rect width="{W}" height="{H}" fill="#fff"/><circle cx="932" cy="232" r="52" fill="#000"/></mask>')
    s.append(f'<circle cx="905" cy="250" r="58" fill="#f6e7b8" mask="url(#moon{uid})"/>')
    # snowflakes (soft)
    for _ in range(26):
        x, y = rnd.randint(0, W), rnd.randint(150, 1080)
        r = rnd.choice([4, 6, 8])
        s.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#fff" opacity="0.85" filter="url(#soft{uid})"/>')
    # snow ground
    s.append(f'<ellipse cx="{CX}" cy="1090" rx="470" ry="70" fill="url(#snow{uid})"/>')
    s.append(f'<ellipse cx="{CX}" cy="1075" rx="300" ry="28" fill="#000" opacity="0.18" filter="url(#soft{uid})"/>')
    return "".join(s)


def tier_path(top_y, bot_y, top_w, bot_w):
    n = max(4, int(2 * bot_w / 62))
    step = 2 * bot_w / n
    d = [f"M{CX - top_w},{top_y}", f"L{CX - bot_w},{bot_y}"]
    x = CX - bot_w
    for _ in range(n):
        d.append(f"Q{x + step / 2},{bot_y + 30} {x + step},{bot_y}")
        x += step
    d.append(f"L{CX + top_w},{top_y} Z")
    return " ".join(d)


def tree(uid):
    tiers = [(330, 460, 0, 120), (400, 580, 28, 175), (500, 700, 60, 230),
             (610, 820, 90, 285), (720, 940, 120, 335), (830, 1050, 150, 385)]
    s = [f'<rect x="{CX - 32}" y="1030" width="64" height="55" rx="6" fill="#6d4027"/>']
    rnd = random.Random(5)
    bulb_cols = ["#ffd54f", "#ff8a80", "#82b1ff", "#b9f6ca"]
    for (ty, by, tw, bw) in reversed(tiers):
        s.append(f'<path d="{tier_path(ty, by, tw, bw)}" fill="url(#leaf{uid})" stroke="#174d2b" stroke-width="3" stroke-linejoin="round"/>')
        # inner shading on the scallops
        s.append(f'<path d="{tier_path(by - 34, by, half_w(by - 34) * 0.98, bw)}" fill="#000" opacity="0.10"/>')
    # garlands with glowing bulbs
    for gy in (450, 560, 670, 780, 890, 1000):
        w0, w1 = half_w(gy - 30) * 0.92, half_w(gy + 10) * 0.92
        x0, y0, x2, y2 = CX - w0, gy - 30, CX + w1, gy + 10
        x1, y1 = CX, gy + 45
        s.append(f'<path d="M{x0},{y0} Q{x1},{y1} {x2},{y2}" stroke="#2b2b2b" stroke-width="2.5" fill="none" opacity="0.7"/>')
        n = int((x2 - x0) / 42)
        for i in range(1, n):
            t = i / n
            bx = (1 - t) ** 2 * x0 + 2 * (1 - t) * t * x1 + t * t * x2
            by_ = (1 - t) ** 2 * y0 + 2 * (1 - t) * t * y1 + t * t * y2
            c = bulb_cols[(i + gy // 10) % 4]
            s.append(f'<circle cx="{bx:.0f}" cy="{by_ + 6:.0f}" r="13" fill="{c}" opacity="0.55" filter="url(#glow{uid})"/>')
            s.append(f'<circle cx="{bx:.0f}" cy="{by_ + 6:.0f}" r="6" fill="{c}"/>')
    # gift boxes
    gifts = [(330, 1040, 90, 70, "#e53935", "#ffd54f"), (720, 1030, 100, 80, "#1e88e5", "#ffffff"),
             (420, 1065, 70, 50, "#8e24aa", "#ffd54f"), (640, 1070, 64, 45, "#ffb300", "#c62828")]
    for (x, y, w, h, c, r) in gifts:
        s.append(f'<g filter="url(#shadow{uid})"><rect x="{x - w / 2}" y="{y}" width="{w}" height="{h}" rx="6" fill="{c}"/>'
                 f'<rect x="{x - 7}" y="{y}" width="14" height="{h}" fill="{r}"/>'
                 f'<rect x="{x - w / 2 - 4}" y="{y - 6}" width="{w + 8}" height="16" rx="4" fill="{c}" stroke="{r}" stroke-width="3"/>'
                 f'<path d="M{x},{y - 6} q-22,-26 -30,-4 q12,8 30,4 q22,-26 30,-4 q-12,8 -30,4" fill="{r}"/></g>')
    return "".join(s)


def star(uid):
    import math
    pts = []
    for i in range(10):
        r = 62 if i % 2 == 0 else 26
        a = -math.pi / 2 + i * math.pi / 5
        pts.append(f"{CX + r * math.cos(a):.1f},{300 + r * math.sin(a):.1f}")
    p = " ".join(pts)
    return (f'<circle cx="{CX}" cy="300" r="80" fill="#ffd54f" opacity="0.45" filter="url(#glow{uid})"/>'
            f'<polygon points="{p}" fill="url(#gold{uid})" stroke="#c98a00" stroke-width="3" stroke-linejoin="round"/>')


def ball(x, y, idx, you, uid, label=None):
    hi, lo = BALL_COLORS[idx % len(BALL_COLORS)]
    gid = f"b{uid}{idx}"
    s = [f'<radialGradient id="{gid}" cx="35%" cy="30%" r="75%"><stop offset="0" stop-color="#fff" stop-opacity="0.9"/>'
         f'<stop offset="0.25" stop-color="{hi}"/><stop offset="1" stop-color="{lo}"/></radialGradient>']
    r = 34 if you else 26
    if you:
        s.append(f'<circle cx="{x}" cy="{y}" r="{r + 16}" fill="#fff7c2" opacity="0.7" filter="url(#glow{uid})"/>')
    s.append(f'<line x1="{x}" y1="{y - r - 22}" x2="{x}" y2="{y - r}" stroke="#e0c070" stroke-width="2"/>')
    s.append(f'<rect x="{x - 9}" y="{y - r - 8}" width="18" height="12" rx="3" fill="url(#gold{uid})"/>')
    s.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="url(#{gid})" stroke="#00000033" stroke-width="2"/>')
    if label:
        s.append(f'<text x="{x}" y="{y + 9}" font-family="{FONT}" font-size="{26 if you else 22}" font-weight="900" fill="#fff" text-anchor="middle">{label}</text>')
    return "".join(s)


def tag(x, y, text, you):
    w = len(text) * 15 + 40
    fill, col = ("#ffd54f", "#3b2400") if you else ("#ffffffee", "#1f2a44")
    return (f'<rect x="{x - w / 2}" y="{y}" width="{w}" height="42" rx="21" fill="{fill}" stroke="#00000022"/>'
            f'<text x="{x}" y="{y + 29}" font-family="{FONT}" font-size="24" font-weight="800" fill="{col}" text-anchor="middle">{text}</text>')


def header(uid):
    return (f'<text x="{CX}" y="105" font-family="{FONT}" font-size="58" font-weight="900" fill="#fff" text-anchor="middle">'
            f'Sevinch\'s New Year tree</text>'
            f'<text x="{CX}" y="160" font-family="{FONT}" font-size="30" font-weight="700" fill="#ffd54f" text-anchor="middle">'
            f'Who knows me best? Can you reach the top?</text>')


def crown_label():
    return tag(CX, 198, "👑 Ali · 15/15", False).replace('#ffffffee', '#fff3c4')


def variant_a(uid="A"):
    s = [f'<svg viewBox="0 0 {W} {H}" width="100%" style="border-radius:14px">', defs(uid), background(uid),
         tree(uid), star(uid), header(uid), crown_label()]
    side = 1
    for i, (name, lv) in enumerate(FRIENDS):
        y = level_y(lv)
        x = CX + side * half_w(y) * 0.55
        you = name == "You"
        s.append(ball(x, y, i, you, uid))
        text = f"{name} · {lv}"
        tw = len(text) * 15 + 40
        r = 34 if you else 26
        s.append(tag(x + side * (r + tw / 2 + 10), y - 21, text, you))
        side = -side
    # bottom card
    s.append(f'<g filter="url(#shadow{uid})"><rect x="60" y="1150" width="960" height="170" rx="36" fill="url(#card{uid})"/></g>')
    s.append(f'<rect x="380" y="1128" width="320" height="52" rx="16" fill="#d64545"/>')
    s.append(f'<text x="{CX}" y="1164" font-family="{FONT}" font-size="26" font-weight="900" fill="#fff" text-anchor="middle" letter-spacing="2">LEVEL 9 / 15</text>')
    s.append(f'<text x="{CX}" y="1235" font-family="{FONT}" font-size="34" font-weight="900" fill="#2b1a0e" text-anchor="middle">'
             f'<tspan fill="#d64545">Jamshid</tspan> is 2 levels above you!</text>')
    s.append(f'<text x="{CX}" y="1285" font-family="{FONT}" font-size="24" font-weight="700" fill="#8a6d52" text-anchor="middle">'
             f'+5 more climbers · @friend_checking_bot</text>')
    s.append('</svg>')
    return "".join(s)


def variant_b(uid="B"):
    s = [f'<svg viewBox="0 0 {W} {H}" width="100%" style="border-radius:14px">', defs(uid), background(uid),
         tree(uid), star(uid), header(uid), crown_label()]
    side = 1
    rows = []
    for i, (name, lv) in enumerate(FRIENDS):
        y = level_y(lv)
        x = CX + side * half_w(y) * 0.55
        you = name == "You"
        s.append(ball(x, y, i, you, uid, label=name[0]))
        rows.append((i, name, lv, you))
        side = -side
    # scoreboard card
    s.append(f'<g filter="url(#shadow{uid})"><rect x="60" y="1120" width="960" height="210" rx="36" fill="url(#card{uid})"/></g>')
    s.append(f'<text x="{CX}" y="1168" font-family="{FONT}" font-size="28" font-weight="900" fill="#d64545" text-anchor="middle" letter-spacing="2">CLIMBERS</text>')
    allrows = [(-1, "Ali", 15, False)] + rows
    for k, (i, name, lv, you) in enumerate(allrows):
        col, row = k % 4, k // 4
        x = 130 + col * 228
        y = 1215 + row * 58
        hi = "#ffd54f" if i < 0 else BALL_COLORS[i % 6][0]
        if you:
            s.append(f'<rect x="{x - 40}" y="{y - 30}" width="200" height="48" rx="24" fill="#ffe9a8"/>')
        s.append(f'<circle cx="{x - 12}" cy="{y - 6}" r="16" fill="{hi}"/>')
        s.append(f'<text x="{x - 12}" y="{y + 1}" font-family="{FONT}" font-size="18" font-weight="900" fill="#fff" text-anchor="middle">{"⭐" if i < 0 else name[0]}</text>')
        s.append(f'<text x="{x + 12}" y="{y + 3}" font-family="{FONT}" font-size="25" font-weight="800" fill="#2b1a0e">{name}</text>')
        s.append(f'<text x="{x + 160}" y="{y + 3}" font-family="{FONT}" font-size="25" font-weight="900" fill="#d64545" text-anchor="end">{lv}</text>')
    s.append(f'<text x="{CX}" y="1322" font-family="{FONT}" font-size="20" font-weight="700" fill="#8a6d52" text-anchor="middle" dy="-8">+5 more · @friend_checking_bot</text>')
    s.append('</svg>')
    return "".join(s)


html = f'''<h2>Shared tree: professional style</h2>
<p class="subtitle">Final size 1080×1350 (Telegram photo). Same art in both, different way of showing names. Example: Ali on the star, "You" on level 9.</p>
<div class="cards">
  <div class="card" data-choice="tags" onclick="toggleSelect(this)">
    <div class="card-image">{variant_a()}</div>
    <div class="card-body"><h3>A · Names on the tree</h3><p>Each climber is a glass ornament with a name tag at their height. Bottom card speaks to the viewer: their level + who is just above them.</p></div>
  </div>
  <div class="card" data-choice="board" onclick="toggleSelect(this)">
    <div class="card-image">{variant_b()}</div>
    <div class="card-body"><h3>B · Initials on tree + scoreboard</h3><p>Cleaner tree (ornaments show initials), full names and levels in a scoreboard card at the bottom. Scales better when there are many climbers.</p></div>
  </div>
</div>
'''

with open(sys.argv[1], "w") as f:
    f.write(html)
