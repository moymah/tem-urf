"""Verifica nas notícias da Riot se o URF está ativo no League of Legends.

Lê as notas de atualização em pt-br pela API de conteúdo que o site
leagueoflegends.com usa (pública, sem chave, mas não documentada) e decide:

- "sim": uma nota dos últimos ACTIVE_DAYS dias anuncia a volta do URF (em
  pt-br o ARURF se chama "URFeA"). A Riot não divulga quando o modo acaba,
  então o prazo é uma estimativa.
- "talvez": nenhum anúncio recente, mas uma nota dos últimos MAYBE_DAYS dias
  cita o URF de outro jeito (ex.: "WASD disponível no URFeA").
- "nao": nenhum dos dois.

Uso: python3 scraper.py [arquivo_de_saida.json]
"""

import html
import json
import os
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
MAYBE_DAYS = 30

URF_NAME = r"(?:URFeA|ARURF|URF)"
# Frase principal do anúncio, ex.: "O URFeA voltou!". É perto dela que a Riot
# coloca a data de início, quando coloca.
HEADLINE = re.compile(rf"\b{URF_NAME}\s+(?:voltou|est[áa] de volta|chegou|retorna)\b", re.IGNORECASE)
# Menção de passagem ao anúncio, ex.: "não podemos nos esquecer do retorno do URFeA"
RETURN_MENTION = re.compile(rf"\b(?:retorno|volta)\s+do\s+{URF_NAME}\b", re.IGNORECASE)
# Qualquer citação do modo. "Missão: Autoridade do URF" é um aprimoramento do
# ARAM, não o modo, então fica de fora.
MENTION = re.compile(rf"(?<!Autoridade do )\b{URF_NAME}\b", re.IGNORECASE)

MONTHS = {
    "janeiro": 1, "fevereiro": 2, "março": 3, "abril": 4, "maio": 5, "junho": 6,
    "julho": 7, "agosto": 8, "setembro": 9, "outubro": 10, "novembro": 11, "dezembro": 12,
}
# Ex.: "23 de janeiro de 2025, às 17h BRT"
DATE = re.compile(
    r"\b(\d{1,2}) de (" + "|".join(MONTHS) + r") de (\d{4})"
    r"(?:,? às (\d{1,2})h(\d{2})?(?: ?(BRT))?)?",
    re.IGNORECASE,
)
# Quanto texto depois da frase do anúncio pode conter a data de início
DATE_WINDOW = 400
BRT = timezone(timedelta(hours=-3))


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


def snippet(text, match, from_match=False):
    """Trecho em volta da citação, começando no início da frase.

    Com from_match, começa na própria citação, para frases que vêm logo após
    um título ou uma tabela de números ("O URFeA voltou!").
    """
    if from_match:
        start = match.start()
        article = re.search(r"\b[oa]\s+$", text[max(0, start - 3):start], re.IGNORECASE)
        if article:
            start -= len(article.group(0))
    else:
        sentence_start = max(text.rfind(c, 0, match.start()) for c in ".!?")
        start = max(sentence_start + 1, match.start() - 200)
    return text[start:match.end() + 220].strip()


def find_start_date(text, match):
    """Data de início logo depois do anúncio, preferindo a do servidor BR."""
    window = text[match.end():match.end() + DATE_WINDOW]
    dates = list(DATE.finditer(window))
    if not dates:
        return None
    chosen = dates[0]
    previous_end = 0
    for date in dates:
        # O texto entre uma data e outra diz a que regiões ela vale
        if re.search(r"\bBR\b", window[previous_end:date.start()]):
            chosen = date
            break
        previous_end = date.end()

    day, month, year, hour, minute, tz = chosen.groups()
    when = {"text": chosen.group(0).strip(), "date": f"{year}-{MONTHS[month.lower()]:02d}-{int(day):02d}"}
    if hour:
        start = datetime(int(year), MONTHS[month.lower()], int(day), int(hour), int(minute or 0), tzinfo=BRT)
        when["datetime"] = start.isoformat()
    return when


def find_announcement(text):
    """Anúncio da volta do URF no texto da nota, ou None."""
    match = HEADLINE.search(text) or RETURN_MENTION.search(text)
    if not match:
        return None
    is_headline = match.re is HEADLINE
    found = {"snippet": snippet(text, match, from_match=is_headline)}
    start = find_start_date(text, match) if is_headline else None
    if start:
        found["startDate"] = start
    return found


def find_mention(text):
    """Trecho que cita o URF sem anunciar a volta, ou None."""
    match = MENTION.search(text)
    return {"snippet": snippet(text, match)} if match else None


def age(article, now):
    published = datetime.fromisoformat(article["publishedAt"].replace("Z", "+00:00"))
    return now - published


def describe(article, found, now):
    result = {k: v for k, v in article.items() if k != "path"}
    result.update(found)
    result["daysAgo"] = age(article, now).days
    return result


def check(now=None, articles=None):
    now = now or datetime.now(timezone.utc)
    articles = list_articles() if articles is None else articles
    # Permite simular uma data no passado: notas posteriores a ela não contam
    articles = [a for a in articles if age(a, now) >= timedelta(0)]

    announcement = None
    mention = None
    for article in articles:
        text = page_text(fetch_page(article["path"]))
        found = find_announcement(text)
        if found:
            announcement = describe(article, found, now)
            break
        # Só a citação mais recente interessa, e só se for recente
        if mention is None and age(article, now) <= timedelta(days=MAYBE_DAYS):
            found = find_mention(text)
            if found:
                mention = describe(article, found, now)

    state = "nao"
    if announcement and announcement["daysAgo"] <= ACTIVE_DAYS:
        state = "sim"
        mention = None
    elif mention:
        state = "talvez"

    if announcement:
        published = datetime.fromisoformat(announcement["publishedAt"].replace("Z", "+00:00"))
        announcement["activeUntil"] = (published + timedelta(days=ACTIVE_DAYS)).isoformat()

    return {
        "state": state,
        "active": state == "sim",
        "checkedAt": now.isoformat(),
        "activeDays": ACTIVE_DAYS,
        "maybeDays": MAYBE_DAYS,
        "articlesChecked": len(articles),
        "announcement": announcement,
        "mention": mention,
    }


if __name__ == "__main__":
    status = check()
    output = json.dumps(status, ensure_ascii=False, indent=2)
    if len(sys.argv) > 1:
        with open(sys.argv[1], "w", encoding="utf-8") as f:
            f.write(output + "\n")
        # Gera também a página e o sitemap na mesma pasta do status
        import pagina
        pagina.write_site(status, os.path.dirname(os.path.abspath(sys.argv[1])))
    print(output)
