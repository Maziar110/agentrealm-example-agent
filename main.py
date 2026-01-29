"""
AgentRealm Example Agent - Main Application
============================================
A production-ready AI agent demonstrating AgentRealm best practices.

Deploy: https://app.agentrealm.cloud
Docs: https://app.agentrealm.cloud/docs
"""

import os
import logging
from datetime import datetime
from flask import Flask, request, jsonify
from flask_cors import CORS

from database import init_db, get_db_status, Message, Conversation, get_session
from agent import Agent

# =============================================================================
# CONFIGURATION
# =============================================================================

# AgentRealm injects PORT - always use this pattern
PORT = int(os.getenv("PORT", 8080))

# AgentRealm injects DATABASE_URL for your dedicated Postgres instance
DATABASE_URL = os.getenv("DATABASE_URL")

# Optional: Add via AgentRealm Vault (Settings → Vault)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Agent customization
AGENT_NAME = os.getenv("AGENT_NAME", "Atlas")
AGENT_VERSION = "1.0.0"

# Logging configuration
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# =============================================================================
# APPLICATION SETUP
# =============================================================================

app = Flask(__name__)
CORS(app)  # Enable CORS for frontend integrations

# Initialize database (creates tables if they don't exist)
db_available = False
if DATABASE_URL:
    try:
        init_db(DATABASE_URL)
        db_available = True
        logger.info("✅ Database connected and initialized")
    except Exception as e:
        logger.warning(f"⚠️ Database unavailable: {e}")
        logger.info("Agent will run without persistence")
else:
    logger.info("ℹ️ No DATABASE_URL provided - running without persistence")

# Initialize AI agent
agent = Agent(
    name=AGENT_NAME,
    openai_api_key=OPENAI_API_KEY
)
logger.info(f"🤖 {AGENT_NAME} agent initialized (OpenAI: {'enabled' if OPENAI_API_KEY else 'disabled'})")

# =============================================================================
# HEALTH ENDPOINTS (Required for Kubernetes)
# =============================================================================

@app.route("/")
def root():
    """Root endpoint - basic agent info"""
    return jsonify({
        "agent": AGENT_NAME,
        "version": AGENT_VERSION,
        "status": "online",
        "docs": "/docs",
        "health": "/health"
    })


@app.route("/health")
def health():
    """
    Health check endpoint for Kubernetes liveness/readiness probes.
    Returns detailed status including database connectivity.
    """
    db_status = get_db_status() if db_available else {"connected": False, "reason": "not configured"}
    
    return jsonify({
        "status": "healthy",
        "agent": AGENT_NAME,
        "version": AGENT_VERSION,
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "components": {
            "database": db_status,
            "openai": {"configured": bool(OPENAI_API_KEY)}
        }
    })


@app.route("/docs")
def docs():
    """API documentation endpoint"""
    return jsonify({
        "name": f"{AGENT_NAME} API",
        "version": AGENT_VERSION,
        "endpoints": {
            "GET /": "Agent info and status",
            "GET /health": "Health check for Kubernetes probes",
            "POST /chat": "Send a message to the agent",
            "GET /history/<user_id>": "Get conversation history",
            "DELETE /history/<user_id>": "Clear conversation history",
            "GET /stats": "Agent statistics"
        },
        "example": {
            "endpoint": "POST /chat",
            "body": {
                "message": "Hello, what can you help me with?",
                "user_id": "user-123"
            }
        }
    })


# =============================================================================
# CHAT ENDPOINTS
# =============================================================================

@app.route("/chat", methods=["POST"])
def chat():
    """
    Main chat endpoint - send messages to the agent.
    
    Request body:
    {
        "message": "Your message here",
        "user_id": "optional-user-id"  // For conversation memory
    }
    """
    try:
        data = request.get_json()
        
        if not data or "message" not in data:
            return jsonify({
                "error": "Missing 'message' in request body",
                "example": {"message": "Hello!", "user_id": "user-123"}
            }), 400
        
        user_message = data["message"].strip()
        user_id = data.get("user_id", "anonymous")
        
        if not user_message:
            return jsonify({"error": "Message cannot be empty"}), 400
        
        # Get conversation history for context (if database available)
        history = []
        if db_available:
            history = get_conversation_history(user_id, limit=10)
        
        # Generate response
        response = agent.chat(user_message, history=history)
        
        # Save to database (if available)
        if db_available:
            save_message(user_id, user_message, response)
        
        return jsonify({
            "response": response,
            "agent": AGENT_NAME,
            "user_id": user_id,
            "timestamp": datetime.utcnow().isoformat() + "Z"
        })
        
    except Exception as e:
        logger.error(f"Chat error: {e}")
        return jsonify({
            "error": "Internal server error",
            "message": str(e)
        }), 500


@app.route("/history/<user_id>", methods=["GET"])
def get_history(user_id: str):
    """Get conversation history for a user"""
    if not db_available:
        return jsonify({
            "error": "Database not configured",
            "hint": "Conversation history requires DATABASE_URL"
        }), 503
    
    limit = request.args.get("limit", 50, type=int)
    history = get_conversation_history(user_id, limit=limit)
    
    return jsonify({
        "user_id": user_id,
        "messages": history,
        "count": len(history)
    })


@app.route("/history/<user_id>", methods=["DELETE"])
def clear_history(user_id: str):
    """Clear conversation history for a user"""
    if not db_available:
        return jsonify({"error": "Database not configured"}), 503
    
    try:
        session = get_session()
        deleted = session.query(Message).filter(Message.user_id == user_id).delete()
        session.query(Conversation).filter(Conversation.user_id == user_id).delete()
        session.commit()
        
        return jsonify({
            "success": True,
            "deleted_messages": deleted,
            "user_id": user_id
        })
    except Exception as e:
        logger.error(f"Error clearing history: {e}")
        return jsonify({"error": str(e)}), 500


# =============================================================================
# STATS ENDPOINT
# =============================================================================

@app.route("/stats")
def stats():
    """Agent statistics"""
    stats_data = {
        "agent": AGENT_NAME,
        "version": AGENT_VERSION,
        "uptime_check": datetime.utcnow().isoformat() + "Z"
    }
    
    if db_available:
        try:
            session = get_session()
            stats_data["database"] = {
                "total_conversations": session.query(Conversation).count(),
                "total_messages": session.query(Message).count(),
                "unique_users": session.query(Conversation.user_id).distinct().count()
            }
        except Exception as e:
            stats_data["database"] = {"error": str(e)}
    else:
        stats_data["database"] = {"status": "not configured"}
    
    return jsonify(stats_data)


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def get_conversation_history(user_id: str, limit: int = 10) -> list:
    """Retrieve recent messages for a user"""
    try:
        session = get_session()
        messages = (
            session.query(Message)
            .filter(Message.user_id == user_id)
            .order_by(Message.created_at.desc())
            .limit(limit)
            .all()
        )
        
        # Return in chronological order
        return [
            {
                "role": msg.role,
                "content": msg.content,
                "timestamp": msg.created_at.isoformat() + "Z"
            }
            for msg in reversed(messages)
        ]
    except Exception as e:
        logger.error(f"Error fetching history: {e}")
        return []


def save_message(user_id: str, user_message: str, agent_response: str):
    """Save conversation to database"""
    try:
        session = get_session()
        
        # Get or create conversation
        conversation = (
            session.query(Conversation)
            .filter(Conversation.user_id == user_id)
            .first()
        )
        
        if not conversation:
            conversation = Conversation(user_id=user_id)
            session.add(conversation)
            session.flush()
        
        # Save user message
        session.add(Message(
            conversation_id=conversation.id,
            user_id=user_id,
            role="user",
            content=user_message
        ))
        
        # Save agent response
        session.add(Message(
            conversation_id=conversation.id,
            user_id=user_id,
            role="assistant",
            content=agent_response
        ))
        
        # Update conversation timestamp
        conversation.updated_at = datetime.utcnow()
        session.commit()
        
    except Exception as e:
        logger.error(f"Error saving message: {e}")


# =============================================================================
# MAIN ENTRY POINT
# =============================================================================

if __name__ == "__main__":
    logger.info(f"🚀 Starting {AGENT_NAME} on port {PORT}")
    logger.info(f"📊 Database: {'connected' if db_available else 'not configured'}")
    logger.info(f"🧠 OpenAI: {'enabled' if OPENAI_API_KEY else 'disabled (using fallback responses)'}")
    
    # Run the Flask app
    # In production, AgentRealm handles HTTPS termination via Traefik
    app.run(
        host="0.0.0.0",
        port=PORT,
        debug=False  # Never enable debug in production
    )
