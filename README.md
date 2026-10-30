# Tem URF?

Site que mostra se o URF/ARURF está ativo no League of Legends: https://tem-urf.marisa-am.workers.dev/

## Como funciona

1. O [scraper.py](scraper.py) lê as notas de atualização de [leagueoflegends.com/pt-br/news](https://www.leagueoflegends.com/pt-br/news/game-updates/) pela API de conteúdo que o próprio site usa (`content.publishing.riotgames.com`, pública e sem chave, mas não documentada) e procura a publicação mais recente que anuncia a volta do modo (ex.: "O URFeA voltou!" ou "o retorno do URFeA"). Em português, o ARURF se chama **URFeA**.
2. A Riot não divulga quando o modo acaba, então o URF é considerado ativo por **60 dias** após o anúncio (`ACTIVE_DAYS` no scraper).
3. O site fica num Worker da Cloudflare, só com arquivos estáticos. A cada build, a Cloudflare roda o scraper, gera o `status.json` e publica a pasta [site/](site/). O arquivo [site/_headers](site/_headers) faz o `status.json` ser servido sem cache.
4. Uma GitHub Action ([update.yml](.github/workflows/update.yml)) dispara um build novo do Worker uma vez por dia (21h UTC, 18h em Brasília), para o status ficar atualizado mesmo sem commits.

Sem chave de API, sem servidor e sem dependências: só Python e a biblioteca padrão.

## Rodar localmente

```bash
python3 scraper.py site/status.json
python3 -m http.server -d site 8000
```

Depois é só abrir http://localhost:8000.

## Configuração na Cloudflare (uma vez só)

1. Na Cloudflare, em **Workers & Pages → Create**, importe o repositório `tem-urf` do GitHub como um Worker.
2. Nas configurações de build do Worker:
   - **Build command:** `python3 scraper.py site/status.json`
   - A pasta publicada como arquivos estáticos é a `site`.
3. Nas configurações de build do Worker, crie um **deploy hook** para a branch `main` e copie a URL.
4. No GitHub, em **Settings → Secrets and variables → Actions**, crie o segredo `DEPLOY_HOOK_URL` com essa URL.

A Action também pode ser rodada na mão em **Actions → Atualizar status do URF → Run workflow**.
