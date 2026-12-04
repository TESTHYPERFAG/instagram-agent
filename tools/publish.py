#!/usr/bin/env python3
"""Publie sur Instagram les carrousels dont la date est aujourd'hui (fuseau Europe/Paris).

Seuls les fichiers présents sur la branche principale sont publiés : fusionner la
pull request de la semaine = valider. Aucun commentaire, aucun message privé n'est touché.

Variables d'environnement :
  IG_ACCESS_TOKEN      jeton Instagram longue durée (secret GitHub)  [obligatoire hors --dry-run]
  IG_USER_ID           identifiant du compte (défaut : "me")
  IG_API_VERSION       version de l'API (défaut : v26.0)
  PUBLISH_DATE         date forcée AAAA-MM-JJ (défaut : aujourd'hui)
  GITHUB_REPOSITORY    propriétaire/dépôt (fourni par GitHub Actions)
  GITHUB_REF_NAME      branche (fournie par GitHub Actions)

Options : --dry-run (contrôles seulement, aucune publication)
          --skip-url-check (ne pas tester l'accès public aux images)
"""
import datetime
import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lint import lint_post  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
STATE_FILE = ROOT / "state" / "published.json"
API = "https://graph.instagram.com/" + os.environ.get("IG_API_VERSION", "v26.0")
REFRESH_URL = "https://graph.instagram.com/refresh_access_token"


def log(msg):
    print(msg, flush=True)


def fail(msg):
    print(f"::error::{msg}", flush=True)
    sys.exit(1)


def http(method, url, params=None, timeout=60):
    data = None
    if params is not None:
        encoded = urllib.parse.urlencode(params)
        if method == "GET":
            url = f"{url}?{encoded}"
        else:
            data = encoded.encode()
    req = urllib.request.Request(url, data=data, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8")
            return json.loads(body) if body else {}
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {e.code} sur {method} {url.split('?')[0]} : {detail[:400]}") from None


def url_is_public(url):
    req = urllib.request.Request(url, method="HEAD")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status == 200
    except Exception:
        return False


def load_state():
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8") or "{}")
    return {}


def save_state(state):
    STATE_FILE.parent.mkdir(exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def refresh_token(token):
    """Prolonge la validité du jeton (60 jours) ; sans effet s'il a moins de 24 h."""
    try:
        res = http("GET", REFRESH_URL, {"grant_type": "ig_refresh_token", "access_token": token})
    except RuntimeError as e:
        log(f"::warning::Renouvellement du jeton impossible : {e}")
        return
    days = int(res.get("expires_in", 0)) // 86400
    log(f"Jeton renouvelé, valide encore environ {days} jours.")
    if res.get("access_token") and res["access_token"] != token:
        log("::warning::Instagram a renvoyé un nouveau jeton : mets à jour le secret IG_ACCESS_TOKEN.")
    if days and days < 10:
        log("::warning::Le jeton expire bientôt : régénère-le dans le tableau de bord Meta.")


def wait_finished(container_id, token, what):
    for _ in range(30):
        res = http("GET", f"{API}/{container_id}", {"fields": "status_code", "access_token": token})
        status = res.get("status_code")
        if status == "FINISHED":
            return
        if status in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"{what} : statut {status}")
        time.sleep(4)
    raise RuntimeError(f"{what} : délai dépassé")


def publish_carousel(post, urls, token, user):
    children = []
    for i, image_url in enumerate(urls, 1):
        res = http("POST", f"{API}/{user}/media", {
            "image_url": image_url, "is_carousel_item": "true", "access_token": token})
        children.append(res["id"])
        log(f"  image {i}/{len(urls)} envoyée")
    for cid in children:
        wait_finished(cid, token, "image")
    caption = post["caption"].strip() + "\n\n" + " ".join(post["hashtags"])
    res = http("POST", f"{API}/{user}/media", {
        "media_type": "CAROUSEL", "children": ",".join(children),
        "caption": caption, "access_token": token})
    carousel_id = res["id"]
    wait_finished(carousel_id, token, "carrousel")
    res = http("POST", f"{API}/{user}/media_publish", {"creation_id": carousel_id, "access_token": token})
    return res["id"]


def main(argv):
    dry_run = "--dry-run" in argv
    skip_url = "--skip-url-check" in argv

    if (ROOT / "PAUSE").exists():
        log("Fichier PAUSE présent : aucune publication.")
        return 0

    paris_today = datetime.datetime.now(ZoneInfo("Europe/Paris")).date().isoformat()
    today = os.environ.get("PUBLISH_DATE") or paris_today
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    branch = os.environ.get("GITHUB_REF_NAME", "main")
    token = os.environ.get("IG_ACCESS_TOKEN", "")
    user = os.environ.get("IG_USER_ID") or "me"
    state = load_state()

    due = []
    for f in sorted((ROOT / "content").glob("*.json")):
        post = json.loads(f.read_text(encoding="utf-8"))
        if post.get("date") == today and post.get("id") not in state:
            due.append((f, post))
    if not due:
        log(f"Rien à publier pour le {today}.")
        return 0

    if not dry_run:
        if not token:
            fail("Secret IG_ACCESS_TOKEN manquant.")
        refresh_token(token)

    for f, post in due:
        log(f"Carrousel {post['id']} ({today})")
        problems = [m for lvl, m in lint_post(post, str(f)) if lvl == "erreur"]
        if problems:
            fail(f"{post['id']} bloqué par le contrôle : " + " ; ".join(problems))
        images = sorted((ROOT / "images" / post["id"]).glob("*.jpg"))
        if len(images) != len(post["slides"]):
            fail(f"{post['id']} : {len(images)} images pour {len(post['slides'])} slides (lancer tools/render.py)")
        if not repo:
            fail("GITHUB_REPOSITORY inconnu : impossible de construire les adresses des images.")
        urls = [f"https://raw.githubusercontent.com/{repo}/{branch}/images/{post['id']}/{p.name}" for p in images]
        if not skip_url:
            missing = [u for u in urls if not url_is_public(u)]
            if missing:
                fail(f"{post['id']} : images inaccessibles publiquement (dépôt public ? fusion faite ?) : {missing[0]}")
        if dry_run:
            log("  contrôles OK (dry-run, rien n'est publié)")
            continue
        try:
            media_id = publish_carousel(post, urls, token, user)
        except RuntimeError as e:
            fail(f"{post['id']} : {e}")
        state[post["id"]] = {"media_id": media_id, "date": today}
        save_state(state)
        log(f"  publié, identifiant {media_id}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
