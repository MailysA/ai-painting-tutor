# Mettre l'app en ligne

Le site tourne sur Google Cloud Run, en Belgique. Il s'éteint quand personne ne l'utilise. Les données et les images
sont dans Supabase. Les tutoriels se créent et se publient **depuis le Mac**, jamais depuis le site.

## Avant de commencer

1. **Qui peut entrer** : dans `.env`, `ALLOWED_EMAILS=*` ouvre le site à tous (depuis le 01/01/2027). Pour un test privé, écrire à la place
   les adresses Google, séparées par des virgules : `ALLOWED_EMAILS=a@gmail.com,b@gmail.com`.
   Les adresses de `ADMIN_EMAILS` sont invitées d'office, mais comme simples utilisateurs du site.
2. **Paiement Google Cloud** : le projet doit avoir un [compte de facturation](https://console.cloud.google.com/billing).
   Google demande une carte, même si l'usage reste gratuit.
3. **Alerte** : créer un [budget](https://console.cloud.google.com/billing/budgets) de 5 €. Il prévient par email, il ne bloque pas les dépenses.

## Mettre en ligne

Trouver le nom du projet sur la [console Google Cloud](https://console.cloud.google.com), puis :

```bash
gcloud auth login                                                      # une seule fois
.venv/bin/python deploy/cloud_run.py --project NOM_DU_PROJET           # montre l'adresse du site, ne fait rien
.venv/bin/python deploy/cloud_run.py --project NOM_DU_PROJET --go      # met en ligne
```

Le script active les services Google nécessaires, range les trois secrets (base, images, connexion) dans Secret Manager,
crée une identité qui ne peut lire que ces secrets, puis construit et lance le site.

**Une seule fois, pour la connexion Google** : ouvrir les [clients OAuth](https://console.cloud.google.com/auth/clients), choisir
celui de l'app et ajouter dans « URI de redirection autorisés » l'adresse affichée par le script, qui finit par
`/oauth2callback`. Garder celle de `localhost`. Si l'[audience](https://console.cloud.google.com/auth/audience) est en mode « Test »,
seules les adresses ajoutées là peuvent se connecter : pour un site ouvert à tous, cliquer sur « Publier l'application ».

## Ensuite

| Je veux… | Je fais… |
|---|---|
| Refermer le site, ou changer les testeurs | Modifier `ALLOWED_EMAILS`, puis relancer la commande avec `--go` |
| Publier un tutoriel | Le publier depuis le Mac (`APP_MODE=public`) : il apparaît sur le site |
| Mettre à jour le code | Relancer la commande avec `--go` |
| Sauvegarder | `.venv/bin/python -m scripts.backup`, une fois par semaine |
| Fermer le site | `gcloud run services delete painting-tutor --region europe-west1 --project NOM_DU_PROJET` (Supabase n'est pas touché) |

## Sécurité

- Chacun entre avec son compte Google et ne voit que ses propres données. L'app le vérifie à chaque action.
- Il faut être connecté pour envoyer un fichier. Les photos sont limitées : 10 par tableau, 60 par compte, 300 par jour pour tout le site.
- Une même adresse Internet ne peut pas ouvrir plus de 15 onglets, et aucun autre site ne peut afficher celui-ci dans une page (`frontend/server.py`).
- Les erreurs techniques ne sont pas montrées aux visiteurs : elles sont dans les journaux de Cloud Run.
- Il n'y a aucun administrateur en ligne : personne ne peut créer, publier ou envoyer une image depuis le site.
- L'API n'est pas joignable d'Internet, et sa clé change à chaque démarrage.
- Les clés OpenAI et Modal ne sont pas envoyées au serveur.
- S'il manque un réglage de sécurité, l'app refuse de démarrer.

## Coût

Cloud Run offre [180 000 secondes de processeur par mois](https://cloud.google.com/run/pricing), soit environ 50 heures avec au moins un
onglet ouvert. Au-delà, l'usage est facturé. Une seule machine tourne à la fois (environ 80 visiteurs en même temps) : même occupée jour et nuit, elle ne peut pas coûter plus
que le prix d'une machine pendant un mois. Le stockage de l'image du site peut coûter quelques centimes.

Trois garde-fous :

- **Pause** : après 15 minutes sans aucun geste, la page coupe sa liaison avec le serveur et propose « Reprendre » (`frontend/pause.js`).
- **Fermeture à 48 h** : au-delà dans le mois, le site affiche « L'atelier rouvre le 1er… » (`MONTHLY_HOURS_LIMIT` dans `deploy/cloud_run.py`).
  Le mois est celui de Google : il change vers 9 h du matin en France. Le site compte lui-même ses heures ; ce n'est pas le compteur de Google.
- **Alerte** : Google envoie un email au-delà de 40 h sur 30 jours ([alertes](https://console.cloud.google.com/monitoring/alerting)).

Supabase gratuit se met en pause après une semaine sans activité : le relancer depuis son tableau de bord.
