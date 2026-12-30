"""Mini-tableau « Citrons » (15 x 20 cm), dessiné par couches : une étape = une couche de plus.

    python designs/mini-tableaux/citrons.py      écrit citrons.html ; la planche citrons.png en est la capture
"""
import math
import re
from pathlib import Path

HERE = Path(__file__).parent
CM = 40  # unités du dessin par centimètre
COIN = 1.625 * CM  # une pièce de 1 centime : la largeur d'une vague
ACROSS, DOWN = 7, 10
X0, Y0 = (15 * CM - ACROSS * COIN) / 2, (20 * CM - DOWN * COIN) / 2
CREAM, PINK, YELLOW, OCHRE, GREEN, RED, WHITE = "#FBF1DC", "#F4A9BC", "#F7C93B", "#E39F1E", "#2F6B4A", "#D7263D", "#FFFDF6"
LEMON = ("M-138,6 C-134,-12 -118,-18 -108,-26 C-86,-70 -40,-92 12,-88 C60,-84 92,-54 108,-26 C120,-20 138,-14 140,2 "
         "C138,16 122,20 110,26 C92,62 54,88 4,90 C-46,90 -88,66 -108,28 C-120,22 -136,18 -138,6z")
LEMONS = [(248, 318, -24), (356, 506, 18)]
LEAVES = [(322, 246, -40, 1), (306, 234, -148, .78), (424, 424, -24, .66), (236, 652, 4, .72)]
FLOWERS = [(158, 480, 58, RED), (438, 270, 52, PINK), (194, 652, 50, RED)]


def edge() -> str:
    r = COIN / 2
    turn = [f"a{r},{r} 0 0 1 {dx},{dy}" for dx, dy, n in ((COIN, 0, ACROSS), (0, COIN, DOWN), (-COIN, 0, ACROSS), (0, -COIN, DOWN)) for _ in range(n)]
    return f"M{X0},{Y0} {' '.join(turn)}z"


def at(x, y, a, inside, s=1) -> str:
    return f'<g transform="translate({x},{y}) rotate({a}) scale({s})">{inside}</g>'


def flower(x, y, r, colour) -> str:
    petals = "".join(f'<circle cx="{x + r * .56 * math.cos(k * 1.2566 - 1.57):.1f}" cy="{y + r * .56 * math.sin(k * 1.2566 - 1.57):.1f}" r="{r * .42:.1f}"/>' for k in range(5))
    return f'<g fill="{colour}">{petals}<circle cx="{x}" cy="{y}" r="{r * .4}"/></g>'


def coins() -> str:
    def coin(x, y, face):
        return (f'<circle cx="{x}" cy="{y}" r="{COIN / 2}" fill="#C9793F" stroke="#8F4E22" stroke-width="3"/><circle cx="{x}" cy="{y}" r="{COIN / 2 - 7}" fill="none" stroke="#E2A06C" stroke-width="2"/>'
                f'<text x="{x}" y="{y + 11}" font-family="Helvetica" font-weight="700" font-size="30" text-anchor="middle" fill="#6E3914">{face}</text>')
    w, h = ACROSS * COIN, DOWN * COIN
    return (f'<rect x="{X0}" y="{Y0}" width="{w}" height="{h}" fill="none" stroke="#777" stroke-width="2.5" stroke-dasharray="10 8"/>'
            f'<path d="{edge()}" fill="none" stroke="#333" stroke-width="4"/>' + coin(X0 + COIN * 2.5, Y0, "1c") + coin(X0 + w, Y0 + COIN * 3.5, "1c"))


FRAME = f'<path d="M0,0H600V800H0z {edge()}" fill-rule="evenodd" fill="{PINK}"/>'
SHAPES = "".join(at(*p, f'<path d="{LEMON}" fill="{YELLOW}"/>') for p in LEMONS)
PLANTS = "".join(at(x, y, a, f'<path d="M0,0 C30,-52 104,-58 150,-6 C104,34 34,38 0,0z" fill="{GREEN}"/>', s) for x, y, a, s in LEAVES) + "".join(flower(*f) for f in FLOWERS)
DETAILS = ("".join(at(*p, f'<path d="M-100,38 C-54,80 50,80 102,36 C74,92 -54,112 -100,38z" fill="{OCHRE}"/><path d="M-76,-32 C-56,-58 -28,-66 2,-65" stroke="{WHITE}" stroke-width="11" fill="none" stroke-linecap="round"/>'
                          + "".join(f'<circle cx="{x}" cy="{y}" r="4.5" fill="{OCHRE}"/>' for x, y in ((34, -22), (62, 2), (10, 8), (-34, 14), (-6, -32)))) for p in LEMONS)
           + "".join(at(x, y, a, f'<path d="M{44 if i == 3 else 16},-3 C64,-14 98,-14 128,-6 M62,-11 L76,-30 M92,-12 L106,-28 M66,-10 L80,10 M96,-11 L108,6" stroke="{CREAM}" stroke-width="5" fill="none" stroke-linecap="round"/>', s)
                     for i, (x, y, a, s) in enumerate(LEAVES))
           + "".join(f'<circle cx="{x}" cy="{y}" r="{r * .24}" fill="{YELLOW}"/>' for x, y, r, _ in FLOWERS))
BASE = f'<rect width="600" height="800" fill="{CREAM}"/>'
STEPS = [
    ("Le fond", "Couvrez toute la toile de crème, puis laissez sécher.", BASE),
    ("Les vagues", "Au crayon, un rectangle à 1,8 cm du bord. Posez une pièce de 1 centime à moitié dessus et tracez l’extérieur. Décalez, recommencez.", BASE + coins()),
    ("Le bord rose", "Peignez dehors : suivez d’abord les vagues au petit pinceau rond, puis remplissez au plat.", BASE + FRAME),
    ("Les citrons", "Deux grandes formes jaunes. Passez deux couches fines.", BASE + FRAME + SHAPES),
    ("Feuilles et fleurs", "Les feuilles, puis cinq petits ronds par fleur.", BASE + FRAME + SHAPES + PLANTS),
    ("Les détails", "Ombre, reflet, nervures et cœur des fleurs.", BASE + FRAME + SHAPES + PLANTS + DETAILS),
]


def card(title: str, text: str, drawing: str) -> str:
    return f'<div><svg viewBox="0 0 600 800" width="186">{drawing}</svg><b>{title}</b><p>{text}</p></div>'


outline = re.sub(r'fill="#[^"]+"', 'fill="#fff" stroke="#333" stroke-width="3"', f'<path d="{edge()}" fill="#fff"/>' + SHAPES + PLANTS)
# les ronds d'une fleur se recouvrent : seul le contour extérieur est à décalquer
outline = re.sub(r'<g fill="#fff" stroke="#333" stroke-width="3">(.*?)</g>', r'<g fill="#333" stroke="#333" stroke-width="6">\1</g><g fill="#fff">\1</g>', outline)
cards = [card("À décalquer", "Le modèle à imprimer, si vous préférez ne rien tracer.", f'<rect width="600" height="800" fill="#fff"/>{outline}')]
cards += [card(f"{i}. {t}", d, s) for i, (t, d, s) in enumerate(STEPS, 1)]
(HERE / "citrons.html").write_text(
    '<!doctype html><meta charset="utf-8"><title>Citrons</title><style>body{margin:0;padding:32px;background:#FDF8EE;font-family:Helvetica;color:#17193A;display:flex;gap:18px}'
    'div{width:186px}svg{border-radius:4px;box-shadow:0 6px 16px #0003}b{display:block;margin-top:14px;font-size:15px}p{margin:4px 0;font-size:13px;line-height:1.35;color:#55566F}</style>' + "".join(cards), encoding="utf-8")
