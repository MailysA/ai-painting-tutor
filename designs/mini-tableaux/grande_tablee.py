"""Série « La grande tablée » : une seule scène de 45 x 40 cm, découpée en 6 toiles de 15 x 20 cm qui tiennent aussi seules.
Écrit grande-tablee.png (la série accrochée au mur) et grande-tablee-toiles.png (les six toiles)."""
import math
import random

from commun import HERE, at, band, disc, line, oval, path, photograph

WINE, STRIPE, TOMATO, BLUSH, BUTTER, GOLD, CREAM = "#571428", "#64192F", "#D8412B", "#F7B4A4", "#F2C774", "#C98A2B", "#F7EDDA"
OLIVE, FOREST, COBALT, COFFEE, SKIN, SKIN_DARK, SILVER = "#7A7F3A", "#1E4035", "#2B4C9F", "#261517", "#C67F57", "#945A3C", "#C4D2DE"
random.seed(4)


def shade(inside: str) -> str:
    return f'<g opacity=".3">{inside}</g>'


def blade(x, y, turn, size, dark=FOREST, light=OLIVE):
    """Une feuille en deux tons."""
    return at(x, y, turn, path("M0,0 C34,-40 100,-40 150,0 C100,40 34,40 0,0z", dark) + path("M0,0 C34,-40 100,-40 150,0z", light), size)


def lemon(x, y, turn, size=1.0):
    return at(x, y, turn, path("M-84,2 C-70,-6 -66,-54 0,-58 C54,-58 66,-20 90,-4 C68,16 58,56 0,58 C-54,58 -66,18 -84,2z", BUTTER)
              + path("M-76,8 C-40,30 40,34 86,2 C66,18 56,58 0,58 C-50,58 -64,22 -76,8z", GOLD) + line("M-40,-30 Q-20,-44 6,-42", CREAM, 9), size)


# Le mur, la fenêtre et la mer
wall = band(0, 0, 1800, 1600, WINE) + "".join(band(x, 0, 50, 900, STRIPE) for x in range(0, 1800, 100))
opening = "M680,900 V340 A220,220 0 0 1 1120,340 V900z"
window = (path("M646,900 V340 A254,254 0 0 1 1154,340 V900z", CREAM) + path(opening, BLUSH) + f'<clipPath id="w"><path d="{opening}"/></clipPath><g clip-path="url(#w)">'
          + disc(900, 520, 104, TOMATO) + band(660, 590, 480, 320, COBALT) + path("M660,590 L660,520 C720,470 770,520 820,560 L850,590z", FOREST)
          + path("M1140,590 V548 C1100,530 1060,560 1010,590z", OLIVE) + "".join(line(f"M{900 - w},{y} H{900 + w}", TOMATO, 11) for w, y in ((92, 618), (60, 648), (78, 680), (40, 712), (56, 746)))
          + path("M1010,700 L1010,618 L1060,692z", CREAM) + path("M984,706 H1076 Q1062,734 1030,734 Q996,734 984,706z", COFFEE) + "</g>")
branch = (line("M560,-10 C680,60 800,70 900,150 C960,196 1040,200 1130,170", COFFEE, 13) + line("M800,88 C800,150 790,180 780,214 M960,190 C970,240 976,260 980,290", COFFEE, 8)
          + "".join(blade(*b) for b in ((640, 30, 70, .8), (700, 60, -40, .8), (770, 74, 20, .85), (850, 116, 120, .8), (900, 150, -50, .95), (990, 192, 50, .9), (1060, 190, -30, .9), (1120, 172, 30, .8), (600, 10, 140, .7)))
          + lemon(776, 268, 96, .82) + lemon(984, 350, 80, .9))

# La femme au chapeau
woman = (path("M176,330 C150,470 150,610 196,700 L420,700 C452,600 456,450 420,330z", COFFEE)
         + path("M250,560 L250,680 C190,720 60,730 34,900 L590,900 C566,740 440,716 366,684 L366,560z", SKIN) + path("M250,600 C290,650 340,640 366,596 L366,650 C330,690 280,680 250,640z", SKIN_DARK)
         + path("M206,330 C196,450 212,540 262,590 C290,618 330,618 358,590 C404,540 414,440 404,330z", SKIN) + path("M206,330 C204,370 205,400 208,424 C270,462 350,440 405,396 L404,330z", SKIN_DARK)
         + line("M306,426 C300,456 288,476 298,486 Q310,494 322,484", SKIN_DARK, 8) + path("M264,528 C284,508 298,512 308,520 C320,510 336,508 354,524 C334,558 286,562 264,528z", TOMATO) + line("M266,529 Q310,536 352,525", WINE, 5)
         + path("M110,900 C120,800 160,740 206,712 C240,800 380,800 420,712 C470,740 508,800 516,900z", COBALT)
         + "".join(disc(x, y, 13, CREAM) for x, y in ((170, 800), (190, 868), (240, 826), (300, 860), (360, 826), (420, 862), (450, 796), (130, 868), (484, 860)))
         + "".join(disc(x, y, 15, BUTTER) for x, y in ((222, 700), (250, 726), (284, 742), (320, 744), (354, 732), (384, 708))) + disc(200, 560, 32, GOLD) + disc(200, 560, 15, COFFEE) + disc(410, 540, 32, GOLD) + disc(410, 540, 15, COFFEE))
hat = at(304, 318, -9, path("M-150,-10 C-150,-190 -90,-226 0,-220 C96,-226 150,-180 150,-10z", BUTTER) + path("M60,-216 C120,-200 150,-150 150,-10 L84,-10 C96,-90 90,-160 60,-216z", GOLD) + path("M-152,-66 Q0,-26 152,-66 L152,0 Q0,40 -152,0z", TOMATO)
         + path("M-330,30 C-300,-40 -180,-40 -150,-18 Q0,34 150,-18 C190,-40 300,-36 330,30 C250,120 -250,130 -330,30z", BUTTER) + path("M-330,30 C-210,96 200,92 330,30 C250,120 -250,130 -330,30z", GOLD)
         + "".join(line(f"M{-250 + 100 * i},{34 + 8 * (1 - abs(i - 2.5) / 2.5):.0f} q34,10 66,6", CREAM, 5) for i in range(6)))

# La nappe
cloth = band(0, 900, 1800, 700, CREAM) + "".join(band(x * 100, 900 + y * 100, 100, 100, BLUSH) for y in range(7) for x in range(18) if (x + y) % 2) + band(0, 890, 1800, 16, TOMATO)


# Le vase et les fleurs
def poppy(x, y, size, colour, dark):
    petals = "".join(at(0, 0, a, path("M0,0 C-70,-30 -74,-108 -20,-116 C0,-104 14,-112 34,-112 C78,-96 60,-26 0,0z", colour if i % 2 else dark)) for i, a in enumerate(range(0, 360, 60)))
    return at(x, y, 0, petals + disc(0, 0, 30, COFFEE) + "".join(disc(round(44 * math.cos(a / 5 * math.pi)), round(44 * math.sin(a / 5 * math.pi)), 5, COFFEE) for a in range(10)) + disc(0, 0, 11, OLIVE), size)


stems = line("M1490,600 C1480,460 1400,400 1370,300 M1500,600 C1500,420 1520,300 1530,190 M1510,600 C1530,500 1620,440 1660,370 M1490,600 C1450,540 1380,520 1330,500 M1515,600 C1560,560 1640,560 1690,580", OLIVE, 12)
flowers = (stems + "".join(blade(*b) for b in ((1470, 520, -150, 1), (1500, 420, -30, 1), (1540, 540, 10, 1), (1500, 330, -140, .9), (1420, 420, 170, .9), (1600, 470, -70, 1.1), (1440, 560, 150, .9)))
           + poppy(1364, 270, 1.05, TOMATO, "#B52F20") + poppy(1542, 170, .95, BLUSH, "#DE8F87") + poppy(1676, 350, 1.05, TOMATO, "#B52F20") + poppy(1322, 506, .72, BUTTER, GOLD) + poppy(1520, 390, .9, CREAM, "#E8CFAE") + poppy(1700, 586, .7, BLUSH, "#DE8F87"))
VASE = "M1440,580 H1570 C1560,650 1650,700 1650,810 C1650,900 1610,960 1572,1000 Q1506,1020 1438,1000 C1400,960 1360,900 1360,810 C1360,700 1450,650 1440,580z"
vase = (shade(oval(1590, 1000, 170, 40, WINE, 8)) + path(VASE, CREAM) + f'<clipPath id="v"><path d="{VASE}"/></clipPath><g clip-path="url(#v)">'
        + "".join(line(f"M{x},560 C{x},660 {1505 + (x - 1505) * 2.4:.0f},700 {1505 + (x - 1505) * 2.4:.0f},810 C{1505 + (x - 1505) * 2.4:.0f},920 {x},960 {x},1010", COBALT, 24) for x in (1449, 1486, 1523, 1560)) + shade(path("M1590,560 C1570,660 1600,720 1600,810 C1600,920 1560,980 1500,1010 H1700 V560z", WINE)) + "</g>")


# Les huîtres
def oyster(x, y, turn, size):
    return at(x, y, turn, path("M-20,-104 C40,-112 74,-60 72,-8 C84,44 40,104 -4,98 C-58,104 -80,42 -68,-4 C-76,-52 -60,-98 -20,-104z", "#4B4A48") + path("M-14,-90 C32,-94 60,-50 58,-6 C68,38 32,86 -4,82 C-46,86 -66,36 -54,-4 C-62,-46 -48,-84 -14,-90z", CREAM)
              + path("M-10,-52 C26,-58 44,-20 38,12 C34,50 6,66 -14,56 C-42,46 -44,10 -34,-14 C-38,-34 -28,-50 -10,-52z", "#A9AC94") + path("M-4,-34 C18,-34 28,-10 22,12 C16,34 -4,40 -14,26 C-26,8 -24,-30 -4,-34z", "#E1CDB5") + line("M-44,-44 Q-40,-66 -22,-76", "#fff", 6), size)


platter = shade(oval(330, 1296, 280, 236, WINE)) + oval(300, 1262, 276, 236, SILVER) + oval(300, 1262, 240, 202, "#A3B7BE") + "".join(at(300 + 212 * math.cos(a), 1262 + 176 * math.sin(a), 0, disc(0, 0, 9, CREAM)) for a in (i * math.pi / 14 for i in range(28)))
oysters = platter + "".join(oyster(300 + 136 * math.cos(math.radians(a)), 1262 + 112 * math.sin(math.radians(a)), a + 90, .84) for a in range(-90, 270, 60))
half = lambda x, y, r, rind, pulp: disc(x, y, r, rind) + disc(x, y, r * .86, CREAM) + "".join(at(x, y, a, path("M0,-8 L-22,-62 Q0,-76 22,-62z", pulp), r / 88) for a in range(0, 360, 45))
oysters += half(300, 1262, 58, GOLD, BUTTER)

# Les spaghettis
pasta = shade(disc(934, 1318, 246, WINE)) + disc(900, 1284, 246, CREAM) + f'<circle cx="900" cy="1284" r="222" fill="none" stroke="{COBALT}" stroke-width="13"/>' + disc(900, 1284, 172, GOLD)
for i in range(30):
    a, r = random.uniform(0, 360), random.uniform(60, 146)
    nest = f'<ellipse cx="{random.uniform(-16, 16):.0f}" cy="{random.uniform(-16, 16):.0f}" rx="{r:.0f}" ry="{r * random.uniform(.68, .95):.0f}" fill="none" stroke="%s" stroke-width="%d" stroke-dasharray="{r * 3.6:.0f} {r * 2.6:.0f}" stroke-linecap="round"/>'
    pasta += at(900, 1284, round(a), nest % (GOLD, 20) + nest % (BUTTER, 13))
pasta += path("M812,1262 C800,1200 870,1170 910,1196 C968,1180 1000,1240 978,1284 C986,1340 920,1362 880,1340 C830,1346 800,1306 812,1262z", TOMATO) + path("M842,1262 C842,1226 880,1212 904,1226 C880,1236 862,1246 858,1276z", "#F0775A") + path("M978,1284 C986,1340 920,1362 880,1340 C920,1336 960,1320 978,1284z", "#A62A1E")
pasta += blade(884, 1262, -58, .66) + blade(890, 1268, 14, .7) + blade(880, 1270, 128, .5)
fork = shade(line("M1050,1440 L1150,1546", WINE, 24)) + at(1010, 1372, -43, line("M0,40 L0,222", SILVER, 22) + path("M-36,-70 H-24 V-6 H-14 V-70 H-4 V-6 H6 V-70 H16 V-6 H26 V-70 H38 V10 C38,44 16,56 0,58 C-18,56 -36,44 -36,10z", SILVER) + line("M6,70 L6,216", "#8FA5AD", 6))

# Le verre, les olives, les oranges
glass = (shade(path("M1310,1440 L1490,1440 L1506,1240 L1572,1300 L1548,1494 Q1450,1520 1370,1500z", WINE)) + path("M1290,1130 H1510 L1490,1440 Q1400,1462 1310,1440z", SILVER) + path("M1302,1200 H1498 L1484,1412 Q1400,1430 1316,1412z", TOMATO) + path("M1440,1200 H1498 L1484,1412 Q1460,1420 1430,1422z", "#A62A1E")
         + at(1382, 1268, -14, band(-52, -52, 104, 104, "#EF7F62", 14) + path("M-38,38 L-38,-38 L38,-38z", "#F6A58D")) + half(1494, 1128, 58, GOLD, "#E58A35") + line("M1318,1150 L1330,1390", CREAM, 9))
olive = lambda x, y, t: at(x, y, t, oval(0, 0, 32, 25, OLIVE) + disc(20, 0, 9, TOMATO) + line("M-14,-10 Q-4,-16 6,-14", "#B7BA72", 5))
olives = shade(disc(1690, 1220, 98, WINE)) + disc(1672, 1200, 98, COBALT) + disc(1672, 1200, 78, "#1D3775") + olive(1642, 1174, 20) + olive(1700, 1170, -40) + olive(1656, 1226, -14) + olive(1712, 1222, 60) + line("M1610,1262 L1760,1120", BUTTER, 7)
oranges = shade(disc(1662, 1452, 92, WINE)) + half(1646, 1434, 90, TOMATO, "#B3202E") + blade(1716, 1500, 20, .7)

scene = wall + window + branch + woman + hat + cloth + flowers + vase + oysters + pasta + fork + olives + glass + oranges
if __name__ == "__main__":
    names = ["La femme au chapeau", "La fenêtre sur la mer", "Les coquelicots", "Les huîtres", "Les spaghettis", "L’apéritif"]
    canvas = lambda i, w: f'<svg viewBox="{i % 3 * 600} {i // 3 * 800} 600 800" width="{w}">{scene.replace("url(#", f"url(#c{i}").replace("clipPath id=\"", f"clipPath id=\"c{i}")}</svg>'
    base = "<!doctype html><meta charset='utf-8'><title>La grande tablée</title><style>body{margin:0;font-family:Didot,Georgia,serif;color:#261517}svg{display:block}"
    wall_page = HERE / "grande-tablee.html"
    wall_page.write_text(base + "body{width:1100px;height:850px;background:#EADFCF;text-align:center}h1{font-size:54px;font-weight:400;margin:0;padding-top:34px}p{margin:6px 0 26px;font-size:19px}"
                         ".g{display:grid;grid-template-columns:repeat(3,230px);gap:14px;justify-content:center}.g svg{box-shadow:0 1px 0 #fff8 inset,3px 4px 5px #0004,12px 18px 26px #0003}</style><h1>La grande tablée</h1><p>Six petites toiles. Un seul grand dîner.</p><div class='g'>"
                         + "".join(canvas(i, 230) for i in range(6)) + "</div>", encoding="utf-8")
    photograph(wall_page, 1100, 850)
    list_page = HERE / "grande-tablee-toiles.html"
    list_page.write_text(base + "body{width:1100px;background:#F8F1E6}.g{display:grid;grid-template-columns:repeat(3,310px);gap:26px 40px;justify-content:center;padding:40px 0}.g svg{box-shadow:4px 8px 18px #0003}b{display:block;font-weight:400;font-size:22px;text-align:center;margin-top:14px}</style><div class='g'>"
                         + "".join(f"<div>{canvas(i, 310)}<b>{n}</b></div>" for i, n in enumerate(names)) + "</div>", encoding="utf-8")
    photograph(list_page, 1100, 1010)
