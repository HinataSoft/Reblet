# 📜 Reblet

A tiny Reddit-style demo board that runs in a **single Docker container**.

There is no authentication. Anyone who lands on the page picks a nickname in
the top-right and immediately can post, comment and vote. State is kept in
a local SQLite file.

> The name is a pun: *sub-reddit* → *sub-**reblet*** (the community is called a
> *reblet*, the action is *to rebble*).

## Features

- Multiple communities (*reblets*) under `r/<name>`
- Posts with title + body, sorted by **Hot / New / Top**
- Nested comments (replies to any comment)
- Up- / down-votes on posts and comments, one vote per nickname per item
- Zero-config, single container, single SQLite file
- Plain server-side rendering – works without JavaScript (votes are a small
  progressive enhancement)

## Tech stack

| Layer    | Choice                                          |
|----------|-------------------------------------------------|
| Language | Python 3.12                                     |
| Web      | [FastAPI](https://fastapi.tiangolo.com/)        |
| Templates| Jinja2                                          |
| Database | SQLite (file in `/data/reblet.db`)              |
| Server   | Uvicorn                                         |
| Frontend | Hand-written CSS, vanilla JS                    |
| Runtime  | Docker (`python:3.12-slim` based image)         |

No build step, no external services, no asset pipeline.

## Project layout

```
.
├── app/
│   ├── main.py            # FastAPI routes
│   ├── db.py              # SQLite connection + schema
│   ├── queries.py         # Data-access helpers
│   ├── templates/         # Jinja2 HTML
│   │   ├── base.html
│   │   ├── index.html
│   │   ├── reblet.html
│   │   ├── post.html
│   │   ├── _post_card.html
│   │   └── _comment.html
│   └── static/            # CSS + JS
│       ├── style.css
│       └── app.js
├── data/                  # SQLite lives here at runtime
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## Running with Docker (recommended)

The image is self-contained, but the SQLite file is kept in a named volume
so your data survives container restarts.

```bash
# build and start in the background
docker compose up -d --build

# follow logs
docker compose logs -f reblet

# open the app
# → http://localhost:8000
```

To stop and remove the container (the volume with the database is kept):

```bash
docker compose down
```

To nuke the data as well:

```bash
docker compose down -v
```

## Running with plain Docker

```bash
docker build -t reblet .
docker run --rm -p 8000:8000 -v reblet_data:/data --name reblet reblet:latest
```

## Running locally (without Docker)

Useful while hacking on the code.

```bash
python -m venv .venv
. .venv/bin/activate   # PowerShell:  .venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

The SQLite file is created at `data/reblet.db` (override with the
`REBLET_DB` environment variable).

## Using the app

1. Open <http://localhost:8000>.
2. Type a nickname in the top-right input and hit **Save** (the cookie
   lasts a year). The nickname is the *only* identity in the system.
3. Create a community: in the hero box, type `cats` and press **Open**
   → you are taken to `r/cats`, which is created on the first post.
4. Click **Create a post**, write a title (and optional body), submit.
5. Click a post title to open it. Comment, reply, vote with ▲ / ▼.
6. Use the **Hot / New / Top** tabs to change the sort order.

## HTTP API (used by the UI, also handy for curl)

| Method | Path                                              | What it does                                  |
|-------:|---------------------------------------------------|-----------------------------------------------|
| GET    | `/`                                               | Front page with all known reblets             |
| GET    | `/r/{name}`                                       | Posts in reblet (sort via `?sort=hot|new|top`)|
| POST   | `/r/{name}/post`                                  | Create a post (form: `title`, `body`)         |
| GET    | `/r/{name}/comments/{post_id}`                    | Post + threaded comments                      |
| POST   | `/r/{name}/comments/{post_id}/comment`            | Add a comment (form: `body`, optional `parent_id`) |
| POST   | `/vote/{post\|comment}/{id}`                      | Cast / toggle a vote (form: `value` ∈ {-1,1})  |
| POST   | `/nick`                                           | Set / change nickname (form: `nick`)          |

Example:

```bash
# set nickname via cookie jar
curl -c jar.txt -b jar.txt -X POST -d 'nick=alice' http://localhost:8000/nick

# create a post in r/cats
curl -b jar.txt -X POST \
  -d 'title=Hello cats&body=first post!' \
  http://localhost:8000/r/cats/post

# upvote post #1
curl -b jar.txt -X POST -d 'value=1' http://localhost:8000/vote/post/1
```

## Data model

```text
nicks(name PK, created_at)
posts(id PK, reblet, author, title, body, created_at, score)
comments(id PK, post_id FK, parent_id FK self, author, body, created_at, score)
votes(target_kind ∈ {post,comment}, target_id, voter, value ∈ {-1,1})
```

`score` on `posts` / `comments` is denormalised (sum of votes) so the
*Hot* and *Top* listings stay fast. The unique key on `votes` ensures one
vote per `(target, voter)`.

## Configuration

| Env var      | Default            | Meaning                              |
|--------------|--------------------|--------------------------------------|
| `REBLET_DB`  | `data/reblet.db`   | Path to the SQLite file              |

## Limitations / notes

- This is a demo. Nicknames are self-declared — there is no auth, no
  rate-limiting and no moderation.
- The database is SQLite. It is fine for a few thousand posts; for real
  load, swap `app/db.py` for Postgres.
- No CSRF protection on the forms. The demo is meant to be run locally or
  in a trusted network.
- The working directory is not under version control (per the brief), so
  there is no `.git` directory and no commits are made.

## License

MIT — do whatever you want with it.


