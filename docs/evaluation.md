# Évaluer les cours générés : quelle variante demande le moins de corrections ?

## Objectif et mesure principale

Choisir la combinaison **modèle d'IA (analyse et rédaction) × modèle de reconstruction (Inverse Painting)**
qui produit un tutoriel de peinture utilisable avec le moins de corrections humaines.

- **Mesure principale : corrections par étape.** Une personne note chaque étape sur les 5 critères,
  de 0 à 3. La note d'une étape est la somme des 5 notes ; la variante gagnante a la moyenne la plus basse.
- **Départage : part d'étapes sans aucune correction.** C'est la part d'étapes utilisables telles quelles.
- **Contrôles automatiques.** Ils repèrent les erreurs objectives avant la relecture (image décalée,
  progression qui recule, mélange qui ne correspond pas à l'image). Ils guident la relecture mais ne la
  remplacent pas.

### Barème (le même pour chaque critère)

| Note | Signification | Exemple |
|---|---|---|
| 0 | Rien à corriger | L'étape peut être suivie telle quelle |
| 1 | Retouche mineure, moins d'une minute | Un mot, une proportion, un nom de couleur à ajuster |
| 2 | Une partie est à réécrire | La consigne de technique ne convient pas à cette zone |
| 3 | Étape fausse ou inutilisable | Le texte décrit autre chose que l'image ; l'image recule |

## Les 5 critères

### 1. Identification des couleurs
- **Relecture :** les couleurs nommées sont-elles celles de la zone peinte ? Les mélanges donnent-ils
  la bonne teinte, la bonne valeur (clair ou foncé) et la bonne saturation ?
- **Contrôles automatiques :**
  - le mélange de l'étape est proche de la couleur mesurée sur l'image (écart ΔE < 20) ;
  - les couleurs sont réalisables avec les peintures choisies.

### 2. Compréhension des formes et de la composition
- **Relecture :** le sujet, les plans et les formes principales sont-ils bien compris ? La zone
  décrite est-elle celle qui change sur l'image ?
- **Contrôles automatiques :**
  - la dernière image correspond au tableau : écart < 10 %, ce qui détecte un recadrage ou un zoom ;
  - les images gardent les proportions du tableau ;
  - les mots de position du texte (haut, bas, gauche, droite) ne contredisent pas l'image.

### 3. Identification des techniques
- **Relecture :** la technique est-elle juste pour l'effet recherché (dégradé pour un ciel, glacis
  pour une ombre, petites touches pour un feuillage) ? Le pinceau convient-il ?
- **Contrôles automatiques :**
  - la technique existe dans la base de connaissances ;
  - elle convient à la taille de la zone (pas de « mise en place des masses » sur 2 % de la toile) ;
  - le pinceau est adapté à la technique.

### 4. Décomposition en étapes
- **Relecture :** l'ordre est-il logique (fond, grandes masses, formes, ombres, détails) ? Chaque
  étape a-t-elle une taille raisonnable ? Manque-t-il une étape ?
- **Contrôles automatiques :**
  - la progression ne revient jamais en arrière ;
  - chaque image apporte un changement visible ;
  - le travail est réparti, pas tout en une seule image ;
  - les grandes masses viennent avant les détails ;
  - le cours compte de 8 à 12 étapes ;
  - chaque étape est liée à sa propre image, dans l'ordre.

### 5. Cohérence pédagogique
- **Relecture :** un débutant peut-il suivre l'étape sans chercher ailleurs ? Le résultat attendu,
  le séchage et les erreurs à éviter sont-ils utiles et propres à ce tableau ?
- **Contrôles automatiques :**
  - toutes les rubriques sont remplies ;
  - le pinceau fait partie de ceux de l'élève ;
  - un débutant a au moins 3 consignes par étape ;
  - le texte est dans la bonne langue ;
  - les consignes sont propres à ce tableau, avec peu de phrases identiques répétées partout.

## Protocole

1. **Jeu de test : au moins 4 tableaux,** les mêmes pour toutes les variantes : un paysage, un coucher
   de soleil ou une marine, des fleurs, et un tableau vertical (la forêt enneigée). Gardez le même
   niveau et les mêmes peintures pour tous.
2. **Variantes :** pour chaque tableau, créez un cours avec chaque combinaison à comparer :
   - modèle d'IA : hors ligne, Claude ou GPT (`LLM_PROVIDER`, `CLAUDE_MODEL`, `OPENAI_MODEL` dans `.env`) ;
   - reconstruction : Inverse Painting sur le Pod, avec éventuellement plusieurs nombres d'étapes
     (`INVERSE_PAINTING_NUM_STAGES`).

   Chaque cours enregistre la variante qui l'a produit (`generated_by`).
3. **Contrôles automatiques :**
   ```bash
   .venv/bin/python -m scripts.evaluate auto --out eval/
   ```
   Le script lit les cours dans `data/` sans les modifier et écrit dans `eval/` :
   - `rapport_auto.md` : les contrôles ratés, à regarder en priorité pendant la relecture ;
   - `grille_<cours>.csv` : une ligne par étape, à ouvrir dans Numbers ou Excel.
4. **Relecture :** remplissez chaque grille avec le cours ouvert dans l'app. Pour limiter les biais,
   cachez la colonne « variante » et relisez les cours dans un ordre mélangé. Si vous relancez la
   commande, les grilles déjà remplies ne sont jamais écrasées.
5. **Bilan :**
   ```bash
   .venv/bin/python -m scripts.evaluate bilan --out eval/
   ```
   Le bilan classe les variantes par corrections par étape. Il donne aussi la moyenne de chaque critère
   et la part de contrôles automatiques réussis. Il est enregistré dans `eval/bilan.md`.

## Règle de décision

- Une variante est **éliminée** si un tableau du jeu de test échoue aux contrôles de reconstruction :
  image finale décalée ou progression qui recule. Aucune rédaction ne peut rattraper des images fausses.
- Parmi les autres, la variante retenue est celle qui a **le moins de corrections par étape**.
- **En cas d'écart de moins de 0,2 :** on retient la variante qui a le plus d'étapes sans correction,
  puis la moins chère.
- **Un critère au-dessus de 1 en moyenne** est un défaut systématique à corriger dans l'app (base de
  connaissances, consignes, prompt), quelle que soit la variante choisie.

## Coûts

- Les contrôles et le bilan sont gratuits et se font en local.
- Créer les cours coûte du temps de Pod (0,59 $/h, environ 2 min par tableau) et, avec une clé
  d'IA, quelques centimes par cours.
