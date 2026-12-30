"""Les 6 tutoriels « Dolce vita » : les textes (français ¦ anglais) et ce que chaque petite image ajoute.

Lu par scripts/mini_courses.py, qui en fait des tutoriels de l'application. Une étape = S(...), une petite image = (texte, dessin).
"""
import re

import dolce_vita as v
import grande_tablee as g
from commun import band, disc, line, oval, path
from dolce_vita import parts
from grande_tablee import BLUSH, BUTTER, COBALT, COFFEE, CREAM, FOREST, GOLD, OLIVE, SILVER, SKIN, SKIN_DARK, STRIPE, TOMATO, WINE, shade

C = {  # clé -> (couleur visée, nom)
    "wine": (WINE, "bordeaux ¦ burgundy"), "stripe": (STRIPE, "bordeaux clair ¦ lighter burgundy"), "tomato": (TOMATO, "rouge tomate ¦ tomato red"), "deep_tomato": (v.DARK_TOMATO, "rouge brique ¦ brick red"),
    "dark_red": ("#B52F20", "rouge foncé ¦ dark red"), "blush": (BLUSH, "rose poudré ¦ powder pink"), "rose": ("#DE8F87", "vieux rose ¦ dusty pink"), "butter": (BUTTER, "jaune beurre ¦ butter yellow"),
    "gold": (GOLD, "ocre doré ¦ golden ochre"), "cream": (CREAM, "crème ¦ cream"), "sand": ("#E8CFAE", "sable ¦ sand"), "olive": (OLIVE, "vert olive ¦ olive green"), "forest": (FOREST, "vert sapin ¦ dark green"),
    "cobalt": (COBALT, "bleu cobalt ¦ cobalt blue"), "navy": ("#1D3775", "bleu nuit ¦ navy blue"), "coffee": (COFFEE, "brun café ¦ coffee brown"), "skin": (SKIN, "peau dorée ¦ golden skin"),
    "skin_dark": (SKIN_DARK, "ombre de peau ¦ skin shadow"), "silver": (SILVER, "gris-bleu clair ¦ pale blue-grey"), "platter": ("#A3B7BE", "gris-bleu ¦ blue-grey"),
    "orange": ("#E58A35", "orange ¦ orange"), "steel_light": (v.STEEL_LIGHT, "gris clair ¦ light grey"), "steel_dark": (v.STEEL_DARK, "gris foncé bleuté ¦ dark blue-grey"), "brown": ("#8C6A5C", "brun clair ¦ light brown"), "glass": (v.GLASS, "bleu clair ¦ light blue"), "glass_dark": ("#5A79BD", "bleu moyen ¦ mid blue"), "amber": (v.AMBER, "abricot ¦ apricot"), "ice_light": ("#F7C48C", "pêche ¦ peach"), "ice": ("#EF7F62", "corail ¦ coral"),
}
DRY = {
    "touch_dry": "Une couche fine sèche en 10 à 20 minutes. Touchez dans un coin : rien ne doit coller. ¦ A thin coat dries in 10 to 20 minutes. Touch a corner: nothing should feel sticky.",
    "fully_dry": "Attendez au moins 30 minutes, ou séchez au sèche-cheveux tiède. La suite se pose sur une peinture bien sèche. ¦ Wait at least 30 minutes, or use a hairdryer on low. The next step needs fully dry paint.",
}


def S(title, goal, area, brush, technique, colours, images, do, expect, mistakes, wait="touch_dry", tools=(), sketch=False):
    return dict(title=title, objective=goal, area=area, brush=brush, technique=technique, colours=colours.split(), images=images, instructions=do, expected=expect,
                mistakes=mistakes, wait=wait, drying=DRY.get(wait, ""), tools=list(tools), sketch=sketch)


# ---------------------------------------------------------------- étapes communes

FLAT = "Aplat ¦ Flat colour"
TAPE = "Scotch de masquage ¦ Masking tape"


def base(colour, name_fr, name_en, drawing):
    return S(f"Le fond {name_fr} ¦ The {name_en} background", "Une couleur unie sur toute la toile, bords compris. ¦ One even colour over the whole canvas, edges included.",
             "Toute la toile et ses quatre côtés. ¦ The whole canvas and its four sides.", "flat", FLAT, colour, [(f"Tout en {name_fr} ¦ All {name_en}", drawing)],
             [f"Préparez une bonne quantité de {name_fr} : il est difficile de refaire exactement la même couleur. ¦ Mix plenty of {name_en}: it is hard to match the same colour twice.",
              "Au pinceau plat, peignez de longs traits dans le même sens, d'un bord à l'autre. ¦ With the flat brush, paint long strokes in one direction, from edge to edge.",
              "Peignez aussi les côtés de la toile : le tableau s'accroche sans cadre. ¦ Paint the sides of the canvas too: it can then hang without a frame.",
              "Laissez sécher, puis passez une deuxième couche dans l'autre sens. ¦ Let it dry, then add a second coat in the other direction."],
             "Un fond uni, où l'on ne voit plus la toile blanche. ¦ An even background with no white canvas showing.",
             ["Trop d'eau rend la couche transparente : gardez une peinture crémeuse. ¦ Too much water makes the coat see-through: keep the paint creamy."], "fully_dry")


def wall_stripes(drawing, extra=(), more=()):
    return S("Les rayures du mur ¦ The striped wall", "Des rayures ton sur ton, très discrètes, qui donnent un air de papier peint. ¦ Subtle tone-on-tone stripes that look like wallpaper.",
             "Tout le mur, de haut en bas. ¦ The whole wall, from top to bottom.", "flat", TAPE, "stripe" + "".join(f" {c}" for c, _ in extra), [("Une bande sur deux, un peu plus claire ¦ Every other band, slightly lighter", drawing), *more],
             ["Collez des bandes de scotch de masquage verticales de 1,25 cm, espacées de 1,25 cm. ¦ Stick vertical strips of 1.25 cm masking tape, 1.25 cm apart.",
              "Passez d'abord un peu de bordeaux du fond sur les bords du scotch : la rayure ne bavera pas. ¦ First brush a little of the background burgundy along the tape edges: the stripe will not bleed.",
              "Peignez les espaces libres en bordeaux clair. ¦ Paint the gaps in lighter burgundy.",
              "Retirez le scotch doucement, avant que la peinture soit complètement sèche. ¦ Peel the tape off gently before the paint is completely dry.", *[t for _, t in extra]],
             "Des rayures droites que l'on devine à peine. ¦ Straight stripes you can only just see.",
             ["Une rayure trop claire attire l'œil : elle doit rester très proche du fond. ¦ A stripe that is too light steals the show: keep it very close to the background."], "fully_dry", ["masking_tape"])


def wide_stripes(x, y, colour, cloth_colour, name_fr, name_en, title):
    return S(title, "Trois larges rayures, comme une nappe de vacances. ¦ Three wide stripes, like a holiday tablecloth.",
             "Toute la toile, de haut en bas : 6 bandes de 2,5 cm. ¦ The whole canvas, top to bottom: 6 bands of 2.5 cm.", "flat", TAPE, colour,
             [("Une bande sur deux ¦ Every other band", "".join(band(x + i, y, 100, 900, cloth_colour) for i in (0, 200, 400)))],
             ["Tous les 2,5 cm, faites une petite marque au crayon en haut et en bas de la toile. ¦ Every 2.5 cm, make a small pencil mark at the top and bottom of the canvas.",
              "Collez du scotch de masquage le long des marques, pour cacher une bande sur deux. ¦ Stick masking tape along the marks to cover every other band.",
              "Passez un peu de la couleur du fond sur les bords du scotch, pour éviter les bavures. ¦ Brush a little background colour along the tape edges to prevent bleeding.",
              f"Peignez les bandes libres en {name_fr}, puis retirez doucement le scotch. ¦ Paint the open bands {name_en}, then gently peel off the tape.",
              "Pressé ? Gardez le fond uni : le tableau marche aussi. ¦ In a hurry? Keep the plain background: the painting works too."],
             "Des rayures larges et droites, en une seule fois. ¦ Wide, straight stripes in a single round.",
             ["Coller le scotch sur une peinture encore fraîche l'arrache : attendez vraiment. ¦ Tape on fresh paint pulls it off: do wait."], "fully_dry", ["masking_tape"])


def transfer(dark, what_fr, what_en):
    tool = ("de la craie blanche", "white chalk") if dark else ("un crayon à papier gras", "a soft pencil")
    return S("Reporter le dessin ¦ Transfer the drawing", f"Placer {what_fr} au bon endroit, sans savoir dessiner. ¦ Put {what_en} in the right place, no drawing skills needed.",
             "Toute la toile. ¦ The whole canvas.", "detail", "Décalque ¦ Tracing", "", [("Le modèle reporté sur la toile ¦ The model transferred to the canvas", "TRACE")],
             ["Imprimez le modèle à 100 %, sans ajustement : il fait la taille de la toile, 15 × 20 cm. ¦ Print the model at 100%, with no scaling: it is the size of the canvas, 15 × 20 cm.",
              f"Frottez {tool[0]} sur tout le dos de la feuille. ¦ Rub {tool[1]} all over the back of the sheet.",
              "Posez la feuille sur la toile, craie ou crayon contre la peinture, et fixez-la avec du scotch de masquage. ¦ Lay the sheet on the canvas, rubbed side down, and hold it with masking tape.",
              "Repassez les traits au stylo, sans trop appuyer, puis soulevez la feuille. ¦ Go over the lines with a pen, not too hard, then lift the sheet."],
             "Des traits fins qui montrent où va chaque forme. ¦ Thin lines that show where each shape goes.",
             ["Imprimer en « ajusté à la page » change la taille : vérifiez que le cadre mesure 15 cm de large. ¦ Printing with “fit to page” changes the size: check that the frame is 15 cm wide."], None, ["masking_tape"], sketch=True)


def inside(piece):
    """L'enveloppe d'un groupe (position) et ses éléments."""
    head, body = re.match(r"(<g[^>]*>)(.*)</g>$", piece, re.S).groups()
    return head, re.findall(r"<(?:path|circle|ellipse|rect)[^>]*/>", body)


def pick(pieces, *keep):
    return "".join(head + "".join(items[i] for i in keep) + "</g>" for head, items in map(inside, pieces))


def two_tone(pieces):
    """Feuilles : d'abord en vert foncé, puis la moitié en olive."""
    return pick(pieces, 0), pick(pieces, 1)


LEAF_TIP = "Peignez chaque feuille en vert sapin. Une fois sec, repassez la moitié du haut en olive. ¦ Paint each leaf dark green. Once dry, go over the top half in olive."
TUTORIELS = []


def tutoriel(slug, title, subject, difficulty, reasons, level, colours, where, texts, steps):
    x, y, zoom, model = v.TABLEAUX[slug]
    TUTORIELS.append(dict(slug=slug, title=title, subject=subject, difficulty=difficulty, reasons=reasons, level=level, colours=colours.split(), where=where, texts=texts, steps=steps, frame=(x, y, zoom), model=model, C=C, collection="dolce_vita"))


# ---------------------------------------------------------------- 1. La femme au chapeau

w = v.w
hh, hat = inside(g.hat)
H = lambda *k: hh + "".join(hat[i] for i in k) + "</g>"
dots, pearls, rings = v.jewels[:6], v.jewels[6:12], v.jewels[12:]
tutoriel("femme-au-chapeau", "La femme au chapeau ¦ Woman in a hat", "Une femme élégante sous un grand chapeau de paille ¦ An elegant woman under a wide straw hat", 3,
    ["Peu de formes, mais un visage à placer avec soin. ¦ Few shapes, but a face to place with care.", "Les ombres se peignent en aplats, sans dégradé. ¦ Shadows are flat shapes, with no blending."], "beginner",
    "wine stripe coffee skin skin_dark cobalt tomato butter gold cream",
    dict(wine="le mur ¦ the wall", stripe="les rayures ¦ the stripes", coffee="les cheveux ¦ the hair", skin="le visage et les épaules ¦ the face and shoulders", skin_dark="les ombres de la peau ¦ the skin shadows", cobalt="la robe ¦ the dress",
         tomato="la bouche et le ruban ¦ the lips and hatband", butter="le chapeau et les perles ¦ the hat and beads", gold="l'ombre du chapeau ¦ the hat shadow", cream="les pois et les coutures ¦ the dots and stitches"),
    dict(composition="Un buste de face, coupé par un très grand chapeau en biais. ¦ A front-facing bust, cut by a very wide tilted hat.", foreground="Le chapeau de paille et le visage. ¦ The straw hat and the face.",
         middle="Les cheveux, les épaules et la robe à pois. ¦ The hair, shoulders and polka-dot dress.", background="Un mur bordeaux rayé. ¦ A striped burgundy wall.", light="La lumière vient d'en haut, à gauche. ¦ Light comes from the upper left.",
         shadows="Le chapeau cache les yeux et assombrit le haut du visage. ¦ The hat hides the eyes and darkens the top of the face.", harmony="Le jaune et le bleu ressortent sur le bordeaux. ¦ Yellow and blue stand out against burgundy.",
         details="La bouche rouge attire l'œil : soignez ses bords. ¦ The red lips catch the eye: take care with their edges."),
    [base("wine", "bordeaux", "burgundy", band(0, 0, 600, 800, WINE)), wall_stripes(v.wall(0, 0, 600, 800)), transfer(True, "le chapeau et le visage", "the hat and the face"),
     S("Cheveux et peau ¦ Hair and skin", "Poser les grandes formes du personnage. ¦ Lay in the big shapes of the figure.", "Au centre, sous la ligne du chapeau, jusqu'en bas de la toile. ¦ In the centre, below the hat line, down to the bottom edge.", "round", FLAT, "coffee skin skin_dark",
       [("Les cheveux ¦ The hair", w[0]), ("Le visage et les épaules ¦ The face and shoulders", w[1] + w[3]), ("L'ombre du cou ¦ The neck shadow", w[2] + w[3])],
       ["Peignez les cheveux en brun café, d'un seul bloc de chaque côté du visage. ¦ Paint the hair coffee brown, one solid shape on each side of the face.", "Peignez le visage, le cou et les épaules en peau dorée. ¦ Paint the face, neck and shoulders golden.",
        "Laissez sécher, puis passez une deuxième couche : la peau doit cacher le bordeaux. ¦ Let it dry, then add a second coat: the skin must hide the burgundy.", "Sous le menton, peignez l'ombre du cou en forme de croissant. ¦ Below the chin, paint the neck shadow as a crescent."],
       "Une silhouette simple, sans traits du visage. ¦ A simple figure with no features yet.", ["Ne cherchez pas à fondre l'ombre : un bord net donne le style. ¦ Do not blend the shadow: the crisp edge makes the style."]),
     S("La robe ¦ The dress", "Une forme bleue franche qui réveille le bordeaux. ¦ A bold blue shape to wake up the burgundy.", "En bas, sur 2 cm de haut, entre les deux épaules. ¦ At the bottom, 2 cm high, between the shoulders.", "round", FLAT, "cobalt", [("La robe bleue ¦ The blue dress", v.dress)],
       ["Suivez d'abord l'arrondi du décolleté avec la pointe du pinceau rond. ¦ First follow the curve of the neckline with the tip of the round brush.", "Remplissez en bleu cobalt jusqu'au bas de la toile. ¦ Fill in with cobalt blue down to the bottom edge.", "Passez une deuxième couche si l'on voit la peau dessous. ¦ Add a second coat if the skin shows through."],
       "Une robe unie, au décolleté bien rond. ¦ A plain dress with a smooth round neckline.", ["Le bleu est très fort : lavez bien le pinceau avant la couleur suivante. ¦ Blue is very strong: wash the brush well before the next colour."]),
     S("Le visage ¦ The face", "Trois formes suffisent : une ombre, un nez, une bouche. ¦ Three shapes are enough: a shadow, a nose, a mouth.", "Le visage, au centre de la toile. ¦ The face, in the centre.", "detail", "Trait fin ¦ Fine line", "skin_dark tomato wine",
       [("L'ombre du chapeau ¦ The hat's shadow", v.face[0]), ("Le nez, d'un seul trait ¦ The nose, in one line", v.face[1]), ("La bouche ¦ The lips", v.face[2] + v.face[3])],
       ["Peignez le haut du visage en ombre de peau : c'est l'ombre du chapeau. ¦ Paint the top of the face in skin shadow: this is the hat's shadow.", "Avec la même couleur un peu diluée, tracez le nez d'un seul trait en forme de L. ¦ With the same colour, slightly thinned, draw the nose as one L-shaped line.",
        "Peignez les lèvres en rouge tomate : deux petites bosses en haut, un arrondi en bas. ¦ Paint the lips tomato red: two small bumps on top, one curve below.", "Une fois sec, séparez les lèvres d'un trait bordeaux très fin. ¦ Once dry, separate the lips with a very thin burgundy line."],
       "Un visage calme et mystérieux, sans yeux. ¦ A calm, mysterious face with no eyes.", ["Une bouche trop grande change tout le visage : restez à l'intérieur du trait. ¦ Lips that are too big change the whole face: stay inside the line."]),
     S("Le grand chapeau ¦ The wide hat", "La pièce maîtresse du tableau : de la paille en deux tons et un ruban rouge. ¦ The star of the painting: two-tone straw and a red band.", "En haut, d'un bord à l'autre de la toile. ¦ At the top, from one edge to the other.", "flat", "Deux tons ¦ Two tones", "butter gold tomato cream",
       [("La paille en jaune beurre ¦ The straw in butter yellow", H(0, 3)), ("Les ombres ocre ¦ The ochre shadows", H(1, 3, 4)), ("Le ruban et les coutures ¦ The band and stitches", H(2, 3, 4, *range(5, len(hat))))],
       ["Peignez le chapeau entier en jaune beurre, en deux couches : le jaune couvre mal. ¦ Paint the whole hat butter yellow, in two coats: yellow covers poorly.", "Une fois sec, ajoutez l'ocre doré sous le bord et sur le côté droit du haut. ¦ Once dry, add golden ochre under the brim and on the right side of the crown.",
        "Peignez le ruban en rouge tomate, d'un geste courbe. ¦ Paint the band tomato red, in one curved move.", "Au pinceau fin, posez six petites coutures crème le long du bord. ¦ With the detail brush, add six small cream stitches along the brim."],
       "Un chapeau qui semble pencher vers la gauche et sortir de la toile. ¦ A hat that tilts to the left and runs off the canvas.", ["Le jaune sur le bordeaux devient terne en une seule couche : posez d'abord une couche crème si besoin. ¦ Yellow over burgundy looks dull in one coat: start with a cream coat if needed."]),
     S("Bijoux et pois ¦ Jewels and dots", "Les petites touches qui donnent l'élégance. ¦ The small touches that bring elegance.", "Les oreilles, le cou et la robe. ¦ The ears, neck and dress.", "round", "Points au manche ¦ Handle dots", "gold coffee butter cream",
       [("Les boucles d'oreilles ¦ The earrings", "".join(rings)), ("Le collier ¦ The necklace", "".join(pearls)), ("Les pois de la robe ¦ The dots on the dress", "".join(dots))],
       ["Peignez deux ronds ocre pour les boucles, puis un petit rond café au milieu. ¦ Paint two ochre circles for the earrings, then a small coffee circle inside.", "Trempez le bout du manche d'un pinceau dans le jaune beurre et posez six perles, en suivant le cou. ¦ Dip the end of a brush handle in butter yellow and place six beads along the neck.",
        "Faites de même en crème pour les pois de la robe. ¦ Do the same in cream for the dots on the dress.", "Signez en bas dans un coin : votre tableau est terminé. ¦ Sign in a bottom corner: your painting is finished."],
       "Des points bien ronds et réguliers. ¦ Neat, even dots.", ["Rechargez le manche à chaque point : sinon ils deviennent de plus en plus petits. ¦ Reload the handle for each dot, or they get smaller and smaller."])])

# ---------------------------------------------------------------- 2. La fenêtre sur la mer

seen, sill = v.seen, v.sill
tutoriel("fenetre-sur-la-mer", "La fenêtre sur la mer ¦ Window on the sea", "Un coucher de soleil et un voilier vus d'une fenêtre en arche ¦ A sunset and a sailing boat seen from an arched window", 1,
    ["De grandes formes simples, sur un mur uni. ¦ Large, simple shapes on a plain wall.", "Les lignes droites se font au scotch. ¦ The straight lines are made with tape."], "beginner",
    "wine cream blush tomato cobalt glass forest olive butter coffee gold sand",
    dict(wine="le mur ¦ the wall", cream="le cadre et une voile ¦ the frame and one sail", blush="le ciel ¦ the sky", tomato="le soleil ¦ the sun", cobalt="la mer ¦ the sea", glass="l'eau devant ¦ the water in front", forest="la colline de gauche ¦ the left hill", olive="la colline de droite ¦ the right hill",
         butter="l'autre voile ¦ the other sail", coffee="la coque ¦ the hull", gold="l'ombre de la voile et du rebord ¦ the shadow of the sail and sill", sand="l'ombre dans l'arche ¦ the shadow inside the arch"),
    dict(composition="Une grande arche au centre encadre la mer. ¦ A large arch in the centre frames the sea.", foreground="Le mur et le rebord de la fenêtre. ¦ The wall and the window sill.", middle="Le voilier. ¦ The sailing boat.",
         background="La mer, le soleil et deux collines. ¦ The sea, the sun and two hills.", light="Un grand soleil rouge qui se couche. ¦ A large red setting sun.", shadows="Une bande sable à gauche, dans l'arche. ¦ A sand band on the left, inside the arch.",
         harmony="Le rose et le rouge chauds répondent au bleu froid de la mer. ¦ Warm pink and red answer the cool blue sea.", details="L'horizon doit être parfaitement droit. ¦ The horizon must be perfectly straight."),
    [base("wine", "bordeaux", "burgundy", v.plain_wall), transfer(True, "l'arche, le soleil et le bateau", "the arch, the sun and the boat"),
     S("L'arche ¦ The arch", "Une grande forme claire dans le mur sombre. ¦ A large pale shape in the dark wall.", "Au centre : 12,7 cm de large. ¦ In the centre: 12.7 cm wide.", "flat", FLAT, "cream", [("L'arche crème et son rebord ¦ The cream arch and its sill", v.frame + sill)],
       ["Peignez toute l'arche en crème, en deux couches pour cacher le bordeaux. ¦ Paint the whole arch cream, in two coats to hide the burgundy.", "Peignez le rebord avec du scotch de masquage en haut et en bas. ¦ Paint the sill with masking tape above and below."],
       "Une arche claire et bien nette. ¦ A crisp, pale arch.", ["Tournez la toile pour peindre l'arrondi : le geste est plus facile. ¦ Turn the canvas to paint the curve: the movement is easier."], "fully_dry", ["masking_tape"]),
     S("Le ciel ¦ The sky", "Ouvrir la fenêtre. ¦ Open the window.", "À l'intérieur de l'arche, sur 11 cm de large. ¦ Inside the arch, 11 cm wide.", "flat", FLAT, "blush", [("Le ciel rose ¦ The pink sky", v.opening + sill)],
       ["Reposez le modèle et retracez l'intérieur au crayon : la crème l'a caché. ¦ Put the model back and trace the inside again in pencil: the cream has hidden it.", "Pour un arrondi parfait, faites le tour d'un bol de 11 cm. ¦ For a perfect curve, trace around an 11 cm bowl.", "Peignez l'intérieur en rose poudré, en laissant 8 mm de crème tout autour. ¦ Paint the inside powder pink, leaving 8 mm of cream all around."],
       "Une fenêtre lumineuse sur le mur sombre. ¦ A bright window in the dark wall.", ["Le rose posé directement sur le bordeaux devient gris : la couche crème est nécessaire. ¦ Pink straight over burgundy turns grey: the cream coat is needed."], "fully_dry"),
     S("Soleil et mer ¦ Sun and sea", "Un grand soleil rouge posé sur un horizon bien droit. ¦ A large red sun resting on a straight horizon.", "Dans la fenêtre : l'horizon est à 13,7 cm du haut. ¦ Inside the window: the horizon is 13.7 cm from the top.", "flat", TAPE, "tomato cobalt", [("Le soleil ¦ The sun", seen(v.sun) + sill), ("La mer ¦ The sea", seen(v.sun + v.sea) + sill)],
       ["Tracez un rond de 7 cm avec un verre et peignez-le en rouge tomate. ¦ Trace a 7 cm circle with a glass and paint it tomato red.", "Une fois sec, collez une bande de scotch au-dessus de la ligne d'horizon. ¦ Once dry, stick a strip of tape above the horizon line.", "Peignez la mer en bleu cobalt sous le scotch, jusqu'au rebord. ¦ Paint the sea cobalt blue below the tape, down to the sill.", "Retirez le scotch pendant que le bleu est encore un peu frais. ¦ Peel off the tape while the blue is still slightly fresh."],
       "Un soleil coupé net par la mer. ¦ A sun cut cleanly by the sea.", ["Un horizon penché se voit tout de suite : mesurez la même hauteur à gauche et à droite. ¦ A tilted horizon shows at once: measure the same height left and right."], "touch_dry", ["masking_tape"]),
     S("Les collines et l'eau claire ¦ The hills and the lighter water", "Trois formes souples pour donner de la profondeur. ¦ Three soft shapes that add depth.", "De chaque côté du soleil, puis en bas de la mer. ¦ On both sides of the sun, then at the bottom of the sea.", "round", FLAT, "forest olive glass",
       [("Les deux collines ¦ The two hills", seen(v.hill_left + v.hill_right) + sill), ("L'eau plus claire devant ¦ The lighter water in front", seen(v.shallow) + sill)],
       ["Peignez la colline de gauche en vert sapin et celle de droite en olive. ¦ Paint the left hill dark green and the right one olive.", "Peignez le bas de la mer en bleu clair, avec un bord souple. ¦ Paint the bottom of the sea light blue with a soft edge."],
       "Un paysage calme, en grandes formes. ¦ A calm view made of large shapes.", ["Pas besoin de vagues ni de reflets : gardez les formes unies. ¦ No waves or reflections needed: keep the shapes plain."], "fully_dry"),
     S("Le bateau ¦ The boat", "Deux voiles et une coque. ¦ Two sails and a hull.", "Un peu à droite, devant le soleil : 4,4 cm de large. ¦ Slightly to the right, in front of the sun: 4.4 cm wide.", "round", FLAT, "cream butter coffee", [("Les deux voiles ¦ The two sails", v.sails), ("La coque ¦ The hull", v.hull)],
       ["Reposez le modèle et retracez le bateau, caché par le soleil et la mer. ¦ Put the model back and trace the boat again: the sun and sea have hidden it.", "Peignez les deux voiles en blanc, laissez sécher, puis une en crème et l'autre en jaune beurre. ¦ Paint both sails white, let them dry, then paint one cream and the other butter yellow.", "Peignez la coque en brun café, comme une demi-lune au fond plat. ¦ Paint the hull coffee brown, like a half-moon with a flat bottom."],
       "Un petit voilier net devant le soleil. ¦ A crisp little boat in front of the sun.", ["Laissez un fin espace entre les deux voiles : il fait office de mât. ¦ Leave a thin gap between the sails: it stands in for the mast."]),
     S("Les ombres ¦ The shadows", "Trois petites bandes qui donnent du relief. ¦ Three small bands that add depth.", "La voile jaune, le côté gauche de l'arche et le dessous du rebord. ¦ The yellow sail, the left side of the arch and below the sill.", "detail", "Deux tons ¦ Two tones", "gold sand",
       [("Une bande ocre sur la voile ¦ An ochre band on the sail", v.sail_shade), ("Une bande sable dans l'arche ¦ A sand band inside the arch", seen(v.reveal)), ("Une ligne ocre sous le rebord ¦ An ochre line below the sill", v.sill_shade)],
       ["Peignez le bord droit de la voile jaune en ocre doré. ¦ Paint the right edge of the yellow sail golden ochre.", "Peignez une bande sable de 5 mm à gauche, à l'intérieur de l'arche : elle s'affine vers le haut. ¦ Paint a 5 mm sand band on the left, inside the arch: it gets thinner towards the top.", "Tracez une ligne ocre sous le rebord, entre deux bandes de scotch. ¦ Paint an ochre line below the sill, between two strips of tape.", "Signez en bas dans un coin : votre tableau est terminé. ¦ Sign in a bottom corner: your painting is finished."],
       "Une vraie fenêtre, avec de l'épaisseur. ¦ A real window, with depth.", ["Gardez les bords nets : fondre les couleurs salit la crème. ¦ Keep the edges crisp: blending makes the cream look dirty."], "touch_dry", ["masking_tape"])])

# ---------------------------------------------------------------- 3. Les coquelicots

leaves = parts(v.leaves)
pop_dark, pop_light = two_tone(leaves[1:])
petal = lambda one: "".join(v.at(x, y, 0, v.at(0, 0, a, path("M0,0 C-70,-30 -74,-108 -20,-116 C0,-104 14,-112 34,-112 C78,-96 60,-26 0,0z", c if one or i % 2 else d)), s) for x, y, s, c, d in v.FLOWERS for i, a in enumerate(range(0, 360, 60)))
clip_v = v.stripes_[:v.stripes_.index("</clipPath>") + 11] + '<g clip-path="url(#v)">'
blue = re.findall(r'<path d="M[^"]*" fill="none"[^>]*/>', v.stripes_)
side = re.findall(r'<g opacity=".3">.*?</g>', v.stripes_)
hearts = [re.findall(r"<circle[^>]*/>", h) for h in v.hearts.split('<g ')[1:]]
heads = re.findall(r"<g [^>]*>", v.hearts)
H2 = lambda f: "".join(h + "".join(f(c)) + "</g>" for h, c in zip(heads, hearts))
tutoriel("coquelicots", "Les coquelicots ¦ Poppies", "Un bouquet de coquelicots dans un vase rayé ¦ A bunch of poppies in a striped vase", 3,
    ["Six fleurs, mais toutes faites avec le même geste. ¦ Six flowers, but all made with the same gesture.", "Les rayures du vase suivent une courbe. ¦ The stripes on the vase follow a curve."], "beginner", "wine stripe blush olive forest cream cobalt tomato dark_red rose butter gold sand coffee",
    dict(wine="le mur ¦ the wall", stripe="les rayures ¦ the stripes", blush="la table et deux fleurs ¦ the table and two flowers", olive="les tiges et les feuilles ¦ the stems and leaves", forest="l'ombre des feuilles ¦ the leaf shadows", cream="le vase et une fleur ¦ the vase and one flower", cobalt="les rayures du vase ¦ the vase stripes",
         tomato="deux fleurs ¦ two flowers", dark_red="leurs pétales foncés ¦ their dark petals", rose="les pétales roses foncés ¦ the dark pink petals", butter="la petite fleur jaune ¦ the small yellow flower", gold="ses pétales foncés ¦ its dark petals", sand="les pétales foncés de la fleur crème ¦ the dark petals of the cream flower", coffee="le cœur des fleurs ¦ the flower centres"),
    dict(composition="Un grand vase au centre, un bouquet ouvert en éventail. ¦ A tall central vase with flowers fanning out.", foreground="Les fleurs aux couleurs vives. ¦ The brightly coloured flowers.", middle="Le vase rayé et les feuilles. ¦ The striped vase and the leaves.", background="Un mur bordeaux et une table rose. ¦ A burgundy wall and a pink table.",
         light="La lumière vient de la gauche. ¦ Light comes from the left.", shadows="Le côté droit du vase et la table sont dans l'ombre. ¦ The right side of the vase and the table are in shadow.", harmony="Les rouges et les roses se répondent ; le bleu rafraîchit l'ensemble. ¦ Reds and pinks echo each other; blue freshens it all.", details="Un pétale clair, un pétale foncé : c'est ce qui donne le volume. ¦ One light petal, one dark petal: that is what gives volume."),
    [base("wine", "bordeaux", "burgundy", band(1100, 0, 900, 1100, WINE)),
     wall_stripes(v.wall(1158, 0, 900, 1040, 63.3), [("blush", "Une fois le mur sec, collez une bande de scotch à 3 cm du bas et peignez la table en rose poudré. ¦ Once the wall is dry, stick a strip of tape 3 cm from the bottom and paint the table powder pink.")], [("La table rose ¦ The pink table", band(1100, 900, 900, 200, BLUSH))]),
     transfer(True, "le vase et les six fleurs", "the vase and the six flowers"),
     S("Tiges et feuilles ¦ Stems and leaves", "Construire le bouquet avant les fleurs. ¦ Build the bunch before the flowers.", "Au-dessus du vase. ¦ Above the vase.", "round", "Feuilles en deux tons ¦ Two-tone leaves", "olive forest", [("Les tiges ¦ The stems", leaves[0]), ("Les feuilles en vert sapin ¦ The leaves in dark green", pop_dark), ("Une moitié en olive ¦ One half in olive", pop_light)],
       ["Peignez les tiges en olive, du vase vers chaque fleur, d'un geste souple. ¦ Paint the stems olive, from the vase towards each flower, in a loose move.", LEAF_TIP, "Ne soignez pas trop le haut des tiges : les fleurs les cacheront. ¦ Do not fuss over the top of the stems: the flowers will hide them."],
       "Un éventail de tiges et sept feuilles. ¦ A fan of stems and seven leaves.", ["Des tiges toutes droites font un bouquet raide : gardez les courbes du modèle. ¦ Straight stems look stiff: keep the curves of the model."]),
     S("Le vase ¦ The vase", "Une belle forme ronde, bien opaque. ¦ A lovely round, solid shape.", "Au centre, dans la moitié basse. ¦ In the centre, in the lower half.", "flat", FLAT, "cream wine", [("Le vase crème ¦ The cream vase", path(g.VASE, CREAM)), ("Son ombre sur la table ¦ Its shadow on the table", v.vase_shadow + path(g.VASE, CREAM))],
       ["Peignez le contour du vase en crème avec le bord du pinceau plat, puis remplissez. ¦ Paint the outline of the vase cream with the edge of the flat brush, then fill in.", "Laissez sécher et passez une deuxième, voire une troisième couche. ¦ Let it dry and add a second, even a third coat.", "Pour l'ombre, diluez un peu de bordeaux avec de l'eau et posez un ovale à droite du pied. ¦ For the shadow, thin a little burgundy with water and paint an oval to the right of the base."],
       "Un vase clair, qui cache bien le mur. ¦ A pale vase that fully hides the wall.", ["Une couche épaisse laisse des traces : mieux vaut trois couches fines. ¦ A thick coat leaves marks: three thin coats are better."], "fully_dry"),
     S("Les rayures du vase ¦ The vase stripes", "Des lignes qui suivent la forme et la font paraître ronde. ¦ Lines that follow the shape and make it look round.", "Sur le vase, de haut en bas. ¦ On the vase, from top to bottom.", "round", "Lignes courbes ¦ Curved lines", "cobalt wine", [("Quatre lignes bleues ¦ Four blue lines", clip_v + "".join(blue) + "</g>"), ("Le côté droit dans l'ombre ¦ The right side in shadow", clip_v + "".join(side) + "</g>")],
       ["Tracez les quatre lignes du col vers le pied : elles s'écartent au milieu et se resserrent en bas. ¦ Draw the four lines from neck to base: they spread in the middle and close in at the bottom.", "Repassez-les en bleu cobalt, sur 5 mm de large. ¦ Paint them cobalt blue, 5 mm wide.", "Une fois sec, passez un voile de bordeaux très dilué sur le bord droit. ¦ Once dry, brush a very thin wash of burgundy over the right edge."],
       "Un vase qui a l'air rond, avec un côté dans l'ombre. ¦ A vase that looks round, with one side in shadow.", ["Des lignes droites aplatissent le vase : suivez bien son contour. ¦ Straight lines flatten the vase: follow its outline."]),
     S("Les fleurs ¦ The flowers", "Six grandes fleurs, un pétale clair puis un pétale foncé. ¦ Six big flowers, one light petal then one dark.", "Le haut de la toile. ¦ The top of the canvas.", "round", "Pétales en deux tons ¦ Two-tone petals", "tomato dark_red blush rose cream sand butter gold", [("Les fleurs en couleur claire ¦ The flowers in the light colour", petal(True)), ("Un pétale sur deux, plus foncé ¦ Every other petal, darker", petal(False))],
       ["Peignez chaque fleur en entier dans sa couleur claire : deux rouges, deux roses, une crème, une jaune. ¦ Paint each whole flower in its light colour: two red, two pink, one cream, one yellow.", "Laissez sécher, puis une deuxième couche pour la crème et la jaune. ¦ Let it dry, then give the cream and yellow ones a second coat.", "Repassez un pétale sur deux dans la couleur foncée : trois par fleur. ¦ Go over every other petal in the darker colour: three per flower.", "Gardez les bords un peu irréguliers, comme de vrais pétales froissés. ¦ Keep the edges slightly uneven, like real crumpled petals."],
       "Six fleurs dont on compte bien les pétales. ¦ Six flowers whose petals you can count.", ["Commencez par les fleurs de derrière, finissez par la crème, qui est devant. ¦ Start with the flowers at the back and end with the cream one, in front."]),
     S("Les cœurs ¦ The centres", "Le détail qui transforme les ronds en coquelicots. ¦ The detail that turns circles into poppies.", "Le milieu de chaque fleur. ¦ The middle of each flower.", "detail", "Points au manche ¦ Handle dots", "coffee olive", [("Un rond café ¦ A coffee circle", H2(lambda c: c[:1])), ("Dix petits points et un cœur olive ¦ Ten small dots and an olive centre", H2(lambda c: c[1:]))],
       ["Peignez un rond café au centre de chaque fleur. ¦ Paint a coffee circle in the centre of each flower.", "Avec la pointe du pinceau fin, posez dix petits points tout autour. ¦ With the tip of the detail brush, place ten small dots around it.", "Une fois sec, ajoutez un point olive au milieu. ¦ Once dry, add an olive dot in the middle.", "Signez en bas dans un coin : votre tableau est terminé. ¦ Sign in a bottom corner: your painting is finished."],
       "Des cœurs sombres qui font ressortir les pétales. ¦ Dark centres that make the petals pop.", ["Trop de peinture sur le pinceau fait couler les points : essuyez-le d'abord. ¦ Too much paint makes the dots run: wipe the brush first."])])

# ---------------------------------------------------------------- 4. La cafetière

tutoriel("cafetiere", "La cafetière ¦ The coffee pot", "Une cafetière italienne sur une table crème, devant un mur rouge ¦ An Italian coffee pot on a cream table, against a red wall", 2,
    ["Un seul objet, fait de formes droites. ¦ A single object made of straight shapes.", "Trois gris suffisent pour donner du volume. ¦ Three greys are enough to create volume."], "beginner", "tomato deep_tomato cream sand steel_light platter steel_dark coffee gold brown",
    dict(tomato="le mur ¦ the wall", deep_tomato="les rayures du mur ¦ the wall stripes", cream="la table et les éclats ¦ the table and the highlights", sand="l'ombre sur la table ¦ the shadow on the table", steel_light="les faces de gauche ¦ the left faces", platter="les faces du milieu ¦ the middle faces", steel_dark="les faces de droite ¦ the right faces",
         coffee="la poignée et le bouton ¦ the handle and the knob", gold="la valve ¦ the valve", brown="la lumière sur la poignée ¦ the light on the handle"),
    dict(composition="Un seul objet, grand et bien au centre. ¦ A single object, large and centred.", foreground="La table et l'ombre. ¦ The table and the shadow.", middle="La cafetière. ¦ The coffee pot.", background="Un mur rouge à larges rayures. ¦ A red wall with wide stripes.", light="La lumière vient de la gauche. ¦ Light comes from the left.",
         shadows="Les faces de droite sont les plus foncées. ¦ The faces on the right are the darkest.", harmony="Les gris froids ressortent sur le rouge chaud. ¦ Cool greys stand out against warm red.", details="Des arêtes nettes entre les gris. ¦ Clean edges between the greys."),
    [base("tomato", "rouge tomate", "tomato red", band(0, 0, 600, 800, TOMATO)),
     wide_stripes(0, 0, "deep_tomato", v.DARK_TOMATO, "rouge brique", "brick red", "Le mur rayé ¦ The striped wall"),
     S("La table ¦ The table", "Une bande claire qui fait ressortir la cafetière. ¦ A pale band that shows off the coffee pot.", "Les 4,5 cm du bas. ¦ The bottom 4.5 cm.", "flat", TAPE, "cream", [("La table crème ¦ The cream table", v.cream_table)],
       ["Mesurez 4,5 cm depuis le bas, à gauche et à droite, et collez une bande de scotch de masquage au-dessus. ¦ Measure 4.5 cm from the bottom, left and right, and stick masking tape just above.", "Peignez la table en crème, en trois couches fines pour cacher le rouge. ¦ Paint the table cream, in three thin coats to hide the red.", "Retirez le scotch doucement. ¦ Gently peel off the tape."],
       "Une table claire et bien droite. ¦ A pale, straight table.", ["Une seule couche épaisse craquelle : préférez plusieurs couches fines. ¦ One thick coat cracks: several thin ones are better."], "fully_dry", ["masking_tape"]),
     transfer(True, "la cafetière", "the coffee pot"),
     S("Le bas de la cafetière ¦ The base of the pot", "Trois faces, trois gris. ¦ Three faces, three greys.", "Sur la table, 6,7 cm de large. ¦ On the table, 6.7 cm wide.", "flat", "Trois tons ¦ Three tones", "sand steel_light platter steel_dark", [("L'ombre sur la table ¦ The shadow on the table", v.pot_shadow), ("La face claire et la face moyenne ¦ The light face and the middle face", v.boiler[0] + v.boiler[1]), ("La face foncée ¦ The dark face", v.boiler[2])],
       ["Sur la table claire, la craie ne se voit pas : retracez le bas de la cafetière au crayon. ¦ Chalk does not show on the pale table: trace the base of the pot in pencil.", "Peignez l'ombre en sable, décalée vers la droite. ¦ Paint the shadow sand, shifted to the right.", "Peignez la face de gauche en gris clair et celle du milieu en gris-bleu. ¦ Paint the left face light grey and the middle one blue-grey.", "Laissez sécher, puis peignez la face de droite en gris foncé. ¦ Let it dry, then paint the right face dark grey."],
       "Un socle qui a déjà du volume. ¦ A base that already looks solid.", ["Ne fondez pas les gris entre eux : ce sont les arêtes nettes qui font le métal. ¦ Do not blend the greys: clean edges are what make it look like metal."]),
     S("Le haut et le couvercle ¦ The top and the lid", "Les trois mêmes gris, dans le même ordre. ¦ The same three greys, in the same order.", "Au centre, sur 9 cm de haut. ¦ In the centre, 9 cm high.", "flat", "Trois tons ¦ Three tones", "steel_light platter steel_dark coffee", [("Le bec et les trois faces ¦ The spout and the three faces", v.spout + "".join(v.pot)), ("L'anneau du milieu ¦ The ring in the middle", v.collar), ("Le couvercle et son trait brun ¦ The lid and its brown line", "".join(v.lid) + v.lid_rim)],
       ["Peignez le bec et la face de gauche en gris clair, puis les deux autres faces. ¦ Paint the spout and the left face light grey, then the other two faces.", "Peignez l'anneau par-dessus le raccord. ¦ Paint the ring over the join.", "Peignez le couvercle avec les trois mêmes gris. ¦ Paint the lid with the same three greys.", "Une fois sec, tracez un fin trait brun sous le couvercle, au pinceau détail. ¦ Once dry, paint a thin brown line below the lid with the detail brush."],
       "Des faces bien alignées du haut jusqu'en bas. ¦ Faces that line up from top to bottom.", ["Préparez assez des trois gris dès le début : ils servent partout. ¦ Mix enough of the three greys at the start: they are used everywhere."]),
     S("La poignée et le bouton ¦ The handle and the knob", "Deux formes sombres qui terminent la silhouette. ¦ Two dark shapes that complete the silhouette.", "À droite, et tout en haut. ¦ On the right, and at the very top.", "round", FLAT, "coffee", [("La poignée ¦ The handle", v.handle), ("Le bouton ¦ The knob", v.knob)],
       ["Peignez la poignée en brun café, d'une seule forme. ¦ Paint the handle coffee brown, as one shape.", "Peignez le bouton du couvercle : une boule sur un petit pied. ¦ Paint the knob on the lid: a ball on a short stem."],
       "Une silhouette que l'on reconnaît tout de suite. ¦ A silhouette you recognise at once.", ["Laissez bien voir le mur entre la poignée et la cafetière. ¦ Keep the wall clearly visible between the handle and the pot."]),
     S("La lumière ¦ The highlights", "Une valve dorée et quelques traits clairs. ¦ A golden valve and a few pale strokes.", "Le bas, la face de gauche et la poignée. ¦ The base, the left face and the handle.", "detail", "Rehauts ¦ Highlights", "gold coffee cream brown", [("La valve dorée ¦ The golden valve", v.valve), ("Les traits de lumière ¦ The strokes of light", v.shine)],
       ["Posez un petit rond ocre doré au milieu du bas, puis un point brun dedans. ¦ Place a small golden ochre circle in the middle of the base, then a brown dot inside.", "Tracez un trait crème sur chaque face de gauche. ¦ Paint a cream stroke on each left face.", "Ajoutez un trait brun clair sur la poignée et un sur le bouton. ¦ Add a light brown stroke on the handle and one on the knob.", "Signez en bas dans un coin : votre tableau est terminé. ¦ Sign in a bottom corner: your painting is finished."],
       "Une cafetière en métal, prête pour le café. ¦ A metal pot, ready for coffee.", ["Tous les traits clairs restent à gauche, du côté de la lumière. ¦ Keep all the pale strokes on the left, where the light comes from."])])

# ---------------------------------------------------------------- 5. Les spaghettis

p = v.p
nood = p[4:-6]
fk = parts(g.fork)
sauce = p[-6:-3]
bas_dark, bas_light = two_tone(p[-3:])
i_fork = g.fork.index('<g transform="translate(1010')
tutoriel("spaghettis", "Les spaghettis ¦ Spaghetti", "Une assiette de spaghettis à la tomate et au basilic ¦ A plate of spaghetti with tomato and basil", 3,
    ["Les pâtes se font avec un seul geste, répété. ¦ The pasta is one gesture, repeated.", "La fourchette demande un pinceau fin et une main calme. ¦ The fork needs a fine brush and a steady hand."], "beginner", "cream blush cobalt gold butter tomato ice dark_red forest olive silver platter wine",
    dict(wine="les ombres, très dilué ¦ the shadows, well diluted", cream="la nappe et l'assiette ¦ the cloth and the plate", blush="les rayures ¦ the stripes", cobalt="le cercle de l'assiette ¦ the ring on the plate", gold="le fond des pâtes ¦ the base of the pasta", butter="les spaghettis ¦ the spaghetti", tomato="la sauce ¦ the sauce", ice="la lumière de la sauce ¦ the sauce highlight", dark_red="l'ombre de la sauce ¦ the sauce shadow",
         forest="le basilic ¦ the basil", olive="le basilic clair ¦ the lighter basil", silver="la fourchette ¦ the fork", platter="l'ombre du manche ¦ the shadow on the handle"),
    dict(composition="Une assiette ronde vue de dessus, une fourchette en diagonale. ¦ A round plate seen from above, a fork across it.", foreground="La sauce, le basilic et la fourchette. ¦ The sauce, basil and fork.", middle="L'assiette et les pâtes. ¦ The plate and the pasta.", background="Une nappe à rayures rose. ¦ A pink striped cloth.", light="La lumière vient du haut, à gauche. ¦ Light comes from the upper left.",
         shadows="L'assiette et la fourchette ont une ombre à droite. ¦ The plate and fork cast shadows to the right.", harmony="Le rouge et le vert se renforcent au centre d'un décor doux. ¦ Red and green boost each other in a soft setting.", details="Laissez voir l'ocre entre les pâtes. ¦ Let the ochre show between the strands."),
    [base("cream", "crème", "cream", band(600, 800, 600, 900, CREAM)), wide_stripes(600, 800, "blush", BLUSH, "rose poudré", "powder pink", "La nappe rayée ¦ The striped cloth"), transfer(False, "l'assiette et la fourchette", "the plate and the fork"),
     S("L'assiette ¦ The plate", "Une grande assiette crème cerclée de bleu. ¦ A large cream plate ringed with blue.", "Au centre, un rond de 12 cm. ¦ In the centre, a 12 cm circle.", "flat", FLAT, "cream cobalt wine", [("L'ombre et l'assiette ¦ The shadow and the plate", p[0] + p[1]), ("Le cercle bleu ¦ The blue ring", p[2])],
       ["Diluez un peu de bordeaux avec de l'eau et peignez l'ombre, décalée vers la droite et le bas. ¦ Thin a little burgundy with water and paint the shadow, shifted right and down.", "Faites le tour d'un bol de 12 cm et remplissez en crème, en deux couches. ¦ Trace around a 12 cm bowl and fill in cream, in two coats.", "Une fois sec, tracez un cercle à 6 mm du bord et repassez-le en bleu cobalt. ¦ Once dry, draw a ring 6 mm from the edge and paint it cobalt blue."],
       "Une assiette simple et bien ronde. ¦ A simple, perfectly round plate.", ["Pour le cercle bleu, tournez la toile, pas la main. ¦ For the blue ring, turn the canvas, not your hand."]),
     S("Les pâtes ¦ The pasta", "Un nid de spaghettis fait de boucles. ¦ A nest of spaghetti made of loops.", "Le milieu de l'assiette, un rond de 8,5 cm. ¦ The middle of the plate, an 8.5 cm circle.", "round", "Boucles ¦ Loops", "gold butter", [("Un rond ocre ¦ An ochre circle", p[3]), ("Les premières boucles jaunes ¦ The first yellow loops", "".join(nood[:12])), ("D'autres boucles par-dessus ¦ More loops on top", "".join(nood[12:]))],
       ["Peignez un rond en ocre doré : ce sera l'ombre entre les pâtes. ¦ Paint a golden ochre circle: it will be the shadow between the strands.", "Une fois sec, posez de grandes boucles en jaune beurre, au pinceau rond bien chargé. ¦ Once dry, paint large butter-yellow loops with a well-loaded round brush.", "Croisez les boucles et changez leur sens, en tournant toujours autour du centre. ¦ Cross the loops and vary their direction, always turning around the centre.", "Si tout devient jaune, redessinez quelques traits ocre entre les pâtes. ¦ If it all turns yellow, redraw a few ochre lines between the strands."],
       "Un nid où l'on suit chaque spaghetti. ¦ A nest where you can follow each strand.", ["Tout remplir en jaune fait une crêpe : gardez de l'ocre visible. ¦ Filling it all with yellow makes a pancake: keep some ochre visible."]),
     S("La sauce ¦ The sauce", "Une belle cuillerée de sauce, en trois rouges. ¦ A generous spoonful of sauce, in three reds.", "Le centre des pâtes, sur 4,5 cm. ¦ The centre of the pasta, 4.5 cm across.", "round", "Trois tons ¦ Three tones", "tomato ice dark_red", [("La tache rouge ¦ The red shape", sauce[0]), ("La lumière en haut ¦ The light on top", sauce[1]), ("L'ombre en bas ¦ The shadow below", sauce[2])],
       ["Peignez une tache aux bords ronds en rouge tomate. ¦ Paint a shape with rounded edges in tomato red.", "Une fois sec, ajoutez un croissant corail en haut à gauche. ¦ Once dry, add a coral crescent at the upper left.", "Terminez par un croissant rouge foncé en bas à droite. ¦ Finish with a dark red crescent at the lower right."],
       "Une sauce qui a du volume. ¦ A sauce that looks three-dimensional.", ["Une forme trop ronde ressemble à une tomate entière : faites des bosses. ¦ Too round a shape looks like a whole tomato: add bumps."]),
     S("Le basilic ¦ The basil", "Trois feuilles fraîches sur la sauce. ¦ Three fresh leaves on the sauce.", "Au centre de la sauce. ¦ In the centre of the sauce.", "detail", "Feuilles en deux tons ¦ Two-tone leaves", "forest olive", [("Trois feuilles en vert sapin ¦ Three dark green leaves", bas_dark), ("Une moitié en olive ¦ One half in olive", bas_light)],
       [LEAF_TIP, "Faites partir les trois feuilles du même point. ¦ Let all three leaves start from the same point.", "Repassez une couche si le rouge se voit au travers. ¦ Add a coat if the red shows through."], "Un petit bouquet vert qui réveille le rouge. ¦ A little green sprig that wakes up the red.", ["Du vert sur du rouge encore frais devient marron : attendez que la sauce soit sèche. ¦ Green over fresh red turns brown: wait for the sauce to dry."]),
     S("La fourchette ¦ The fork", "Le dernier détail, posé en diagonale. ¦ The final detail, laid across the plate.", "En bas à droite de l'assiette. ¦ At the lower right of the plate.", "detail", "Trait fin ¦ Fine line", "silver platter wine", [("Son ombre ¦ Its shadow", g.fork[:i_fork]), ("La fourchette ¦ The fork", g.fork[i_fork:])],
       ["Posez l'ombre du manche au bordeaux très dilué, un peu à gauche. ¦ Paint the shadow of the handle in very thin burgundy, slightly to the left.", "Peignez la fourchette en gris-bleu clair : le manche d'abord, puis les quatre dents. ¦ Paint the fork pale blue-grey: the handle first, then the four prongs.", "Tracez une ligne gris-bleu le long du manche. ¦ Draw a blue-grey line along the handle.", "Signez en bas dans un coin : votre tableau est terminé. ¦ Sign in a bottom corner: your painting is finished."],
       "Une fourchette qui plonge dans les pâtes. ¦ A fork diving into the pasta.", ["Appuyez la main sur une partie sèche pour ne pas trembler. ¦ Rest your hand on a dry area so it does not shake."])])

# ---------------------------------------------------------------- 6. Le spritz

tutoriel("aperitif", "Le spritz ¦ The spritz", "Un verre de spritz et sa tranche d'orange, sur fond bleu ¦ A glass of spritz with an orange slice, on a blue background", 2,
    ["Un seul objet, bien au centre. ¦ A single object, right in the centre.", "La tranche d'orange est un ovale : le modèle à décalquer la donne. ¦ The orange slice is an oval: the model to trace gives you its shape."], "beginner", "cobalt blush rose glass glass_dark orange tomato amber cream ice_light ice gold",
    dict(cobalt="le mur ¦ the wall", blush="la table ¦ the table", rose="l'ombre du verre ¦ the shadow of the glass", glass="le verre ¦ the glass", glass_dark="l'intérieur du verre, en haut ¦ the inside of the glass, at the top", orange="la boisson et la tranche ¦ the drink and the slice", tomato="le côté sombre de la boisson ¦ the dark side of the drink",
         amber="la surface de la boisson ¦ the surface of the drink", cream="le dessus des glaçons et la lumière ¦ the tops of the ice cubes and the highlights", ice_light="le côté clair des glaçons ¦ the light side of the ice cubes", ice="leur côté sombre ¦ their dark side", gold="l'épaisseur de la tranche ¦ the thickness of the slice"),
    dict(composition="Un grand verre au centre, une tranche d'orange sur le bord. ¦ A large glass in the centre, an orange slice on the rim.", foreground="Le verre. ¦ The glass.", middle="La table rose et l'ombre. ¦ The pink table and the shadow.", background="Un mur bleu uni. ¦ A plain blue wall.", light="La lumière vient de la gauche. ¦ Light comes from the left.",
         shadows="Une seule ombre, posée sur la table à droite. ¦ A single shadow on the table, to the right.", harmony="L'orange et le bleu sont opposés : ils se renforcent. ¦ Orange and blue are opposites: each makes the other stronger.", details="Les ovales du verre, tous bien horizontaux. ¦ The ovals of the glass, all perfectly level."),
    [base("cobalt", "bleu cobalt", "cobalt blue", band(0, 0, 600, 800, COBALT)),
     S("La table ¦ The table", "Une bande rose qui pose le décor. ¦ A pink band that sets the scene.", "Les 4,2 cm du bas. ¦ The bottom 4.2 cm.", "flat", TAPE, "blush", [("La table rose ¦ The pink table", v.table)],
       ["Mesurez 4,2 cm depuis le bas, à gauche et à droite, et collez une bande de scotch de masquage au-dessus. ¦ Measure 4.2 cm from the bottom, left and right, and stick masking tape just above.", "Passez un peu de bleu sur le bord du scotch : le rose ne bavera pas. ¦ Brush a little blue along the tape edge: the pink will not bleed.", "Peignez la table en rose poudré, en deux ou trois couches fines. ¦ Paint the table powder pink, in two or three thin coats.", "Retirez le scotch doucement. ¦ Gently peel off the tape."],
       "Une ligne de table bien droite. ¦ A perfectly straight table edge.", ["Coller le scotch sur une peinture encore fraîche l'arrache : attendez vraiment. ¦ Tape on fresh paint pulls it off: do wait."], "fully_dry", ["masking_tape"]),
     transfer(True, "le verre et la tranche d'orange", "the glass and the orange slice"),
     S("Le verre ¦ The glass", "Une silhouette fine et élancée, en bleu clair. ¦ A slim, slender silhouette in pale blue.", "Au centre, sur 14,5 cm de haut. ¦ In the centre, 14.5 cm high.", "round", FLAT, "rose glass glass_dark", [("L'ombre sur la table ¦ The shadow on the table", v.glass_shadow), ("Le pied, la tige et le ballon ¦ The foot, the stem and the bowl", v.stem + v.bowl), ("L'ovale du haut, plus foncé ¦ The top oval, darker", v.rim)],
       ["Peignez l'ombre en vieux rose : un ovale aplati, décalé vers la droite. ¦ Paint the shadow dusty pink: a flat oval, shifted to the right.", "Peignez tout le verre en bleu clair, du ballon jusqu'au pied. Passez au pinceau détail pour la tige. ¦ Paint the whole glass light blue, from the bowl to the foot. Switch to the detail brush for the stem.", "Une fois sec, peignez l'ovale du haut en bleu moyen : on voit l'intérieur du verre. ¦ Once dry, paint the top oval mid blue: you can see inside the glass."],
       "Un verre vide, mais déjà en volume. ¦ An empty glass that already looks solid.", ["Un ovale pointu sur les côtés casse la perspective : arrondissez bien les bouts. ¦ An oval with pointed ends breaks the perspective: round them off."]),
     S("Le spritz ¦ The drink", "Remplir le verre avec trois couleurs. ¦ Fill the glass with three colours.", "Dans le ballon, en laissant un fin bord bleu tout autour. ¦ Inside the bowl, leaving a thin blue edge all around.", "round", "Superposition ¦ Layering", "orange tomato amber", [("L'orange ¦ The orange", v.liquid), ("Le côté droit rouge ¦ The red right side", v.liquid_dark), ("La surface plus claire ¦ The lighter surface", v.surface)],
       ["Peignez la boisson en orange, en deux couches. ¦ Paint the drink orange, in two coats.", "Ajoutez un croissant rouge tomate sur la droite. ¦ Add a tomato-red crescent on the right.", "Une fois sec, peignez la surface : un ovale abricot, bien horizontal. ¦ Once dry, paint the surface: a level apricot oval."],
       "Une boisson lumineuse, avec du volume. ¦ A bright drink with real depth.", ["Sans le bord bleu, le verre disparaît : ne remplissez pas jusqu'au contour. ¦ Without the blue edge the glass disappears: do not fill right up to the outline."]),
     S("Les glaçons ¦ The ice cubes", "Deux cubes, trois faces chacun. ¦ Two cubes, three faces each.", "Un à la surface, un plus bas à droite. ¦ One at the surface, one lower on the right.", "detail", "Trois tons ¦ Three tones", "ice_light ice cream", [("Les deux glaçons, face par face ¦ Both ice cubes, face by face", v.ice_cubes)],
       ["Si la craie a disparu, reposez le modèle et retracez seulement les cubes. ¦ If the chalk has gone, put the model back and trace only the cubes.", "Peignez la face de gauche en pêche, celle de droite en corail. ¦ Paint the left face peach and the right face coral.", "Terminez par le dessus, en crème. ¦ Finish with the top, in cream.", "Pressé ? Un seul glaçon suffit. ¦ In a hurry? One ice cube is enough."],
       "Des cubes que l'on croit pouvoir attraper. ¦ Cubes you could almost pick up.", ["Laissez sécher une face avant de peindre la voisine : l'arête restera nette. ¦ Let one face dry before painting the next: the edge will stay crisp."]),
     S("La tranche d'orange ¦ The orange slice", "Un ovale penché, posé sur le bord du verre. ¦ A tilted oval sitting on the rim of the glass.", "En haut à droite, sur 4 cm de haut. ¦ At the upper right, 4 cm high.", "detail", "Quartiers ¦ Segments", "gold orange cream", [("L'épaisseur en ocre, puis la face orange ¦ The thickness in ochre, then the orange face", v.slice_edge + v.slice_rind), ("L'ovale crème ¦ The cream oval", v.slice_pith), ("Huit quartiers orange ¦ Eight orange segments", v.slice_segments)],
       ["Peignez d'abord l'ovale ocre : son bord gauche restera visible et donnera l'épaisseur. ¦ Paint the ochre oval first: its left edge will stay visible and show the thickness.", "Une fois sec, peignez l'ovale orange, décalé vers la droite. ¦ Once dry, paint the orange oval, shifted to the right.", "Peignez un ovale crème plus petit, puis huit quartiers orange qui partent du centre. ¦ Paint a smaller cream oval, then eight orange segments from the centre."],
       "Une tranche vue de biais, avec une vraie épaisseur. ¦ A slice seen at an angle, with real thickness.", ["Un rond parfait paraît collé à plat : gardez l'ovale du modèle. ¦ A perfect circle looks stuck on flat: keep the oval of the model."]),
     S("La lumière ¦ The highlights", "Trois traits, et le verre brille. ¦ Three strokes, and the glass shines.", "À gauche du ballon, sur la tige et sur le pied. ¦ On the left of the bowl, on the stem and on the foot.", "detail", "Rehauts ¦ Highlights", "cream", [("Trois traits crème ¦ Three cream strokes", v.gleams)],
       ["Prenez du crème à peine dilué, au bout du pinceau détail. ¦ Pick up barely thinned cream on the tip of the detail brush.", "Tracez un long trait courbe à gauche du ballon, puis un petit sur la tige et un sur le pied. ¦ Paint one long curved stroke on the left of the bowl, then a small one on the stem and one on the foot.", "Signez en bas dans un coin : votre tableau est terminé. ¦ Sign in a bottom corner: your painting is finished."],
       "Un verre brillant, prêt à être servi. ¦ A shiny glass, ready to be served.", ["Trois traits suffisent : au-delà, le verre paraît rayé. ¦ Three strokes are enough: any more and the glass looks scratched."])])
