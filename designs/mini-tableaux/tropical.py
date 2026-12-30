"""Série « Tropical » : six tableaux pop et ensoleillés (projet, sans les étapes). Écrit ensemble-tropical.png."""
import math

from commun import HERE, at, background, band, disc, line, oval, path, photograph

SUN, TOMATO, HOT, BLUSH, CREAM = "#F2A81D", "#D8412B", "#E8658C", "#F6B3B8", "#F7EDDA"
TEAL, LEAF, LIME, NAVY, SKY, PLUM = "#0F5C4D", "#3E8E55", "#8DB94A", "#17376E", "#7CC4C4", "#4A1B3A"


def shadow(inside: str) -> str:
    return f'<g opacity=".28">{inside}</g>'


def palm(x, y, turn, size, colour, vein):
    """Une palme : une nervure et des folioles qui raccourcissent vers la pointe."""
    out = ""
    for i in range(11):
        px, length = 26 + i * 27, 150 * math.sin(math.pi * (i + 2.4) / 14.5)
        for side in (-1, 1):
            out += at(px, 0, side * (58 - i * 2.4), path(f"M0,-9 C{length * .4:.0f},-20 {length * .8:.0f},-13 {length:.0f},0 C{length * .8:.0f},9 {length * .4:.0f},13 0,9z", colour))
    return at(x, y, turn, out + line("M0,0 L330,0", vein, 7), size)


def monstera(x, y, turn, size, dark, light):
    half = "M0,0 C-20,-40 -90,-52 -128,-20 L-70,-34 C-120,-50 -160,-94 -154,-140 L-84,-92 C-140,-130 -160,-190 -136,-226 L-66,-150 C-104,-206 -98,-262 -66,-286 L-34,-196 C-44,-250 -28,-300 0,-330z"
    return at(x, y, turn, path(half, dark) + f'<g transform="scale(-1,1)">{path(half, light)}</g>' + line("M0,40 L0,-300", CREAM, 5), size)


# 1. Le flamant
neck = "M318,560 C214,520 200,440 270,396 C346,348 372,290 330,238 C300,202 246,212 232,250"
flamingo = (background(TEAL) + disc(300, 330, 236, SUN) + band(0, 640, 600, 160, NAVY) + "".join(line(f"M{x},{y} h{w}", SKY, 8) for x, y, w in ((60, 690, 90), (420, 680, 120), (150, 748, 70), (360, 756, 150), (20, 770, 60)))
            + line("M352,610 L352,738 M400,604 L436,664 L372,690", HOT, 11) + path("M280,520 C330,452 470,452 556,540 C500,548 480,560 452,592 C400,640 300,630 280,560z", HOT) + path("M360,522 C420,490 500,510 556,540 C500,548 478,562 448,588 C410,594 370,570 360,522z", "#C23B68")
            + line("M386,536 Q430,560 474,548 M398,560 Q430,576 456,570", BLUSH, 7) + line(neck, HOT, 40) + path("M212,262 C210,214 262,196 290,222 C296,250 262,274 236,276z", HOT) + path("M214,250 C190,252 166,274 168,310 C186,312 206,296 236,276z", CREAM) + path("M168,310 C166,294 172,280 182,270 L204,292 C190,306 180,312 168,310z", PLUM) + disc(252, 240, 9, PLUM) + disc(255, 237, 3, CREAM)
            + palm(-30, 40, 32, .86, LEAF, LIME) + palm(640, 30, 142, .8, LEAF, LIME))

# 2. L'ananas
fruit = "M300,300 C408,300 446,400 440,508 C434,620 380,690 300,690 C220,690 166,620 160,508 C154,400 192,300 300,300z"
crown = "".join(at(300, 318, a, path("M-24,0 C-40,-70 -22,-150 0,-206 C22,-150 40,-70 24,0z", c), s) for a, s, c in ((-62, .8, TEAL), (62, .8, TEAL), (-40, 1, LEAF), (40, 1, LEAF), (-20, 1.16, TEAL), (20, 1.16, TEAL), (0, 1.26, LEAF)))
grid = "".join(line(f"M{x},250 L{x + 420},740", "#C97A12", 7) + line(f"M{x + 420},250 L{x},740", "#C97A12", 7) for x in range(-330, 520, 74))
pineapple = (band(0, 0, 300, 800, TOMATO) + band(300, 0, 300, 800, BLUSH) + band(0, 620, 300, 180, PLUM) + band(300, 620, 300, 180, HOT) + shadow(path("M300,690 C420,700 560,640 600,600 L600,760 C520,790 360,740 300,690z", PLUM)) + crown + path(fruit, SUN)
             + f'<clipPath id="an"><path d="{fruit}"/></clipPath><g clip-path="url(#an)">{grid}' + "".join(disc(152 + 37 * (i % 2) + 74 * j, 330 + 43.2 * i, 6, CREAM) for i in range(9) for j in range(5)) + shadow(path("M390,280 C420,420 400,620 320,700 H480 V280z", PLUM)) + "</g>")

# 3. La piscine
pool = (background(CREAM) + "".join(band(x * 75, y * 75, 75, 75, SUN) for x in range(8) for y in range(11) if (x + y) % 2) + path("M96,-10 H610 V640 C610,690 570,704 530,704 H190 C130,704 96,670 96,610z", CREAM) + path("M126,-10 H610 V610 C610,660 570,674 530,674 H200 C150,674 126,650 126,600z", SKY)
        + "".join(line(f"M{x},{y} q22,-20 44,0 t44,0 t44,0", CREAM, 7) for x, y in ((180, 90), (400, 60), (460, 300), (170, 560), (400, 610), (200, 300))) + shadow(disc(376, 420, 132, NAVY)) + disc(350, 390, 132, HOT)
        + "".join(at(350, 390, a, path("M-29,-129 A132,132 0 0 1 29,-129 L13,-57 A58,58 0 0 0 -13,-57z", CREAM)) for a in range(0, 360, 60)) + disc(350, 390, 58, SKY) + line("M322,390 q14,-14 28,0 t28,0", CREAM, 6)
        + line("M60,250 H190 M60,330 H190", NAVY, 15) + line("M150,250 V330 M182,250 V330", NAVY, 10) + palm(630, 830, -138, .95, TEAL, LIME) + palm(660, 700, -160, .6, LEAF, LIME))

# 4. La papaye
half = "M0,-250 C74,-250 96,-150 128,-30 C166,110 110,226 0,226 C-110,226 -166,110 -128,-30 C-96,-150 -74,-250 0,-250z"
seeds = "".join(oval(round(46 * math.cos(a) * (r / 2)), round(72 + 78 * math.sin(a) * (r / 2)), 11, 14, PLUM, round(math.degrees(a))) for r in (.55, 1.25, 1.9) for a in [i * 2 * math.pi / round(3 + 5 * r) + r for i in range(round(3 + 5 * r))])
papaya = (background(HOT) + monstera(120, 330, -34, 1.02, TEAL, LEAF) + monstera(560, 820, 24, 1.0, TEAL, LEAF) + shadow(at(392, 452, 18, path(half, PLUM), 1.12)) + at(330, 408, 18, path(half, LIME) + path(half, SUN).replace('<path', '<path transform="scale(.93)"') + path(half, "#EE7A34").replace('<path', '<path transform="scale(.84)"')
          + path("M0,-90 C40,-60 66,30 58,96 C50,160 20,176 0,176 C-20,176 -50,160 -58,96 C-66,30 -40,-60 0,-90z", TOMATO) + seeds + "".join(oval(x - 3, y - 4, 2.5, 3.5, CREAM) for x, y in ((0, 60), (20, 96), (-22, 100), (8, 130))) + line("M-104,20 C-110,70 -100,120 -80,152", CREAM, 8), 1.12))

# 5. Les planches de surf
board = "M0,-300 C62,-220 78,-60 72,110 C68,210 44,280 0,300 C-44,280 -68,210 -72,110 C-78,-60 -62,-220 0,-300z"


def surf(n, x, y, turn, colour, inside):
    return shadow(at(x + 34, y + 10, turn, path(board, PLUM))) + at(x, y, turn, f'<clipPath id="s{n}"><path d="{board}"/></clipPath>' + path(board, colour) + f'<g clip-path="url(#s{n})">{inside}</g>' + line("M0,-296 L0,296", CREAM if n != 2 else PLUM, 4))


surfboards = (background(LEAF) + "".join(band(x, 0, 6, 640, TEAL) for x in range(70, 600, 100)) + band(0, 640, 600, 160, "#EBC27A") + "".join(oval(x, y, 9, 4, "#C99A4C") for x, y in ((50, 700), (150, 760), (290, 740), (430, 770), (540, 710), (370, 690)))
              + surf(1, 132, 400, -5, TOMATO, "".join(line(f"M-90,{y} q30,-40 60,0 t60,0 t60,0", SUN, 22) for y in range(-150, 260, 110))) + surf(2, 304, 366, 0, CREAM, band(-90, -90, 180, 60, HOT) + band(-90, -30, 180, 60, SUN) + band(-90, 30, 180, 60, SKY))
              + surf(3, 474, 404, 5, NAVY, disc(0, -60, 54, SUN) + "".join(at(0, -60, a, path("M-9,-64 L0,-104 L9,-64z", SUN)) for a in range(0, 360, 30)) + path("M-90,140 C-40,90 10,180 90,110 V320 H-90z", SKY)) + palm(-20, -20, 40, .74, TEAL, LIME))

# 6. Le perroquet
macaw = (band(0, 0, 600, 800, SKY) + path("M0,800 V300 A300,300 0 0 1 600,300 V800z", CREAM) + palm(600, 560, -150, 1.0, LEAF, LIME) + palm(20, 640, -50, .9, TEAL, LIME) + line("M-10,600 C160,570 420,600 610,560", PLUM, 30)
         + path("M336,540 L396,790 L352,800 L300,560z", NAVY) + path("M306,540 L340,800 L296,800 L276,560z", TOMATO) + path("M214,196 C252,120 372,128 392,232 C408,316 430,420 372,560 C344,612 276,610 250,552 C214,470 226,370 214,300z", TOMATO)
         + path("M392,262 C440,340 446,500 372,664 C330,600 312,480 330,380 C338,320 360,280 392,262z", SUN) + path("M408,330 C436,420 424,540 374,664 C342,606 328,520 336,440 C360,430 390,390 408,330z", LEAF) + path("M414,420 C424,500 408,580 374,664 C354,626 342,584 338,536 C370,520 400,480 414,420z", NAVY)
         + path("M216,196 C240,176 296,190 300,240 C300,282 262,300 222,290 C206,262 204,222 216,196z", CREAM) + "".join(line(f"M{x},{y} h26", TOMATO, 4) for x, y in ((236, 256), (232, 270))) + path("M222,190 C160,180 128,232 150,300 C162,282 190,276 220,280 C206,250 206,216 222,190z", PLUM) + path("M176,284 C190,300 208,304 224,290 L220,278 C204,276 188,278 176,284z", "#2B1022")
         + disc(262, 226, 15, SUN) + disc(262, 226, 8, PLUM) + disc(265, 223, 2.6, CREAM) + line("M286,590 v26 M306,592 v26 M330,590 v26", SUN, 11))

NAMES = {"Le flamant": flamingo, "L’ananas": pineapple, "La piscine": pool, "La papaye": papaya, "Les planches de surf": surfboards, "Le perroquet": macaw}
if __name__ == "__main__":
    page = HERE / "ensemble-tropical.html"
    page.write_text("<!doctype html><meta charset='utf-8'><title>Tropical</title><style>body{margin:0;width:1100px;background:#EADFCF;font-family:Didot,Georgia,serif;color:#261517;text-align:center}svg{display:block;box-shadow:3px 4px 5px #0004,12px 18px 26px #0003}"
                    "h1{font-size:58px;font-weight:400;margin:0;padding-top:34px}p{margin:4px 0 34px;font-size:20px}.g{display:grid;grid-template-columns:repeat(3,290px);gap:34px 50px;justify-content:center}b{display:block;font-weight:400;font-size:20px;margin-top:16px}</style>"
                    "<h1>Tropical</h1><p>Six tableaux ensoleillés à peindre soi-même</p><div class='g'>" + "".join(f'<div><svg viewBox="0 0 600 800" width="290">{d}</svg><b>{n}</b></div>' for n, d in NAMES.items()) + "</div>", encoding="utf-8")
    photograph(page, 1100, 1130)
