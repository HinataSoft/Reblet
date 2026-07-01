"""
Reblet - a small Reddit-style demo forum.

No authentication: every visitor just picks a nickname (kept in the browser).
Everything (posts, threaded comments, votes) lives in a single SQLite file,
so the whole service runs happily inside one Docker container.
"""
import math
import os
import sqlite3
import time
from contextlib import closing

from flask import Flask, g, jsonify, request, send_from_directory

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.environ.get("REBLET_DATA_DIR", os.path.join(APP_DIR, "data"))
DB_PATH = os.path.join(DATA_DIR, "reblet.db")

app = Flask(__name__, static_folder=None)


# --------------------------------------------------------------------------- #
# Database helpers
# --------------------------------------------------------------------------- #
SCHEMA = """
CREATE TABLE IF NOT EXISTS posts (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    title      TEXT NOT NULL,
    url        TEXT,
    body       TEXT,
    author     TEXT NOT NULL,
    created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS comments (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id    INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    parent_id  INTEGER REFERENCES comments(id) ON DELETE CASCADE,
    body       TEXT NOT NULL,
    author     TEXT NOT NULL,
    created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS votes (
    voter       TEXT NOT NULL,
    target_type TEXT NOT NULL,          -- 'post' or 'comment'
    target_id   INTEGER NOT NULL,
    value       INTEGER NOT NULL,       -- +1 or -1
    PRIMARY KEY (voter, target_type, target_id)
);

CREATE INDEX IF NOT EXISTS idx_comments_post ON comments(post_id);
CREATE INDEX IF NOT EXISTS idx_votes_target  ON votes(target_type, target_id);
"""


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    os.makedirs(DATA_DIR, exist_ok=True)
    with closing(sqlite3.connect(DB_PATH)) as db:
        db.executescript(SCHEMA)
        db.commit()


# --------------------------------------------------------------------------- #
# Scoring helpers
# --------------------------------------------------------------------------- #
def scores_for(db, target_type, ids, voter):
    """Return {id: {'score': int, 'my_vote': int}} for a batch of targets."""
    result = {i: {"score": 0, "my_vote": 0} for i in ids}
    if not ids:
        return result
    placeholders = ",".join("?" * len(ids))
    rows = db.execute(
        f"SELECT target_id, COALESCE(SUM(value), 0) AS score "
        f"FROM votes WHERE target_type = ? AND target_id IN ({placeholders}) "
        f"GROUP BY target_id",
        [target_type, *ids],
    ).fetchall()
    for row in rows:
        result[row["target_id"]]["score"] = row["score"]
    if voter:
        rows = db.execute(
            f"SELECT target_id, value FROM votes "
            f"WHERE target_type = ? AND voter = ? AND target_id IN ({placeholders})",
            [target_type, voter, *ids],
        ).fetchall()
        for row in rows:
            result[row["target_id"]]["my_vote"] = row["value"]
    return result


def hot_rank(score, created_at):
    """A Reddit-flavoured hotness score."""
    order = math.log10(max(abs(score), 1))
    sign = 1 if score > 0 else (-1 if score < 0 else 0)
    seconds = created_at - 1_700_000_000
    return round(sign * order + seconds / 45000, 7)


# --------------------------------------------------------------------------- #
# API: posts
# --------------------------------------------------------------------------- #
def voter():
    return (request.headers.get("X-Nickname") or "").strip()[:40]


def require_nick(data):
    nick = (data.get("author") or "").strip()[:40]
    if not nick:
        return None
    return nick


@app.get("/api/posts")
def list_posts():
    db = get_db()
    sort = request.args.get("sort", "hot")
    rows = db.execute("SELECT * FROM posts").fetchall()
    ids = [r["id"] for r in rows]
    sc = scores_for(db, "post", ids, voter())
    comment_counts = {
        row["post_id"]: row["n"]
        for row in db.execute(
            "SELECT post_id, COUNT(*) AS n FROM comments GROUP BY post_id"
        ).fetchall()
    }
    posts = []
    for r in rows:
        posts.append(
            {
                "id": r["id"],
                "title": r["title"],
                "url": r["url"],
                "body": r["body"],
                "author": r["author"],
                "created_at": r["created_at"],
                "score": sc[r["id"]]["score"],
                "my_vote": sc[r["id"]]["my_vote"],
                "comments": comment_counts.get(r["id"], 0),
            }
        )
    if sort == "new":
        posts.sort(key=lambda p: p["created_at"], reverse=True)
    elif sort == "top":
        posts.sort(key=lambda p: (p["score"], p["created_at"]), reverse=True)
    else:  # hot
        posts.sort(key=lambda p: hot_rank(p["score"], p["created_at"]), reverse=True)
    return jsonify(posts)


@app.post("/api/posts")
def create_post():
    data = request.get_json(force=True, silent=True) or {}
    nick = require_nick(data)
    title = (data.get("title") or "").strip()
    if not nick or not title:
        return jsonify({"error": "nickname and title are required"}), 400
    url = (data.get("url") or "").strip()[:2000] or None
    body = (data.get("body") or "").strip()[:20000] or None
    db = get_db()
    cur = db.execute(
        "INSERT INTO posts (title, url, body, author, created_at) VALUES (?,?,?,?,?)",
        (title[:300], url, body, nick, int(time.time())),
    )
    db.commit()
    return jsonify({"id": cur.lastrowid}), 201


@app.get("/api/posts/<int:post_id>")
def get_post(post_id):
    db = get_db()
    r = db.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
    if not r:
        return jsonify({"error": "not found"}), 404
    sc = scores_for(db, "post", [post_id], voter())[post_id]
    post = {
        "id": r["id"],
        "title": r["title"],
        "url": r["url"],
        "body": r["body"],
        "author": r["author"],
        "created_at": r["created_at"],
        "score": sc["score"],
        "my_vote": sc["my_vote"],
    }
    return jsonify(post)


# --------------------------------------------------------------------------- #
# API: comments (threaded)
# --------------------------------------------------------------------------- #
@app.get("/api/posts/<int:post_id>/comments")
def list_comments(post_id):
    db = get_db()
    rows = db.execute(
        "SELECT * FROM comments WHERE post_id = ? ORDER BY created_at ASC", (post_id,)
    ).fetchall()
    ids = [r["id"] for r in rows]
    sc = scores_for(db, "comment", ids, voter())
    nodes = {}
    for r in rows:
        nodes[r["id"]] = {
            "id": r["id"],
            "parent_id": r["parent_id"],
            "body": r["body"],
            "author": r["author"],
            "created_at": r["created_at"],
            "score": sc[r["id"]]["score"],
            "my_vote": sc[r["id"]]["my_vote"],
            "children": [],
        }
    roots = []
    for node in nodes.values():
        parent = nodes.get(node["parent_id"])
        if parent:
            parent["children"].append(node)
        else:
            roots.append(node)

    def sort_tree(items):
        items.sort(key=lambda c: c["score"] * 100000 + c["created_at"] / 1e6, reverse=True)
        for it in items:
            sort_tree(it["children"])

    sort_tree(roots)
    return jsonify(roots)


@app.post("/api/posts/<int:post_id>/comments")
def create_comment(post_id):
    data = request.get_json(force=True, silent=True) or {}
    nick = require_nick(data)
    body = (data.get("body") or "").strip()[:20000]
    if not nick or not body:
        return jsonify({"error": "nickname and body are required"}), 400
    db = get_db()
    if not db.execute("SELECT 1 FROM posts WHERE id = ?", (post_id,)).fetchone():
        return jsonify({"error": "post not found"}), 404
    parent_id = data.get("parent_id")
    if parent_id is not None:
        ok = db.execute(
            "SELECT 1 FROM comments WHERE id = ? AND post_id = ?", (parent_id, post_id)
        ).fetchone()
        if not ok:
            return jsonify({"error": "parent comment not found"}), 400
    cur = db.execute(
        "INSERT INTO comments (post_id, parent_id, body, author, created_at) "
        "VALUES (?,?,?,?,?)",
        (post_id, parent_id, body, nick, int(time.time())),
    )
    db.commit()
    return jsonify({"id": cur.lastrowid}), 201


# --------------------------------------------------------------------------- #
# API: voting
# --------------------------------------------------------------------------- #
@app.post("/api/vote")
def vote():
    data = request.get_json(force=True, silent=True) or {}
    nick = require_nick(data)
    target_type = data.get("target_type")
    target_id = data.get("target_id")
    value = data.get("value")
    if not nick or target_type not in ("post", "comment") or value not in (-1, 0, 1):
        return jsonify({"error": "invalid vote"}), 400
    db = get_db()
    if value == 0:
        db.execute(
            "DELETE FROM votes WHERE voter = ? AND target_type = ? AND target_id = ?",
            (nick, target_type, target_id),
        )
    else:
        db.execute(
            "INSERT INTO votes (voter, target_type, target_id, value) VALUES (?,?,?,?) "
            "ON CONFLICT(voter, target_type, target_id) DO UPDATE SET value = excluded.value",
            (nick, target_type, target_id, value),
        )
    db.commit()
    row = db.execute(
        "SELECT COALESCE(SUM(value), 0) AS score FROM votes "
        "WHERE target_type = ? AND target_id = ?",
        (target_type, target_id),
    ).fetchone()
    return jsonify({"score": row["score"], "my_vote": value})


# --------------------------------------------------------------------------- #
# Static frontend
# --------------------------------------------------------------------------- #
@app.get("/")
def index():
    return send_from_directory(os.path.join(APP_DIR, "static"), "index.html")


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.get("/<path:path>")
def static_files(path):
    return send_from_directory(os.path.join(APP_DIR, "static"), path)


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8000)), debug=True)
