"""
Database setup and operations for Reblet application
Uses SQLite for simplicity and single-container deployment
"""
import sqlite3
from datetime import datetime
from typing import Optional, List
import os

# Database path
DATABASE_PATH = "/app/reblet.db"


def get_db_connection():
    """Get a database connection"""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initialize the database with required tables"""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Create posts table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            author TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            score INTEGER DEFAULT 0,
            comment_count INTEGER DEFAULT 0
        )
    """)

    # Create comments table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            post_id INTEGER NOT NULL,
            content TEXT NOT NULL,
            author TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            score INTEGER DEFAULT 0,
            FOREIGN KEY (post_id) REFERENCES posts(id) ON DELETE CASCADE
        )
    """)

    # Create votes table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS votes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            post_id INTEGER,
            comment_id INTEGER,
            direction INTEGER NOT NULL,  -- 1 for upvote, -1 for downvote
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (post_id) REFERENCES posts(id) ON DELETE CASCADE,
            FOREIGN KEY (comment_id) REFERENCES comments(id) ON DELETE CASCADE
        )
    """)

    # Create indexes for better performance
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_posts_author ON posts(author)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_posts_created ON posts(created_at DESC)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_comments_post ON comments(post_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_votes_post ON votes(post_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_votes_comment ON votes(comment_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_votes_user ON votes(user_id)")

    conn.commit()
    conn.close()


def get_posts(limit: int = 50, offset: int = 0, sort_by: str = "new") -> List[dict]:
    """Get list of posts with pagination and sorting"""
    conn = get_db_connection()
    cursor = conn.cursor()

    order_by = "created_at DESC" if sort_by == "new" else "score DESC, created_at DESC"

    cursor.execute("""
        SELECT p.*
        FROM posts p
        ORDER BY """ + order_by + """
        LIMIT ? OFFSET ?
    """, (limit, offset))

    posts = cursor.fetchall()
    conn.close()
    return [dict(post) for post in posts]


def get_post_by_id(post_id: int) -> Optional[dict]:
    """Get a single post by ID"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT p.*
        FROM posts p
        WHERE p.id = ?
    """, (post_id,))

    post = cursor.fetchone()
    conn.close()
    return dict(post) if post else None


def create_post(title: str, content: str, author: str) -> dict:
    """Create a new post"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO posts (title, content, author, created_at, score, comment_count)
        VALUES (?, ?, ?, ?, 0, 0)
    """, (title, content, author, datetime.now().isoformat()))

    post_id = cursor.lastrowid
    conn.commit()

    # Return the created post
    post = get_post_by_id(post_id)
    conn.close()
    return post


def update_post_score(post_id: int):
    """Update post score based on votes"""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Calculate score from votes
    cursor.execute("""
        SELECT COALESCE(SUM(direction), 0) as total_score
        FROM votes
        WHERE post_id = ?
    """, (post_id,))

    result = cursor.fetchone()
    total_score = result['total_score'] if result else 0

    cursor.execute("""
        UPDATE posts SET score = ?, comment_count = comment_count WHERE id = ?
    """, (total_score, post_id))

    conn.commit()
    conn.close()


def get_comments_by_post(post_id: int) -> List[dict]:
    """Get all comments for a post"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT c.*, 
               (SELECT COALESCE(SUM(direction), 0) FROM votes v WHERE v.comment_id = c.id) as score
        FROM comments c
        WHERE c.post_id = ?
        ORDER BY c.score DESC, c.created_at DESC
    """, (post_id,))

    comments = cursor.fetchall()
    conn.close()
    return [dict(comment) for comment in comments]


def get_comment_by_id(comment_id: int) -> Optional[dict]:
    """Get a single comment by ID"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT c.*,
               (SELECT COALESCE(SUM(direction), 0) FROM votes v WHERE v.comment_id = c.id) as score
        FROM comments c
        WHERE c.id = ?
    """, (comment_id,))

    comment = cursor.fetchone()
    conn.close()
    return dict(comment) if comment else None


def create_comment(post_id: int, content: str, author: str) -> dict:
    """Create a new comment"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO comments (post_id, content, author, created_at)
        VALUES (?, ?, ?, ?)
    """, (post_id, content, author, datetime.now().isoformat()))

    comment_id = cursor.lastrowid
    conn.commit()

    # Update post comment count
    cursor.execute("""
        UPDATE posts SET comment_count = comment_count + 1 WHERE id = ?
    """, (post_id,))
    conn.commit()

    comment = get_comment_by_id(comment_id)
    conn.close()
    return comment


def get_votes_by_user(user_id: str) -> List[dict]:
    """Get all votes by a user"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM votes WHERE user_id = ?
    """, (user_id,))

    votes = cursor.fetchall()
    conn.close()
    return [dict(vote) for vote in votes]


def get_vote_by_user_and_post(user_id: str, post_id: int) -> Optional[dict]:
    """Get a vote by user and post"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM votes WHERE user_id = ? AND post_id = ?
    """, (user_id, post_id))

    vote = cursor.fetchone()
    conn.close()
    return dict(vote) if vote else None


def get_vote_by_user_and_comment(user_id: str, comment_id: int) -> Optional[dict]:
    """Get a vote by user and comment"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM votes WHERE user_id = ? AND comment_id = ?
    """, (user_id, comment_id))

    vote = cursor.fetchone()
    conn.close()
    return dict(vote) if vote else None


def create_or_update_vote(user_id: str, post_id: Optional[int] = None, 
                          comment_id: Optional[int] = None, direction: int = 1) -> dict:
    """Create or update a vote"""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Check if vote already exists
    existing_vote = None
    if post_id:
        existing_vote = get_vote_by_user_and_post(user_id, post_id)
    elif comment_id:
        existing_vote = get_vote_by_user_and_comment(user_id, comment_id)

    if existing_vote:
        # Update existing vote
        if existing_vote['direction'] == direction:
            # Remove vote (toggle off)
            cursor.execute("DELETE FROM votes WHERE id = ?", (existing_vote['id'],))
            action = "removed"
        else:
            # Update direction
            cursor.execute("""
                UPDATE votes SET direction = ? WHERE id = ?
            """, (direction, existing_vote['id']))
            action = "updated"
    else:
        # Create new vote
        cursor.execute("""
            INSERT INTO votes (user_id, post_id, comment_id, direction, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (user_id, post_id, comment_id, direction, datetime.now().isoformat()))
        action = "created"

    conn.commit()

    # Update scores
    if post_id:
        update_post_score(post_id)
    elif comment_id:
        update_comment_score(comment_id)

    conn.close()

    return {"action": action, "user_id": user_id, "post_id": post_id, 
            "comment_id": comment_id, "direction": direction}


def update_comment_score(comment_id: int):
    """Update comment score based on votes"""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Calculate score from votes
    cursor.execute("""
        SELECT COALESCE(SUM(direction), 0) as total_score
        FROM votes
        WHERE comment_id = ?
    """, (comment_id,))

    result = cursor.fetchone()
    total_score = result['total_score'] if result else 0

    cursor.execute("""
        UPDATE comments SET score = ? WHERE id = ?
    """, (total_score, comment_id))

    conn.commit()
    conn.close()


def search_posts(query: str, limit: int = 50) -> List[dict]:
    """Search posts by title or content"""
    conn = get_db_connection()
    cursor = conn.cursor()

    search_pattern = f"%{query}%"
    cursor.execute("""
        SELECT p.*
        FROM posts p
        WHERE p.title LIKE ? OR p.content LIKE ?
        ORDER BY p.score DESC, p.created_at DESC
        LIMIT ?
    """, (search_pattern, search_pattern, limit))

    posts = cursor.fetchall()
    conn.close()
    return [dict(post) for post in posts]


def search_comments(query: str, limit: int = 50) -> List[dict]:
    """Search comments by content"""
    conn = get_db_connection()
    cursor = conn.cursor()

    search_pattern = f"%{query}%"
    cursor.execute("""
        SELECT c.*
        FROM comments c
        WHERE c.content LIKE ?
        ORDER BY c.score DESC, c.created_at DESC
        LIMIT ?
    """, (search_pattern, limit))

    comments = cursor.fetchall()
    conn.close()
    return [dict(comment) for comment in comments]


def search_all(query: str, limit: int = 50) -> dict:
    """Search both posts and comments"""
    posts = search_posts(query, limit)
    comments = search_comments(query, limit)
    
    return {
        "posts": posts,
        "comments": comments
    }


# Initialize database on first use
def ensure_db():
    """Ensure database exists and is initialized"""
    if not os.path.exists(DATABASE_PATH):
        init_db()
    # Also ensure the directory exists
    db_dir = os.path.dirname(DATABASE_PATH)
    if db_dir and not os.path.exists(db_dir):
        os.makedirs(db_dir, exist_ok=True)
