from commun import CREAM, GREEN, INK, OCHRE, WHITE, YELLOW, background, disc, leaf, line, outline, path, sheet, veins

SKY, ORANGE, BROWN, BLUE = "#8FD0CB", "#F0782E", "#8A4B2A", "#2E6FB7"
sun = disc(290, 340, 225, YELLOW)
branch = path("M-10,622 C160,590 380,640 610,596 L610,640 C380,690 160,640 -10,668z", BROWN)
LEAVES = [(66, 632, 100, .9), (410, 644, 98, .9), (520, 632, 78, .9), (508, 616, -58, .72)]
leaves = "".join(leaf(x, y, a, GREEN, s) for x, y, a, s in LEAVES)
body = path("M216,222 C262,160 384,178 394,284 C402,360 384,400 374,456 C358,548 304,604 244,612 L196,742 C186,762 128,744 134,720 L162,570 C124,470 150,306 216,222z", INK)
chest = path("M322,232 C376,226 398,272 392,326 C388,384 372,420 330,424 C280,424 262,372 272,318 C278,270 292,236 322,232z", CREAM)
beak = path("M372,236 C430,176 548,196 572,326 C576,350 560,356 548,342 C500,322 440,334 390,334 C380,300 376,270 372,236z", ORANGE)
under = path("M390,334 C440,334 500,322 548,342 C512,374 440,382 388,360z", OCHRE)
tip = path("M530,246 C554,268 568,296 572,326 C576,350 560,356 548,342 C540,338 532,336 524,335 C540,306 542,276 530,246z", INK)
eye = disc(330, 282, 27, BLUE) + disc(330, 282, 15, INK) + disc(336, 276, 5, WHITE)
wing = line("M196,360 C176,430 190,500 238,548 M226,372 C210,430 222,484 262,520 M256,390 C246,430 254,464 284,490", "#4A5078", 7)
feet = line("M268,604 l-8,30 M290,600 l-2,34 M312,592 l6,34", ORANGE, 11)
sheet("toucan", "Toucan", outline(sun + leaves + branch + body + chest + beak + under + tip + eye), [
    ("Le fond", "Couvrez la toile de bleu turquoise clair. Laissez sécher.", background(SKY)),
    ("Le soleil", "Tracez un grand rond de 11 cm avec un bol, et peignez-le en jaune.", sun),
    ("La branche", "Une bande brune un peu ondulée, puis les feuilles.", leaves + branch),
    ("Le toucan", "Le corps en noir, d’un seul bloc, puis la gorge crème.", body + chest),
    ("Le bec", "L’orange en haut, l’ocre en dessous, la pointe noire en dernier.", beak + under + tip),
    ("Les détails", "L’œil, les plumes de l’aile, les pattes et les nervures.", eye + wing + feet + "".join(veins(x, y, a, "#A9D19A", s) for x, y, a, s in LEAVES)),
])
