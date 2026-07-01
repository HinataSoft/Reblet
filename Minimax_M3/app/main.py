"""FastAPI entry point for Reblet."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from . import db, queries

BASE_DIR = Path(__file__).resolve().parent
TEMPLATES = Jinja2Templates(directory=str(BASE_DIR / "templates"))

app = FastAPI(title="Reblet")
app.mount(
    "/static",
    StaticFiles(directory=str(BASE_DIR / "static")),
    name="static",
)


@app.on_event("startup")
def _startup() -> None:
    db.init_db()


# ---------------- helpers ----------------

NICK_COOKIE = "reblet_nick"


def get_nick(request: Request) -> str:
    return (request.cookies.get(NICK_COOKIE) or "").strip()


def timeago(ts: int) -> str:
    """Tiny human-friendly "X minutes ago" helper."""
    import time

    delta = max(0, int(time.time()) - int(ts))
    if delta < 60:
        return f"{delta}s ago"
    if delta < 3600:
        return f"{delta // 60}m ago"
    if delta < 86400:
        return f"{delta // 3600}h ago"
    return f"{delta // 86400}d ago"


TEMPLATES.env.filters["timeago"] = timeago


# ---------------- routes ----------------

def _ctx(request: Request, **extra) -> dict:
    nick = get_nick(request)
    return {"request": request, "nick": nick, **extra}


def _require_nick(nick: str) -> str:
    if not nick:
        raise HTTPException(
            status_code=400,
            detail="Set your nickname first (top-right form).",
        )
    return nick


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    reblets = queries.list_reblets()
    return TEMPLATES.TemplateResponse(
        "index.html", _ctx(request, reblets=reblets)
    )


@app.post("/nick")
def set_nick(request: Request, nick: str = Form(...)):
    nick = nick.strip()
    if not nick or len(nick) > 32:
        raise HTTPException(400, "Nickname must be 1-32 characters.")
    queries.ensure_nick(nick)
    resp = RedirectResponse(request.headers.get("referer") or "/", 303)
    resp.set_cookie(NICK_COOKIE, nick, max_age=60 * 60 * 24 * 365,
                    samesite="lax")
    return resp


@app.get("/r/{name}", response_class=HTMLResponse)
def reblet_page(name: str, request: Request, sort: str = "hot"):
    if not queries.is_valid_reblet_name(name):
        raise HTTPException(404, "Unknown reblet")
    posts = queries.list_posts(name, sort=sort)
    return TEMPLATES.TemplateResponse(
        "reblet.html",
        _ctx(request, reblet=name, posts=posts, sort=sort),
    )


@app.post("/r/new")
def open_reblet(name: str = Form(...)):
    name = (name or "").strip().lower()
    if not queries.is_valid_reblet_name(name):
        raise HTTPException(400, "Invalid reblet name.")
    return RedirectResponse(f"/r/{name}", 303)


@app.post("/r/{name}/post")
def submit_post(
    name: str,
    request: Request,
    title: str = Form(...),
    body: str = Form(""),
):
    nick = _require_nick(get_nick(request))
    if not queries.is_valid_reblet_name(name):
        raise HTTPException(404, "Unknown reblet")
    if len(title) > 200:
        raise HTTPException(400, "Title too long (max 200 chars).")
    if len(body) > 10000:
        raise HTTPException(400, "Body too long (max 10000 chars).")
    post_id = queries.create_post(name, nick, title, body)
    return RedirectResponse(f"/r/{name}/comments/{post_id}", 303)


@app.get("/r/{name}/comments/{post_id}", response_class=HTMLResponse)
def post_page(
    name: str, post_id: int, request: Request, sort: str = "hot"
):
    post = queries.get_post(post_id)
    if not post or post["reblet"] != name:
        raise HTTPException(404, "Post not found")
    flat = queries.list_comments(post_id)
    tree = queries.comments_tree(flat)
    nick = get_nick(request)
    post_vote = None
    if nick:
        v = queries.get_vote("post", post_id, nick)
        if v:
            post_vote = v["value"]
    comment_votes = {}
    if nick:
        for c in flat:
            v = queries.get_vote("comment", c["id"], nick)
            if v:
                comment_votes[c["id"]] = v["value"]
    return TEMPLATES.TemplateResponse(
        "post.html",
        _ctx(
            request,
            reblet=name,
            post=post,
            tree=tree,
            post_vote=post_vote,
            comment_votes=comment_votes,
        ),
    )


@app.post("/r/{name}/comments/{post_id}/comment")
def submit_comment(
    name: str,
    post_id: int,
    request: Request,
    body: str = Form(...),
    parent_id: Optional[int] = Form(default=None),
):
    nick = _require_nick(get_nick(request))
    if not queries.get_post(post_id):
        raise HTTPException(404, "Post not found")
    if len(body) > 5000:
        raise HTTPException(400, "Comment too long (max 5000 chars).")
    parent = None
    if parent_id:
        parent = queries.get_comment(int(parent_id))
        if not parent or parent["post_id"] != post_id:
            raise HTTPException(400, "Invalid parent comment")
        parent_id = parent["id"]
    queries.create_comment(post_id, nick, body, parent_id=parent_id)
    return RedirectResponse(
        f"/r/{name}/comments/{post_id}", 303
    )


@app.post("/vote/{kind}/{target_id}")
def vote(
    kind: str,
    target_id: int,
    request: Request,
    value: int = Form(...),
):
    if kind not in ("post", "comment"):
        raise HTTPException(404, "Unknown target")
    nick = _require_nick(get_nick(request))
    # For toggling, the client sends the *next* value it wants.
    # If the user already has that exact vote, treat as a clear (value=0).
    current = queries.get_vote(kind, target_id, nick)
    next_value = value
    if current and current["value"] == value:
        next_value = 0
    new_score = queries.cast_vote(kind, target_id, nick, next_value)
    return {"score": new_score, "vote": next_value}


