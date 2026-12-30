"""Le westie au béret, redessiné simplement : fond uni, pas de sourire, quelques grandes formes. Écrit westie.png."""
from commun import at, background, disc, line, mirror, outline, path, sheet
from tropical_2 import BLUE, CREAM, PINK, RED
from tropical_3 import YELLOW

WHITE, SAND, INK, DARK_RED = "#FFFDF6", "#E6D3B8", "#2A2A35", "#AB3350"
body = path("M70,800 C76,660 170,580 300,580 C430,580 524,660 530,800z", BLUE)
stripes = line("M150,672 Q300,730 450,672 M100,748 Q300,812 500,748", CREAM, 24)
half = "M301,212 C276,206 256,210 240,222 L128,96 C98,150 98,214 122,268 C100,304 94,350 102,392 L66,424 L106,436 C108,468 118,494 134,516 L108,560 L156,556 C172,588 196,612 222,628 L222,676 L256,652 L272,700 L301,672z"
head = mirror(path(half, WHITE))
shade = path("M478,268 C500,304 506,350 498,392 L534,424 L494,436 C492,468 482,494 466,516 L492,560 L444,556 C428,588 404,612 378,628 L378,676 L344,652 L328,700 L312,684 C400,620 446,540 452,440 C456,380 450,320 478,268z", SAND)
ears = mirror(path("M132,140 L206,226 C176,234 152,248 138,264 C120,222 120,178 132,140z", PINK))
beret = path("M214,226 C176,168 226,112 314,110 C404,108 444,152 410,232 C346,218 274,214 214,226z", RED) + line("M312,110 L322,82", RED, 16)
beret_more = path("M410,232 C444,152 404,108 314,110 C376,128 396,170 376,224z", DARK_RED)
face = path("M300,432 C250,410 206,440 192,500 L214,498 L204,548 L236,536 L240,590 L274,566 L300,612 L326,566 L360,590 L364,536 L396,548 L386,498 L408,500 C394,440 350,410 300,432z", SAND) + mirror(disc(222, 372, 20, INK) + disc(228, 365, 6, WHITE)) + path("M300,420 C342,420 354,442 344,462 C332,484 316,492 300,492 C284,492 268,484 256,462 C246,442 258,420 300,420z", INK) + line("M300,492 V532", INK, 8) + line("M280,438 Q290,432 304,433", WHITE, 6)

if __name__ == "__main__":
    sheet("westie", "Le westie au béret", outline(body + head) + head + outline(beret + face).split("/>", 1)[1], [
        ("Le fond", "Couvrez la toile de jaune, en deux couches. Rien d’autre derrière.", background(YELLOW)),
        ("La marinière", "Les épaules en bleu, puis deux larges lignes crème.", body + stripes),
        ("La tête", "Une grande forme blanche. Tirez quelques pointes vers l’extérieur pour les poils.", head),
        ("L’ombre", "Le côté droit en beige, puis l’intérieur des oreilles en rose.", shade + ears),
        ("Le béret", "Une forme rouge, puis le côté droit en framboise.", beret + beret_more),
        ("Le regard", "Le museau beige en pointes, deux yeux, la truffe et un seul trait dessous.", face),
    ])
