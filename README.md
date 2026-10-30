# Tem URF?

Site que mostra se o URF/ARURF está ativo no League of Legends.

## Como funciona

1. O [scraper.py](scraper.py) lê as notícias de [leagueoflegends.com/pt-br/news](https://www.leagueoflegends.com/pt-br/news/) e procura, nas notas de atualização, a publicação mais recente que anuncia a volta do modo (ex.: "O URFeA voltou!" ou "o retorno do URFeA"). Em português, o ARURF se chama **URFeA**.
2. A Riot não divulga quando o modo acaba, então o URF é considerado ativo por **60 dias** após o anúncio (`ACTIVE_DAYS` no scraper).
3. O site fica no Netlify. A cada build, o Netlify roda o scraper, gera o `status.json` e publica a pasta [site/](site/) (ver [netlify.toml](netlify.toml)).
4. Uma GitHub Action ([update.yml](.github/workflows/update.yml)) dispara um build novo no Netlify uma vez por dia (21h UTC, 18h em Brasília), para o status ficar atualizado mesmo sem commits.

Sem chave de API, sem servidor e sem dependências: só Python e a biblioteca padrão.

## Rodar localmente

```bash
python3 scraper.py site/status.json
python3 -m http.server -d site 8000
```

Depois é só abrir http://localhost:8000.

## Configuração do Netlify (uma vez só)

1. No Netlify, **Add new project → Import an existing project → GitHub** e escolha o `tem-urf`. As configurações de build já vêm do `netlify.toml`, é só confirmar.
2. Em **Project configuration → Build & deploy → Build hooks**, crie um hook (ex.: `atualizacao-urf`, branch `main`) e copie a URL.
3. No GitHub, em **Settings → Secrets and variables → Actions**, crie o segredo `NETLIFY_BUILD_HOOK` com essa URL.

A Action também pode ser rodada na mão em **Actions → Atualizar status do URF → Run workflow**.
