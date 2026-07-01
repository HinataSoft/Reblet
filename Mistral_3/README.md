# Reblet

> **Reddit-like posting service** - Ukázková webová aplikace pro psaní příspěvků ve stylu Redditu

![Reblet Logo](https://img.shields.io/badge/Reblet-FF4500?style=for-the-badge&logo=reddit&logoColor=white)

## 📋 Popis

Reblet je jednoduchá webová služba, která umožňuje uživatelům:
- **Vytvářet příspěvky** s titulky a obsahem
- **Komentovat** existující příspěvky
- **Hlasovat** (upvote/downvote) o příspěvcích a komentářích
- **Vyhledávat** příspěvky podle klíčových slov
- **Prohlížit** příspěvky seřazené podle data vytváření nebo skóre

✨ **Specifikace:** Žádná autentikace není potřeba - každý uživatel si prostě napíše svou přezdívku při vytváření příspěvku nebo komentáře.

## 🚀 Rychlý start

### Předpoklady
- [Docker Engine](https://docs.docker.com/engine/install/) (testováno s Docker 20.10+)
- [Docker Compose](https://docs.docker.com/compose/install/) (volitelné, pro snadnější správu)

### Spuštění pomocí Docker Compose (doporučeno)

```bash
# Klonujte nebo rozbalte tento projekt
cd reblet

# Sestavte a spusťte container
docker-compose up -d

# Zobrazte aplikaci v prohlížeči
# http://localhost:8000
```

### Spuštění pomocí Dockeru přímo

```bash
# Sestavte image
docker build -t reblet .

# Spusťte container
docker run -d -p 8000:8000 --name reblet -v $(pwd)/reblet.db:/app/reblet.db reblet

# Zobrazte aplikaci
# http://localhost:8000
```

### Vývojové prostředí s auto-reload

```bash
# Spusťte s auto-reload (pro vývoj)
docker-compose --profile dev up reblet-dev
```

## 🎯 Funkce

### Hlavní funkce
- **Vytváření příspěvků** - Kdokoli může vytvořit příspěvek s vlastním jménem
- **Komentáře** - Diskuse pod jednotlivými příspěvky
- **Hlasovací systém** - Upvote (▲) a downvote (▼) pro příspěvky i komentáře
- **Skóre** - Automatické počítání skóre na základě hlasů
- **Vyhledávání** - Full-text vyhledávání v titulcích a obsahu příspěvků
- **Řazení** - Příspěvky lze řadit podle novosti nebo skóre

### Technické vlastnosti
- **Single-container deployment** - Všechno běží v jednom Docker containeru
- **SQLite databáze** - Vestavěná databáze bez nutnosti externího serveru
- **REST API** - Plně funkční API pro programové přístupy
- **Responzivní design** - Optimalizováno pro mobilní i desktop zařízení
- **Performance** - Indexované dotazy pro rychlé načítání

## 📡 API Endpointy

### Příspěvky
| Metoda | Endpoint | Popis |
|--------|----------|--------|
| GET | `/api/posts` | Získat seznam všech příspěvků |
| GET | `/api/posts?sort=new` | Nejnovější příspěvky |
| GET | `/api/posts?sort=top` | Příspěvky s nejvyšším skóre |
| GET | `/api/posts/{id}` | Detail příspěvku |
| POST | `/posts` | Vytvořit nový příspěvek |

### Komentáře
| Metoda | Endpoint | Popis |
|--------|----------|--------|
| GET | `/api/posts/{post_id}/comments` | Získat komentáře k příspěvku |
| POST | `/posts/{post_id}/comments` | Přidat komentář k příspěvku |

### Hlasování
| Metoda | Endpoint | Popis |
|--------|----------|--------|
| POST | `/posts/{post_id}/upvote` | Hlasovat nahoru pro příspěvek |
| POST | `/posts/{post_id}/downvote` | Hlasovat dolů pro příspěvek |
| POST | `/comments/{comment_id}/upvote` | Hlasovat nahoru pro komentář |
| POST | `/comments/{comment_id}/downvote` | Hlasovat dolů pro komentář |

### Vyhledávání
| Metoda | Endpoint | Popis |
|--------|----------|--------|
| GET | `/search?q={query}` | Vyhledat příspěvky |

## 📦 Tech Stack

| Komponenta | Technologie | Verze |
|-----------|-------------|-------|
| Backend | [FastAPI](https://fastapi.tiangolo.com/) | 0.104.x |
| Frontend | HTML5, CSS3, Vanilla JavaScript | - |
| Template Engine | [Jinja2](https://jinja.palletsprojects.com/) | 3.1.x |
| Databáze | [SQLite](https://www.sqlite.org/) | Vestavěná |
| Web Server | [Uvicorn](https://www.uvicorn.org/) | 0.24.x |
| Container | [Docker](https://www.docker.com/) | 20.10+ |

## 🎨 UI Funkce

- **Responzivní design** - Funkční na všech zařízeních
- **Klasický Reddit styl** - Čisté, jednoduché rozhraní
- **Hlasovací tlačítka** - Vizualizované upvote/downvote
- **Skóre barevně odlišeno** - Zelené (pozitivní), červené (negativní)
- **Časové označení** - Relativní čas (před 5 minutami, včera, atd.)
- **Toaster notifikace** - Okamžitá zpětná vazba po akcích
- **Klávesové zkratky**
  - `n` - Nový příspěvek
  - `s` - Hledání
  - `h` - Domů

## 📁 Struktura projektu

```
reblet/
├── backend/
│   ├── __init__.py
│   ├── main.py          # FastAPI aplikace
│   ├── models.py        # Pydantic modely
│   └── database.py      # SQLite operace
├── frontend/
│   ├── static/
│   │   ├── css/
│   │   │   └── style.css
│   │   └── js/
│   │       └── main.js
│   └── templates/
│       ├── base.html    # Základní šablona
│       ├── index.html   # Seznam příspěvků
│       ├── create_post.html
│       ├── post_detail.html
│       └── search.html
├── docker-compose.yml
├── Dockerfile
├── README.md
└── requirements.txt
```

## 🔧 Konfigurace

### Prostředí (Environment Variables)

| Proměnná | Popis | Výchozí |
|----------|--------|---------|
| `PORT` | Port serveru | 8000 |
| `PYTHONUNBUFFERED` | Okamžité zobrazení logů | 1 |
| `PYTHONDONTWRITEBYTECODE` | Zakázat .pyc soubory | 1 |

### Databáze

Aplikace používá SQLite databázi uloženou v `/app/reblet.db` uvnitř containeru. 
Při spuštění s Docker Compose je databáze mapována do souboru `./reblet.db` v pracovním adresáři.

## 🧪 Testování

### Manuální testování

1. Navštivte http://localhost:8000
2. Klikněte na "Nový příspěvek"
3. Vyplňte formulář a publikujte
4. Navštivte vytvořený příspěvek
5. Přidejte komentář
6. Vyhlasujte (upvote/downvote)

### API Testování (cURL)

```bash
# Vytvořit příspěvek
curl -X POST http://localhost:8000/posts \
  -H "Content-Type: application/json" \
  -d '{"title":"Testovací příspěvek","content":"Toto je test.","author":"TestUser"}'

# Získat všechny příspěvky
curl http://localhost:8000/api/posts

# Přidat komentář
curl -X POST http://localhost:8000/posts/1/comments \
  -H "Content-Type: application/json" \
  -d '{"content":"Testovací komentář","author":"TestUser"}'

# Hlasovat pro příspěvek
curl -X POST http://localhost:8000/posts/1/upvote
```

## 🛠️ Příkazové řádky

| Příkaz | Popis |
|--------|--------|
| `docker-compose up -d` | Spustit v pozadí |
| `docker-compose down` | Zastavit a odebrat containery |
| `docker-compose logs -f` | Zobrazit logy |
| `docker-compose build --no-cache` | Přeestavit image |
| `docker-compose restart` | Restartovat službu |
| `docker exec -it reblet bash` | Připojit se do containeru |

## 📊 Výkon

- **Odezva serveru**: < 100ms pro většinu dotazů
- **Databáze**: SQLite s indexy pro rychlé vyhledávání
- **Paměť**: ~100MB při běžném používání
- **CPU**: Minimální nároky

## 🔒 Bezpečnost

⚠️ **POZOR**: Jedná se o ukázkovou aplikaci bez autentikace!

- **Není vhodná pro produkční nasazení**
- **Žádná ochrana proti CSRF**
- **Žádné ověřování uživatelů**
- **IP adresa slouží jako identifikátor uživatele** (pro hlasování)
- **SQLite není vhodná pro vysokou zátěž**

Pro produkční nasazení doporučujeme:
- Přidat autentikaci (JWT, OAuth2)
- Použít robustnější databázi (PostgreSQL, MySQL)
- Implementovat CSRF ochranu
- Přidat rate limiting
- Použít HTTPS

## 🤝 Přispívání

Toto je ukázková aplikace. Pokud chcete přispět:
1. Forkněte repository
2. Vytvořte feature branch
3. Zcommitujte změny
4. Odeslat Pull Request

## 📄 Licence

MIT License - Volné použití pro jakýkoli účel.

## 📞 Kontakty

Pro dotazy týkající se této aplikace kontaktujte autora.

---

**Reblet** - Vytvořeno pro ukázkové účely | © 2024
