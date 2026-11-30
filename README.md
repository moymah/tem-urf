# Tem URF?

Um site de uma pergunta só: **o URF está ativo no League of Legends agora?**

👉 [temurf.com](https://temurf.com/)

O URF (Ultra Rápido e Furioso) é um modo temporário do LoL que aparece e some sem calendário fixo. Em vez de procurar nas notas de atualização, o site responde direto: **Sim**, **Talvez** ou **Não**.

## Como a resposta é decidida

Todo dia, o [scraper.py](scraper.py) lê as notas de atualização oficiais do League of Legends em português e classifica o que encontrou:

| Resposta | Quando |
| --- | --- |
| **Sim** | Uma nota dos últimos 60 dias anuncia a volta do modo (ex.: "O URFeA voltou!"). |
| **Talvez** | Não há anúncio recente, mas uma nota dos últimos 30 dias cita o URF de outro jeito. |
| **Não** | Nenhum dos dois. |

Alguns detalhes:

- Em português, o ARURF se chama **URFeA**, e o scraper reconhece os dois nomes.
- A Riot não divulga quando o modo acaba, então os 60 dias do "Sim" são uma estimativa. Os prazos ficam em `ACTIVE_DAYS` e `MAYBE_DAYS`, no início do scraper.
- Quando o anúncio traz a data de início, ela aparece no site. Se houver datas por região, vale a do servidor BR.
- Citações que não são o modo, como o aprimoramento "Missão: Autoridade do URF" do ARAM, são ignoradas.

Os dados vêm da mesma API de conteúdo que o site leagueoflegends.com usa para montar suas páginas. Ela é pública e não pede chave, mas não é documentada, então pode mudar sem aviso.

## Como o projeto é organizado

```
scraper.py              lê as notas e gera status.json
pagina.py               gera index.html e sitemap.xml a partir do status
pagina.html             modelo da página
worker.js               Cloudflare Worker: serve o site e o contador de visitas
wrangler.jsonc          configuração do Worker
site/                   arquivos estáticos publicados (imagens, robots.txt, exemplos)
.github/workflows/      Action para disparar uma atualização na mão
```

- **Sem dependências:** o scraper e o gerador da página usam só Python e a biblioteca padrão.
- **Página gerada no build:** a página já sai com a resposta, o título e a descrição do dia, para funcionar e aparecer nos buscadores sem depender de JavaScript.
- **Hospedagem:** o site roda num [Cloudflare Worker](https://developers.cloudflare.com/workers/). A cada build, a Cloudflare roda o scraper e publica a pasta `site/`. O Worker também guarda um contador de visitantes num Durable Object (`/api/visitas`).
- **Atualização diária:** um [Cron Trigger](https://developers.cloudflare.com/workers/configuration/cron-triggers/) do Worker dispara um build novo uma vez por dia, depois do horário em que a Riot costuma publicar as notas. Uma GitHub Action faz o mesmo quando acionada na mão.

## Rodando localmente

Precisa de Python 3 e, para o Worker, de Node.js.

```bash
python3 scraper.py site/status.json
npx wrangler dev
```

Depois, abra http://localhost:8787.

Se quiser só a página, sem o contador de visitantes:

```bash
python3 -m http.server -d site 8000
```

Para ver cada resposta com dados de exemplo (tirados de notas reais de 2025), adicione `?exemplo=sim`, `?exemplo=talvez` ou `?exemplo=nao` ao endereço. Os arquivos ficam em [site/exemplos/](site/exemplos/).

## Publicando a sua versão

1. Importe o repositório como um Worker na Cloudflare (**Workers & Pages → Create**).
2. Configure o build:
   - **Build command:** `python3 scraper.py site/status.json`
   - **Deploy command:** `npx wrangler deploy`
3. Crie um **deploy hook** para a branch `main` e salve a URL como o segredo `DEPLOY_HOOK_URL` nas variáveis e segredos do Worker. É ele que o Cron Trigger usa para atualizar o site todo dia. Para também poder atualizar pela GitHub Action, salve a mesma URL como segredo `DEPLOY_HOOK_URL` em **Settings → Secrets and variables → Actions**.
4. Troque o domínio `temurf.com` pelo seu em [wrangler.jsonc](wrangler.jsonc), [worker.js](worker.js), [pagina.py](pagina.py) (`SITE_URL`) e [site/robots.txt](site/robots.txt).

## Licença e aviso

O código está sob a [licença MIT](LICENSE).

O Tem URF? é um projeto de fã, sem ligação com a Riot Games. League of Legends e todos os nomes, imagens e marcas relacionados pertencem à Riot Games, Inc. e não estão cobertos pela licença do código.
