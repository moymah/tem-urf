"""Verifica nas notícias da Riot se o URF está ativo no League of Legends.

Lê a lista de notícias de leagueoflegends.com/pt-br, procura a publicação
mais recente que anuncia a volta do URF (em pt-br o ARURF se chama "URFeA")
e considera o modo ativo por ACTIVE_DAYS dias a partir dela, já que a Riot
não divulga quando o modo acaba.

Uso: python3 scraper.py [arquivo_de_saida.json]
"""

import html
import json
import re
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

BASE_URL = "https://www.leagueoflegends.com"
NEWS_URL = f"{BASE_URL}/pt-br/news/"
ACTIVE_DAYS = 60

# Frases que a Riot usa ao anunciar a volta do modo, ex.: "O URFeA voltou!",
# "o retorno do URFeA". Evita falsos positivos como "Missão: Autoridade do URF".
URF_NAME = r"(?:URFeA|ARURF|URF)"
ANNOUNCEMENT = re.compile(
    rf"\b{URF_NAME}\s+(?:voltou|est[áa] de volta|chegou|retorna)\b"
    rf"|\b(?:retorno|volta)\s+do\s+{URF_NAME}\b",
    re.IGNORECASE,
)


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (tem-urf)"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8")


def next_data(page):
    match = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', page, re.S)
    if not match:
        raise RuntimeError("Página da Riot sem __NEXT_DATA__; o layout mudou?")
    return json.loads(match.group(1))


def list_articles():
    """Notícias da página principal, da mais nova para a mais antiga."""
    blades = next_data(fetch(NEWS_URL))["props"]["pageProps"]["page"]["blades"]
    items = [item for blade in blades for item in blade.get("items") or []]
    articles = []
    for item in items:
        url = item.get("action", {}).get("payload", {}).get("url", "")
        if not item.get("publishedAt") or not url.startswith("/pt-br/news/"):
            continue
        articles.append({
            "title": item["title"],
            "url": BASE_URL + url,
            "category": item.get("category", {}).get("machineName", ""),
            "publishedAt": item["publishedAt"],
        })
    articles.sort(key=lambda a: a["publishedAt"], reverse=True)
    return articles


def page_text(page):
    page = re.sub(r"<script.*?</script>|<style.*?</style>", " ", page, flags=re.S)
    text = html.unescape(re.sub(r"<[^>]+>", " ", page))
    return re.sub(r"\s+", " ", text)


def find_announcement(article):
    """Retorna o trecho que anuncia o URF, ou None."""
    text = page_text(fetch(article["url"]))
    match = ANNOUNCEMENT.search(text)
    if not match:
        return None
    # Começa o trecho no início da frase do anúncio
    sentence_start = max(text.rfind(c, 0, match.start()) for c in ".!?")
    start = max(sentence_start + 1, match.start() - 200)
    return text[start:match.end() + 220].strip()


def check(now=None):
    now = now or datetime.now(timezone.utc)
    # O anúncio sai nas notas de atualização, então elas são lidas primeiro
    articles = list_articles()
    articles.sort(key=lambda a: a["category"] != "game-updates")

    announcement = None
    for article in articles:
        if article["category"] != "game-updates":
            break
        snippet = find_announcement(article)
        if snippet:
            announcement = {**article, "snippet": snippet}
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
        "articlesChecked": len([a for a in articles if a["category"] == "game-updates"]),
        "announcement": announcement,
    }


if __name__ == "__main__":
    status = check()
    output = json.dumps(status, ensure_ascii=False, indent=2)
    if len(sys.argv) > 1:
        with open(sys.argv[1], "w", encoding="utf-8") as f:
            f.write(output + "\n")
    print(output)
