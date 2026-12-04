# Agent Instagram, sans Make : Claude + GitHub

Tout tourne sur GitHub (gratuit pour un dépôt public) et sur ton abonnement Claude.

```
Dimanche : Claude rédige 4 carrousels, les images sont générées, une pull request s'ouvre
Toi      : tu relis (10 à 15 min, sur mobile possible), tu fusionnes = validé
Chaque jour à 18 h : si un carrousel validé a la date du jour, il est publié sur Instagram
```

Rien ne part sans ta fusion. L'agent ne touche jamais aux commentaires ni aux messages privés.

## Installation (une seule fois)

### 1. Le dépôt GitHub
1. Crée un compte GitHub avec un nom et un e-mail neutres, sans lien avec ton identité (le compte Instagram est anonyme, le dépôt est public).
2. Crée un dépôt **public** au nom neutre. Il doit être public : Instagram va chercher les images à une adresse publique.
3. Mets-y tout le contenu de ce dossier, **y compris le dossier caché `.github`**. Le plus simple : ouvre ce dossier dans Claude Code et demande « crée le dépôt public GitHub [nom] et pousse tout ». Sinon, sur github.com : Add file > Upload files, puis crée les 4 fichiers de `.github/workflows/` avec Add file > Create new file en tapant le chemin complet.
4. Réglages du dépôt : Settings > Actions > General > Workflow permissions : **Read and write permissions**, et coche **Allow GitHub Actions to create and approve pull requests**.

### 2. Le jeton Claude (ton abonnement)
1. Installe Claude Code sur ton ordinateur et connecte-toi.
2. Lance `claude setup-token` : copie le jeton affiché.
3. Dépôt > Settings > Secrets and variables > Actions > New repository secret : nom `CLAUDE_CODE_OAUTH_TOKEN`, valeur = le jeton.
4. Installe l'application GitHub de Claude sur le dépôt : https://github.com/apps/claude
5. Si une erreur d'authentification apparaît plus tard (par exemple après un changement d'abonnement), refais `claude setup-token` et remplace le secret.

### 3. Instagram (API officielle de Meta)
Les intitulés exacts de l'interface Meta changent : suis l'esprit, et vérifie dans la documentation officielle (developers.facebook.com, « Instagram API with Instagram Login »).
1. Passe le compte Instagram en **compte professionnel** (Paramètres > Type de compte). Pas besoin de page Facebook avec cette méthode.
2. Sur developers.facebook.com : Mes apps > Créer une app > ajoute le produit Instagram > « API setup with Instagram login ».
3. Ajoute ton compte Instagram, active la permission `instagram_business_content_publish`, puis clique **Generate token**.
4. Si le jeton fait seulement 1 heure, échange-le contre un jeton de 60 jours en ouvrant cette adresse dans ton navigateur (remplace les deux valeurs) :
   `https://graph.instagram.com/access_token?grant_type=ig_exchange_token&client_secret=SECRET_DE_L_APP&access_token=JETON_COURT`
5. Mets le jeton de 60 jours dans un secret GitHub nommé `IG_ACCESS_TOKEN`.
6. Pour ton propre compte, Meta n'impose pas d'examen d'application (accès standard) : à confirmer dans la documentation au moment de l'installation.
Le script renouvelle le jeton à chaque publication. Si l'envoi échoue un jour pour cause de jeton, GitHub t'envoie un e-mail : régénère le jeton (étapes 3 à 5).

### 4. Test à blanc (obligatoire avant le premier vrai post)
1. Fais d'abord tout sur un **compte Instagram de test** vide, pas sur le vrai.
2. Onglet Actions > « Générer la semaine » > Run workflow. Une pull request s'ouvre : relis-la.
3. Fusionne-la, puis Actions > « Publier » > Run workflow avec `dry_run` coché : il vérifie que les images sont accessibles publiquement.
4. Pour un vrai essai : Run workflow en saisissant la date d'un carrousel fusionné, `dry_run` décoché.
5. Vérifie sur Instagram que les 7 images s'affichent bien. Si Meta n'arrive pas à récupérer les images GitHub, c'est le point faible connu : il faudra un autre hébergement d'images.

## Chaque semaine
1. Dimanche, une pull request « Lot du … » arrive. Ouvre-la (application GitHub mobile possible).
2. Onglet « Files changed » : regarde les images et lis les notes « À relire » de chaque carrousel.
3. Un carrousel à supprimer : supprime son fichier dans `content/` et son dossier dans `images/`.
4. Un texte à corriger : modifie le fichier `content/….json`, puis Actions > « Régénérer les images » (nom de la branche de la pull request).
5. **Merge pull request** = validé. Le reste est automatique.
6. Montre le lot à ton professionnel de santé de temps en temps, son avis compte plus que n'importe quel contrôle automatique.

## Frein d'urgence
- Crée un fichier vide nommé `PAUSE` à la racine du dépôt : plus rien ne se publie. Supprime-le pour reprendre.
- Ou désactive les workflows dans l'onglet Actions.

## Ce que contrôle `tools/lint.py` (bloque la publication)
Format (5 à 7 slides, longueurs, 5 hashtags max, 3 lignes de légende max, source présente), ressource d'aide sur la dernière slide, et les lignes rouges : chiffres de poids ou de calories, IMC, avant/après, vocabulaire de perte de poids ou pro-TCA, « bon/mauvais aliment », méthodes de compensation. Ce n'est qu'un filet de sécurité : ta relecture reste l'étape qui compte.

## Points à vérifier
- Le numéro d'écoute (09 69 32 59 00) et ses horaires : confirme sur ffab.fr. Il est écrit dans `tools/lint.py`, `tools/render.py` et `prompts/generation.md`.
- Les règles d'Instagram sur ce thème et sur la publication automatisée : relis-les de temps en temps.
- L'heure : 17 h UTC, donc 18 h en hiver et 19 h en été. GitHub peut retarder les tâches planifiées de quelques minutes.
- Sur un dépôt public, GitHub désactive les tâches planifiées après 60 jours sans activité. Une fusion par semaine suffit normalement.
- La police Nunito (licence SIL OFL, voir `assets/OFL.txt`) est incluse.

## Coûts
GitHub : gratuit pour un dépôt public. Claude : la génération hebdomadaire consomme l'usage de ton abonnement, pas de facturation à l'API. Instagram API : gratuite.
