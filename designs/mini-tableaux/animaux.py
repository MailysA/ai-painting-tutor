"""Série « Animaux chics », version 2 : un animal centré, l'air sérieux, un accessoire, un fond graphique simple.
Écrit ensemble-animaux.png. Dessins originaux ; fonds unis, larges rayures ou gros pois seulement, jamais de carreaux."""
import re

import westie as w
from commun import HERE, at, background, band, disc, line, mirror, oval, path, photograph
from tropical_2 import BLUE, CREAM, GREEN, ORANGE, PINK, RASPBERRY, RED, SKY
from tropical_3 import SKIN, YELLOW
from westie import INK, SAND, WHITE

RUST, FAWN, CHESTNUT, PEACH = "#C24E1C", "#E3BC8C", "#8A4028", "#E8BE98"


def stripes(ground, colour):
    return background(ground) + "".join(band(x, 0, 100, 800, colour) for x in (0, 200, 400))


def dots(ground, colour, r=34):
    """Gros pois en quinconce, à tamponner avec un bouchon."""
    return background(ground) + "".join(disc(x + (100 if row % 2 else 0), y, r, colour) for row, y in enumerate(range(40, 840, 120)) for x in (0, 200, 400, 600))


def eye(x, y, r=20):
    return disc(x, y, r, INK) + disc(x + 6, y - 7, 6, WHITE)


def nose(y, wide=46):
    return path(f"M300,{y} C{300 + wide},{y} {300 + wide + 8},{y + 26} {300 + wide - 6},{y + 42} C{300 + wide - 18},{y + 60} 316,{y + 66} 300,{y + 66} C284,{y + 66} {300 - wide + 18},{y + 60} {300 - wide + 6},{y + 42} C{300 - wide - 8},{y + 26} {300 - wide},{y} 300,{y}z", INK) + line(f"M282,{y + 17} Q291,{y + 12} 304,{y + 13}", WHITE, 6) + line(f"M300,{y + 66} v32", INK, 8)


# Le westie : fond uni
westie = background(YELLOW) + w.body + w.stripes + w.head + w.shade + w.ears + w.beret + w.beret_more + w.face

# Le corgi : foulard vert
corgi = (stripes(SKY, CREAM) + path("M96,800 C96,660 150,510 300,510 C450,510 504,660 504,800z", ORANGE) + path("M210,800 C216,720 240,660 300,640 C360,660 384,720 390,800z", WHITE)
         + mirror(path("M301,196 C280,192 262,196 246,206 C232,150 202,92 162,62 C126,116 124,204 154,270 C116,314 98,366 108,412 C122,490 206,548 301,556z", ORANGE) + path("M166,108 C146,152 148,208 170,250 C184,232 202,218 222,208 C212,168 192,132 166,108z", PINK))
         + path("M446,270 C484,314 502,366 492,412 C478,490 394,548 300,556 C400,510 446,440 440,360 C438,320 440,290 446,270z", RUST)
         + path("M300,206 C288,310 272,346 236,366 C186,392 186,480 236,520 C270,546 330,546 364,520 C414,480 414,392 364,366 C328,346 312,310 300,206z", WHITE) + mirror(eye(206, 350)) + nose(392)
         + path("M150,572 C240,618 360,618 450,572 L462,610 C420,640 360,660 300,740 C240,660 180,640 138,610z", GREEN) + "".join(disc(x, y, 9, CREAM) for x, y in ((214, 622), (264, 636), (300, 676), (336, 636), (386, 622))))

# Le lapin : lunettes de soleil et col roulé
glasses = mirror(path("M158,372 C196,352 256,356 284,376 C288,430 262,462 224,462 C180,462 154,424 158,372z", RED) + path("M180,388 C206,376 246,378 264,390 C266,422 248,442 224,442 C198,442 180,420 180,388z", INK) + line("M200,396 L212,386", WHITE, 7)) + line("M280,386 Q300,374 320,386", RED, 12)
rabbit = (dots(GREEN, PINK) + path("M92,800 C96,700 170,640 300,640 C430,640 504,700 508,800z", YELLOW) + mirror(path("M301,300 C290,296 280,294 270,294 C282,200 264,84 220,44 C168,74 172,222 210,314 C166,344 144,396 152,448 C162,524 222,570 301,572z", CREAM) + path("M224,92 C196,130 200,226 228,300 C240,292 250,290 252,284 C260,214 250,130 224,92z", PINK))
          + path("M390,314 C434,344 456,396 448,448 C438,524 378,570 300,572 C380,530 420,470 414,400 C410,360 400,336 390,314z", SAND)
          + band(204, 560, 192, 92, YELLOW, 22) + line("M212,606 H388", ORANGE, 8) + path("M420,660 C480,690 506,740 508,800 H440 C446,750 440,700 420,660z", ORANGE) + glasses + path("M278,480 H322 C322,498 312,508 300,512 C288,508 278,498 278,480z", RASPBERRY) + line("M300,512 v24", INK, 7))

# Le chat : paupières lourdes et collier de perles
cat = (stripes(RED, PINK) + mirror(path("M301,214 C276,210 256,214 238,224 L146,96 C126,176 128,252 146,306 C132,360 146,420 188,456 C214,478 232,492 234,520 C238,600 184,640 128,690 C96,720 86,760 84,800 H301z", INK) + path("M160,150 L216,232 C190,244 172,260 160,280 C148,236 150,190 160,150z", RASPBERRY)
       + path("M176,338 L278,350 C276,392 254,410 230,410 C200,410 178,384 176,338z", YELLOW) + path("M218,344 L244,347 C246,376 240,396 231,402 C222,392 216,370 218,344z", INK) + disc(238, 362, 4, WHITE))
       + path("M280,430 H320 C318,446 310,454 300,458 C290,454 282,446 280,430z", PINK) + line("M300,458 v20", RASPBERRY, 6)
       + "".join(disc(x, y, 19, CREAM) for x, y in ((226, 548), (250, 580), (282, 598), (318, 598), (350, 580), (374, 548))) + disc(300, 640, 22, YELLOW))

# Le carlin : un bob jaune
pug = (dots(BLUE, CREAM) + path("M80,800 C84,670 170,590 300,590 C430,590 516,670 520,800z", FAWN) + path("M300,210 C420,210 484,300 482,410 C480,520 400,604 300,604 C200,604 120,520 118,410 C116,300 180,210 300,210z", FAWN)
       + path("M430,270 C470,310 484,360 482,410 C480,520 400,604 300,604 C400,560 446,470 440,380 C438,340 436,300 430,270z", "#C99A66")
       + mirror(path("M150,300 C104,320 84,400 106,452 C146,440 176,392 190,320 C178,304 164,298 150,300z", INK)) + path("M300,410 C370,410 408,450 404,502 C398,560 352,584 300,584 C248,584 202,560 196,502 C192,450 230,410 300,410z", "#4A3B3E")
       + mirror(disc(214, 396, 30, WHITE) + disc(218, 398, 25, INK) + disc(226, 388, 7, WHITE) + path("M180,384 C196,360 236,360 250,388 L250,366 C230,344 194,346 178,366z", FAWN)) + nose(440, 42) + line("M276,350 Q300,334 324,350", "#C99A66", 8)
       + path("M176,250 C176,150 220,104 300,104 C380,104 424,150 424,250z", YELLOW) + path("M176,236 C130,262 106,300 100,330 C220,290 380,290 500,330 C494,300 470,262 424,236 C340,216 260,216 176,236z", YELLOW)
       + path("M372,122 C410,146 424,190 424,240 L384,230 C388,190 386,152 372,122z", ORANGE) + line("M178,238 C260,216 340,216 422,238", ORANGE, 9) + line("M134,642 C220,700 380,700 466,642", RED, 30) + disc(300, 706, 24, YELLOW))

# Le cocker : un gros nœud
cocker = (background(PINK) + path("M92,800 C96,680 170,620 206,500 H394 C430,620 504,680 508,800z", SKIN) + path("M300,150 C396,150 430,230 428,330 C426,450 380,560 300,562 C220,560 174,450 172,330 C170,230 204,150 300,150z", SKIN)
          + path("M300,390 C350,390 384,430 380,482 C376,534 340,560 300,560 C260,560 224,534 220,482 C216,430 250,390 300,390z", PEACH) + path("M300,166 C314,250 322,320 336,392 H264 C278,320 286,250 300,166z", PEACH)
          + mirror(path("M214,176 C150,170 84,290 78,430 C74,520 84,590 112,606 C124,590 134,604 146,618 C160,600 172,608 184,610 C210,570 222,470 210,370 C204,310 210,240 214,176z", CHESTNUT) + line("M118,420 C112,480 118,520 124,556 M160,400 C158,470 164,520 166,566", SKIN, 8) + eye(240, 340)) + nose(410)
          + mirror(path("M300,640 C250,580 180,576 156,600 C146,640 146,690 160,722 C196,736 256,706 300,664z", RED) + line("M190,634 C220,634 246,642 268,652", RASPBERRY, 9)) + disc(300, 652, 32, RASPBERRY))

SERIES = {"Le westie": westie, "Le corgi": corgi, "Le lapin": rabbit, "Le chat": cat, "Le carlin": pug, "Le cocker": cocker}

if __name__ == "__main__":
    page = HERE / "ensemble-animaux.html"
    page.write_text("<!doctype html><meta charset='utf-8'><title>Animaux chics</title><style>body{margin:0;width:1100px;background:#E6E3DE;font-family:Didot,Georgia,serif;color:#2A2A35;text-align:center}svg{display:block;border-radius:2px;box-shadow:inset 0 0 0 1px #0001,2px 3px 4px #0004,12px 18px 26px #0003}"
                    "h1{font-size:58px;font-weight:400;margin:0 0 30px;padding-top:30px}.g{display:grid;grid-template-columns:repeat(3,310px);gap:30px 36px;justify-content:center}b{display:block;font-weight:400;font-size:22px;margin-top:16px}</style>"
                    "<h1>Animaux chics</h1><div class='g'>" + "".join(f'<div><svg viewBox="0 0 600 800" width="310">{d}</svg><b>{n}</b></div>' for n, d in SERIES.items()) + "</div>", encoding="utf-8")
    photograph(page, 1100, 1110)
