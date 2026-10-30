# Tem URF?

Site que mostra se o URF/ARURF está ativo no League of Legends.

## Como funciona

1. O [scraper.py](scraper.py) lê as notícias de [leagueoflegends.com/pt-br/news](https://www.leagueoflegends.com/pt-br/news/) e procura, nas notas de atualização, a publicação mais recente que anuncia a volta do modo (ex.: "O URFeA voltou!" ou "o retorno do URFeA"). Em português, o ARURF se chama **URFeA**.
2. A Riot não divulga quando o modo acaba, então o URF é considerado ativo por **60 dias** após o anúncio (`ACTIVE_DAYS` no scraper).
3. Uma GitHub Action ([update.yml](.github/workflows/update.yml)) roda o scraper a cada 6 horas, gera o `status.json` e publica a pasta [site/](site/) no GitHub Pages.

Sem chave de API, sem servidor e sem dependências: só Python e a biblioteca padrão.

## Rodar localmente

```bash
python3 scraper.py site/status.json
python3 -m http.server -d site 8000
```

Depois é só abrir http://localhost:8000.

## Configuração do GitHub Pages

Uma vez só, em **Settings → Pages**, coloque **Source: GitHub Actions**. A Action também pode ser rodada na mão em **Actions → Atualizar status do URF → Run workflow**.
