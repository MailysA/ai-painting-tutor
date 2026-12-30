"""Série « Tropical », version 2 : une palette commune de 11 couleurs, chaude, sans zone vide. Écrit ensemble-tropical-2.png.

Règles : chaque toile a du jaune, du rouge ou de l'orange, du vert et une couleur sombre ; le bleu n'est qu'un accent ;
les ombres sont une couleur plus foncée du fond, jamais du gris.
"""
import math

from commun import HERE, at, background, band, disc, line, oval, path, photograph
from tropical import board, fruit, half, monstera, neck, palm, seeds

MARIGOLD, ORANGE, RED, PINK, RASPBERRY, WINE = "#F0A823", "#E8691F", "#C9331C", "#F2A3AE", "#AB3350", "#5A1631"
GREEN, LEAF, BLUE, SKY, CREAM = "#1C5B38", "#5B9A48", "#1B4272", "#86B6CC", "#FBE6CB"
PALETTE = (MARIGOLD, ORANGE, RED, PINK, RASPBERRY, WINE, GREEN, LEAF, BLUE, SKY, CREAM)


def hibiscus(x, y, size, petal, heart, turn=0):
    petals = "".join(at(0, 0, a, path("M0,0 C-56,-24 -62,-92 -22,-104 C-8,-94 8,-94 22,-104 C62,-92 56,-24 0,0z", petal) + line("M0,-22 L0,-74", heart, 5)) for a in range(0, 360, 72))
    return at(x, y, turn, petals + disc(0, 0, 20, heart) + line("M0,0 L34,-50", MARIGOLD, 8) + "".join(disc(a, b, 6, MARIGOLD) for a, b in ((30, -60), (42, -52), (44, -40))), size)


# 1. Le flamant : camaïeu orange et rose, palmes vertes
flamingo = (background(ORANGE) + disc(300, 340, 250, MARIGOLD) + disc(300, 340, 196, "#F6BE4C") + band(0, 636, 600, 164, RASPBERRY) + "".join(band(300 - w, y, 2 * w, 13, MARIGOLD) for w, y in ((190, 652), (150, 682), (176, 712), (104, 742), (60, 770))) + "".join(line(f"M{x},{y} h{w}", PINK, 7) for x, y, w in ((20, 668, 60), (520, 690, 70), (30, 740, 90), (470, 756, 110)))
            + line("M352,610 L352,744 M400,604 L438,664 L372,692", RED, 11) + path("M280,520 C330,452 470,452 556,540 C500,548 480,560 452,592 C400,640 300,630 280,560z", PINK) + path("M352,526 C420,486 500,506 556,540 C500,548 478,562 448,588 C404,598 366,574 352,526z", RASPBERRY) + path("M392,528 C440,506 500,514 556,540 C508,540 474,552 446,566 C420,566 400,552 392,528z", RED)
            + line(neck, PINK, 42) + path("M212,262 C210,214 262,196 290,222 C296,250 262,274 236,276z", PINK) + path("M214,250 C190,252 166,274 168,310 C186,312 206,296 236,276z", CREAM) + path("M168,310 C166,294 172,280 182,270 L204,292 C190,306 180,312 168,310z", WINE) + disc(252, 240, 9, WINE) + disc(255, 237, 3, CREAM)
            + palm(-34, 30, 34, .9, GREEN, LEAF) + palm(636, 10, 138, .92, GREEN, LEAF) + palm(-30, 330, 12, .5, LEAF, GREEN) + palm(630, 330, 168, .5, LEAF, GREEN))

# 2. L'ananas : deux moitiés, un sol à damier
crown = "".join(at(300, 318, a, path("M-24,0 C-40,-70 -22,-150 0,-206 C22,-150 40,-70 24,0z", GREEN) + path("M0,0 V-206 C22,-150 40,-70 24,0z", LEAF), s) for a, s in ((-64, .82), (64, .82), (-42, 1), (42, 1), (-20, 1.16), (20, 1.16), (0, 1.26)))
grid = "".join(line(f"M{x},250 L{x + 420},740", RED, 7) + line(f"M{x + 420},250 L{x},740", RED, 7) for x in range(-330, 520, 74))
floor = "".join(band(x * 100, 600 + y * 100, 100, 100, (WINE if (x + y) % 2 else RASPBERRY)) for x in range(6) for y in range(2))
pineapple = (band(0, 0, 300, 600, PINK) + band(300, 0, 300, 600, GREEN) + "".join(band(x, 0, 25, 600, "#EE8F9E") for x in range(25, 300, 50)) + disc(300, 330, 214, RED) + floor + path("M300,690 C420,700 540,664 600,630 L600,740 C520,770 360,740 300,690z", "#43102A") + crown + path(fruit, MARIGOLD)
             + f'<clipPath id="tb"><path d="{fruit}"/></clipPath><g clip-path="url(#tb)">' + path("M390,280 C420,420 400,620 320,700 H480 V280z", ORANGE) + grid + "".join(disc(152 + 37 * (i % 2) + 74 * j, 330 + 43.2 * i, 7, CREAM) for i in range(9) for j in range(5)) + "</g>")

# 3. La piscine : parasol, transat et bouée vus d'en haut
deck = background(ORANGE) + "".join(band(x * 75, y * 75, 75, 75, MARIGOLD) for x in range(8) for y in range(11) if (x + y) % 2)
parasol = disc(176, 640, 168, "#C4531A") + "".join(at(150, 610, a, path("M0,0 L-64.3,-155.2 Q0,-186 64.3,-155.2z", c)) for a, c in zip(range(0, 360, 45), (RED, CREAM) * 4)) + disc(150, 610, 14, WINE)
lounger = path("M352,716 h250 v72 h-250z", "#C4531A") + band(340, 660, 280, 104, CREAM, 14) + "".join(band(362 + i * 48, 660, 24, 104, GREEN) for i in range(6))
water = path("M196,-10 H610 V430 C610,500 580,530 520,530 H290 C226,530 196,500 196,440z", CREAM) + path("M224,-10 H610 V410 C610,474 580,502 520,502 H300 C246,502 224,478 224,424z", SKY) + path("M224,-10 H610 V40 C500,20 420,70 330,44 C290,34 254,40 224,56z", BLUE)
pool = (deck + water + "".join(line(f"M{x},{y} q22,-20 44,0 t44,0 t44,0", CREAM, 7) for x, y in ((250, 120), (440, 100), (250, 440), (430, 450))) + disc(436, 306, 124, "#5D93B0") + disc(414, 280, 124, PINK)
        + "".join(at(414, 280, a, path("M-27,-121 A124,124 0 0 1 27,-121 L12,-54 A55,55 0 0 0 -12,-54z", RED)) for a in range(0, 360, 60)) + disc(414, 280, 55, SKY) + line("M388,280 q13,-13 26,0 t26,0", CREAM, 6) + line("M160,190 H286 M160,264 H286", WINE, 14) + line("M250,190 V264 M280,190 V264", WINE, 9)
        + lounger + parasol + palm(-20, -20, 60, .95, GREEN, LEAF) + palm(-40, 60, 20, .6, LEAF, GREEN))

# 4. La papaye : vert profond, feuilles roses
papaya = (background(GREEN) + monstera(150, 340, -38, 1.06, "#2F7A48", LEAF) + monstera(486, 268, 30, .8, RASPBERRY, PINK) + monstera(40, 860, 24, .98, RASPBERRY, PINK) + monstera(560, 860, -16, 1.04, "#2F7A48", LEAF)
          + at(376, 448, 18, path(half, "#0F3B24"), 1.2) + at(312, 404, 18, path(half, MARIGOLD) + path(half, "#F6BE4C").replace("<path", '<path transform="scale(.93)"') + path(half, ORANGE).replace("<path", '<path transform="scale(.85)"')
          + path("M0,-100 C44,-64 70,30 62,98 C54,164 22,182 0,182 C-22,182 -54,164 -62,98 C-70,30 -44,-64 0,-100z", RED) + seeds.replace("#4A1B3A", WINE) + "".join(oval(x - 3, y - 4, 2.5, 3.5, PINK) for x, y in ((0, 60), (20, 96), (-22, 100), (8, 130))) + line("M-100,16 C-108,70 -98,120 -78,152", CREAM, 8), 1.2))


# 5. Les planches de surf : mur rose, sable jaune
def surf(n, x, y, turn, colour, inside):
    return at(x + 36, y + 10, turn, path(board, "#D9798A")) + at(x, y, turn, f'<clipPath id="tc{n}"><path d="{board}"/></clipPath>' + path(board, colour) + f'<g clip-path="url(#tc{n})">{inside}</g>' + line("M0,-296 L0,296", CREAM, 4))


surfboards = (background(PINK) + "".join(band(x, 0, 50, 650, "#EE8F9E") for x in range(0, 600, 100)) + disc(300, 210, 176, MARIGOLD)
              + surf(1, 132, 392, -5, RED, "".join(line(f"M-90,{y} q30,-40 60,0 t60,0 t60,0", MARIGOLD, 22) + line(f"M-90,{y + 30} q30,-40 60,0 t60,0 t60,0", PINK, 9) for y in range(-190, 260, 104))) + surf(2, 304, 356, 0, GREEN, band(-90, -110, 180, 56, CREAM) + band(-90, -54, 180, 56, ORANGE) + band(-90, 2, 180, 56, MARIGOLD) + band(-90, 58, 180, 56, RASPBERRY))
              + surf(3, 474, 396, 5, BLUE, disc(0, -60, 50, MARIGOLD) + "".join(at(0, -60, a, path("M-8,-59 L0,-90 L8,-59z", ORANGE)) for a in range(0, 360, 30)) + path("M-90,120 C-40,70 10,160 90,90 V320 H-90z", SKY) + path("M-90,186 C-40,136 10,226 90,156 V320 H-90z", CREAM))
              + path("M0,652 C120,620 260,668 380,644 C470,626 540,650 600,640 V800 H0z", ORANGE) + path("M0,690 C140,660 260,706 400,684 C480,672 540,690 600,682 V800 H0z", MARIGOLD) + "".join(oval(x, y, 9, 4, ORANGE) for x, y in ((60, 740), (170, 770), (290, 736), (430, 764), (540, 730)))
              + palm(-20, -10, 42, .84, GREEN, LEAF) + palm(620, -10, 140, .7, GREEN, LEAF))

# 6. Le perroquet : nuit bleue, arche orangée, feuillage et hibiscus
body = "M214,196 C252,120 372,128 392,232 C408,316 430,420 372,560 C344,612 276,610 250,552 C214,470 226,370 214,300z"
macaw = (background(BLUE) + path("M50,800 V310 A250,250 0 0 1 550,310 V800z", MARIGOLD) + path("M84,800 V314 A216,216 0 0 1 516,314 V800z", PINK) + palm(560, 600, -128, .95, GREEN, LEAF) + palm(60, 640, -62, .95, GREEN, LEAF) + palm(620, 470, -170, .6, LEAF, GREEN) + palm(-20, 470, -12, .6, LEAF, GREEN)
         + line("M-10,600 C160,570 420,600 610,560", WINE, 30) + path("M336,540 L396,790 L352,800 L300,560z", BLUE) + path("M306,540 L340,800 L296,800 L276,560z", ORANGE) + path(body, RED) + path("M392,262 C440,340 446,500 372,664 C330,600 312,480 330,380 C338,320 360,280 392,262z", MARIGOLD) + path("M408,330 C436,420 424,540 374,664 C342,606 328,520 336,440 C360,430 390,390 408,330z", LEAF)
         + path("M414,420 C424,500 408,580 374,664 C354,626 342,584 338,536 C370,520 400,480 414,420z", BLUE) + "".join(line(f"M{x},{y} q14,14 28,0", ORANGE, 6) for x, y in ((250, 340), (282, 372), (248, 404), (280, 436), (254, 468), (284, 500))) + path("M216,196 C240,176 296,190 300,240 C300,282 262,300 222,290 C206,262 204,222 216,196z", CREAM) + "".join(line(f"M{x},{y} h26", RED, 4) for x, y in ((236, 256), (232, 270)))
         + path("M222,190 C160,180 128,232 150,300 C162,282 190,276 220,280 C206,250 206,216 222,190z", WINE) + path("M176,284 C190,300 208,304 224,290 L220,278 C204,276 188,278 176,284z", "#350B1C") + disc(262, 226, 15, MARIGOLD) + disc(262, 226, 8, WINE) + disc(265, 223, 2.6, CREAM) + line("M286,590 v26 M306,592 v26 M330,590 v26", MARIGOLD, 11)
         + hibiscus(110, 716, 1.02, ORANGE, WINE, -12) + hibiscus(506, 704, .92, RASPBERRY, WINE, 20) + hibiscus(222, 782, .62, CREAM, RED, 30))

NAMES = {"Le flamant": flamingo, "L’ananas": pineapple, "La piscine": pool, "La papaye": papaya, "Les planches de surf": surfboards, "Le perroquet": macaw}
# Un grain léger de gouache, seulement sur l'image de présentation.
GRAIN = ('<filter id="grain" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="3" seed="3"/><feColorMatrix values="0 0 0 0 .5  0 0 0 0 .3  0 0 0 0 .2  .55 .55 0 0 -.44"/></filter>'
         '<rect width="600" height="800" filter="url(#grain)" opacity=".5" style="mix-blend-mode:multiply"/>')
if __name__ == "__main__":
    page = HERE / "ensemble-tropical-2.html"
    page.write_text("<!doctype html><meta charset='utf-8'><title>Tropical</title><style>body{margin:0;width:1100px;background:#F3E3CC;font-family:Didot,Georgia,serif;color:#5A1631;text-align:center}svg{display:block;box-shadow:3px 4px 5px #5A163140,12px 18px 26px #5A163130}"
                    "h1{font-size:58px;font-weight:400;margin:0;padding-top:30px}.c{display:flex;justify-content:center;gap:8px;margin:12px 0 32px}.c i{width:30px;height:30px;border-radius:50%}.g{display:grid;grid-template-columns:repeat(3,310px);gap:30px 36px;justify-content:center}b{display:block;font-weight:400;font-size:20px;margin-top:14px}</style>"
                    "<h1>Tropical</h1><div class='c'>" + "".join(f'<i style="background:{c}"></i>' for c in PALETTE) + "</div><div class='g'>" + "".join(f'<div><svg viewBox="0 0 600 800" width="310">{d}{GRAIN}</svg><b>{n}</b></div>' for n, d in NAMES.items()) + "</div>", encoding="utf-8")
    photograph(page, 1100, 1140)
