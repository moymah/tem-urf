"""Verifica nas notícias da Riot se o URF está ativo no League of Legends.

Lê as notas de atualização em pt-br pela API de conteúdo que o site
leagueoflegends.com usa (pública, sem chave, mas não documentada), procura a
publicação mais recente que anuncia a volta do URF (em pt-br o ARURF se chama
"URFeA") e considera o modo ativo por ACTIVE_DAYS dias a partir dela, já que
a Riot não divulga quando o modo acaba.

Uso: python3 scraper.py [arquivo_de_saida.json]
"""

import html
import json
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

BASE_URL = "https://www.leagueoflegends.com"
API_URL = (
    "https://content.publishing.riotgames.com/publishing-content/v2.0"
    "/public/channel/league_of_legends_website/page/"
)
LOCALE = "pt-br"
ACTIVE_DAYS = 60

# Frases que a Riot usa ao anunciar a volta do modo, ex.: "O URFeA voltou!",
# "o retorno do URFeA". Evita falsos positivos como "Missão: Autoridade do URF".
URF_NAME = r"(?:URFeA|ARURF|URF)"
ANNOUNCEMENT = re.compile(
    rf"\b{URF_NAME}\s+(?:voltou|est[áa] de volta|chegou|retorna)\b"
    rf"|\b(?:retorno|volta)\s+do\s+{URF_NAME}\b",
    re.IGNORECASE,
)


def fetch_page(path):
    """Busca uma página do site na API, ex.: "/news/game-updates/"."""
    url = f"{API_URL}{urllib.parse.quote(path, safe='')}?locale={LOCALE}"
    req = urllib.request.Request(url, headers={"User-Agent": "tem-urf"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def list_articles():
    """Notas de atualização, da mais nova para a mais antiga."""
    page = fetch_page("/news/game-updates/")
    items = [item for blade in page["blades"] for item in blade.get("items") or []]
    prefix = f"/{LOCALE}/news/"
    articles = []
    for item in items:
        # A lista também traz vídeos do YouTube, que ficam de fora
        url = item.get("action", {}).get("payload", {}).get("url", "")
        if not item.get("publishedAt") or not url.startswith(prefix):
            continue
        articles.append({
            "title": item["title"],
            "url": BASE_URL + url,
            "path": "/news/" + url[len(prefix):].strip("/") + "/",
            "publishedAt": item["publishedAt"],
        })
    articles.sort(key=lambda a: a["publishedAt"], reverse=True)
    return articles


def strings(node):
    """Todos os textos de um JSON, na ordem em que aparecem."""
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for value in node.values():
            yield from strings(value)
    elif isinstance(node, list):
        for value in node:
            yield from strings(value)


def page_text(page):
    text = html.unescape(re.sub(r"<[^>]+>", " ", " ".join(strings(page))))
    return re.sub(r"\s+", " ", text)


def find_announcement(article):
    """Retorna o trecho que anuncia o URF, ou None."""
    text = page_text(fetch_page(article["path"]))
    match = ANNOUNCEMENT.search(text)
    if not match:
        return None
    # Começa o trecho no início da frase do anúncio
    sentence_start = max(text.rfind(c, 0, match.start()) for c in ".!?")
    start = max(sentence_start + 1, match.start() - 200)
    return text[start:match.end() + 220].strip()


def check(now=None):
    now = now or datetime.now(timezone.utc)
    articles = list_articles()

    announcement = None
    for article in articles:
        snippet = find_announcement(article)
        if snippet:
            announcement = {k: v for k, v in article.items() if k != "path"}
            announcement["snippet"] = snippet
            break

    active = False
    if announcement:
        published = datetime.fromisoformat(announcement["publishedAt"].replace("Z", "+00:00"))
        announcement["daysAgo"] = (now - published).days
        announcement["activeUntil"] = (published + timedelta(days=ACTIVE_DAYS)).isoformat()
        active = now - published <= timedelta(days=ACTIVE_DAYS)

    return {
        "active": active,
        "checkedAt": now.isoformat(),
        "activeDays": ACTIVE_DAYS,
        "articlesChecked": len(articles),
        "announcement": announcement,
    }


if __name__ == "__main__":
    status = check()
    output = json.dumps(status, ensure_ascii=False, indent=2)
    if len(sys.argv) > 1:
        with open(sys.argv[1], "w", encoding="utf-8") as f:
            f.write(output + "\n")
    print(output)
