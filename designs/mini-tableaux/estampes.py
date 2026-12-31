"""« Petits classiques » : deux estampes de Hokusai (domaine public) redessinées librement et un bouquet original, dans le style et les couleurs de vague.py.
Pour débuter : de grandes formes en aplats. Les couches de PARTS sont dans l'ordre où on les peint (voir estampes_tutoriels.py). Écrit ensemble-estampes.png. Toiles de 20 x 15 cm (800 x 600)."""
import math

from commun import HERE, at, band, disc, line, oval, path, photograph
from vague import BLUE, FOAM, FRAME, NAVY, PALE, PICTURE, SKY

RED, RED_D, ORANGE, YELLOW = "#BF4630", "#6E2A24", "#E58A4E", "#E3B04B"
PINE, PINE_D, MIST = "#4F8577", "#234F4A", "#CDBFA6"
PINK, VERMILION = "#E9B3A6", "#DB6A45"
W, H = 800, 600


# ---------------------------------------------------------------- L'oiseau et le cerisier (« Bouvreuil et cerisier pleureur », vers 1834)

def blossom(x, y, turn, size) -> tuple[str, str, str]:
    """Une fleur de cerisier : cinq pétales ronds, le cœur rose, les points jaunes."""
    petals_ = "".join(at(0, 0, a, path("M0,0 C-26,-10 -34,-44 -18,-60 C-12,-66 -5,-64 0,-56 C5,-64 12,-66 18,-60 C34,-44 26,-10 0,0z", FOAM)) for a in range(0, 360, 72))
    heart = "".join(at(0, 0, a, path("M0,0 C-10,-8 -9,-24 0,-32 C9,-24 10,-8 0,0z", PINK)) for a in range(0, 360, 72))
    dots = "".join(at(0, 0, a, disc(0, -21, 4, YELLOW)) for a in range(36, 396, 72)) + disc(0, 0, 7, RED)
    return tuple(at(x, y, turn, d, size) for d in (petals_, heart, dots))


def cherry_bud(x, y, turn, size=1.0) -> str:
    return at(x, y, turn, path("M0,0 C-22,-10 -22,-40 0,-52 C22,-40 22,-10 0,0z", PINK) + path("M-13,-10 C-8,-22 8,-22 13,-10 C8,4 -8,4 -13,-10z", RED), size)


blossoms = [blossom(*b) for b in ((612, 142, 10, 1.15), (724, 236, 40, 1.0), (694, 60, -14, .9), (118, 372, 20, 1.05), (212, 494, -10, 1.15), (72, 512, 34, .85), (560, 480, 6, 1.0), (690, 430, 30, .85))]
bloom = lambda k: "".join(b[k] for b in blossoms)
cerisier = dict(
    sky=band(0, 0, 800, 600, BLUE),
    twigs=line("M612,300 C606,240 600,200 612,142 M676,272 C700,220 690,120 694,60 M200,424 C160,410 130,396 118,372 M240,416 C246,450 226,470 212,494 M150,440 C110,460 84,480 72,512 M500,344 C540,380 556,420 560,480 M620,304 C670,340 690,380 690,430 M330,384 C330,430 344,460 350,500 M560,322 C530,280 516,250 520,214 M426,366 L434,410 M740,262 C764,280 772,300 770,332", RED_D, 8),
    branch=path("M-10,470 C90,456 170,436 250,404 C350,366 440,352 530,316 C620,282 700,262 810,196 V232 C720,290 640,312 550,346 C450,384 360,396 268,434 C180,470 90,492 -10,504z", RED_D),
    buds=cherry_bud(350, 494, 176) + cherry_bud(520, 222, -8) + cherry_bud(436, 408, 160, .8) + cherry_bud(770, 330, 150, .9),
    blossoms=bloom(0), blossom_hearts=bloom(1),
    tail=path("M424,268 C470,290 520,330 548,384 L520,392 L508,410 C470,380 420,340 392,300z", NAVY),
    body=path("M232,150 C262,112 330,112 358,154 C400,176 446,232 446,292 C430,344 380,372 326,368 C268,362 226,314 222,256 C220,220 220,182 232,150z", MIST),
    breast=path("M232,176 C250,196 284,196 300,184 C318,226 310,300 340,366 C280,370 226,318 222,256 C220,226 222,200 232,176z", RED),
    wing=path("M330,204 C386,198 440,244 470,322 C424,330 372,318 344,284 C328,262 320,232 330,204z", NAVY), wing_band=line("M346,262 C378,290 412,300 448,300", FOAM, 9),
    cap=path("M222,176 C222,132 256,106 298,110 C334,114 356,136 360,160 C330,152 304,162 288,182 C266,188 240,186 222,176z", NAVY), beak=path("M228,150 C212,152 200,162 194,176 C208,184 224,184 236,176z", YELLOW),
    eye=disc(270, 146, 9, FOAM) + disc(268, 146, 5, NAVY), feet=line("M300,366 L296,392 M344,366 L346,380", YELLOW, 8), blossom_dots=bloom(2))


# ---------------------------------------------------------------- Les coquelicots : un bouquet original, sans symétrie

def curve(points) -> str:
    """Une courbe douce et fermée qui passe par tous les points."""
    n, d = len(points), f"M{points[0][0]:.1f},{points[0][1]:.1f}"
    for i in range(n):
        (ax, ay), (bx, by), (cx, cy), (dx, dy) = (points[(i + k) % n] for k in (-1, 0, 1, 2))
        d += f" C{bx + (cx - ax) / 6:.1f},{by + (cy - ay) / 6:.1f} {cx - (dx - bx) / 6:.1f},{cy - (dy - by) / 6:.1f} {cx:.1f},{cy:.1f}"
    return d + "z"


def folds(turn, r, spread) -> str:
    """Les deux plis d'un pétale."""
    return at(0, 0, turn, line(" ".join(f"M{r * .4 * math.sin(math.radians(a)):.0f},{-r * .4 * math.cos(math.radians(a)):.0f} Q{r * .62 * math.sin(math.radians(a * 1.35)):.0f},{-r * .62 * math.cos(math.radians(a * 1.35)):.0f} {r * .78 * math.sin(math.radians(a * 1.25)):.0f},{-r * .78 * math.cos(math.radians(a * 1.25)):.0f}" for a in (-spread * .38, spread * .3)), RED_D, 4))


def petal(turn, r, spread, colour, phase=0.0) -> str:
    """Un pétale de coquelicot : un large éventail au bord froissé."""
    edge = []
    for k in range(15):
        a = -spread + 2 * spread * k / 14
        reach = r * (.7 + .3 * math.cos(a / spread * math.pi / 2)) * (1 + .035 * math.sin(k * 1.9 + phase) + .02 * math.sin(k * 3.1 + 2 * phase))
        edge.append((reach * math.sin(math.radians(a)), -reach * math.cos(math.radians(a))))
    return at(0, 0, turn, path(curve([(-r * .08, r * .06), (r * .08, r * .06), *reversed(edge)]), colour))


def open_poppy(x, y, turn, r, squash) -> dict[str, str]:
    """De face ou de trois quarts : deux pétales derrière, deux devant, le cœur sombre."""
    place = lambda d: f'<g transform="translate({x},{y}) rotate({turn}) scale(1,{squash})">{d}</g>'
    stamens = "".join(disc(r * .29 * math.cos(math.radians(a)), r * .29 * math.sin(math.radians(a)), r * .028, NAVY) for a in range(0, 360, 24))
    return dict(back=place(petal(-84, r, 72, RED, 1) + petal(92, r * .97, 70, RED, 2.4)), front=place(petal(6, r * .93, 74, VERMILION, .4) + petal(184, r * .9, 78, VERMILION, 3.3)),
                folds=place(folds(6, r * .93, 74) + folds(184, r * .9, 78)), heart=place(disc(0, 0, r * .2, NAVY) + disc(0, 0, r * .11, PINE)), stamens=place(stamens))


def side_poppy(x, y, turn, r) -> dict[str, str]:
    """De profil : une coupe, le pétale du fond, puis deux pétales devant."""
    place = lambda d: at(x, y, turn, d)
    return dict(back=place(petal(0, r * 1.02, 62, RED, 1.2)), front=place(petal(-36, r * .92, 44, VERMILION, 2) + petal(34, r * .86, 46, VERMILION, .3)), folds=place(folds(-36, r * .92, 44) + folds(34, r * .86, 46)), heart=place(oval(0, 4, r * .13, r * .08, PINE_D)))


def blade(x0, y0, cx, cy, x1, y1, w, colour) -> str:
    """Une feuille longue et souple, qui suit la courbe de sa nervure."""
    left, right = [], []
    for k in range(9):
        u = k / 8
        x, y = ((1 - u) ** 2 * p + 2 * u * (1 - u) * q + u * u * e for p, q, e in ((x0, cx, x1), (y0, cy, y1)))
        dx, dy = (2 * (1 - u) * (q - p) + 2 * u * (e - q) for p, q, e in ((x0, cx, x1), (y0, cy, y1)))
        size = w * math.sin(math.pi * min(1, u * .94 + .06)) ** .8 / math.hypot(dx, dy)
        left.append((x - dy * size, y + dx * size)); right.append((x + dy * size, y - dx * size))
    return path(curve(left + right[-2::-1]), colour)


def opening_bud(x, y, turn, size) -> str:
    """Un bouton dressé qui s'ouvre : les pétales rouges sortent de deux sépales verts."""
    return at(x, y, turn, path("M-15,-26 C-30,-52 -24,-80 -8,-88 C-2,-82 4,-84 10,-90 C28,-78 30,-50 15,-26z", RED) + path("M-4,-26 C-14,-50 -8,-72 10,-90 C28,-78 30,-50 15,-26z", VERMILION)
              + path("M0,4 C-26,0 -30,-34 -20,-58 C-10,-46 -2,-36 0,-26 C2,-36 10,-46 20,-58 C30,-34 26,0 0,4z", PINE_D), size)


blooms = [side_poppy(556, 200, 26, 140), side_poppy(196, 372, -50, 128), open_poppy(330, 200, -14, 158, .9), open_poppy(486, 348, 20, 126, .76)]
coquelicots = dict(
    sky=band(0, 0, 800, 600, PALE),
    leaves_back=blade(404, 620, 360, 500, 292, 410, 19, PINE) + blade(424, 620, 540, 500, 610, 400, 21, PINE),
    stems="".join(line(d, PINE, 8) for d in ("M432,620 C420,520 396,430 346,320", "M396,620 C430,500 530,360 551,205", "M446,620 C390,520 270,480 200,376", "M404,620 C430,540 460,490 474,420",
                                               "M388,620 C470,520 660,480 704,330", "M436,620 C360,520 150,480 88,236")),
    leaves=blade(412, 625, 330, 530, 170, 520, 24, PINE_D) + blade(424, 625, 520, 540, 680, 500, 25, PINE_D),
    buds=opening_bud(704, 332, 16, 1.05) + opening_bud(88, 238, -14, .95),
    sides_back=blooms[0]["back"] + blooms[1]["back"], sides_front=blooms[0]["front"] + blooms[1]["front"], sides_folds=blooms[0]["folds"] + blooms[1]["folds"], cups=blooms[0]["heart"] + blooms[1]["heart"],
    big_back=blooms[2]["back"], big_front=blooms[2]["front"], big_folds=blooms[2]["folds"], small_back=blooms[3]["back"], small_front=blooms[3]["front"], small_folds=blooms[3]["folds"],
    hearts=blooms[2]["heart"] + blooms[3]["heart"], stamens=blooms[2]["stamens"] + blooms[3]["stamens"])


# ---------------------------------------------------------------- Les grues (« Umezawa, dans la province de Sagami », vers 1830-1832)

def crane(x, y, size, bowed=False, flip=1) -> dict[str, str]:
    """Une grue debout, ou penchée vers l'eau."""
    legs = line("M-8,40 L-14,96 L-6,150 M16,40 L20,98 L30,150 M-6,150 l-18,6 M-6,150 l16,8 M30,150 l-16,8 M30,150 l18,6", NAVY, 6)
    tail = path("M-24,-12 C-70,-14 -104,14 -112,62 L-92,46 L-90,72 L-70,48 L-64,72 L-44,42 C-22,40 -10,22 -24,-12z", NAVY)
    body = path("M58,-24 C40,-50 -8,-52 -44,-26 C-66,-10 -76,8 -82,26 C-52,20 -40,40 -8,48 C32,54 66,16 58,-24z", FOAM)
    if bowed:
        neck, dark, head, beak, cap = "M44,-14 C84,-26 112,6 104,56 C100,82 108,100 122,106", "M92,2 C106,18 108,40 104,62", (124, 106), "M132,108 L170,130 L128,120z", (124, 98)
    else:
        neck, dark, head, beak, cap = "M42,-16 C86,-40 70,-84 54,-104 C40,-126 52,-150 72,-152", "M72,-62 C68,-80 60,-94 53,-106", (74, -152), "M82,-160 L124,-150 L82,-144z", (72, -163)
    place = lambda d: at(x, y, 0, d, size * flip, size)
    return dict(legs=place(legs), tail=place(tail), body=place(body + line(neck, FOAM, 20) + disc(*head, 14, FOAM)), dark=place(line(dark, NAVY, 13)), beak=place(path(beak, YELLOW)), cap=place(oval(*cap, 11, 6, RED)))


flock = [crane(150, 420, .95), crane(330, 432, .86, True), crane(520, 424, .8, False, -1)]
together = lambda part: "".join(c[part] for c in flock)
grues = dict(
    sky=band(0, 0, 800, 600, SKY), top=band(0, 0, 800, 46, BLUE),
    fuji=path("M150,300 C300,250 430,170 536,72 L552,78 L568,70 L584,76 C640,146 720,196 810,220 V320 H150z", NAVY), snow=path("M452,142 C484,118 512,96 536,72 L552,78 L568,70 L584,76 C604,102 628,126 656,146 L632,142 L620,168 L598,144 L578,178 L556,146 L530,174 L514,144 L486,160z", FOAM),
    hill=path("M330,330 C420,320 470,214 580,210 C680,208 720,280 810,290 V360 H330z", PINE),
    mist=path("M-10,300 C90,270 200,300 300,286 C420,272 520,306 640,288 C710,278 760,290 810,284 V400 H-10z", MIST), mist_edge=line("M-10,300 C90,270 200,300 300,286 C420,272 520,306 640,288 C710,278 760,290 810,284", FOAM, 6),
    meadow=path("M-10,372 C80,330 180,352 260,344 C380,330 450,366 560,346 C660,328 740,352 810,340 V610 H-10z", PINE), bushes="".join(path(f"M{x},{y} C{x + 4},{y - 40} {x + 44},{y - 46} {x + 58},{y - 26} C{x + 90},{y - 44} {x + 124},{y - 24} {x + 124},{y}z", PINE_D) for x, y in ((-20, 366), (614, 352), (706, 372))),
    water=path("M-10,528 C120,500 230,540 380,520 C520,502 640,540 810,508 V610 H-10z", BLUE), ripples=line("M40,566 H170 M250,582 H400 M500,560 H640 M690,584 H780", PALE, 6),
    legs=together("legs"), tails=together("tail"), bodies=together("body"), necks=together("dark"), beaks=together("beak"), caps=together("cap"))

PARTS = {"L'oiseau et le cerisier": cerisier, "Le bouquet de coquelicots": coquelicots, "Les grues": grues}

if __name__ == "__main__":
    x, y, zoom = FRAME
    series = {"La grande vague": f'<g transform="scale({zoom}) translate({-x},{-y})">{PICTURE}</g>'} | {n: "".join(d.values()) for n, d in PARTS.items()}
    page = HERE / "ensemble-estampes.html"
    page.write_text("<!doctype html><meta charset='utf-8'><title>Petits classiques</title><style>body{margin:0;width:1400px;background:#E6E3DE;font-family:Didot,Georgia,serif;color:#2A2A35;text-align:center}svg{display:block;border-radius:2px;box-shadow:2px 3px 4px #0004,12px 18px 26px #0003}"
                    "h1{font-size:58px;font-weight:400;margin:0 0 30px;padding-top:30px}.g{display:grid;grid-template-columns:repeat(2,620px);gap:34px 44px;justify-content:center}b{display:block;font-weight:400;font-size:24px;margin-top:16px}</style>"
                    "<h1>Petits classiques</h1><div class='g'>" + "".join(f'<div><svg viewBox="0 0 800 600" width="620">{d}</svg><b>{n}</b></div>' for n, d in series.items()) + "</div>", encoding="utf-8")
    photograph(page, 1400, 1260)
