"""
AgentRealm Example Agent - Database Layer
==========================================
SQLAlchemy models and database initialization.
Demonstrates proper use of AgentRealm's per-agent PostgreSQL database.
"""

import logging
from datetime import datetime
from typing import Optional
from contextlib import contextmanager

from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship

logger = logging.getLogger(__name__)

# SQLAlchemy setup
Base = declarative_base()
engine = None
SessionLocal = None


# =============================================================================
# MODELS
# =============================================================================

class Conversation(Base):
    """
    Represents a conversation thread with a user.
    Each user can have multiple conversation sessions.
    """
    __tablename__ = "conversations"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(255), nullable=False, index=True)
    title = Column(String(500), nullable=True)  # Optional conversation title
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationship to messages
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Conversation(id={self.id}, user_id='{self.user_id}')>"


class Message(Base):
    """
    Individual message in a conversation.
    Stores both user messages and agent responses.
    """
    __tablename__ = "messages"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False)
    user_id = Column(String(255), nullable=False, index=True)  # Denormalized for easier queries
    role = Column(String(50), nullable=False)  # "user" or "assistant"
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationship back to conversation
    conversation = relationship("Conversation", back_populates="messages")
    
    def __repr__(self):
        return f"<Message(id={self.id}, role='{self.role}', user_id='{self.user_id}')>"


class AgentState(Base):
    """
    Optional: Store agent state/memory that persists across restarts.
    Useful for storing learned preferences, cached data, etc.
    """
    __tablename__ = "agent_state"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    key = Column(String(255), unique=True, nullable=False, index=True)
    value = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f"<AgentState(key='{self.key}')>"


# =============================================================================
# DATABASE INITIALIZATION
# =============================================================================

def init_db(database_url: str) -> None:
    """
    Initialize the database connection and create tables.
    
    Best Practice: Call this once at startup. AgentRealm provides
    the DATABASE_URL automatically - you don't need to configure it.
    
    Args:
        database_url: PostgreSQL connection string from DATABASE_URL env var
    """
    global engine, SessionLocal
    
    # Create engine with connection pooling
    engine = create_engine(
        database_url,
        pool_size=5,           # Number of connections to keep open
        max_overflow=10,       # Extra connections when pool is full
        pool_timeout=30,       # Seconds to wait for available connection
        pool_recycle=1800,     # Recycle connections after 30 minutes
        echo=False             # Set to True for SQL debugging
    )
    
    # Create session factory
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    # Create all tables (if they don't exist)
    # This is safe to call multiple times - it won't drop existing data
    Base.metadata.create_all(bind=engine)
    
    logger.info("✅ Database initialized successfully")


def get_session():
    """
    Get a database session.
    
    Usage:
        session = get_session()
        try:
            # your database operations
            session.commit()
        except:
            session.rollback()
            raise
        finally:
            session.close()
    """
    if SessionLocal is None:
        raise RuntimeError("Database not initialized. Call init_db() first.")
    return SessionLocal()


@contextmanager
def get_session_context():
    """
    Context manager for database sessions.
    Automatically handles commit/rollback/close.
    
    Usage:
        with get_session_context() as session:
            session.query(Message).all()
    """
    session = get_session()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def get_db_status() -> dict:
    """
    Check database connectivity and return status.
    Used by health check endpoint.
    """
    if engine is None:
        return {"connected": False, "reason": "not initialized"}
    
    try:
        # Quick connectivity test
        with engine.connect() as conn:
            conn.execute("SELECT 1")
        
        return {
            "connected": True,
            "pool_size": engine.pool.size(),
            "checked_out": engine.pool.checkedout()
        }
    except Exception as e:
        return {
            "connected": False,
            "reason": str(e)
        }


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def get_or_create_conversation(user_id: str, session=None) -> Conversation:
    """Get existing conversation or create a new one for a user."""
    close_session = False
    if session is None:
        session = get_session()
        close_session = True
    
    try:
        conversation = (
            session.query(Conversation)
            .filter(Conversation.user_id == user_id)
            .first()
        )
        
        if not conversation:
            conversation = Conversation(user_id=user_id)
            session.add(conversation)
            session.flush()
        
        return conversation
    finally:
        if close_session:
            session.close()


def save_agent_state(key: str, value: str) -> None:
    """Save a key-value pair to persistent agent state."""
    with get_session_context() as session:
        state = session.query(AgentState).filter(AgentState.key == key).first()
        
        if state:
            state.value = value
            state.updated_at = datetime.utcnow()
        else:
            state = AgentState(key=key, value=value)
            session.add(state)


def get_agent_state(key: str) -> Optional[str]:
    """Retrieve a value from persistent agent state."""
    with get_session_context() as session:
        state = session.query(AgentState).filter(AgentState.key == key).first()
        return state.value if state else None
