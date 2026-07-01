"""
Reblet - Reddit-like posting service
FastAPI backend with SQLite database
"""
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from typing import Optional, List
from datetime import datetime
import os

from .models import Post, Comment, PostCreate, CommentCreate, VoteCreate
from .database import (
    init_db, ensure_db, get_posts, get_post_by_id, create_post, 
    get_comments_by_post, get_comment_by_id, create_comment, create_or_update_vote,
    search_posts, search_comments, search_all, get_vote_by_user_and_post, get_vote_by_user_and_comment
)

# Ensure database exists on startup
ensure_db()

app = FastAPI(title="Reblet", description="Reddit-like posting service")

# Mount static files
app.mount("/static", StaticFiles(directory="/app/frontend/static"), name="static")

# Setup templates
templates = Jinja2Templates(directory="/app/frontend/templates")

# Add custom template filter for datetime formatting
def format_datetime(value) -> str:
    """Format datetime for display"""
    if not value:
        return ""
    
    # Handle string timestamps (from SQLite)
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value.replace('Z', '+00:00'))
        except (ValueError, AttributeError):
            try:
                value = datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
            except (ValueError, TypeError):
                return value
    
    now = datetime.now()
    delta = now - value
    
    if delta.days == 0:
        if delta.seconds < 60:
            return "právě teď"
        elif delta.seconds < 3600:
            minutes = delta.seconds // 60
            return f"před {minutes} minutami" if minutes == 1 else f"před {minutes} minutami"
        else:
            hours = delta.seconds // 3600
            return f"před {hours} hodinami" if hours == 1 else f"před {hours} hodinami"
    elif delta.days == 1:
        return "včera"
    elif delta.days < 7:
        return f"před {delta.days} dny"
    else:
        return value.strftime("%d. %m. %Y")

# Register the filter with Jinja2 environment
templates.env.filters["format_datetime"] = format_datetime


@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    """Home page - list of all posts"""
    sort_by = request.query_params.get("sort", "new")
    posts = get_posts(sort_by=sort_by)
    
    return templates.TemplateResponse("index.html", {
        "request": request,
        "posts": posts,
        "sort_by": sort_by
    })


@app.get("/create", response_class=HTMLResponse)
async def create_post_page(request: Request):
    """Page for creating a new post"""
    return templates.TemplateResponse("create_post.html", {
        "request": request
    })


@app.post("/posts")
async def api_create_post(post: PostCreate):
    """API endpoint for creating a new post"""
    if not post.title or not post.title.strip():
        raise HTTPException(status_code=400, detail="Titulek je povinný")
    
    if not post.content or not post.content.strip():
        raise HTTPException(status_code=400, detail="Obsah je povinný")
    
    if not post.author or not post.author.strip():
        raise HTTPException(status_code=400, detail="Přezdívka je povinná")
    
    new_post = create_post(
        title=post.title.strip(),
        content=post.content.strip(),
        author=post.author.strip()
    )
    
    return {"success": True, "post": new_post}


@app.get("/posts/{post_id}", response_class=HTMLResponse)
async def read_post(request: Request, post_id: int):
    """Post detail page with comments"""
    post = get_post_by_id(post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Příspěvek nebyl nalezen")
    
    comments = get_comments_by_post(post_id)
    
    return templates.TemplateResponse("post_detail.html", {
        "request": request,
        "post": post,
        "comments": comments
    })


@app.post("/posts/{post_id}/comments")
async def api_create_comment(post_id: int, comment: CommentCreate):
    """API endpoint for creating a new comment"""
    post = get_post_by_id(post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Příspěvek nebyl nalezen")
    
    if not comment.content or not comment.content.strip():
        raise HTTPException(status_code=400, detail="Komentář nemůže být prázdný")
    
    if not comment.author or not comment.author.strip():
        raise HTTPException(status_code=400, detail="Přezdívka je povinná")
    
    new_comment = create_comment(
        post_id=post_id,
        content=comment.content.strip(),
        author=comment.author.strip()
    )
    
    return {"success": True, "comment": new_comment}


@app.post("/posts/{post_id}/upvote")
async def upvote_post(post_id: int, request: Request):
    """Upvote a post"""
    user_id = request.client.host  # Use IP as user identifier for demo
    
    post = get_post_by_id(post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Příspěvek nebyl nalezen")
    
    result = create_or_update_vote(
        user_id=user_id,
        post_id=post_id,
        direction=1
    )
    
    # Update post score
    updated_post = get_post_by_id(post_id)
    
    return {"success": True, "action": result["action"], "score": updated_post["score"]}


@app.post("/posts/{post_id}/downvote")
async def downvote_post(post_id: int, request: Request):
    """Downvote a post"""
    user_id = request.client.host  # Use IP as user identifier for demo
    
    post = get_post_by_id(post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Příspěvek nebyl nalezen")
    
    result = create_or_update_vote(
        user_id=user_id,
        post_id=post_id,
        direction=-1
    )
    
    # Update post score
    updated_post = get_post_by_id(post_id)
    
    return {"success": True, "action": result["action"], "score": updated_post["score"]}


@app.post("/comments/{comment_id}/upvote")
async def upvote_comment(comment_id: int, request: Request):
    """Upvote a comment"""
    user_id = request.client.host  # Use IP as user identifier for demo
    
    comment = get_comment_by_id(comment_id)
    if not comment:
        raise HTTPException(status_code=404, detail="Komentář nebyl nalezen")
    
    result = create_or_update_vote(
        user_id=user_id,
        comment_id=comment_id,
        direction=1
    )
    
    # Update comment score
    updated_comment = get_comment_by_id(comment_id)
    
    return {"success": True, "action": result["action"], "score": updated_comment["score"]}


@app.post("/comments/{comment_id}/downvote")
async def downvote_comment(comment_id: int, request: Request):
    """Downvote a comment"""
    user_id = request.client.host  # Use IP as user identifier for demo
    
    comment = get_comment_by_id(comment_id)
    if not comment:
        raise HTTPException(status_code=404, detail="Komentář nebyl nalezen")
    
    result = create_or_update_vote(
        user_id=user_id,
        comment_id=comment_id,
        direction=-1
    )
    
    # Update comment score
    updated_comment = get_comment_by_id(comment_id)
    
    return {"success": True, "action": result["action"], "score": updated_comment["score"]}


@app.get("/search", response_class=HTMLResponse)
async def search_page(request: Request):
    """Search page"""
    query = request.query_params.get("q", "")
    search_type = request.query_params.get("type", "all")  # all, posts, comments
    
    results = {"posts": [], "comments": []}
    
    if query:
        if search_type == "all":
            results = search_all(query)
        elif search_type == "posts":
            results["posts"] = search_posts(query)
        elif search_type == "comments":
            results["comments"] = search_comments(query)
    
    return templates.TemplateResponse("search.html", {
        "request": request,
        "query": query,
        "search_type": search_type,
        **results
    })


@app.get("/api/posts", response_model=List[Post])
async def api_get_posts(limit: int = 50, offset: int = 0, sort_by: str = "new"):
    """API endpoint to get posts"""
    posts = get_posts(limit=limit, offset=offset, sort_by=sort_by)
    return posts


@app.get("/api/posts/{post_id}", response_model=Post)
async def api_get_post(post_id: int):
    """API endpoint to get a single post"""
    post = get_post_by_id(post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Příspěvek nebyl nalezen")
    return post


@app.get("/api/posts/{post_id}/comments", response_model=List[Comment])
async def api_get_comments(post_id: int):
    """API endpoint to get comments for a post"""
    post = get_post_by_id(post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Příspěvek nebyl nalezen")
    
    comments = get_comments_by_post(post_id)
    return comments


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
