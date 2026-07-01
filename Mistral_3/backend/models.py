"""
Data models for Reblet application
"""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel


class UserBase(BaseModel):
    """Base user model - username only, no authentication needed"""
    username: str


class PostBase(BaseModel):
    """Base post model"""
    title: str
    content: str
    author: str


class PostCreate(PostBase):
    """Post creation model"""
    pass


class Post(PostBase):
    """Full post model with metadata"""
    id: int
    created_at: datetime
    score: int = 0
    comment_count: int = 0

    class Config:
        from_attributes = True


class CommentBase(BaseModel):
    """Base comment model"""
    content: str
    author: str


class CommentCreate(CommentBase):
    """Comment creation model"""
    pass


class Comment(CommentBase):
    """Full comment model with metadata"""
    id: int
    post_id: int
    created_at: datetime
    score: int = 0

    class Config:
        from_attributes = True


class VoteBase(BaseModel):
    """Base vote model"""
    direction: int  # 1 for upvote, -1 for downvote


class VoteCreate(VoteBase):
    """Vote creation model"""
    pass


class Vote(VoteBase):
    """Full vote model"""
    id: int
    user_id: str  # Using username as identifier
    post_id: Optional[int] = None
    comment_id: Optional[int] = None
    created_at: datetime

    class Config:
        from_attributes = True


class PostWithComments(Post):
    """Post model with nested comments"""
    comments: List[Comment] = []

    class Config:
        from_attributes = True
