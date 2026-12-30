from commun import CREAM, GREEN, PINK, RED, WHITE, at, background, disc, leaf, line, outline, path, sheet, veins

CHERRIES = [(174, 540), (426, 590)]
SQUARE = 100  # 2,5 cm
checks = "".join(f'<rect x="{x * SQUARE}" y="{y * SQUARE}" width="{SQUARE}" height="{SQUARE}" fill="{PINK}"/>' for y in range(8) for x in range(6) if (x + y) % 2)
fruit = "".join(at(x, y, 0, path("M0,-88 C34,-122 122,-104 120,-8 C118,72 62,116 0,114 C-62,116 -118,72 -120,-8 C-122,-104 -34,-122 0,-88z", RED)) for x, y in CHERRIES)
stems = line("M174,456 C184,350 240,256 330,186", GREEN, 13) + line("M426,506 C424,390 392,280 330,186", GREEN, 13)
leaves = leaf(330, 188, -14, GREEN, 1.25) + leaf(330, 188, -158, GREEN, 1.25)
shade = "".join(at(x, y, 0, path("M-92,58 C-40,104 50,104 100,44 C78,98 38,114 0,114 C-42,115 -74,96 -92,58z", "#A3152B")) for x, y in CHERRIES)
light = "".join(at(x, y, 0, line("M-84,-14 C-84,-44 -70,-64 -48,-72", WHITE, 15) + disc(-80, 18, 8, WHITE)) for x, y in CHERRIES)
sheet("cerises", "Cerises", outline(fruit + stems + leaves), [
    ("Le fond", "Couvrez la toile de crème. Laissez sécher.", background(CREAM)),
    ("Le damier", "<b>Au scotch de masquage (2,5 cm) :</b> sur le crème bien sec, cachez une colonne sur deux, puis une rangée sur deux. Peignez les carrés libres en rose, retirez, laissez sécher. Recommencez en décalant d’un carré dans les deux sens.<b>Plus rapide :</b> tamponnez avec une éponge coupée en carré de 2,5 cm.<b>Sans matériel :</b> tracez à la règle, peignez au pinceau plat.", checks),
    ("Les cerises", "Tracez deux ronds avec un petit verre de 6 cm, creusez un peu le haut, puis peignez en rouge.", fruit),
    ("Tiges et feuilles", "Deux tiges qui se rejoignent, puis deux feuilles.", stems + leaves),
    ("Les détails", "L’ombre en bas, le reflet blanc et les nervures.", shade + light + veins(330, 188, -14, CREAM, 1.25) + veins(330, 188, -158, CREAM, 1.25)),
])
