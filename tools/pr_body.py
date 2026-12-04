#!/usr/bin/env python3
"""Génère le texte de la pull request hebdomadaire à partir des nouveaux carrousels."""
import json
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lint import lint_post  # noqa: E402

out = subprocess.run(["git", "status", "--porcelain", "content/"], capture_output=True, text=True).stdout
files = sorted(l[3:].strip() for l in out.splitlines() if l.strip().endswith(".json"))

lines = [
    "## Lot de la semaine : à relire avant de fusionner",
    "",
    "**Fusionner cette pull request = valider.** Chaque carrousel part à sa date de publication.",
    "Pour refuser un carrousel, supprime son fichier dans `content/` et son dossier dans `images/`.",
    "Pour corriger, modifie le fichier JSON puis lance l'action « Régénérer les images » ou demande à Claude.",
    "",
]
for f in files:
    p = pathlib.Path(f)
    post = json.loads(p.read_text(encoding="utf-8"))
    lines += [f"### {post.get('date')} : {post.get('theme', '')}", "",
              f"Type : {post.get('type', '?')}", "",
              f"**À relire :** {post.get('relecture', 'non précisé')}", "",
              "**Sources :** " + " ; ".join(post.get("sources", [])), "",
              "**Texte des slides :**"]
    lines += [f"{i}. {s}" for i, s in enumerate(post.get("slides", []), 1)]
    lines += ["", f"**Légende :** {post.get('caption', '')}", ""]
    for lvl, msg in lint_post(post, f):
        lines.append(f"- {'⚠️ ' if lvl == 'avertissement' else '❌ '}{msg}")
    lines.append("")
print("\n".join(lines))
