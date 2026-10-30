"""Gera site/index.html e site/sitemap.xml a partir do status do URF.

A página sai pronta com a resposta, para os buscadores lerem sem depender do
JavaScript. O modelo fica em pagina.html, com campos no formato {{nome}}.
"""

import html
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

SITE_URL = "https://tem-urf.marisa-am.workers.dev/"
TEMPLATE = Path(__file__).parent / "pagina.html"
BRT = timezone(timedelta(hours=-3))
MONTHS = [
    "janeiro", "fevereiro", "março", "abril", "maio", "junho",
    "julho", "agosto", "setembro", "outubro", "novembro", "dezembro",
]

ANSWERS = {"sim": "SIM", "talvez": "TALVEZ", "nao": "NÃO"}
EMOTES = {
    "sim": "Teemo fazendo joinha",
    "talvez": "Blitzcrank em dúvida",
    "nao": "Amumu chorando",
}
TITLES = {
    "sim": "Sim, o URF está ativo no LoL! | Tem URF?",
    "talvez": "Talvez: o URF pode estar voltando ao LoL | Tem URF?",
    "nao": "Não, o URF não está ativo no LoL agora | Tem URF?",
}

FAQ_WHAT = (
    "O URF (Ultra Rápido e Furioso) é um modo de jogo temporário do League of Legends "
    "em que as habilidades recarregam muito mais rápido, não gastam mana e os campeões "
    "ficam mais velozes. O URFeA, chamado de ARURF em inglês, é a versão do modo com "
    "campeões aleatórios."
)
FAQ_HOW = (
    "Todo dia, o Tem URF? lê as notas de atualização oficiais do League of Legends em "
    "português e procura o anúncio da volta do URF (URFeA)."
)
DISCLAIMER = (
    "Tem URF? não é endossado pela Riot Games e não reflete as opiniões da Riot Games "
    "nem de ninguém oficialmente envolvido na produção ou gerenciamento das propriedades "
    "da Riot Games. Riot Games e todas as propriedades associadas são marcas comerciais "
    "ou registradas da Riot Games, Inc."
)


def parse_date(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(BRT)


def long_date(value):
    d = parse_date(value)
    return f"{d.day} de {MONTHS[d.month - 1]} de {d.year}"


def days_text(days):
    if days == 0:
        return "hoje"
    return f"há {days} dia" if days == 1 else f"há {days} dias"


def start_text(start):
    if not start.get("datetime"):
        year, month, day = (int(part) for part in start["date"].split("-"))
        return f"{day} de {MONTHS[month - 1]} de {year}"
    d = datetime.fromisoformat(start["datetime"]).astimezone(BRT)
    minutes = f"{d.minute:02d}" if d.minute else ""
    return f"{d.day} de {MONTHS[d.month - 1]} de {d.year}, às {d.hour}h{minutes} (horário de Brasília)"


def texts(status):
    """Resumo, descrição e resposta do "Quando volta o URF?" para o estado atual."""
    state, ann, mention = status["state"], status["announcement"], status["mention"]
    last = f"O último anúncio foi nas {ann['title']}, publicadas em {long_date(ann['publishedAt'])}." if ann else ""

    if state == "sim":
        summary = f"A Riot anunciou a volta do URF {days_text(ann['daysAgo'])}."
        when = f"O URF já voltou! A Riot anunciou a volta nas {ann['title']}, publicadas em {long_date(ann['publishedAt'])}."
        if ann.get("startDate"):
            when += f" O evento começa em {start_text(ann['startDate'])}."
        description = f"Sim! O URF (URFeA) voltou ao League of Legends. {when}"
    elif state == "talvez":
        summary = "A Riot citou o URF numa nota recente, mas sem anunciar que ele voltou."
        when = (
            f"A Riot ainda não confirmou a volta do URF, mas citou o modo nas {mention['title']}, "
            f"publicadas em {long_date(mention['publishedAt'])}. {last}"
        ).strip()
        description = f"Talvez: a Riot citou o URF (URFeA) numa nota recente, mas não confirmou a volta. {last}".strip()
    else:
        summary = f"O último anúncio do URF foi {days_text(ann['daysAgo'])}." if ann else (
            "Nenhum anúncio do URF nas notas de atualização recentes."
        )
        when = f"A Riot ainda não anunciou a próxima volta do URF. {last} O Tem URF? confere as notas de atualização todo dia.".replace("  ", " ")
        description = f"Não: o URF (URFeA) não está ativo no League of Legends agora. {last} Veja quando o URF volta.".replace("  ", " ")

    return summary, description, when


def json_ld(status, description, faq_when):
    data = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebSite",
                "name": "Tem URF?",
                "url": SITE_URL,
                "inLanguage": "pt-BR",
            },
            {
                "@type": "WebPage",
                "name": TITLES[status["state"]],
                "url": SITE_URL,
                "description": description,
                "inLanguage": "pt-BR",
                "dateModified": status["checkedAt"],
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": question,
                     "acceptedAnswer": {"@type": "Answer", "text": answer}}
                    for question, answer in [
                        ("Quando volta o URF?", faq_when),
                        ("O que é o URF?", FAQ_WHAT),
                        ("Como o Tem URF? sabe se o URF está ativo?", FAQ_HOW),
                    ]
                ],
            },
        ],
    }
    # "</" dentro do JSON fecharia a tag <script> antes da hora
    return json.dumps(data, ensure_ascii=False).replace("</", "<\\/")


def render(status):
    state = status["state"]
    summary, description, faq_when = texts(status)
    checked = parse_date(status["checkedAt"])
    fields = {
        "title": TITLES[state],
        "description": description,
        "url": SITE_URL,
        "image": f"{SITE_URL}img/{state}.png",
        "state": state,
        "answer": ANSWERS[state],
        "emote_alt": EMOTES[state],
        "summary": summary,
        "faq_when": faq_when,
        "faq_what": FAQ_WHAT,
        "faq_how": FAQ_HOW,
        "checked": checked.strftime("%d/%m/%Y, %H:%M"),
        "disclaimer": DISCLAIMER,
    }
    values = {name: html.escape(value) for name, value in fields.items()}
    values["json_ld"] = json_ld(status, description, faq_when)

    page = TEMPLATE.read_text(encoding="utf-8")
    page = re.sub(r"<!-- Modelo da página\..*?-->\n", "", page)
    page = re.sub(r"\{\{(\w+)\}\}", lambda m: values[m.group(1)], page)
    return page


def sitemap(status):
    lastmod = status["checkedAt"][:10]
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"  <url><loc>{SITE_URL}</loc><lastmod>{lastmod}</lastmod><changefreq>daily</changefreq></url>\n"
        "</urlset>\n"
    )


def write_site(status, folder):
    folder = Path(folder)
    (folder / "index.html").write_text(render(status), encoding="utf-8")
    (folder / "sitemap.xml").write_text(sitemap(status), encoding="utf-8")
