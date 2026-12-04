# Projet : compte Instagram de sensibilisation aux TCA (anonyme)

Ce dépôt génère, contrôle et publie des carrousels Instagram pédagogiques. Un humain valide chaque lot en fusionnant la pull request hebdomadaire.

- Les règles de rédaction sont dans `prompts/generation.md` : les appliquer à toute demande de contenu.
- Ne jamais écrire de chiffres liés au corps ou à l'alimentation, de conseils alimentaires ou médicaux, de témoignage, ni de description de crise.
- Ne jamais ajouter de fonctionnalité qui répond à des commentaires ou à des messages privés.
- Les contrôles sont dans `tools/lint.py`. Ne pas les assouplir sans demande explicite de l'utilisateur.
- Aucun secret dans le dépôt : les jetons sont dans les secrets GitHub.
