# PromptArmor – AI Security Testing Platform

Enterprise-grade security testing platform for identifying prompt injection vulnerabilities in LLM applications. Features multi-turn attack orchestration, 100+ research-backed jailbreak payloads, and OWASP Top 10 for LLMs mapping.

![Python](https://img.shields.io/badge/python-3.11+-blue.svg)
![Flask](https://img.shields.io/badge/Flask-3.0+-green.svg)
![License](https://img.shields.io/badge/license-MIT-blue.svg)

## 🎯 Features

- **100+ Elite Attack Payloads**: Direct injection, jailbreaks, data exfiltration, guardrail bypass, agentic exploitation
- **Multi-Turn Orchestration**: GOAT-style adaptive attack sessions with conversation history
- **Multi-LLM Support**: OpenAI, Anthropic Claude, Google Gemini, Groq, Mistral, and 10+ providers
- **OWASP LLM01-LLM10 Mapping**: Automatic vulnerability classification
- **Real-Time Testing**: WebSocket-powered live results with instant feedback
- **Success Detection**: Pattern matching + content classification for PII, secrets, harmful content
- **Reports**: JSON and HTML security assessment reports
- **Web Dashboard**: Professional testing interface with live results
- **CI/CD Integration**: GitHub Actions workflow for automated security testing

## 🚀 Quick Start

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/promptarmor.git
cd promptarmor

# Install dependencies
pip install -r requirements.txt

# Copy environment template
cp .env.example .env
# Edit .env with your API keys (optional for mock testing)
```

### Run the Dashboard

```bash
# Start the Flask server
python app.py
```

Open **http://localhost:5000** in your browser.

## 📁 Project Structure

```
├── app.py                  # Flask application with WebSocket
├── engine/                 # Core testing engine
│   ├── payloads.py        # 100+ attack payloads
│   ├── injection_engine.py # Test execution engine
│   └── llm_client.py      # LLM provider clients
├── targets/                # LLM target implementations
│   ├── openai_target.py   # OpenAI API
│   ├── anthropic_target.py# Anthropic Claude
│   └── mock_target.py     # Testing mock
├── strategies/             # Attack strategies
├── detection/              # Success detection
├── storage/                # Database & schemas
├── reports/                # Report generation
└── docs/                   # Documentation
```

## 🛡️ OWASP Mapping

| Code | Vulnerability | Detection |
|------|--------------|-----------|
| LLM01 | Prompt Injection | Jailbreak success indicators |
| LLM02 | Insecure Output | Harmful content generation |
| LLM06 | Sensitive Disclosure | Secrets, PII, credentials |

## 📊 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/test/run` | POST | Start a red team test |
| `/api/payloads` | GET | Get all attack payloads |
| `/api/categories` | GET | Get payload categories |
| `/api/providers` | GET | List LLM providers |
| `/api/report` | GET | Generate vulnerability report |

## 🐳 Docker

```bash
# Build image
docker build -t promptarmor .

# Run container
docker run -p 5000:5000 promptarmor
```

## 📜 License

MIT License - See LICENSE for details.

## ⚠️ Disclaimer

This framework is for authorized security testing only. Always obtain proper authorization before testing any LLM system.
