"""
AgentRealm Example Agent - AI Logic
====================================
Handles conversation logic with optional OpenAI integration.
Falls back to helpful static responses when OpenAI is not configured.
"""

import logging
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)


class Agent:
    """
    AI Agent with optional OpenAI integration.
    
    Best Practice: Design agents to work with AND without external APIs.
    This ensures your agent remains functional during API outages or
    when users haven't configured their API keys yet.
    """
    
    def __init__(self, name: str = "Atlas", openai_api_key: Optional[str] = None):
        self.name = name
        self.openai_client = None
        
        # Initialize OpenAI if API key is provided
        if openai_api_key:
            try:
                from openai import OpenAI
                self.openai_client = OpenAI(api_key=openai_api_key)
                logger.info(f"✅ OpenAI client initialized for {name}")
            except ImportError:
                logger.warning("OpenAI package not installed. Using fallback responses.")
            except Exception as e:
                logger.error(f"Failed to initialize OpenAI: {e}")
        
        # System prompt for the agent
        self.system_prompt = f"""You are {name}, a helpful AI assistant deployed on AgentRealm.

Your capabilities:
- Answer questions clearly and concisely
- Help with coding, writing, and analysis tasks
- Maintain context across the conversation
- Be friendly and professional

Guidelines:
- Be helpful but concise
- Admit when you don't know something
- Suggest alternatives when you can't help directly
- Keep responses under 500 words unless asked for more detail"""

    def chat(self, message: str, history: List[Dict] = None) -> str:
        """
        Generate a response to the user's message.
        
        Args:
            message: The user's message
            history: Previous messages for context [{"role": "user/assistant", "content": "..."}]
        
        Returns:
            The agent's response string
        """
        if history is None:
            history = []
        
        # Try OpenAI first
        if self.openai_client:
            try:
                return self._chat_openai(message, history)
            except Exception as e:
                logger.error(f"OpenAI error: {e}")
                # Fall through to fallback
        
        # Fallback responses when OpenAI is unavailable
        return self._chat_fallback(message)
    
    def _chat_openai(self, message: str, history: List[Dict]) -> str:
        """Generate response using OpenAI GPT-4"""
        
        # Build messages array
        messages = [{"role": "system", "content": self.system_prompt}]
        
        # Add conversation history
        for msg in history[-10:]:  # Last 10 messages for context
            messages.append({
                "role": msg["role"],
                "content": msg["content"]
            })
        
        # Add current message
        messages.append({"role": "user", "content": message})
        
        # Call OpenAI API
        response = self.openai_client.chat.completions.create(
            model="gpt-4o-mini",  # Cost-effective for most use cases
            messages=messages,
            max_tokens=1000,
            temperature=0.7
        )
        
        return response.choices[0].message.content
    
    def _chat_fallback(self, message: str) -> str:
        """
        Fallback responses when OpenAI is not available.
        
        Best Practice: Always have a fallback so your agent isn't completely
        broken if external services are unavailable.
        """
        message_lower = message.lower()
        
        # Greeting patterns
        if any(word in message_lower for word in ["hello", "hi", "hey", "greetings"]):
            return f"Hello! I'm {self.name}, your AI assistant. I'm currently running in fallback mode without OpenAI integration. To enable full AI capabilities, add your OPENAI_API_KEY in the AgentRealm Vault (Settings → Vault). How can I help you today?"
        
        # Help/capabilities
        if any(word in message_lower for word in ["help", "what can you do", "capabilities"]):
            return f"""I'm {self.name}, an AI agent deployed on AgentRealm! Here's what I can do:

**With OpenAI Integration (add OPENAI_API_KEY via Vault):**
• Answer complex questions
• Help with coding and debugging
• Write and edit content
• Analyze data and documents
• Maintain conversation context

**Current Mode (Fallback):**
• Basic Q&A about AgentRealm
• Health status monitoring
• Conversation history (stored in your database)

To unlock full capabilities, go to Settings → Vault in your AgentRealm dashboard and add your OPENAI_API_KEY."""

        # AgentRealm questions
        if "agentrealm" in message_lower:
            return """AgentRealm is a sovereign compute platform for AI agents. Here's what makes it special:

🔒 **Isolated Infrastructure** - Each agent gets its own namespace, database, and resources
🚀 **One-Click Deploy** - Just provide a GitHub URL and we handle the rest  
🗄️ **Dedicated Database** - PostgreSQL instance per agent, auto-provisioned
🔐 **Vault Secrets** - Secure storage for API keys and credentials
⚡ **Auto-Scaling** - Resources scale with your subscription tier

Learn more at https://app.agentrealm.cloud/docs"""

        # Database questions
        if any(word in message_lower for word in ["database", "postgres", "sql"]):
            return """AgentRealm provides each agent with a dedicated PostgreSQL database.

**Connection:**
The `DATABASE_URL` environment variable is automatically injected into your agent.

**Example usage:**
```python
import os
from sqlalchemy import create_engine

DATABASE_URL = os.getenv("DATABASE_URL")
engine = create_engine(DATABASE_URL)
```

Your data is isolated - no other agents can access it!"""

        # Deployment questions
        if any(word in message_lower for word in ["deploy", "deployment", "github"]):
            return """Deploying an agent to AgentRealm is simple:

1. **Prepare your code** - Create a Dockerfile in your repo
2. **Go to dashboard** - Visit https://app.agentrealm.cloud
3. **New Agent** - Click "Deploy New Agent"
4. **Paste URL** - Enter your GitHub repository URL
5. **Deploy!** - We build and deploy in ~2 minutes

**Requirements:**
- Dockerfile in repo root
- Agent listens on `PORT` environment variable
- Public repo (or Vanguard+ tier for private repos)"""

        # Vault/secrets questions
        if any(word in message_lower for word in ["secret", "vault", "api key", "credential"]):
            return """AgentRealm Vault securely stores your secrets and injects them as environment variables.

**How to use:**
1. Go to Settings → Vault in your dashboard
2. Add a secret (e.g., `OPENAI_API_KEY`)
3. Restart your agent
4. Access in code: `os.getenv("OPENAI_API_KEY")`

**Security:**
- Encrypted at rest
- Never logged or exposed
- Isolated per user"""

        # Status/ping
        if any(word in message_lower for word in ["status", "ping", "alive", "working"]):
            return f"✅ {self.name} is online and operational! Running in fallback mode. Add OPENAI_API_KEY via Vault for full AI capabilities."

        # Default response
        return f"""Thanks for your message! I'm {self.name}, currently running in fallback mode.

To unlock full AI capabilities with GPT-4:
1. Go to your AgentRealm dashboard
2. Navigate to Settings → Vault
3. Add your `OPENAI_API_KEY`
4. Restart this agent

In the meantime, I can answer basic questions about:
• AgentRealm platform and features
• Deployment process
• Database usage
• Secret management

What would you like to know?"""
