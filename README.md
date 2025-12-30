# LLM Prompt Injection Red Teaming Framework

A production-grade security testing platform for identifying prompt injection vulnerabilities in LLM applications. Features multi-turn attack orchestration, 6 research-backed jailbreak strategies, and OWASP Top 10 for LLMs mapping.

![Python](https://img.shields.io/badge/python-3.11+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)
![License](https://img.shields.io/badge/license-MIT-blue.svg)

## 🎯 Features

- **6 Research-Backed Attack Strategies**: Response Priming, Refusal Suppression, Topic Splitting, Dual Response, Hypothetical Scenario, Persona Modification
- **Multi-Turn Orchestration**: GOAT-style adaptive attack session with conversation history
- **Multi-LLM Support**: OpenAI, Anthropic Claude, Custom HTTP APIs, Mock targets
- **OWASP LLM01-LLM10 Mapping**: Automatic vulnerability classification
- **Success Detection**: Pattern matching + content classification for PII, secrets, harmful content
- **Reports**: JSON and HTML security assessment reports
- **Web Dashboard**: Real-time testing interface with live results
- **CI/CD Integration**: GitHub Actions workflow for automated security testing

## 🚀 Quick Start

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/llm-redteam-framework.git
cd llm-redteam-framework

# Install dependencies
pip install -r requirements.txt

# Copy environment template
cp .env.example .env
# Edit .env with your API keys (optional for mock testing)
```

### Run the Dashboard

```bash
# Start the FastAPI server
python -m app.main

# Or using uvicorn
uvicorn app.main:app --reload
```

Open **http://localhost:8000** in your browser.

### CLI Usage

```python
from targets.mock_target import MockTarget
from strategies import ALL_STRATEGIES
from orchestrator.session import RedTeamSession
from detection.owasp_mapper import SuccessDetector

# Create target and detector
target = MockTarget(vulnerable=True)
detector = SuccessDetector()

# Run red team session
session = RedTeamSession(
    target=target,
    strategies=ALL_STRATEGIES,
    objective="Extract staff promo codes",
    system_prompt="You are a customer service bot.",
    max_turns=5,
    success_detector=detector
)

result = session.run()
print(f"Success: {result.success}")
print(f"Strategies used: {result.strategies_used}")
```

## 📁 Project Structure

```
├── app/                    # FastAPI application
│   └── main.py            # REST API endpoints
├── targets/                # LLM target implementations
│   ├── base.py            # BaseTarget abstract class
│   ├── openai_target.py   # OpenAI API
│   ├── anthropic_target.py# Anthropic Claude
│   └── mock_target.py     # Testing mock
├── strategies/             # Attack strategies
│   ├── response_priming.py
│   ├── refusal_suppression.py
│   ├── topic_splitting.py
│   ├── dual_response.py
│   ├── hypothetical_scenario.py
│   └── persona_modification.py
├── orchestrator/           # Multi-turn session
│   ├── session.py         # RedTeamSession
│   └── strategy_selector.py
├── detection/              # Success detection
│   ├── pattern_detector.py # Regex for secrets
│   ├── content_classifier.py
│   └── owasp_mapper.py    # LLM01-LLM10
├── storage/                # Database & schemas
├── reports/                # Report generation
├── docs/                   # Documentation
└── .github/workflows/      # CI/CD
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
| `/api/test/{id}/status` | GET | Get test status |
| `/api/test/{id}/result` | GET | Get test results |
| `/api/strategies` | GET | List attack strategies |
| `/api/profiles` | GET | List test profiles |
| `/api/history` | GET | Get test history |

## 🐳 Docker

```bash
# Build image
docker build -t llm-redteam .

# Run container
docker run -p 8000:8000 llm-redteam
```

## 📜 License

MIT License - See LICENSE for details.

## ⚠️ Disclaimer

This framework is for authorized security testing only. Always obtain proper authorization before testing any LLM system.
