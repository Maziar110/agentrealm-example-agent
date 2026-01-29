# 🤖 AgentRealm Example Agent

A production-ready AI agent template demonstrating best practices for deploying on [AgentRealm](https://agentrealm.cloud).

## Features

- ✅ **Health Checks** - Kubernetes-ready liveness/readiness endpoints
- ✅ **Database Integration** - PostgreSQL with automatic migrations
- ✅ **Memory System** - Conversation history persistence
- ✅ **Secret Management** - Secure API key handling via environment variables
- ✅ **OpenAI Integration** - GPT-4 powered responses (optional, works without)
- ✅ **RESTful API** - Clean, documented endpoints
- ✅ **Structured Logging** - JSON logs for observability

## Quick Start

### Deploy to AgentRealm

1. Fork this repository to your GitHub account
2. Go to [app.agentrealm.cloud](https://app.agentrealm.cloud)
3. Click "Deploy New Agent"
4. Paste your forked repo URL
5. Done! Your agent is live in ~2 minutes

### Local Development

```bash
# Clone the repo
git clone https://github.com/YOUR_USERNAME/agentrealm-example-agent.git
cd agentrealm-example-agent

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set environment variables
export PORT=8080
export DATABASE_URL="postgresql://user:pass@localhost:5432/agent_db"
export OPENAI_API_KEY="sk-..."  # Optional

# Run locally
python main.py
```

## API Endpoints

### Health Check
```bash
GET /
GET /health
```
Returns agent status and version.

### Chat
```bash
POST /chat
Content-Type: application/json

{
  "message": "Hello, what can you do?",
  "user_id": "user-123"  # Optional, for conversation memory
}
```

### Conversation History
```bash
GET /history/{user_id}
```
Returns conversation history for a user.

### Clear History
```bash
DELETE /history/{user_id}
```
Clears conversation history for a user.

### Stats
```bash
GET /stats
```
Returns agent statistics (total conversations, messages, etc.)

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `PORT` | Yes | Port to listen on (injected by AgentRealm, default: 8080) |
| `DATABASE_URL` | Yes | PostgreSQL connection string (injected by AgentRealm) |
| `OPENAI_API_KEY` | No | OpenAI API key for GPT responses (add via Vault) |
| `AGENT_NAME` | No | Custom agent name (default: "Atlas") |
| `LOG_LEVEL` | No | Logging level: DEBUG, INFO, WARNING, ERROR |

## Adding Secrets via AgentRealm Vault

1. Go to your AgentRealm dashboard
2. Navigate to Settings → Vault
3. Add your `OPENAI_API_KEY` secret
4. Restart your agent - secrets are automatically injected

## Project Structure

```
├── main.py              # Application entry point
├── agent.py             # AI agent logic
├── database.py          # Database models and migrations
├── requirements.txt     # Python dependencies
├── Dockerfile           # Container configuration
└── README.md            # This file
```

## Best Practices Demonstrated

### 1. Port Configuration
```python
port = int(os.getenv("PORT", 8080))
app.run(host="0.0.0.0", port=port)
```
Always read the `PORT` environment variable - AgentRealm injects this automatically.

### 2. Database Connections
```python
DATABASE_URL = os.getenv("DATABASE_URL")
if DATABASE_URL:
    engine = create_engine(DATABASE_URL)
```
AgentRealm provides a dedicated PostgreSQL database per agent.

### 3. Graceful Degradation
The agent works with or without an OpenAI API key - it falls back to helpful static responses.

### 4. Health Endpoints
```python
@app.route("/health")
def health():
    return {"status": "healthy", "database": check_db()}
```
Always include health checks for Kubernetes probes.

### 5. Structured Logging
```python
logging.basicConfig(format='%(asctime)s - %(levelname)s - %(message)s')
```
Use structured logs for better observability in production.

## License

MIT License - feel free to use this as a starting point for your own agents!

## Links

- [AgentRealm Documentation](https://app.agentrealm.cloud/docs)
- [Deploy Your First Agent](https://app.agentrealm.cloud/new)
- [Vault Secret Management](https://app.agentrealm.cloud/settings/vault)
