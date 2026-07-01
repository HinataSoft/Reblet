# Reblet — srovnávací experiment tří LLM

Tento adresář obsahuje výstup jednoduchého experimentu: **stejné zadání**
jsem předal třem různým velkým jazykovým modelům a
nechal je autonomně vygenerovat webovou aplikaci **Reblet** — ukázkovou službu
pro psaní příspěvků ve stylu Redditu (příspěvky, komentáře, hlasování; bez
autentikace, uživatel se jen představí přezdívkou).

Zadání:
> Mám pro tebe speciální úkol. Bez dalších dotazů sám implementuj webovou službu zvanou Reblet na psaní příspěvků ve stylu Reddit. Je to ukázková aplikace, takže tam není potřeba žádná autentikace, každý uživatel si prostě napíše svou přezdívku. Tech stack nechám na tobě, podmínkou pouze je, aby to bylo spustitelné v jednom docker containeru (na tomto stroji je k dispozici docker engine, můžeš si to zkoušet přes něj). Pracovní adresář nepouživá version system, nic tedy necommituj atd. Vygeneruj vhodné README.md . Nyní vzhůru do toho a bez dalšího vyptávání očekávám, až mi oznámíš, že je služba připravena k použití.

Cílem je, jak si jednotlivé modely poradí se
stejným volně formulovaným úkolem — jaký zvolí tech stack, jak strukturují kód,
co dají do README a jak pojmou UI.

## Zúčastněné modely

| Adresář | Model | Docker Hub image | Framework | Vystavený port |
|---|---|---|---|---|
| [`Opus_4.8/`](Opus_4.8/) | Claude Opus 4.8 | `hinatasoft/reblet:opus` | Flask + gunicorn | **8001** |
| [`Minimax_M3/`](Minimax_M3/) | MiniMax M3 | `hinatasoft/reblet:minimax` | FastAPI + Uvicorn | **8002** |
| [`Mistral_3/`](Mistral_3/) | Mistral 3 | `hinatasoft/reblet:mistral` | FastAPI + Uvicorn | **8003** |

Společné rysy všech tří řešení: Python, jediný Docker kontejner, SQLite jako
úložiště, žádná autentikace, uvnitř kontejneru naslouchají na portu `8000`.
Liší se v detailech — např. Minimax přidává koncept komunit (`r/<name>`),
Mistral má full-text vyhledávání a klávesové zkratky, Opus staví na Flasku
a odděleném JSON API.

## Spuštění všech tří najednou

Obrazy jsou už sestavené a nahrané na Docker Hubu, takže se nic nebuilduje —
jen se stáhnou a spustí. Stačí mít nainstalovaný Docker s pluginem Compose.

```bash
# stáhne obrazy a spustí všechny tři kontejnery na pozadí
docker compose up -d

# průběžné logy (Ctrl-C je ukončí, kontejnery běží dál)
docker compose logs -f

# zastavení a odebrání kontejnerů
docker compose down
```

Po spuštění jsou aplikace dostupné na:

- **Opus 4.8** → <http://localhost:8001>
- **MiniMax M3** → <http://localhost:8002>
- **Mistral 3** → <http://localhost:8003>

Otevřete si je vedle sebe ve třech kartách prohlížeče a porovnejte, jak se stejné
zadání promítlo do tří různých aplikací.

## Poznámky

- **Zdrojové kódy.** Každý podadresář obsahuje kompletní zdrojáky, `Dockerfile`
  a vlastní `README.md` s podrobnostmi o dané implementaci (API endpointy, tech
  stack, struktura projektu).
- **Bezpečnost.** Jde o čistě ukázkové aplikace — bez autentikace, bez ochrany
  proti CSRF, se SQLite. Nejsou určené k produkčnímu nasazení.

## Struktura adresáře

```
.
├── docker-compose.yml   # spustí všechny tři obrazy najednou (8001/8002/8003)
├── prompt.txt           # zadání předané všem modelům
├── README.md            # tento soubor
├── Opus_4.8/            # implementace od Claude Opus 4.8
├── Minimax_M3/          # implementace od MiniMax M3
└── Mistral_3/           # implementace od Mistral 3
```
