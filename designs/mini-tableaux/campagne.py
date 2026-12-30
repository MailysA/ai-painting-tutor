"""Série « Campagne chic » : proposition d'ensemble, avant les tutoriels. Écrit ensemble-campagne.png.
Dessins originaux : un grand sujet, un fond uni, à larges rayures ou à gros pois, une ombre ton sur ton, un trait de lumière."""
from commun import HERE, at, background, band, disc, line, mirror, oval, path, photograph

FOREST, GREEN, OLIVE, LIME = "#17402F", "#1F5A41", "#7C8A35", "#B5B760"
CREAM, SAND, BLUSH, ROSE = "#F9EEDA", "#E6D3B3", "#F3B0A6", "#DD8C83"
TOMATO, BRICK, BUTTER, OCHRE = "#D93F2A", "#AE2B1E", "#F5C04A", "#D8952A"
NAVY, SKY, STEEL, MIST = "#22335A", "#8DB3CC", "#5F86A6", "#CFE0E8"
CHESTNUT, UMBER = "#8E4B30", "#6B3422"


def leaf(x, y, turn, size=1.0, dark=GREEN, light=OLIVE):
    return at(x, y, turn, path("M0,0 C34,-42 104,-42 150,0 C104,42 34,42 0,0z", dark) + path("M0,0 C34,-42 104,-42 150,0z", light), size)


def tomato(x, y, r):
    star = "".join(at(0, -r * .72, a, path(f"M-7,0 Q0,{-r * .62:.0f} 0,{-r * .62:.0f} Q2,{-r * .3:.0f} 7,0z", GREEN)) for a in (-100, -50, 0, 50, 100))
    return at(x, y, 0, oval(0, 0, r * 1.08, r, TOMATO) + path(f"M{r * .5:.0f},{-r * .87:.0f} C{r * 1.1:.0f},{-r * .5:.0f} {r * 1.3:.0f},{r * .5:.0f} {r * .3:.0f},{r * .96:.0f} C{r * .8:.0f},{r * .4:.0f} {r * .8:.0f},{-r * .3:.0f} {r * .5:.0f},{-r * .87:.0f}z", BRICK)
              + line(f"M{-r * .7:.0f},{-r * .1:.0f} Q{-r * .66:.0f},{-r * .42:.0f} {-r * .4:.0f},{-r * .6:.0f}", CREAM, 7) + star)


# 1. Le canard colvert et ses lunettes rondes
duck = (background(CREAM) + "".join(band(x, 0, 100, 800, BLUSH) for x in (0, 200, 400))
        + path("M136,800 C136,650 214,590 238,500 H414 C440,586 560,640 572,800z", CHESTNUT) + path("M414,500 C440,586 560,640 572,800 H470 C470,680 392,600 372,500z", UMBER)
        + path("M240,520 C240,440 196,404 192,310 C188,196 262,126 352,126 C448,126 500,204 490,306 C482,396 412,430 414,520z", GREEN) + path("M412,140 C472,166 498,230 490,306 C482,396 412,430 414,520 H362 C366,420 440,380 442,290 C444,224 432,176 412,140z", FOREST)
        + path("M232,494 Q326,530 420,494 L428,536 Q326,576 222,536z", CREAM)
        + path("M212,268 C160,274 96,300 50,344 C40,366 60,380 92,378 C150,376 204,370 226,356z", BUTTER) + path("M52,362 C110,356 176,346 222,330 L226,356 C204,370 150,376 92,378 C64,380 48,374 52,362z", OCHRE)
        + line("M376,262 L480,244", TOMATO, 15) + oval(214, 262, 30, 50, NAVY) + f'<ellipse cx="214" cy="262" rx="30" ry="50" fill="none" stroke="{TOMATO}" stroke-width="14"/>'
        + disc(318, 268, 64, NAVY) + f'<circle cx="318" cy="268" r="64" fill="none" stroke="{TOMATO}" stroke-width="17"/>' + line("M286,262 Q292,236 316,228", CREAM, 9))

# 2. Les sardines, tête-bêche dans leur boîte


def sardine(x, y, flip=1):
    return at(x, y, 0, path("M150,0 L204,-40 Q190,0 204,40z", STEEL) + path("M-196,4 C-150,-54 40,-60 164,0 C40,60 -150,56 -196,4z", MIST) + path("M-196,4 C-150,-54 40,-60 164,0 C60,-14 -110,-16 -196,4z", NAVY)
              + path("M-124,-38 C-100,-16 -100,20 -124,42 C-164,34 -186,16 -196,4 C-184,-12 -158,-30 -124,-38z", SKY) + disc(-150, -4, 11, CREAM) + disc(-150, -4, 5, NAVY) + line("M-60,20 H70", STEEL, 6), flip, 1)


tin = (background(BUTTER) + band(56, 214, 512, 470, OCHRE, 74) + band(40, 196, 512, 470, STEEL, 74) + band(66, 222, 460, 418, TOMATO, 54)
       + sardine(294, 306) + sardine(300, 432, -1) + sardine(294, 558)
       + band(76, 112, 440, 92, STEEL, 46) + band(76, 112, 440, 58, SKY, 29) + line("M124,134 H330", CREAM, 9) + line("M516,158 H556", NAVY, 13) + f'<ellipse cx="566" cy="158" rx="15" ry="32" fill="none" stroke="{NAVY}" stroke-width="12"/>')

# 3. Le bocal de tomates
jar_shape = "M168,262 C120,290 112,320 112,372 V616 C112,656 138,680 176,680 H424 C462,680 488,656 488,616 V372 C488,320 480,290 432,262z"
jar = (background(SKY) + band(0, 600, 600, 200, GREEN) + oval(350, 684, 214, 24, FOREST) + path(jar_shape, MIST)
       + tomato(204, 392, 72) + tomato(376, 386, 74) + tomato(290, 492, 76) + tomato(196, 594, 74) + tomato(386, 598, 74)
       + path("M432,262 C480,290 488,320 488,372 V616 C488,656 462,680 424,680 H416 C452,660 462,640 462,606 V372 C462,320 452,290 416,262z", "#A9C6D6")
       + path("M172,222 C176,150 230,122 300,122 C370,122 424,150 428,222 L486,318 C444,300 420,330 380,312 C346,298 326,330 290,314 C252,298 232,330 194,312 C164,300 146,314 114,318z", CREAM)
       + path("M428,222 C424,150 370,122 326,124 C378,144 392,176 392,222 L420,318 C446,306 466,310 486,318z", SAND)
       + band(162, 206, 276, 34, TOMATO, 17) + path("M300,222 C254,176 214,180 208,206 C204,240 250,250 300,222z", TOMATO) + path("M300,222 C346,176 386,180 392,206 C396,240 350,250 300,222z", BRICK) + line("M292,230 L262,296 M308,230 L342,292", TOMATO, 14) + disc(300, 222, 17, BRICK))

# 4. Le mouton et son foulard


def wool(points, r):
    return "".join(disc(x, y, r, CREAM) for x, y in points)


sheep = (background(GREEN) + "".join(disc(x + (100 if row % 2 else 0), y, 32, BUTTER) for row, y in enumerate(range(40, 840, 130)) for x in (0, 200, 400, 600))
         + path("M70,800 C70,640 170,560 300,560 C430,560 530,640 530,800z", CREAM) + wool(((92, 740), (126, 664), (186, 606), (414, 606), (474, 664), (508, 740)), 56) + path("M430,600 C520,650 560,720 560,800 H440 C460,720 450,650 430,600z", SAND)
         + mirror(path("M196,296 C130,262 66,276 34,326 C70,366 140,372 200,346z", NAVY) + path("M176,310 C134,296 94,300 66,326 C100,346 144,346 180,332z", ROSE))
         + path("M190,280 C190,430 214,560 300,560 C386,560 410,430 410,280z", NAVY) + path("M410,280 C410,430 386,560 300,560 C346,520 366,420 364,280z", "#17233F")
         + wool(((196, 254), (236, 190), (300, 164), (364, 190), (404, 254), (300, 240), (250, 262), (350, 262)), 50)
         + mirror(disc(240, 384, 25, CREAM) + disc(244, 388, 15, NAVY) + path("M208,384 C208,346 272,346 272,384z", "#3B4E7A")) + path("M274,484 H326 Q318,512 300,512 Q282,512 274,484z", ROSE) + line("M300,512 V532", ROSE, 7)
         + path("M176,566 C240,606 360,606 424,566 L440,622 C360,664 240,664 160,622z", TOMATO) + path("M300,640 L250,744 L300,722 L350,744z", TOMATO) + path("M300,640 L350,744 L300,722z", BRICK) + disc(300, 634, 27, BRICK))

# 5. Les bottes fleuries


def boot(x, y, colour, shade):
    return at(x, y, 0, path("M0,0 H148 V226 C176,262 256,262 268,320 V352 H0z", colour) + path("M0,0 H44 V352 H0z", shade) + band(-8, -8, 164, 38, shade, 10) + band(-6, 344, 282, 26, NAVY, 10))


def poppy(x, y, s, colour, dark):
    return at(x, y, 0, "".join(at(0, 0, a, path("M0,0 C-66,-20 -72,-92 -26,-104 C0,-96 26,-104 40,-98 C76,-76 56,-20 0,0z", c)) for a, c in ((0, dark), (90, colour), (180, dark), (270, colour))) + disc(0, 0, 25, NAVY) + disc(0, 0, 9, BUTTER), s)


boots = (background(BLUSH) + band(0, 660, 600, 140, TOMATO) + line("M196,400 C190,300 170,260 150,200 M220,400 C230,280 262,190 292,140 M330,430 C350,320 400,280 440,250", GREEN, 13)
         + leaf(204, 330, 214, .78) + leaf(228, 330, -46, .8) + leaf(352, 350, -8, .8, GREEN, OLIVE)
         + poppy(142, 186, .92, CREAM, SAND) + poppy(300, 136, 1.02, TOMATO, BRICK) + poppy(448, 236, .92, BUTTER, OCHRE)
         + oval(330, 726, 250, 20, BRICK) + boot(262, 372, FOREST, "#0F2D21") + boot(112, 350, GREEN, FOREST) + line("M178,404 V540", LIME, 10))

# 6. L'artichaut


def scale(x, y, turn, size=1.0):
    return at(x, y, turn, path("M0,-104 C54,-50 66,4 44,46 C28,74 10,88 0,92 C-10,88 -28,74 -44,46 C-66,4 -54,-50 0,-104z", OLIVE) + path("M0,-104 C54,-50 66,4 44,46 C28,74 10,88 0,92z", GREEN) + path("M0,-104 C22,-82 34,-62 42,-42 Q0,-60 -42,-42 C-34,-62 -22,-82 0,-104z", ROSE), size)


rows = (((300, 212, 0),), ((212, 262, -16), (388, 262, 16)), ((150, 364, -24), (300, 332, 0), (450, 364, 24)), ((218, 434, -14), (382, 434, 14)), ((300, 490, 0),))
artichoke = (background(TOMATO) + path("M272,560 H328 L336,800 H264z", OLIVE) + path("M300,560 H328 L336,800 H300z", GREEN) + leaf(322, 764, -32, 1.4) + leaf(278, 770, 212, 1.4, OLIVE, GREEN)
             + "".join(scale(x, y, a, 1.5) for row in rows for x, y, a in row))

SERIES = {"Le canard": duck, "Les sardines": tin, "Le bocal de tomates": jar, "Le mouton": sheep, "Les bottes fleuries": boots, "L’artichaut": artichoke}

if __name__ == "__main__":
    page = HERE / "ensemble-campagne.html"
    page.write_text("<!doctype html><meta charset='utf-8'><title>Campagne chic</title><style>body{margin:0;width:1100px;background:#EAE3D3;font-family:Didot,Georgia,serif;color:#22335A;text-align:center}svg{display:block;border-radius:2px;box-shadow:2px 3px 4px #0004,12px 18px 26px #0003}"
                    "h1{font-size:58px;font-weight:400;margin:0 0 30px;padding-top:30px}.g{display:grid;grid-template-columns:repeat(3,310px);gap:30px 36px;justify-content:center}b{display:block;font-weight:400;font-size:22px;margin-top:16px}</style>"
                    "<h1>Campagne chic</h1><div class='g'>" + "".join(f'<div><svg viewBox="0 0 600 800" width="310">{d}</svg><b>{n}</b></div>' for n, d in SERIES.items()) + "</div>", encoding="utf-8")
    photograph(page, 1100, 1110)
