# Seed2.0

> Generative Agent Orchestration Framework — Windows-Native, LLM-Agnostic

A **generative seed** for orchestrating LLM agents as a team, with HTTP queue, web HUD, and TODO board. Inspired by [mypeople](https://github.com/delattre1/plow-seedlab-mypeople), evolved for Windows and any LLM.

## What is Seed2.0?

Seed2.0 is a **generative specification** — when an LLM reads `seed2.0.md`, it can generate the entire orchestration system. The included implementation is a **reference** that works out of the box.

### Key Features

- **Windows-Native** — Python + PowerShell, no WSL2/Docker/Linux required
- **LLM-Agnostic** — OpenAI, Claude, Gemini, Ollama, or any HTTP-compatible LLM
- **Generative** — The seed spec can be read by any LLM to generate the system
- **Battle-Tested Contracts** — Hard-won protocols from the original mypeople project

## Quick Start

### Prerequisites

- Python 3.10+

### Install

```bash
# Clone or download
git clone https://github.com/your-username/seed2.0.git
cd seed2.0

# Run installer
python seed2.0-installer.py

# Or silent install (for experts)
python seed2.0-installer.py --silent --backend openai --api-key YOUR_KEY
```

### Manual Start

```bash
# Start queue server
python bin/queue-server.py

# Open in browser
# Dashboard: http://localhost:9900/dashboard
# TODO Board: http://localhost:9900/
```

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    SEED2.0 SYSTEM                       │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐ │
│  │  TODO Board  │    │  HUD Panel  │    │   Terminal   │ │
│  │   :9933      │    │   :9900     │    │    :7681     │ │
│  └──────┬──────┘    └──────┬──────┘    └──────┬──────┘ │
│         │                  │                  │         │
│         └──────────────────┼──────────────────┘         │
│                            │                            │
│                    ┌───────┴───────┐                    │
│                    │  Queue Server │                    │
│                    │    :9900      │                    │
│                    └───────┬───────┘                    │
│                            │                            │
│         ┌──────────────────┼──────────────────┐         │
│         │                  │                  │         │
│  ┌──────┴──────┐    ┌──────┴──────┐    ┌──────┴──────┐ │
│  │   Boss      │    │  Worker 1   │    │  Worker N   │ │
│  │  (main)     │    │  (eng-1)    │    │  (eng-N)    │ │
│  └─────────────┘    └─────────────┘    └─────────────┘ │
│                                                         │
│                    ┌─────────────┐                      │
│                    │ LLM Backend │                      │
│                    │ (any LLM)   │                      │
│                    └─────────────┘                      │
└─────────────────────────────────────────────────────────┘
```

## Configuration

### LLM Backend

Create `~/.config/seed2.0/llm.yaml`:

```yaml
default_backend: openai

backends:
  openai:
    api_url: "https://api.openai.com/v1/chat/completions"
    api_key: "${OPENAI_API_KEY}"
    model: "gpt-4-turbo"
    
  claude:
    api_url: "https://api.anthropic.com/v1/messages"
    api_key: "${ANTHROPIC_API_KEY}"
    model: "claude-sonnet-4-20250514"
    
  ollama:
    api_url: "http://localhost:11434/api/generate"
    model: "llama3"
```

### Environment Variables

```bash
# Windows
set SEED2_QUEUE_SECRET=your-secret-here
set OPENAI_API_KEY=sk-...

# Or Linux/Mac
export SEED2_QUEUE_SECRET=your-secret-here
export OPENAI_API_KEY=sk-...
```

## The Seed (Generative Spec)

The core of Seed2.0 is `seed2.0.md` — a 2322+ line specification that any LLM can read and generate the system from. This includes:

- **Contracts** — Battle-hardened protocols from production use
- **Verification Gates** — 49 acceptance criteria
- **UI Tokens** — Design system for dark product UI
- **Communication Protocols** — HTTP API, WebSocket, heartbeats
- **Supervisor Patterns** — Self-healing, auto-respawn

### Reading the Seed

Any LLM can read `seed2.0.md` and:

1. Generate a new installation
2. Create custom adapters
3. Build alternative UIs
4. Extend the protocol

## API Reference

### Queue Server (`:9900`)

| Endpoint | Method | Auth | Description |
|----------|--------|------|-------------|
| `/health` | GET | No | Health check |
| `/dashboard` | GET | No | HUD panel |
| `/` | GET | No | TODO board |
| `/agents` | GET | Yes | List agents |
| `/agents/register` | POST | Yes | Register agent |
| `/heartbeat` | POST | Yes | Agent heartbeat |
| `/task/submit` | POST | Yes | Submit task |
| `/task/poll` | GET | Yes | Poll tasks |
| `/task/result` | POST | Yes | Task result |

### Headers

```
Cookie: mp_session=<token>
```

## Development

### Project Structure

```
seed2.0/
├── README.md              # This file
├── seed2.0.md             # Generative specification
├── seed2.0-installer.py   # Reference installer
├── bin/
│   ├── queue-server.py    # HTTP queue server
│   └── llm/
│       └── adapters.py    # LLM backend adapters
└── examples/              # Generated examples (future)
```

### Running Tests

```bash
# Compile check
python -m py_compile seed2.0-installer.py
python -m py_compile bin/queue-server.py
python -m py_compile bin/llm/adapters.py

# Functional tests
python test_suite.py
```

## Roadmap

- [ ] WebSocket terminal server
- [ ] Supervisor daemon
- [ ] Agent process management
- [ ] Multi-node support
- [ ] Plugin system
- [ ] Dashboard animations
- [ ] Mobile-responsive UI

## Credits

Built on the shoulders of [mypeople](https://github.com/delattre1/plow-seedlab-mypeople) — the original generative seed for agent orchestration.

## License

MIT — Use freely, build amazing things.

---

**Seed2.0** — *Any LLM. Any OS. One Seed.*
