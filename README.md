# Tem URF?

Site que mostra se o URF/ARURF está ativo no League of Legends: https://temurf.com/

## Como funciona

1. O [scraper.py](scraper.py) lê as notas de atualização de [leagueoflegends.com/pt-br/news](https://www.leagueoflegends.com/pt-br/news/game-updates/) pela API de conteúdo que o próprio site usa (`content.publishing.riotgames.com`, pública e sem chave, mas não documentada). Em português, o ARURF se chama **URFeA**.
2. A resposta do site é uma de três:
   - **Sim:** uma nota dos últimos **60 dias** (`ACTIVE_DAYS`) anuncia a volta do modo (ex.: "O URFeA voltou!" ou "o retorno do URFeA"). A Riot não divulga quando o modo acaba, então esse prazo é uma estimativa.
   - **Talvez:** nenhum anúncio recente, mas uma nota dos últimos **30 dias** (`MAYBE_DAYS`) cita o URF de outro jeito (ex.: "WASD disponível no URFeA"). "Missão: Autoridade do URF", um aprimoramento do ARAM, não conta.
   - **Não:** nenhum dos dois.
3. Se o anúncio traz a data de início (ex.: "23 de janeiro de 2025, às 17h BRT"), ela aparece no site. Quando há datas por região, vale a do servidor BR.
4. O site fica num Worker da Cloudflare ([wrangler.jsonc](wrangler.jsonc)). A cada build, a Cloudflare roda o scraper, que gera o `status.json`, o `index.html` (a partir do modelo [pagina.html](pagina.html), via [pagina.py](pagina.py)) e o `sitemap.xml`, e publica a pasta [site/](site/). A página já sai com a resposta, o título e a descrição do dia, para os buscadores lerem sem depender do JavaScript. O arquivo [site/_headers](site/_headers) faz o `status.json` ser servido sem cache.
   - O [worker.js](worker.js) também guarda o contador de visitantes num Durable Object (`/api/visitas`). Cada navegador conta uma vez só.
5. Uma GitHub Action ([update.yml](.github/workflows/update.yml)) dispara um build novo do Worker uma vez por dia (21h UTC, 18h em Brasília), para o status ficar atualizado mesmo sem commits.

Sem chave de API e sem dependências: o scraper usa só Python e a biblioteca padrão.

## Rodar localmente

```bash
python3 scraper.py site/status.json
npx wrangler dev
```

Depois é só abrir http://localhost:8787. (Com `python3 -m http.server -d site 8000` também funciona, mas sem o contador de visitantes.) Para ver como fica cada resposta com dados de exemplo (notas reais de 2025), use `?exemplo=sim`, `?exemplo=talvez` ou `?exemplo=nao`. Os arquivos ficam em [site/exemplos/](site/exemplos/).

## Configuração na Cloudflare (uma vez só)

1. Na Cloudflare, em **Workers & Pages → Create**, importe o repositório `tem-urf` do GitHub como um Worker.
2. Nas configurações de build do Worker:
   - **Build command:** `python3 scraper.py site/status.json`
   - **Deploy command:** `npx wrangler deploy` (lê o [wrangler.jsonc](wrangler.jsonc), que já aponta a pasta `site` e o contador).
3. Nas configurações de build do Worker, crie um **deploy hook** para a branch `main` e copie a URL.
4. No GitHub, em **Settings → Secrets and variables → Actions**, crie o segredo `DEPLOY_HOOK_URL` com essa URL.
5. Nas configurações do Worker, em **Domains & Routes**, adicione `temurf.com` como domínio personalizado (o domínio precisa estar na Cloudflare). Se trocar de domínio, mude `SITE_URL` em [pagina.py](pagina.py) e o endereço do sitemap em [site/robots.txt](site/robots.txt).

A Action também pode ser rodada na mão em **Actions → Atualizar status do URF → Run workflow**.
