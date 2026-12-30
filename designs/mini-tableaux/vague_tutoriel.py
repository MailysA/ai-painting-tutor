"""Le tutoriel « La grande vague », d'après Hokusai : les textes (français ¦ anglais) et ce que chaque petite image ajoute.

Même principe que campagne_tutoriels.py, sur une toile en paysage de 20 x 15 cm. Le dessin vient de vague.py.
"""
import vague as v
from dolce_vita_tutoriels import FLAT, TAPE, S, base, transfer
from tropical_tutoriels import LAYERS, LIGHT, SIGN, STOP, TONES, one

C = {  # clé -> (couleur visée, nom)
    "sand": (v.SKY, "sable doré ¦ golden sand"), "haze": (v.HAZE, "beige gris ¦ grey beige"), "smoke": (v.SMOKE, "gris brume ¦ misty grey"),
    "foam": (v.FOAM, "blanc cassé ¦ off-white"), "pale": (v.PALE, "bleu très pâle ¦ very pale blue"), "blue": (v.BLUE, "bleu moyen ¦ mid blue"), "navy": (v.NAVY, "bleu de Prusse ¦ Prussian blue"),
    "boat": (v.BOAT, "bois clair ¦ light wood"), "wood": (v.BOAT_DARK, "brun ¦ brown"),
}
RETRACE = "Une fois la peinture bien sèche, reposez le modèle au même endroit et retracez les formes qui viennent. ¦ Once the paint is fully dry, put the model back in place and trace the next shapes again."
sketch = transfer(False, "la vague, le mont Fuji et la barque", "the wave, Mount Fuji and the boat")
sketch["instructions"] = [t.replace("15 × 20 cm", "20 × 15 cm") for t in sketch["instructions"]]
sketch["mistakes"] = [t.replace("15 cm de large", "20 cm de large").replace("15 cm wide", "20 cm wide") for t in sketch["mistakes"]]
streak_a, streak_navy, streak_b, streak_navy_right, streak_c, streak_d, streak_low = v.streaks

STEPS = [
    base("sand", "sable doré", "golden sand", v.sky),
    S("La brume ¦ The mist", "Deux bandes grises pour un ciel lourd, au ras de la mer. ¦ Two grey bands for a heavy sky, just above the sea.", "La moitié du bas : la première bande commence à 7,3 cm du haut, la seconde à 8,9 cm. ¦ The lower half: the first band starts 7.3 cm from the top, the second 8.9 cm.",
      "flat", TAPE, "haze smoke", [("Tout le bas en beige gris ¦ The whole lower part in grey beige", v.haze), ("Une bande plus foncée ¦ A darker band", v.smoke)],
      ["Collez une bande de scotch de masquage bien droite à 7,3 cm du haut et peignez dessous en beige gris. ¦ Stick a straight strip of masking tape 7.3 cm from the top and paint grey beige below it.",
       "Retirez le scotch, laissez sécher, puis recommencez à 8,9 cm avec le gris brume. ¦ Peel off the tape, let it dry, then repeat at 8.9 cm with the misty grey.",
       "Inutile de soigner le bas de la toile : la vague le couvrira. ¦ No need to be careful at the bottom of the canvas: the wave will cover it."],
      "Trois tons du plus clair au plus foncé, en allant vers la mer. ¦ Three tones, from lightest to darkest towards the sea.", ["Un gris trop noir écrase le Fuji : il doit rester plus clair que la montagne. ¦ A grey that is too black hides Mount Fuji: keep it lighter than the mountain."], "fully_dry", ["masking_tape"]),
    sketch,
    S("Le mont Fuji ¦ Mount Fuji", "La petite montagne enneigée, loin derrière la vague. ¦ The small snowy mountain, far behind the wave.", "À droite du centre : 6 cm de large, 2 cm de haut. ¦ Right of centre: 6 cm wide, 2 cm high.",
      "round", LAYERS, "navy foam", [("La montagne en bleu de Prusse ¦ The mountain in Prussian blue", v.fuji), ("La neige en blanc cassé ¦ The snow in off-white", v.snow)],
      ["Peignez la montagne en bleu de Prusse, avec des pentes un peu creusées. ¦ Paint the mountain Prussian blue, with slightly hollow slopes.",
       "Une fois sec, posez la neige en blanc cassé, avec un bas en zigzag. Passez deux couches. ¦ Once dry, add the snow in off-white, with a zigzag lower edge. Use two coats.",
       "Descendez un peu plus bas que le trait de la vague : elle passera par-dessus. ¦ Go slightly below the line of the wave: it will be painted over it."],
      "Un Fuji minuscule, qui rend la vague immense. ¦ A tiny Mount Fuji that makes the wave look huge.", ["Une montagne trop grande casse l'effet : respectez la taille du modèle. ¦ A mountain that is too big spoils the effect: keep to the size of the model."]),
    S("La silhouette de la vague ¦ The shape of the wave", "Toute la mer en une seule forme claire. C'est la courbe la plus importante du tableau. ¦ The whole sea in a single pale shape. It is the most important curve of the painting.", "Toute la gauche, le bas et la pente de droite. ¦ The whole left side, the bottom and the slope on the right.",
      "flat", FLAT, "foam", [("Toute la mer en blanc cassé ¦ The whole sea in off-white", v.swell)],
      ["Au pinceau rond, suivez d'abord le contour : le dos de la vague, puis le grand creux jusqu'à droite. ¦ With the round brush, follow the outline first: the back of the wave, then the large hollow across to the right.",
       "Remplissez au pinceau plat, en deux couches, pour cacher le gris. ¦ Fill it in with the flat brush, in two coats, to hide the grey.", RETRACE],
      "Une grande forme blanche qui se penche vers la droite. ¦ A large white shape leaning to the right.", ["Tracez la courbe d'un geste lent et continu : des petits coups la rendent bosselée. ¦ Paint the curve in one slow, continuous movement: short dabs make it bumpy."], "fully_dry"),
    S("Le creux bleu foncé ¦ The dark blue hollow", "Le grand bleu qui donne sa force à la vague. ¦ The deep blue that gives the wave its power.", "Sous la crête, dans le coin gauche, sous la barque et à droite. ¦ Under the crest, in the left corner, under the boat and on the right.",
      "round", LAYERS, "navy", [("Le creux de la grande vague ¦ The hollow of the big wave", v.hollow), ("Le coin gauche et le creux sous la barque ¦ The left corner and the hollow under the boat", v.corner + v.trough), ("Les vagues de droite ¦ The waves on the right", v.right + streak_navy + streak_navy_right)],
      ["Commencez par le creux de la grande vague, en bleu de Prusse. ¦ Start with the hollow of the big wave, in Prussian blue.", "Peignez ensuite les autres zones foncées, de gauche à droite. ¦ Then paint the other dark areas, from left to right.",
       "Le haut des zones bleues peut rester irrégulier : l'écume le couvrira. ¦ The top of the blue areas can stay uneven: the foam will cover it."],
      "On reconnaît déjà la grande vague. ¦ You can already recognise the great wave.", ["Gardez bien la bosse blanche au premier plan : elle sépare la vague du bas de la toile. ¦ Keep the white mound in the foreground: it separates the wave from the bottom of the canvas."], "fully_dry"),
    S("La barque ¦ The boat", "Une longue barque de pêche, prise dans le creux. ¦ A long fishing boat caught in the trough.", "En bas à droite du centre, 9 cm de long. ¦ At the bottom, right of centre, 9 cm long.",
      "round", TONES, "boat wood", [("La barque en bois clair ¦ The boat in light wood", v.boat), ("Le dessous en brun ¦ The underside in brown", v.boat_shade)],
      ["Peignez la barque en bois clair, en deux couches, fine et pointue aux deux bouts. ¦ Paint the boat in light wood, in two coats, slim and pointed at both ends.", "Une fois sec, peignez une bande brune le long du bas. ¦ Once dry, paint a brown band along the bottom."],
      "Une touche chaude au milieu des bleus. ¦ A warm touch among the blues.", ["Une barque trop épaisse ressemble à une banane : gardez-la fine. ¦ A boat that is too thick looks like a banana: keep it slim."]),
    S("Les reflets bleus ¦ The blue streaks", "De longues bandes qui montrent l'eau qui monte. ¦ Long bands that show the water rising.", "Dans les zones foncées, puis sur la mer à droite. ¦ In the dark areas, then on the sea to the right.",
      "round", LAYERS, "blue", [("Les bandes dans le creux ¦ The bands in the hollow", "".join(v.ribs[:7])), ("Celles du bas à gauche ¦ The ones at the bottom left", "".join(v.ribs[7:])), ("Les vagues longues à droite ¦ The long waves on the right", streak_a + streak_b + streak_c + streak_d + streak_low)],
      ["Peignez chaque bande en bleu moyen, d'un seul geste, de haut en bas. ¦ Paint each band mid blue in a single stroke, from top to bottom.", "Suivez la courbe de la vague : toutes les bandes vont dans le même sens. ¦ Follow the curve of the wave: all the bands flow the same way.",
       "Sur la mer à droite, peignez des formes longues, pointues aux deux bouts. ¦ On the sea to the right, paint long shapes, pointed at both ends."],
      "L'eau semble monter dans la vague. ¦ The water seems to rise into the wave.", ["Laissez du bleu foncé entre les bandes : trop serrées, elles se confondent. ¦ Leave dark blue between the bands: if they are too close, they merge."], "fully_dry"),
    S("Les ombres de l'écume ¦ The shadows of the foam", "Un bleu très pâle qui donnera du relief au blanc. ¦ A very pale blue that will give the white some depth.", "Sur la mer blanche, puis sous les trois bords d'écume. ¦ On the white sea, then under the three edges of foam.",
      "round", TONES, "pale", [("Les ombres sur le blanc ¦ The shadows on the white", "".join(v.mist)), ("Les griffes en bleu très pâle ¦ The claws in very pale blue", v.crest_back + v.middle_back + v.low_back)],
      ["Peignez les longues ombres pâles sur le dos et au pied de la vague. ¦ Paint the long pale shadows on the back and at the foot of the wave.",
       "Peignez ensuite les griffes : appuyez en haut, tournez vers la droite et relevez le pinceau pour finir en pointe. ¦ Then paint the claws: press at the top, turn to the right and lift the brush to end in a point.",
       "Ne cherchez pas la perfection : le blanc en couvrira la plus grande partie. ¦ Do not aim for perfection: the white will cover most of it."],
      "Des rangées de petites griffes pâles, toutes tournées du même côté. ¦ Rows of small pale claws, all turned the same way.", ["Entraînez-vous d'abord sur une feuille : le geste vient en cinq ou six essais. ¦ Practise on a sheet of paper first: the movement comes after five or six tries."], "fully_dry"),
    S("Les griffes d'écume ¦ The claws of foam", "Le détail le plus célèbre de l'estampe. ¦ The most famous detail of the print.", "Sur la crête, au milieu de la vague, en bas à gauche et sur la pente de droite. ¦ On the crest, in the middle of the wave, at the bottom left and on the right slope.",
      "detail", LAYERS, "foam", [("La crête ¦ The crest", v.crest), ("L'écume du milieu ¦ The foam in the middle", v.middle), ("En bas à gauche et à droite ¦ At the bottom left and on the right", v.low + v.side)],
      ["Peignez d'abord la masse d'écume en blanc cassé, puis ajoutez les griffes une par une. ¦ Paint the mass of foam off-white first, then add the claws one by one.", "Décalez chaque griffe un peu plus haut et à droite que la pâle : un liseré bleu doit rester visible. ¦ Shift each claw slightly higher and to the right of the pale one: a blue edge must still show.",
       "Sur le bleu foncé, passez une deuxième couche fine. ¦ Over the dark blue, add a second thin coat."],
      "Des doigts d'écume qui semblent attraper le ciel. ¦ Fingers of foam that seem to grab at the sky.", ["Quelques griffes de moins ne se verront pas : arrêtez-vous quand cela vous plaît. ¦ Nobody will notice a few missing claws: stop when you like the result."], "fully_dry"),
    S("Le trait de l'estampe ¦ The line of the print", "Un contour fin, comme sur une gravure japonaise. ¦ A thin outline, as on a Japanese print.", "Le dos de la vague, puis le grand creux jusqu'au bord droit. ¦ The back of the wave, then the large hollow across to the right edge.",
      "detail", "Trait fin ¦ Fine line", "navy", [("Deux longues lignes ¦ Two long lines", v.ridge)],
      ["Ajoutez quelques gouttes d'eau au bleu de Prusse : la peinture doit couler comme de l'encre. ¦ Add a few drops of water to the Prussian blue: the paint should flow like ink.", "Tracez le dos de la vague de gauche à droite, le petit doigt posé sur la toile. ¦ Paint the back of the wave from left to right, resting your little finger on the canvas.", "Faites de même pour le grand creux. ¦ Do the same for the large hollow."],
      "La vague se détache nettement du ciel. ¦ The wave stands out clearly against the sky.", ["Si le trait tremble, laissez sécher et corrigez-le avec la couleur d'à côté. ¦ If the line wobbles, let it dry and correct it with the colour next to it."]),
    S("Les gouttes ¦ The spray", "Quelques points, et la vague éclate. ¦ A few dots, and the wave breaks.", "Devant la crête et dans le bleu foncé. ¦ In front of the crest and in the dark blue.",
      "detail", LIGHT, "foam", [("Des points de blanc cassé ¦ Off-white dots", v.spray)],
      ["Trempez le bout du manche du pinceau dans le blanc cassé et posez des points de tailles différentes. ¦ Dip the tip of the brush handle in off-white and place dots of different sizes.", "Mettez-en une dizaine dans le ciel et autant dans le bleu. ¦ Place about ten in the sky and as many in the blue.", STOP, SIGN],
      "Votre grande vague est prête à être accrochée. ¦ Your great wave is ready to hang.", ["Des points bien alignés font un motif : dispersez-les. ¦ Dots in neat rows look like a pattern: scatter them."]),
]

TUTORIELS = [dict(
    slug="vague", title="La grande vague ¦ The Great Wave", subject="La grande vague de Kanagawa, avec le mont Fuji au loin ¦ The great wave off Kanagawa, with Mount Fuji in the distance", difficulty=3, level="beginner", size=(v.W, v.H), collection="classics",
    after=dict(artist="Katsushika Hokusai", date="ca. 1830–32", kind="sea", credit="The Metropolitan Museum of Art"),
    reasons=["De grandes formes en aplats, à décalquer. ¦ Large flat shapes to trace.", "Les griffes d'écume demandent de la patience. ¦ The claws of foam take some patience."],
    colours=list(C), where=dict(sand="le ciel ¦ the sky", haze="le bas du ciel ¦ the lower sky", smoke="la brume derrière le Fuji ¦ the mist behind Mount Fuji", foam="l'écume, la neige et les gouttes ¦ the foam, the snow and the spray", pale="les ombres de l'écume ¦ the shadows of the foam",
                                 blue="les reflets de l'eau ¦ the streaks in the water", navy="le creux de la vague, le Fuji et le trait ¦ the hollow of the wave, Mount Fuji and the outline", boat="la barque ¦ the boat", wood="le dessous de la barque ¦ the underside of the boat"),
    texts=dict(composition="La vague occupe toute la gauche et se referme sur le Fuji, tout petit. ¦ The wave fills the whole left side and closes over a tiny Mount Fuji.", foreground="La barque dans le creux et la bosse d'écume. ¦ The boat in the trough and the mound of foam.", middle="La grande vague et ses griffes. ¦ The great wave and its claws.",
               background="Le mont Fuji sous un ciel doré et gris. ¦ Mount Fuji under a golden and grey sky.", light="Une lumière égale, sans ombre portée, comme sur l'estampe. ¦ Even light with no cast shadows, as on the print.", shadows="Un bleu très pâle sous l'écume. ¦ A very pale blue under the foam.",
               harmony="Des bleus froids sur un ciel chaud. ¦ Cool blues against a warm sky.", details="Les griffes d'écume tournent toutes vers la droite. ¦ The claws of foam all turn to the right."),
    steps=STEPS, frame=v.FRAME, C=C,
    model="".join([v.haze, v.smoke, v.fuji, v.snow, v.swell, v.hollow, v.trough, v.corner, v.right, *v.streaks, v.boat, v.boat_shade, *v.ribs, *v.mist, one(v.crest), one(v.middle), one(v.low), v.side]))]
