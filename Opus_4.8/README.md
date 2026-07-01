# Reblet 🟠

A tiny **Reddit-style discussion board** — a self-contained demo app that runs in a
single Docker container. No accounts, no login: every visitor just picks a
nickname (stored in their browser) and starts posting.

## Features

- **Posts** — title, optional link URL, optional text body
- **Threaded comments** — reply to posts and to other comments, nested to any depth
- **Voting** — up/down vote both posts and comments, with live score updates
  (one vote per nickname per item)
- **Sorting** — `hot` (Reddit-style time-decayed ranking), `new`, and `top`
- **No authentication** — pick or change your nickname anytime
- **Single container** — Flask + SQLite, no external database or services

## Tech stack

| Layer     | Choice                                              |
|-----------|-----------------------------------------------------|
| Backend   | Python 3.12, Flask, served by gunicorn              |
| Storage   | SQLite (single file, kept in a Docker volume)       |
| Frontend  | Vanilla HTML/CSS/JS (no build step, no framework)   |
| Packaging | One `Dockerfile`, runs as one container             |

Everything lives in one image; the only runtime state is a single SQLite file.

## Quick start

Build the image:

```bash
docker build -t reblet:latest .
```

Run it:

```bash
docker run -d --name reblet -p 8000:8000 reblet:latest
```

Then open **http://localhost:8000** in your browser.

### Persisting data across restarts

By default the database lives inside the container and is lost when the container
is removed. Mount a volume to keep it:

```bash
docker run -d --name reblet -p 8000:8000 -v reblet-data:/data reblet:latest
```

### Using a different port

The app listens on `8000` inside the container. To expose it on, say, `9000`:

```bash
docker run -d --name reblet -p 9000:8000 reblet:latest
```

## How it works

1. On first visit you're prompted for a nickname. It's saved in `localStorage`
   and sent with each request via an `X-Nickname` header — there are no passwords
   or sessions.
2. Posts and comments are stored in SQLite. Votes are keyed by
   `(nickname, target)`, so voting again toggles or changes your vote.
3. The `hot` ranking blends an item's score with its age, so fresh, well-received
   posts float to the top — the same idea Reddit uses.

## HTTP API

The frontend is a thin client over a small JSON API:

| Method | Path                              | Purpose                          |
|--------|-----------------------------------|----------------------------------|
| GET    | `/api/posts?sort=hot\|new\|top`   | List posts                       |
| POST   | `/api/posts`                      | Create a post                    |
| GET    | `/api/posts/<id>`                 | Get a single post                |
| GET    | `/api/posts/<id>/comments`        | Get the comment tree for a post  |
| POST   | `/api/posts/<id>/comments`        | Add a comment (optional `parent_id`) |
| POST   | `/api/vote`                       | Vote on a post or comment        |
| GET    | `/health`                         | Health check                     |

Example — create a post:

```bash
curl -X POST http://localhost:8000/api/posts \
  -H 'Content-Type: application/json' \
  -d '{"author":"alice","title":"Hello Reblet!","body":"First post."}'
```

## Local development (without Docker)

```bash
pip install -r requirements.txt
python app.py     # serves on http://localhost:8000 with auto-reload
```

## Project layout

```
.
├── app.py              # Flask application + JSON API
├── static/
│   ├── index.html      # single-page frontend
│   ├── app.js          # client logic (routing, voting, comments)
│   └── style.css       # styling
├── requirements.txt    # Python dependencies
├── Dockerfile          # single-container build
└── README.md
```
