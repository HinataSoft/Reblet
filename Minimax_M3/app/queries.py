"""High-level queries used by the FastAPI layer."""

from __future__ import annotations

import re
import sqlite3
import time
from typing import Iterable, Optional

from . import db

# Reddit-like allowed characters for a community name.
_REBLET_RE = re.compile(r"^[a-z0-9_-]{1,24}$")


def is_valid_reblet_name(name: str) -> bool:
    return bool(_REBLET_RE.match(name or ""))


def ensure_nick(name: str) -> None:
    name = (name or "").strip()
    if not name or len(name) > 32:
        return
    with db.transaction() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO nicks(name, created_at) VALUES (?, ?)",
            (name, int(time.time())),
        )


def create_post(reblet: str, author: str, title: str, body: str) -> int:
    reblet = (reblet or "").strip().lower()
    title = (title or "").strip()
    body = (body or "").strip()
    if not title or not author:
        raise ValueError("title and author are required")
    if not is_valid_reblet_name(reblet):
        raise ValueError("invalid reblet name")
    with db.transaction() as conn:
        cur = conn.execute(
            "INSERT INTO posts(reblet, author, title, body, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (reblet, author, title, body, int(time.time())),
        )
        return int(cur.lastrowid)


def get_post(post_id: int) -> Optional[sqlite3.Row]:
    return db.get_conn().execute(
        "SELECT * FROM posts WHERE id = ?", (post_id,)
    ).fetchone()


def list_posts(reblet: str, sort: str = "hot", limit: int = 50) -> list:
    reblet = (reblet or "").strip().lower()
    if not is_valid_reblet_name(reblet):
        return []
    if sort == "new":
        order = "created_at DESC, id DESC"
        sql = f"SELECT * FROM posts WHERE reblet = ? ORDER BY {order} LIMIT ?"
        return db.get_conn().execute(sql, (reblet, limit)).fetchall()
    if sort == "top":
        order = "score DESC, id DESC"
        sql = f"SELECT * FROM posts WHERE reblet = ? ORDER BY {order} LIMIT ?"
        return db.get_conn().execute(sql, (reblet, limit)).fetchall()
    # hot: simple Reddit-style score with a slow time decay.
    order = "(score - (CAST((? - created_at) AS REAL) / 3600.0)) DESC, id DESC"
    sql = f"SELECT * FROM posts WHERE reblet = ? ORDER BY {order} LIMIT ?"
    return db.get_conn().execute(sql, (reblet, int(time.time()), limit)).fetchall()


def list_reblets() -> list:
    return db.get_conn().execute(
        "SELECT reblet, COUNT(*) AS posts, MAX(created_at) AS last "
        "FROM posts GROUP BY reblet ORDER BY last DESC"
    ).fetchall()


def create_comment(
    post_id: int,
    author: str,
    body: str,
    parent_id: Optional[int] = None,
) -> int:
    body = (body or "").strip()
    if not body or not author:
        raise ValueError("body and author are required")
    with db.transaction() as conn:
        cur = conn.execute(
            "INSERT INTO comments(post_id, parent_id, author, body, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (post_id, parent_id, author, body, int(time.time())),
        )
        return int(cur.lastrowid)


def list_comments(post_id: int) -> list:
    return db.get_conn().execute(
        "SELECT * FROM comments WHERE post_id = ? "
        "ORDER BY created_at ASC, id ASC",
        (post_id,),
    ).fetchall()


def get_comment(comment_id: int) -> Optional[sqlite3.Row]:
    return db.get_conn().execute(
        "SELECT * FROM comments WHERE id = ?", (comment_id,)
    ).fetchone()


def get_vote(kind: str, target_id: int, voter: str):
    return db.get_conn().execute(
        "SELECT * FROM votes WHERE target_kind=? AND target_id=? AND voter=?",
        (kind, target_id, voter),
    ).fetchone()


def cast_vote(kind: str, target_id: int, voter: str, value: int) -> int:
    """Apply a vote. value in {-1, 0, 1} where 0 clears the vote."""
    if kind not in ("post", "comment"):
        raise ValueError("invalid kind")
    if value not in (-1, 0, 1):
        raise ValueError("invalid value")
    table = "posts" if kind == "post" else "comments"
    with db.transaction() as conn:
        row = conn.execute(
            "SELECT value FROM votes WHERE target_kind=? AND target_id=? AND voter=?",
            (kind, target_id, voter),
        ).fetchone()
        previous = row["value"] if row else 0
        delta = value - previous
        if delta == 0:
            return _score(conn, table, target_id)
        if value == 0:
            conn.execute(
                "DELETE FROM votes WHERE target_kind=? AND target_id=? AND voter=?",
                (kind, target_id, voter),
            )
        elif row is None:
            conn.execute(
                "INSERT INTO votes(target_kind, target_id, voter, value) "
                "VALUES (?, ?, ?, ?)",
                (kind, target_id, voter, value),
            )
        else:
            conn.execute(
                "UPDATE votes SET value=? "
                "WHERE target_kind=? AND target_id=? AND voter=?",
                (value, kind, target_id, voter),
            )
        conn.execute(
            f"UPDATE {table} SET score = score + ? WHERE id = ?",
            (delta, target_id),
        )
        return _score(conn, table, target_id)


def _score(conn, table: str, target_id: int) -> int:
    row = conn.execute(
        f"SELECT score FROM {table} WHERE id = ?", (target_id,)
    ).fetchone()
    return int(row["score"]) if row else 0


def comments_tree(rows: Iterable) -> list:
    """Turn a flat list of comment rows into a nested tree."""
    by_id: dict = {}
    for r in rows:
        by_id[r["id"]] = {"row": r, "children": []}
    roots: list = []
    for node in by_id.values():
        r = node["row"]
        pid = r["parent_id"]
        if pid and pid in by_id:
            by_id[pid]["children"].append(node)
        else:
            roots.append(node)
    return roots
