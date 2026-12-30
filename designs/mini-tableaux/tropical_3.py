"""Série « Tropical », version 3, façon atelier débutant. Écrit ensemble-tropical-3.png.

Règles : un seul sujet en gros plan, de grands aplats aux bords souples, peu de couleurs par toile, ni carreaux ni rayures,
et un niveau de difficulté par tableau. Les finitions (ombre ton sur ton, éclat clair, quelques traits) forment une
dernière couche à part, FINISH : le tableau tient déjà sans elles.
"""
import re

from commun import HERE, at, background, band, disc, line, mirror, oval, path, photograph
from tropical import half
from tropical_2 import BLUE, CREAM, GREEN, LEAF, ORANGE, PINK, RASPBERRY, RED, SKY, WINE

YELLOW, SKIN = "#F0B040", "#C07A50"


def frond(x, y, turn, size):
    """Une grande feuille simple : une moitié foncée, une moitié claire, une nervure."""
    return at(x, y, turn, path("M0,0 C-110,-90 -100,-270 0,-400 C100,-270 110,-90 0,0z", GREEN) + path("M0,0 C110,-90 100,-270 0,-400z", LEAF) + line("M0,0 V-340", CREAM, 7), size)


# Niveau 1
boat = (background(PINK) + disc(300, 330, 214, RED) + line("M300,84 V540", WINE, 13) + path("M282,140 C262,270 206,400 116,500 H282z", CREAM) + path("M318,92 C410,220 466,360 482,500 H318z", YELLOW)
        + path("M84,526 H516 C500,600 462,640 420,640 H190 C140,640 100,600 84,526z", WINE) + band(0, 600, 600, 200, BLUE) + path("M0,706 C150,664 300,752 600,690 V800 H0z", SKY))
papaya = (background(PINK) + path("M0,0 H600 V250 C520,330 420,250 330,330 C220,430 130,360 0,470z", GREEN) + at(352, 458, 18, path(half, RASPBERRY), 1.36)
          + at(300, 412, 18, path(half, YELLOW) + at(0, 0, 0, path(half, ORANGE), .86) + path("M0,-110 C50,-66 76,30 66,102 C56,168 24,184 0,184 C-24,184 -56,168 -66,102 C-76,30 -50,-66 0,-110z", RED) + path("M0,-110 C50,-66 76,30 66,102 C56,168 24,184 0,184 C44,140 50,20 0,-110z", RASPBERRY)
               + "".join(oval(x, y, 15, 19, WINE, t) for x, y, t in ((0, -10, 0), (-24, 34, 20), (24, 38, -20), (0, 74, 0), (-34, 92, 20), (34, 96, -20), (0, 134, 0))), 1.36))
# Niveau 2
flamingo = (background(ORANGE) + disc(330, 330, 250, YELLOW) + path("M0,640 C160,600 300,680 600,620 V800 H0z", RED) + frond(60, 830, 8, 1.0)
            + path("M236,800 C230,650 360,540 600,548 V800z", PINK) + path("M380,800 C390,690 480,630 600,632 V800z", RED)
            + line("M330,650 C250,560 300,470 380,410 C470,340 440,196 330,196 C300,196 280,206 264,222", PINK, 76) + oval(282, 224, 72, 56, PINK, -28)
            + path("M236,190 C176,210 140,262 146,330 C200,330 250,300 268,262z", CREAM) + path("M146,330 C142,290 152,258 172,232 L232,300 C206,320 178,330 146,330z", WINE) + disc(296, 208, 13, WINE))
toucan = (background(YELLOW) + path("M600,0 V420 C500,400 520,250 400,210 C300,176 330,60 260,0z", PINK) + frond(520, 850, 20, 1.05)
          + path("M392,560 L470,800 H350 L320,600z", RED) + path("M250,270 C240,130 440,100 482,250 C520,390 520,520 430,650 C330,650 250,560 250,430z", WINE)
          + path("M250,270 C270,200 370,200 384,290 C396,390 330,450 256,440z", CREAM) + path("M286,190 C200,110 40,150 34,316 C34,340 54,344 66,326 C96,284 190,300 292,300z", ORANGE)
          + path("M112,166 C60,196 34,250 34,316 C34,340 54,344 66,326 C76,312 92,304 112,300 C130,250 130,206 112,166z", RED) + disc(338, 232, 32, YELLOW) + disc(338, 232, 15, WINE)
          + path("M0,640 C180,600 380,680 600,610 V662 C380,730 180,650 0,694z", GREEN))
# Niveau 3
bather = (background(PINK) + disc(300, 330, 236, RED) + band(0, 330, 600, 300, BLUE) + path("M0,600 C160,540 420,640 600,560 V800 H0z", YELLOW)
          + path("M92,800 C90,660 150,590 250,566 V470 H350 V566 C450,590 510,660 508,800z", SKIN) + path("M136,800 C150,740 176,690 190,606 L222,594 C224,720 270,760 300,760 C330,760 376,720 378,594 L410,606 C424,690 450,740 464,800z", RED)
          + path("M196,370 C170,470 220,520 196,610 C190,660 240,690 290,672 C350,690 416,650 404,590 C386,520 430,460 404,370z", WINE)
          + path("M40,352 C120,250 480,250 560,352 C500,436 100,436 40,352z", YELLOW) + path("M170,316 C160,170 240,130 300,130 C360,130 440,170 430,316 C360,352 240,352 170,316z", YELLOW) + path("M168,270 C240,306 360,306 432,270 L430,322 C360,358 240,358 170,322z", BLUE))
parrot = (background(BLUE) + disc(330, 330, 240, PINK) + frond(40, 850, 2, 1.15)
          + path("M214,250 C230,90 470,80 500,270 C520,400 600,520 600,800 H210 C190,640 250,520 232,400z", RED) + path("M600,470 C470,500 400,640 410,800 H600z", YELLOW) + path("M600,600 C530,630 490,710 492,800 H600z", GREEN)
          + path("M222,216 C290,170 384,220 372,310 C360,386 280,396 230,356z", CREAM) + path("M236,190 C130,170 76,270 112,410 C140,372 176,360 238,366 C214,310 212,240 236,190z", WINE) + disc(306, 262, 28, YELLOW) + disc(306, 262, 14, WINE))

# Le crabe vu de dessus, sur une assiette bleue. Sans visage : deux yeux courts seulement.
claw = path("M0,30 C-60,10 -92,-60 -70,-130 C-56,-176 -20,-196 14,-204 C-10,-160 -8,-130 6,-104 C22,-126 40,-150 74,-160 C92,-96 72,0 0,30z", RED)
legs = "".join(line(d, RED, w) for d, w in (("M200,470 C120,430 70,450 34,520", 26), ("M206,520 C130,510 90,550 74,630", 24), ("M226,560 C170,580 146,630 156,706", 22)))
crab = (background(PINK) + "".join(band(x, 0, 100, 800, CREAM) for x in (0, 200, 400)) + disc(300, 420, 330, SKY) + disc(300, 420, 318, BLUE) + mirror(legs + line("M214,440 C150,410 120,370 136,300", RED, 40) + at(138, 292, -8, claw, 1.08) + line("M262,392 V352", RED, 14) + disc(262, 346, 15, WINE))
        + path("M300,376 C390,372 470,420 474,474 C470,560 390,616 300,616 C210,616 130,560 126,474 C130,420 210,372 300,376z", RED)
        + path("M300,412 C366,410 424,440 432,476 C390,452 350,446 300,446 C250,446 210,452 168,476 C176,440 234,410 300,412z", ORANGE)
        + disc(520, 742, 116, YELLOW) + disc(520, 742, 90, CREAM) + "".join(at(520, 742, a, path("M0,-12 L-30,-74 Q0,-88 30,-74z", YELLOW)) for a in range(0, 360, 60)))

# Le perroquet est gardé en réserve : trois oiseaux dans la même série, c'était trop.
FINISH = {
    "Le voilier": path("M318,92 C410,220 466,360 482,500 H424 C420,350 380,210 318,92z", ORANGE) + path("M300,84 L352,62 L300,42z", RASPBERRY) + line("M300,42 V84", WINE, 13) + line("M100,556 H500", CREAM, 9),
    "La papaye": at(300, 412, 18, line("M-119,30 C-128,84 -116,130 -92,164", CREAM, 7) + "".join(oval(x - 5, y - 6, 3, 5, PINK) for x, y in ((0, -10), (-24, 34), (24, 38), (0, 74), (-34, 92), (34, 96), (0, 134))), 1.36),
    "Le flamant": line("M448,800 C456,736 514,694 600,692", RASPBERRY, 12) + line("M516,800 C522,772 552,752 600,750", RASPBERRY, 12) + disc(296, 208, 21, CREAM) + disc(296, 208, 13, WINE) + disc(300, 203, 4, CREAM) + line("M206,250 L224,234", WINE, 6)
        + line("M300,596 C286,540 320,496 372,456", CREAM, 7),
    "Le toucan": path("M340,480 C410,450 470,390 490,320 C508,440 494,560 432,640 C380,620 344,560 340,480z", RASPBERRY) + line("M392,520 C430,500 460,466 478,424 M410,572 C440,552 466,520 480,484", WINE, 7) + line("M128,186 C176,154 232,162 270,190", YELLOW, 12)
        + line("M96,302 C130,258 210,252 288,254", WINE, 6) + disc(343, 227, 5, CREAM) + "".join(line(f"M{x},632 v34", ORANGE, 16) for x in (384, 408, 432)),
    "La baigneuse": path("M364,142 C424,170 436,236 431,270 C420,276 408,280 394,284 C404,230 394,176 364,142z", ORANGE) + path("M40,352 C100,436 500,436 560,352 C470,402 130,402 40,352z", ORANGE) + line("M258,424 C240,490 272,540 246,630 M306,426 C310,500 330,560 316,646 M352,424 C350,480 376,530 364,610", RASPBERRY, 8)
        + "".join(disc(x, y, 8, CREAM) for x, y in ((186, 776), (212, 730), (232, 780), (414, 776), (388, 730), (368, 780))),
    "Le crabe": mirror(at(138, 292, -8, path("M-62,-40 C-76,-110 -56,-160 -12,-186 C-36,-136 -38,-90 -30,-20z", ORANGE) + line("M-34,16 Q0,34 34,14", WINE, 7), 1.08) + line("M288,376 C282,340 296,316 280,284", RED, 6) + disc(259, 342, 4, CREAM))
        + path("M136,508 C160,590 230,616 300,616 C370,616 440,590 464,508 C424,566 360,582 300,582 C240,582 176,566 136,508z", RASPBERRY) + "".join(disc(x, y, 9, CREAM) for x, y in ((216, 510), (258, 540), (300, 512), (342, 540), (384, 510))),
}
SERIES = [("Le voilier", 1, boat), ("La papaye", 1, papaya), ("Le flamant", 2, flamingo), ("Le toucan", 2, toucan), ("La baigneuse", 3, bather), ("Le crabe", 3, crab)]
SERIES = [(name, level, drawing + FINISH[name]) for name, level, drawing in SERIES]


def colours(drawing: str) -> list[str]:
    return list(dict.fromkeys(re.findall(r'(?:fill|stroke)="(#[^"]+)"', drawing)))


if __name__ == "__main__":
    page = HERE / "ensemble-tropical-3.html"
    cards = "".join(f'<div><svg viewBox="0 0 600 800" width="310">{d}</svg><b>{n}</b><i>Niveau {level}</i><p>' + "".join(f'<s style="background:{c}"></s>' for c in colours(d)) + "</p></div>" for n, level, d in SERIES)
    page.write_text("<!doctype html><meta charset='utf-8'><title>Tropical</title><style>body{margin:0;width:1100px;background:#F3E3CC;font-family:Didot,Georgia,serif;color:#5A1631;text-align:center}svg{display:block;box-shadow:3px 4px 5px #5A163140,12px 18px 26px #5A163130}h1{font-size:58px;font-weight:400;margin:0 0 26px;padding-top:30px}"
                    ".g{display:grid;grid-template-columns:repeat(3,310px);gap:26px 36px;justify-content:center}b,i{display:block;font-weight:400}b{font-size:22px;margin-top:18px}i{font-size:15px}p{display:flex;justify-content:center;gap:6px;margin:8px 0}s{width:18px;height:18px;border-radius:50%}</style>"
                    f"<h1>Tropical</h1><div class='g'>{cards}</div>", encoding="utf-8")
    photograph(page, 1100, 1190)
    for n, _, d in SERIES:
        print(n, len(colours(d)), "couleurs,", len(re.findall(r"<(?:path|circle|ellipse|rect)", d)), "formes")
