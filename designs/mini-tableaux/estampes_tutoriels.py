"""Les tutoriels « L'oiseau et le cerisier », « Le bouquet de coquelicots » et « Les grues » : les textes (français ¦ anglais) et ce que chaque petite image ajoute.

Les couches viennent de estampes.py (PARTS), dans l'ordre où on les peint ; les couleurs d'une étape sont lues dans le dessin.
On dessine d'abord au crayon sur la toile blanche, puis on remplit les formes une par une. Toiles en paysage de 20 x 15 cm.
"""
import re

import estampes as e
from dolce_vita_tutoriels import FLAT, S, TAPE, transfer
from tropical_tutoriels import AGAIN, LAYERS, LIGHT, SIGN, TONES, one

C = {
    "navy": (e.NAVY, "bleu de Prusse ¦ Prussian blue"), "blue": (e.BLUE, "bleu moyen ¦ mid blue"), "pale": (e.PALE, "bleu très pâle ¦ very pale blue"), "foam": (e.FOAM, "blanc cassé ¦ off-white"),
    "sand": (e.SKY, "sable doré ¦ golden sand"), "mist": (e.MIST, "beige gris ¦ grey beige"), "red": (e.RED, "rouge brique ¦ brick red"), "vermilion": (e.VERMILION, "rouge orangé ¦ orange red"), "brown": (e.RED_D, "brun rouge ¦ red brown"),
    "pink": (e.PINK, "rose pâle ¦ pale pink"), "yellow": (e.YELLOW, "jaune doré ¦ golden yellow"), "green": (e.PINE, "vert doux ¦ soft green"), "green_dark": (e.PINE_D, "vert sapin ¦ fir green"),
}
KEY = {hex_: key for key, (hex_, _) in C.items()}
FINE = "Trait fin ¦ Fine line"
KEEP = "Laissez en blanc les formes dessinées par-dessus : vous les peindrez aux étapes suivantes. ¦ Leave the shapes drawn on top white: you will paint them in the next steps."
# Peints par-dessus une couleur déjà posée : on ne leur garde pas de place en blanc.
OVER = {"blossom_hearts", "blossom_dots", "wing_band", "eye", "feet", "sides_folds", "big_folds", "small_folds", "hearts", "stamens", "cups", "mist_edge", "ripples", "necks", "caps"}
WHOLE = {"twigs", "stems", "legs", "bodies"}  # peints d'un seul tenant : un seul contour
TUTORIELS = []


def drawing(what_fr: str, what_en: str) -> dict:
    s = transfer(False, what_fr, what_en)
    do = s["instructions"]
    return s | dict(title="Le dessin au crayon ¦ The pencil drawing", instructions=[
        do[0].replace("15 × 20 cm", "20 × 15 cm"), do[1],
        "Posez la feuille sur la toile blanche, côté crayon contre la toile, et fixez-la avec du scotch de masquage. ¦ Lay the sheet on the white canvas, pencil side down, and hold it with masking tape.",
        do[3], "Vous aimez dessiner ? Vous pouvez aussi le faire à main levée, en regardant le modèle. ¦ Do you enjoy drawing? You can also do it freehand, looking at the model."],
        mistakes=[m.replace("15 cm de large", "20 cm de large").replace("15 cm wide", "20 cm wide") for m in s["mistakes"]])


def tutoriel(slug, name, title, subject, level, reasons, after, where, texts, pencil, steps) -> None:
    """steps : (titre, but, endroit, pinceau, technique, [(texte, couches ajoutées)], consignes, résultat, erreur, attente, outils)."""
    parts, used, made = e.PARTS[name], [], [pencil]
    shape = lambda n: one(parts[n]) if n in WHOLE else parts[n]
    for title_, goal, area, brush, technique, images, do, expect, mistake, wait, *tools in steps:
        shown = []
        for text, layers in images:
            used += layers.split()
            shown.append((text, "".join(parts[n] for n in layers.split())))
        colours = dict.fromkeys(KEY[h] for h in re.findall(r"#[0-9A-Fa-f]{6}", "".join(d for _, d in shown)))
        made.append(S(title_, goal, area, brush, technique, " ".join(colours), shown, do, expect, [mistake], wait, tools) | dict(left="".join(shape(n) for n in parts if n not in OVER and n not in used)))
    assert used == list(parts), f"{name} : les étapes ne suivent pas les couches du dessin"
    colours = list(dict.fromkeys(k for s in made for k in s["colours"]))
    assert set(colours) == set(where), f"{name} : {set(colours) ^ set(where)}"
    TUTORIELS.append(dict(slug=slug, title=title, subject=subject, difficulty=level, reasons=reasons, level="beginner", size=(e.W, e.H), collection="classics", after=after, colours=colours, where=where,
                          texts=texts, steps=made, frame=(0, 0, 1), C=C, model="".join(shape(n) for n in parts if n != "sky")))


def around(fr: str, en: str, images, more=()) -> tuple:
    """Le fond, peint autour du dessin."""
    return (f"Le fond {fr} ¦ The {en} background", "Une couleur unie tout autour du dessin, comme un coloriage. ¦ One even colour all around the drawing, like colouring in.", "Tout le fond et les côtés de la toile. ¦ The whole background and the sides of the canvas.", "flat", FLAT, images,
            [f"Préparez une bonne quantité de {fr} : il est difficile de refaire exactement la même couleur. ¦ Mix plenty of {en}: it is hard to match the same colour twice.",
             "Suivez d'abord les traits de crayon avec un pinceau rond, puis remplissez les grandes zones au pinceau plat. ¦ First follow the pencil lines with a round brush, then fill the large areas with the flat brush.", KEEP,
             "Laissez sécher, puis passez une deuxième couche. Peignez aussi les côtés de la toile : elle s'accroche sans cadre. ¦ Let it dry, then add a second coat. Paint the sides of the canvas too: it can then hang without a frame.", *more],
            "Un fond uni, et toutes les autres formes encore blanches. ¦ An even background, with every other shape still white.", "Un petit débordement n'est pas grave : la couleur suivante le couvrira. ¦ A small overlap does not matter: the next colour will cover it.", "fully_dry")


# ---------------------------------------------------------------- 1. L'oiseau et le cerisier

tutoriel("oiseau", "L'oiseau et le cerisier", "L'oiseau et le cerisier ¦ The bird and the cherry tree", "Un bouvreuil sur une branche de cerisier en fleurs ¦ A bullfinch on a branch of cherry blossom", 2,
    ["Un oiseau aux formes rondes, facile à remplir. ¦ A bird with rounded shapes, easy to fill in.", "Les huit fleurs se peignent toutes de la même façon. ¦ The eight flowers are all painted the same way."],
    dict(artist="Katsushika Hokusai", date="ca. 1834"),
    dict(blue="le fond ¦ the background", brown="la branche ¦ the branch", pink="les boutons et le cœur des fleurs ¦ the buds and the hearts of the flowers", red="la gorge de l'oiseau et la base des boutons ¦ the bird's breast and the base of the buds",
         foam="les fleurs ¦ the flowers", navy="la tête, l'aile et la queue ¦ the head, the wing and the tail", mist="le dos et le ventre ¦ the back and the belly", yellow="le bec, les pattes et les points des fleurs ¦ the beak, the feet and the dots of the flowers"),
    dict(composition="La branche traverse la toile en montant, l'oiseau est posé en son milieu. ¦ The branch rises across the canvas, with the bird sitting in the middle.", foreground="L'oiseau. ¦ The bird.", middle="La branche et les fleurs. ¦ The branch and the flowers.", background="Un bleu uni, sans détail. ¦ A plain blue with no detail.",
         light="Une lumière égale, comme sur une estampe. ¦ Even light, as on a print.", shadows="Aucune ombre : seulement des aplats. ¦ No shadows: only flat colours.", harmony="Le rouge de la gorge et le blanc des fleurs ressortent sur le bleu. ¦ The red breast and the white flowers stand out against the blue.", details="L'œil rond de l'oiseau, avec son bord clair. ¦ The bird's round eye with its pale rim."),
    drawing("l'oiseau, la branche et les fleurs", "the bird, the branch and the flowers"),
    [around("bleu moyen", "mid blue", [("Le bleu, autour des formes ¦ The blue, around the shapes", "sky")]),
     ("La branche ¦ The branch", "La ligne qui porte tout le tableau. ¦ The line that carries the whole painting.", "D'un bord à l'autre, en montant vers la droite. ¦ From one edge to the other, rising to the right.", "round", LAYERS,
      [("Les tiges fines ¦ The thin twigs", "twigs"), ("La grosse branche ¦ The thick branch", "branch")],
      ["Peignez d'abord les tiges fines en brun rouge, du bout vers la branche, avec la pointe du pinceau. ¦ First paint the thin twigs red brown, from the tip to the branch, with the point of the brush.", "Peignez ensuite la grosse branche, en deux couches. ¦ Then paint the thick branch, in two coats.",
       "Arrêtez-vous au bord des fleurs et de l'oiseau : ils restent blancs. ¦ Stop at the edge of the flowers and of the bird: they stay white."],
      "Une branche souple qui monte vers la droite. ¦ A supple branch rising to the right.", "Une branche un peu irrégulière est plus naturelle : ne la tracez pas à la règle. ¦ A slightly uneven branch looks more natural: do not use a ruler.", "touch_dry"),
     ("Les boutons ¦ The buds", "Quatre petites touches roses au bout des tiges. ¦ Four small touches of pink at the ends of the twigs.", "Au bout des quatre tiges sans fleur. ¦ At the ends of the four twigs with no flower.", "detail", TONES,
      [("Les boutons roses et leur base rouge ¦ The pink buds and their red base", "buds")],
      ["Peignez chaque bouton en rose pâle, en forme de goutte, en deux couches. ¦ Paint each bud pale pink, in the shape of a drop, in two coats.", "Une fois sec, peignez la base en rouge brique, du côté de la tige. ¦ Once dry, paint the base brick red, on the side of the twig."],
      "Quatre boutons prêts à s'ouvrir. ¦ Four buds ready to open.", "Sur le bleu, le rose demande deux couches pour rester clair. ¦ Over blue, pink needs two coats to stay pale.", "touch_dry"),
     ("Les fleurs ¦ The flowers", "Huit fleurs de cerisier, toutes faites de cinq pétales. ¦ Eight cherry flowers, each made of five petals.", "En haut à droite, en bas à gauche et sous la branche. ¦ At the top right, at the bottom left and below the branch.", "round", LAYERS,
      [("Les pétales en blanc cassé ¦ The petals in off-white", "blossoms"), ("Une étoile rose au centre ¦ A pink star in the centre", "blossom_hearts")],
      ["Peignez les cinq pétales en blanc cassé, en partant du centre vers le bord. Passez deux couches. ¦ Paint the five petals off-white, from the centre to the edge. Use two coats.", "Gardez la petite encoche au bout de chaque pétale : c'est elle qui fait la fleur de cerisier. ¦ Keep the small notch at the tip of each petal: it is what makes it a cherry flower.",
       "Une fois sec, posez cinq petites touches de rose pâle au centre. ¦ Once dry, add five small touches of pale pink in the centre."],
      "Des fleurs claires, bien rondes. ¦ Pale, nicely rounded flowers.", "Rincez bien le pinceau avant le blanc : un reste de bleu le salit tout de suite. ¦ Rinse the brush well before using white: any trace of blue dirties it at once.", "fully_dry"),
     ("Le corps de l'oiseau ¦ The bird's body", "Trois grandes formes qui se suivent : la queue, le corps, la gorge. ¦ Three large shapes, one after the other: the tail, the body, the breast.", "Au centre, 6 cm de haut. ¦ In the centre, 6 cm high.", "round", LAYERS,
      [("La queue en bleu de Prusse ¦ The tail in Prussian blue", "tail"), ("Le corps en beige gris ¦ The body in grey beige", "body"), ("La gorge en rouge brique ¦ The breast in brick red", "breast")],
      ["Peignez la queue en bleu de Prusse, par-dessus la branche. ¦ Paint the tail Prussian blue, over the branch.", "Peignez le corps en beige gris, sauf la gorge, la tête et l'aile. ¦ Paint the body grey beige, except for the breast, the head and the wing.",
       "Une fois sec, peignez la gorge en rouge brique, en deux couches. ¦ Once dry, paint the breast brick red, in two coats."],
      "Un oiseau bien rond, à la gorge rouge. ¦ A nicely rounded bird with a red breast.", "Laissez sécher entre deux couleurs : le rouge et le beige se mélangent facilement. ¦ Let each colour dry: red and beige mix easily.", "fully_dry"),
     ("L'aile ¦ The wing", "Une grande feuille foncée, repliée sur le dos. ¦ A large dark leaf shape folded over the back.", "Sur le côté droit du corps. ¦ On the right side of the body.", "round", LIGHT,
      [("L'aile en bleu de Prusse ¦ The wing in Prussian blue", "wing"), ("Une bande claire ¦ A pale band", "wing_band")],
      ["Peignez l'aile en bleu de Prusse, ronde en haut et pointue vers la queue. ¦ Paint the wing Prussian blue, rounded at the top and pointed towards the tail.", "Une fois sec, tracez une bande en blanc cassé au pinceau à détails, d'un seul geste courbe. ¦ Once dry, paint an off-white band with the detail brush, in a single curved stroke."],
      "L'aile rejoint la queue sans coupure. ¦ The wing runs into the tail without a gap.", "La bande claire doit rester fine : 2 mm suffisent. ¦ Keep the pale band thin: 2 mm is enough.", "touch_dry"),
     ("La tête ¦ The head", "Une calotte foncée et un petit bec. ¦ A dark cap and a small beak.", "En haut de l'oiseau, tournée vers la gauche. ¦ At the top of the bird, facing left.", "round", LAYERS,
      [("La tête en bleu de Prusse ¦ The head in Prussian blue", "cap"), ("Le bec en jaune doré ¦ The beak in golden yellow", "beak")],
      ["Peignez la tête en bleu de Prusse, avec un arrondi au-dessus de la gorge. ¦ Paint the head Prussian blue, with a curve above the breast.", "Une fois sec, peignez le bec en jaune doré : court, large et pointé un peu vers le bas. ¦ Once dry, paint the beak golden yellow: short, wide and pointing slightly down."],
      "L'oiseau regarde vers la gauche. ¦ The bird is looking to the left.", "Un bec trop long change d'oiseau : gardez-le court. ¦ A beak that is too long makes it another bird: keep it short.", "fully_dry"),
     ("L'œil et les pattes ¦ The eye and the feet", "De très petits détails, et l'oiseau prend vie. ¦ Very small details, and the bird comes to life.", "Sur la tête, puis entre le ventre et la branche. ¦ On the head, then between the belly and the branch.", "detail", LAYERS,
      [("Un rond clair et un point foncé ¦ A pale circle and a dark dot", "eye"), ("Deux petites pattes ¦ Two small feet", "feet")],
      [AGAIN, "Posez un petit rond en blanc cassé. Une fois sec, ajoutez un point en bleu de Prusse au milieu, avec le bout du manche du pinceau. ¦ Place a small off-white circle. Once dry, add a Prussian blue dot in the middle with the tip of the brush handle.", "Tracez deux petits traits en jaune doré, du ventre à la branche. ¦ Paint two short golden yellow lines, from the belly to the branch."],
      "Un regard rond et vif. ¦ A round, lively eye.", "Trop gros, l'œil fait dessin animé : 4 à 5 mm suffisent. ¦ Too large, the eye looks like a cartoon: 4 to 5 mm is enough.", "touch_dry"),
     ("Le cœur des fleurs ¦ The hearts of the flowers", "Une pluie de petits points pour finir. ¦ A sprinkle of small dots to finish.", "Au centre des huit fleurs. ¦ In the centre of the eight flowers.", "detail", LIGHT,
      [("Cinq points jaunes et un point rouge par fleur ¦ Five yellow dots and one red dot per flower", "blossom_dots")],
      ["Avec le bout du manche du pinceau, posez cinq points en jaune doré entre les touches roses. ¦ With the tip of the brush handle, place five golden yellow dots between the touches of pink.", "Ajoutez un point en rouge brique au milieu de chaque fleur. ¦ Add a brick red dot in the middle of each flower.", SIGN],
      "Votre oiseau est prêt à être accroché. ¦ Your bird is ready to hang.", "Reprenez de la peinture tous les deux ou trois points, pour qu'ils aient la même taille. ¦ Take more paint every two or three dots, so that they are the same size.", "touch_dry")])


# ---------------------------------------------------------------- 2. Le bouquet de coquelicots

BACK = "Peignez d'abord les pétales du fond en rouge brique et laissez sécher. ¦ First paint the back petals brick red and let them dry."
FRONT = "Peignez les deux pétales de devant en rouge orangé, avec un bord un peu tremblé. ¦ Paint the two front petals orange red, with a slightly wavy edge."
FOLD = "Une fois sec, tracez deux plis en brun rouge sur chaque pétale de devant, au pinceau à détails. ¦ Once dry, paint two red brown folds on each front petal, with the detail brush."
tutoriel("bouquet_coquelicots", "Le bouquet de coquelicots", "Le bouquet de coquelicots ¦ The bunch of poppies", "Un bouquet de coquelicots sur un fond bleu pâle ¦ A bunch of poppies on a pale blue background", 2,
    ["Des pétales froissés : un bord irrégulier est parfait. ¦ Crumpled petals: an uneven edge is perfect.", "Deux rouges suffisent pour toutes les fleurs. ¦ Two reds are enough for all the flowers."],
    {},
    dict(pale="le fond ¦ the background", green="les tiges et les feuilles du fond ¦ the stems and the back leaves", green_dark="les feuilles de devant et la base des fleurs ¦ the front leaves and the base of the flowers", red="les pétales du fond ¦ the back petals", vermilion="les pétales de devant ¦ the front petals",
         brown="les plis des pétales ¦ the folds of the petals", navy="le cœur des fleurs ¦ the hearts of the flowers"),
    dict(composition="Quatre fleurs à des hauteurs différentes, sur des tiges qui se croisent en bas. ¦ Four flowers at different heights, on stems that cross at the bottom.", foreground="La petite fleur ouverte et les deux feuilles foncées. ¦ The small open flower and the two dark leaves.", middle="La grande fleur et les deux de profil. ¦ The large flower and the two seen from the side.",
         background="Un bleu très pâle, uni. ¦ A plain, very pale blue.", light="Une lumière égale, sans ombre portée. ¦ Even light with no cast shadows.", shadows="Un rouge plus foncé pour les pétales du fond. ¦ A darker red for the back petals.", harmony="Des rouges chauds sur un bleu doux. ¦ Warm reds on a soft blue.", details="Le cœur presque noir, entouré de petits points. ¦ The almost black heart, surrounded by small dots."),
    drawing("les fleurs, les tiges et les feuilles", "the flowers, the stems and the leaves"),
    [around("bleu très pâle", "very pale blue", [("Le bleu pâle, autour des formes ¦ The pale blue, around the shapes", "sky")]),
     ("Les tiges ¦ The stems", "Six tiges souples qui partent du même endroit. ¦ Six supple stems that start from the same place.", "Du bas de la toile jusqu'aux fleurs. ¦ From the bottom of the canvas up to the flowers.", "round", LAYERS,
      [("Deux feuilles claires ¦ Two light leaves", "leaves_back"), ("Les tiges ¦ The stems", "stems")],
      ["Peignez les deux longues feuilles en vert doux, larges au milieu et pointues au bout. ¦ Paint the two long leaves soft green, wide in the middle and pointed at the tip.", "Tracez chaque tige du bas vers la fleur, d'un geste lent et continu. ¦ Paint each stem from the bottom up to the flower, in one slow, continuous movement.", "En bas, les tiges se croisent : c'est normal. ¦ The stems cross at the bottom: that is how it should be."],
      "Des tiges fines et courbes, comme dans un vrai bouquet. ¦ Thin, curved stems, as in a real bunch.", "Des tiges toutes droites font raide : suivez les courbes du modèle. ¦ Straight stems look stiff: follow the curves of the model.", "touch_dry"),
     ("Les feuilles foncées ¦ The dark leaves", "Deux grandes feuilles qui tiennent le bouquet. ¦ Two large leaves that hold the bunch together.", "En bas, de chaque côté des tiges. ¦ At the bottom, on either side of the stems.", "round", FLAT,
      [("Deux feuilles en vert sapin ¦ Two leaves in fir green", "leaves")],
      ["Posez le pinceau à la base de la feuille, appuyez au milieu, puis relevez-le pour finir en pointe. ¦ Place the brush at the base of the leaf, press in the middle, then lift it to end in a point.", "Passez une deuxième couche si le bleu se voit encore. ¦ Add a second coat if the blue still shows."],
      "Une base solide, un peu cachée par les tiges. ¦ A solid base, with the stems tucked behind.", "Pas besoin de nervures : ces feuilles restent toutes simples. ¦ No veins needed: these leaves stay very simple.", "fully_dry"),
     ("Les deux boutons ¦ The two buds", "Deux fleurs qui commencent à s'ouvrir. ¦ Two flowers that are starting to open.", "Au bout des tiges, tout à gauche et tout à droite. ¦ At the ends of the stems, on the far left and the far right.", "detail", LAYERS,
      [("Les pétales, puis l'enveloppe verte ¦ The petals, then the green case", "buds")],
      ["Peignez la pointe du bouton en rouge brique, puis sa moitié droite en rouge orangé. ¦ Paint the tip of the bud brick red, then its right half orange red.", "Une fois sec, peignez l'enveloppe en vert sapin, avec deux pointes qui remontent sur le rouge. ¦ Once dry, paint the case fir green, with two points rising over the red."],
      "Deux boutons bien droits au bout de leur tige. ¦ Two upright buds at the ends of their stems.", "Gardez-les petits : 2 cm de haut environ. ¦ Keep them small: about 2 cm high.", "touch_dry"),
     ("Les fleurs de profil ¦ The flowers seen from the side", "Deux coupes ouvertes vers le haut. ¦ Two cups opening upwards.", "En haut à droite, puis à gauche. ¦ At the top right, then on the left.", "round", TONES,
      [("Le pétale du fond ¦ The back petal", "sides_back"), ("Les deux pétales de devant ¦ The two front petals", "sides_front"), ("Les plis et la base verte ¦ The folds and the green base", "sides_folds cups")],
      [BACK, FRONT, FOLD, "Terminez par un petit ovale en vert sapin, là où la fleur rejoint la tige. ¦ Finish with a small fir green oval where the flower meets the stem."],
      "Deux coquelicots légers, penchés chacun de son côté. ¦ Two light poppies, each leaning its own way.", "Laissez dépasser un peu de rouge foncé derrière : c'est lui qui donne la profondeur. ¦ Let a little dark red show behind: it is what gives depth.", "fully_dry"),
     ("La grande fleur ¦ The large flower", "La vedette du bouquet, grande ouverte. ¦ The star of the bunch, wide open.", "En haut, à gauche du centre : 8 cm de large. ¦ At the top, left of centre: 8 cm wide.", "flat", TONES,
      [("Les pétales du fond ¦ The back petals", "big_back"), ("Les pétales de devant ¦ The front petals", "big_front"), ("Les plis ¦ The folds", "big_folds")],
      [BACK, FRONT, "Peignez du centre vers le bord : les traces du pinceau suivent alors le pétale. ¦ Paint from the centre to the edge: the brush marks then follow the petal.", FOLD],
      "Une grande fleur à quatre pétales. ¦ A large flower with four petals.", "Un bord trop lisse fait artificiel : laissez trembler le pinceau. ¦ An edge that is too smooth looks artificial: let the brush wobble.", "fully_dry"),
     ("La petite fleur ouverte ¦ The small open flower", "La même en plus petit, devant la grande. ¦ The same, smaller, in front of the large one.", "Au centre, un peu à droite : 6 cm de large. ¦ In the centre, slightly to the right: 6 cm wide.", "round", TONES,
      [("Les pétales du fond ¦ The back petals", "small_back"), ("Les pétales de devant ¦ The front petals", "small_front"), ("Les plis ¦ The folds", "small_folds")],
      [BACK, FRONT, FOLD, "Elle passe devant la grande fleur : recouvrez-en un petit morceau. ¦ It sits in front of the large flower: paint over a small part of it."],
      "Les fleurs se touchent et forment un vrai bouquet. ¦ The flowers touch and make a real bunch.", "Attendez que la grande fleur soit bien sèche, sinon les rouges se mélangent. ¦ Wait until the large flower is fully dry, or the reds will mix.", "fully_dry"),
     ("Le cœur des fleurs ¦ The hearts of the flowers", "Le rond sombre qui fait reconnaître le coquelicot. ¦ The dark circle that makes a poppy a poppy.", "Au centre des deux fleurs ouvertes. ¦ In the centre of the two open flowers.", "round", LAYERS,
      [("Un rond foncé, puis un rond vert ¦ A dark circle, then a green one", "hearts")],
      [AGAIN, "Peignez un rond en bleu de Prusse, un peu écrasé. ¦ Paint a slightly flattened Prussian blue circle.", "Une fois sec, posez un rond plus petit en vert doux au milieu. ¦ Once dry, add a smaller soft green circle in the middle."],
      "Deux cœurs presque noirs qui attirent le regard. ¦ Two almost black hearts that catch the eye.", "Le vert sur le bleu foncé demande deux couches. ¦ Green over dark blue needs two coats.", "touch_dry"),
     ("Les étamines ¦ The stamens", "Une couronne de petits points, et c'est fini. ¦ A ring of small dots, and it is finished.", "Autour des deux cœurs. ¦ Around the two hearts.", "detail", LIGHT,
      [("Des points tout autour ¦ Dots all around", "stamens")],
      ["Trempez le bout du manche du pinceau dans le bleu de Prusse et posez une quinzaine de points autour de chaque cœur. ¦ Dip the tip of the brush handle in Prussian blue and place about fifteen dots around each heart.", "Laissez un petit espace entre le cœur et les points. ¦ Leave a small gap between the heart and the dots.", SIGN],
      "Votre bouquet est prêt à être accroché. ¦ Your bunch is ready to hang.", "Des points un peu irréguliers sont plus naturels : ne les mesurez pas. ¦ Slightly uneven dots look more natural: do not measure them.", "touch_dry")])


# ---------------------------------------------------------------- 3. Les grues

tutoriel("grues", "Les grues", "Les grues ¦ The cranes", "Trois grues au bord de l'eau, devant le mont Fuji ¦ Three cranes at the water's edge, in front of Mount Fuji", 2,
    ["Un paysage en grandes bandes, facile à remplir. ¦ A landscape made of large bands, easy to fill in.", "Les cous et les pattes demandent une main légère. ¦ The necks and the legs need a light hand."],
    dict(artist="Katsushika Hokusai", date="ca. 1830–32", kind="country"),
    dict(sand="le ciel ¦ the sky", blue="le haut du ciel et l'eau ¦ the top of the sky and the water", navy="le Fuji, les pattes, les queues et les cous ¦ Mount Fuji, the legs, the tails and the necks", foam="la neige, le bord de la brume et les grues ¦ the snow, the edge of the mist and the cranes",
         green="la colline et la prairie ¦ the hill and the meadow", mist="la brume ¦ the mist", green_dark="les buissons ¦ the bushes", pale="les reflets de l'eau ¦ the ripples on the water", yellow="les becs ¦ the beaks", red="la tache rouge des têtes ¦ the red patch on the heads"),
    dict(composition="Trois grues devant, une montagne à droite : le regard va des unes à l'autre. ¦ Three cranes in front, a mountain on the right: the eye moves from one to the other.", foreground="L'eau et les trois grues. ¦ The water and the three cranes.", middle="La prairie, les buissons et la brume. ¦ The meadow, the bushes and the mist.", background="Le mont Fuji sous un ciel doré. ¦ Mount Fuji under a golden sky.",
         light="Une lumière égale de petit matin. ¦ Even early morning light.", shadows="Aucune ombre : seulement des aplats. ¦ No shadows: only flat colours.", harmony="Des verts et des bleus calmes, réveillés par trois points rouges. ¦ Calm greens and blues, lifted by three red dots.", details="La courbe des cous, chacun différent. ¦ The curve of the necks, each one different."),
    drawing("les grues, le mont Fuji et le paysage", "the cranes, Mount Fuji and the landscape"),
    [("Le ciel ¦ The sky", "Un ciel doré, avec une bande bleue tout en haut comme sur les estampes. ¦ A golden sky, with a blue band at the very top as on Japanese prints.", "Le tiers du haut et les côtés de la toile. ¦ The top third and the sides of the canvas.", "flat", TAPE,
      [("Le ciel en sable doré ¦ The sky in golden sand", "sky"), ("La bande bleue ¦ The blue band", "top")],
      ["Peignez le ciel en sable doré autour de la montagne et des têtes, en deux couches. ¦ Paint the sky golden sand around the mountain and the heads, in two coats.", "Inutile de peindre tout le bas : les autres couleurs le couvriront. ¦ No need to paint all of the lower part: the other colours will cover it.",
       "Une fois bien sec, collez du scotch de masquage à 1,2 cm du haut et peignez la bande en bleu moyen. ¦ Once fully dry, stick masking tape 1.2 cm from the top and paint the band mid blue."],
      "Un ciel chaud, fermé en haut par une ligne bien nette. ¦ A warm sky, closed at the top by a crisp line.", "Lissez le scotch avec l'ongle pour éviter les bavures. ¦ Smooth the tape with a fingernail to prevent bleeding.", "fully_dry", "masking_tape"),
     ("Le mont Fuji ¦ Mount Fuji", "La grande montagne calme, au fond. ¦ The large, calm mountain in the background.", "À droite, juste sous la bande bleue. ¦ On the right, just below the blue band.", "flat", LAYERS,
      [("La montagne en bleu de Prusse ¦ The mountain in Prussian blue", "fuji"), ("La neige en blanc cassé ¦ The snow in off-white", "snow")],
      ["Peignez la montagne en bleu de Prusse, avec des pentes un peu creusées. ¦ Paint the mountain Prussian blue, with slightly hollow slopes.", "Peignez la neige en blanc cassé, avec un bas en zigzag. Passez deux couches. ¦ Paint the snow off-white, with a zigzag lower edge. Use two coats."],
      "Une montagne sombre au sommet tout blanc. ¦ A dark mountain with a pure white top.", "Un zigzag irrégulier est plus beau : variez la longueur des pointes. ¦ An uneven zigzag looks better: vary the length of the points.", "fully_dry"),
     ("La colline et la brume ¦ The hill and the mist", "Une bande de brume sépare le lointain du premier plan. ¦ A band of mist separates the distance from the foreground.", "Au pied du Fuji, puis sur toute la largeur. ¦ At the foot of Mount Fuji, then across the full width.", "round", LAYERS,
      [("La colline en vert doux ¦ The hill in soft green", "hill"), ("La brume en beige gris ¦ The mist in grey beige", "mist"), ("Son bord en blanc cassé ¦ Its edge in off-white", "mist_edge")],
      ["Peignez la colline ronde en vert doux, devant le Fuji. ¦ Paint the rounded hill soft green, in front of Mount Fuji.", "Peignez la bande de brume en beige gris, en contournant les cous des grues. ¦ Paint the band of mist grey beige, going around the necks of the cranes.", "Une fois sec, suivez le haut de la brume d'un trait en blanc cassé. ¦ Once dry, follow the top of the mist with an off-white line."],
      "Le Fuji semble flotter au-dessus de la brume. ¦ Mount Fuji seems to float above the mist.", "Le trait blanc doit onduler doucement : pas de règle. ¦ The white line should wave gently: no ruler.", "touch_dry"),
     ("La prairie ¦ The meadow", "Une grande bande verte derrière les grues. ¦ A large green band behind the cranes.", "La moitié du bas, sauf l'eau. ¦ The lower half, except for the water.", "flat", LAYERS,
      [("La prairie en vert doux ¦ The meadow in soft green", "meadow"), ("Les buissons en vert sapin ¦ The bushes in fir green", "bushes")],
      ["Suivez d'abord le contour des grues au pinceau rond, en vert doux. ¦ First follow the outline of the cranes with the round brush, in soft green.", "Remplissez le reste au pinceau plat, en deux couches. ¦ Fill in the rest with the flat brush, in two coats.", "Une fois sec, peignez les buissons en vert sapin : trois petites bosses rondes chacun. ¦ Once dry, paint the bushes fir green: three small rounded bumps each."],
      "Les trois grues apparaissent en blanc sur le vert. ¦ The three cranes appear in white against the green.", "Prenez votre temps autour des cous : ce sont eux qui font l'élégance des grues. ¦ Take your time around the necks: they are what makes the cranes elegant.", "fully_dry"),
     ("L'eau ¦ The water", "Une bande bleue où les grues ont les pieds. ¦ A blue band where the cranes are standing.", "Les 2 derniers centimètres. ¦ The last 2 centimetres.", "flat", LAYERS,
      [("L'eau en bleu moyen ¦ The water in mid blue", "water"), ("Quelques reflets ¦ A few ripples", "ripples")],
      ["Peignez l'eau en bleu moyen, avec un bord qui ondule. ¦ Paint the water mid blue, with a wavy edge.", "Une fois sec, tracez quatre traits horizontaux en bleu très pâle. ¦ Once dry, paint four horizontal lines in very pale blue."],
      "Une eau calme au pied des grues. ¦ Calm water at the cranes' feet.", "Quatre reflets suffisent : trop de traits agitent l'eau. ¦ Four ripples are enough: too many lines make the water look rough.", "fully_dry"),
     ("Les pattes et les queues ¦ The legs and the tails", "Les parties foncées, avant le blanc du corps. ¦ The dark parts, before the white of the bodies.", "Sous chaque grue et à l'arrière. ¦ Under each crane and at the back.", "detail", FINE,
      [("Les pattes ¦ The legs", "legs"), ("Les plumes de la queue ¦ The tail feathers", "tails")],
      ["Ajoutez quelques gouttes d'eau au bleu de Prusse : la peinture doit couler comme de l'encre. ¦ Add a few drops of water to the Prussian blue: the paint should flow like ink.", "Tracez chaque patte de haut en bas, le petit doigt posé sur la toile. ¦ Paint each leg from top to bottom, resting your little finger on the canvas.", "Peignez les plumes de la queue avec une peinture plus épaisse : trois ou quatre pointes par grue. ¦ Paint the tail feathers with thicker paint: three or four points per crane."],
      "Des pattes longues et fines. ¦ Long, thin legs.", "Si une patte est trop épaisse, laissez sécher et reprenez-la avec la couleur du fond. ¦ If a leg is too thick, let it dry and trim it with the background colour.", "fully_dry"),
     ("Le corps des grues ¦ The cranes' bodies", "Trois formes blanches, du dos jusqu'à la tête. ¦ Three white shapes, from the back up to the head.", "Au premier plan, de gauche à droite. ¦ In the foreground, from left to right.", "round", FLAT,
      [("Les trois corps en blanc cassé ¦ The three bodies in off-white", "bodies")],
      ["Peignez le corps en blanc cassé, puis le cou d'un seul geste jusqu'à la tête. ¦ Paint the body off-white, then the neck in a single stroke up to the head.", "Passez deux couches fines plutôt qu'une épaisse. ¦ Two thin coats are better than one thick coat.", "Recouvrez le début des plumes foncées, pour que la queue semble sortir du corps. ¦ Cover the start of the dark feathers, so that the tail seems to come out of the body."],
      "Trois grues, chacune avec sa pose. ¦ Three cranes, each with its own pose.", "Rincez bien le pinceau avant le blanc : un reste de vert le salit tout de suite. ¦ Rinse the brush well before using white: any trace of green dirties it at once.", "fully_dry"),
     ("Les cous et les becs ¦ The necks and the beaks", "La bande sombre qui souligne la courbe du cou. ¦ The dark band that follows the curve of the neck.", "Sur chaque cou, puis au bout de chaque tête. ¦ On each neck, then at the tip of each head.", "detail", LAYERS,
      [("Une bande en bleu de Prusse ¦ A Prussian blue band", "necks"), ("Les becs en jaune doré ¦ The beaks in golden yellow", "beaks")],
      [AGAIN, "Tracez une bande en bleu de Prusse sur chaque cou, en laissant du blanc de chaque côté. ¦ Paint a Prussian blue band on each neck, leaving some white on either side.", "Peignez les becs en jaune doré : un long triangle très fin. ¦ Paint the beaks golden yellow: a long, very thin triangle."],
      "On reconnaît tout de suite des grues du Japon. ¦ You can tell at once that these are Japanese cranes.", "Finissez le bec en relevant le pinceau : la pointe vient toute seule. ¦ Finish the beak by lifting the brush: the point comes by itself.", "touch_dry"),
     ("Les taches rouges ¦ The red patches", "Trois petites touches vives, et c'est fini. ¦ Three small bright touches, and it is finished.", "Sur le dessus des trois têtes. ¦ On top of the three heads.", "detail", LIGHT,
      [("Un petit ovale rouge par grue ¦ One small red oval per crane", "caps")],
      ["Posez un petit ovale en rouge brique sur chaque tête, d'une seule touche. ¦ Place a small brick red oval on each head, in a single touch.", "Reculez de deux pas et corrigez seulement ce qui vous gêne. ¦ Take two steps back and correct only what bothers you.", SIGN],
      "Vos grues sont prêtes à être accrochées. ¦ Your cranes are ready to hang.", "Un point trop gros ressemble à un chapeau : restez à 5 mm. ¦ A dot that is too large looks like a hat: keep it to 5 mm.", "touch_dry")])
