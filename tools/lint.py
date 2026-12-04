#!/usr/bin/env python3
"""Contrôle automatique des carrousels avant publication.

Usage : python3 tools/lint.py content/*.json
Code retour 1 si au moins une erreur bloquante. Les avertissements ne bloquent pas.
"""
import json
import pathlib
import re
import sys
from datetime import date

RESSOURCE = "09 69 32 59 00"  # Anorexie Boulimie Info Écoute (à re-vérifier sur ffab.fr)
MIN_SLIDES, MAX_SLIDES = 2, 7
MAX_WORDS_HOOK, MAX_WORDS_SLIDE = 12, 25
MAX_HASHTAGS = 5
MAX_CAPTION_LINES = 3

# Erreurs bloquantes : lignes rouges du projet
ERRORS = [
    (r"\b\d+(?:[.,]\d+)?\s?(?:kg|kilos?|kcal|cal|calories?|g|grammes?)\b",
     "chiffre lié au poids, aux calories ou aux quantités"),
    (r"\b(?:imc|indice de masse corporelle)\b", "IMC"),
    (r"\bavant\s*[/-]?\s*apr[èe]s\b", "avant/après"),
    (r"\b(?:maigrir|perdre du poids|perte de poids|je[uû]ne|d[ée]tox)\b", "vocabulaire de perte de poids"),
    (r"\b(?:pro[\s-]?ana|pro[\s-]?mia|thinspo|bonespo)\b", "vocabulaire pro-TCA"),
    (r"\b(?:bons?|mauvais)\s+aliments?\b", "langage bon/mauvais aliment"),
    (r"\b(?:vomir|vomissements?|purges?|purger|laxatifs?|diur[ée]tiques?)\b",
     "méthode de compensation"),
]
# Avertissements : à relire
WARNINGS = [
    (r"\br[ée]gime\b", "mot « régime » : vérifier qu'il n'y a aucun conseil"),
    (r"\bcalories?\b", "mot « calories » : vérifier le contexte"),
    (r"\b(?:poids|balance|maigre|gros(?:se)?)\b", "vocabulaire du corps : vérifier le contexte"),
    (r"\b(?:gu[ée]ri[rs]?|gu[ée]rison)\b", "promesse de guérison possible : vérifier"),
]
ID_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-[a-z0-9-]+$")


def words(text: str) -> int:
    return len(text.split())


def all_text(post: dict) -> str:
    parts = list(post.get("slides", [])) + [post.get("caption", "")] + list(post.get("hashtags", []))
    return "\n".join(str(p) for p in parts)


def lint_post(post: dict, filename: str = "") -> list:
    """Retourne une liste de (niveau, message). niveau = 'erreur' ou 'avertissement'."""
    out = []

    def err(msg):
        out.append(("erreur", msg))

    def warn(msg):
        out.append(("avertissement", msg))

    for key in ("id", "date", "slides", "caption", "hashtags", "sources"):
        if key not in post:
            err(f"champ manquant : {key}")
    if out:
        return out

    if not ID_RE.match(post["id"]):
        err("id invalide (attendu : AAAA-MM-JJ-sujet-en-minuscules)")
    else:
        if post["id"][:10] != post["date"]:
            err("l'id doit commencer par la date de publication")
        if filename and pathlib.Path(filename).stem != post["id"]:
            err("le nom du fichier doit être identique à l'id")
    try:
        date.fromisoformat(post["date"])
    except ValueError:
        err("date invalide (attendu : AAAA-MM-JJ)")

    slides = post["slides"]
    if not (MIN_SLIDES <= len(slides) <= MAX_SLIDES):
        err(f"{len(slides)} slides : il en faut entre {MIN_SLIDES} et {MAX_SLIDES}")
    for i, s in enumerate(slides, 1):
        limit = MAX_WORDS_HOOK if i == 1 else MAX_WORDS_SLIDE
        if not isinstance(s, str) or not s.strip():
            err(f"slide {i} vide")
        elif words(s) > limit:
            err(f"slide {i} : {words(s)} mots (maximum {limit})")
    if slides and RESSOURCE not in slides[-1]:
        err(f"la dernière slide doit afficher la ressource d'aide ({RESSOURCE})")

    tags = post["hashtags"]
    if len(tags) > MAX_HASHTAGS:
        err(f"{len(tags)} hashtags (maximum {MAX_HASHTAGS})")
    if any(not str(t).startswith("#") or " " in str(t) for t in tags):
        err("hashtag mal formé (doit commencer par # et ne pas contenir d'espace)")

    caption_lines = [l for l in post["caption"].splitlines() if l.strip()]
    if len(caption_lines) > MAX_CAPTION_LINES:
        err(f"légende de {len(caption_lines)} lignes (maximum {MAX_CAPTION_LINES})")
    if len(post["caption"]) + sum(len(t) + 1 for t in tags) > 2000:
        err("légende trop longue pour Instagram")

    if not post["sources"]:
        err("aucune source indiquée (écrire « à vérifier » si aucune)")

    text = all_text(post).lower()
    for pattern, label in ERRORS:
        m = re.search(pattern, text, flags=re.IGNORECASE)
        if m:
            err(f"ligne rouge : {label} (« {m.group(0)} »)")
    for pattern, label in WARNINGS:
        m = re.search(pattern, text, flags=re.IGNORECASE)
        if m:
            warn(f"{label} (« {m.group(0)} »)")
    return out


def main(argv):
    files = [pathlib.Path(a) for a in argv if a.endswith(".json")]
    if not files:
        print("Aucun fichier à contrôler.")
        return 0
    failed = False
    for f in sorted(files):
        try:
            post = json.loads(f.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            print(f"::error file={f}::JSON invalide : {e}")
            failed = True
            continue
        for level, msg in lint_post(post, str(f)):
            tag = "error" if level == "erreur" else "warning"
            print(f"::{tag} file={f}::{msg}")
            if level == "erreur":
                failed = True
        print(f"{f} contrôlé")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
