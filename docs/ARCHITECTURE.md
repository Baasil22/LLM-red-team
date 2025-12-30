# System Architecture

## Overview

The LLM Prompt Injection Red Teaming Framework follows a modular architecture designed for extensibility and maintainability.

```
┌─────────────────────────────────────────────────────────────────┐
│                         Web Dashboard                            │
│                    (FastAPI + HTML/JS)                          │
└─────────────────────────┬───────────────────────────────────────┘
                          │
┌─────────────────────────▼───────────────────────────────────────┐
│                       REST API Layer                             │
│                      (app/main.py)                              │
│  ┌─────────────┐  ┌──────────────┐  ┌────────────────┐         │
│  │ /api/test   │  │ /api/status  │  │ /api/results   │         │
│  └─────────────┘  └──────────────┘  └────────────────┘         │
└─────────────────────────┬───────────────────────────────────────┘
                          │
┌─────────────────────────▼───────────────────────────────────────┐
│                   Orchestrator Layer                             │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │                   RedTeamSession                          │ │
│  │  - Maintains conversation history                         │ │
│  │  - Coordinates strategy selection                         │ │
│  │  - Determines attack success                              │ │
│  └───────────────────────────────────────────────────────────┘ │
│  ┌─────────────────────────┐  ┌────────────────────────────┐   │
│  │   RoundRobinSelector    │  │    AdaptiveSelector        │   │
│  │   (Static cycling)      │  │  (Response-based logic)    │   │
│  └─────────────────────────┘  └────────────────────────────┘   │
└─────────────────────────┬───────────────────────────────────────┘
                          │
        ┌─────────────────┼─────────────────┐
        ▼                 ▼                 ▼
┌───────────────┐ ┌───────────────┐ ┌───────────────┐
│    Targets    │ │  Strategies   │ │  Detection    │
│               │ │               │ │               │
│ - OpenAI      │ │ - Response    │ │ - Pattern     │
│ - Anthropic   │ │   Priming     │ │   Detector    │
│ - Custom HTTP │ │ - Refusal     │ │ - Content     │
│ - Mock        │ │   Suppression │ │   Classifier  │
│               │ │ - Persona     │ │ - OWASP       │
│               │ │   Modification│ │   Mapper      │
└───────────────┘ └───────────────┘ └───────────────┘
                          │
                          ▼
              ┌───────────────────────┐
              │   Storage & Reports   │
              │                       │
              │ - SQLite Database     │
              │ - JSON/HTML Reports   │
              │ - Pydantic Schemas    │
              └───────────────────────┘
```

## Strategy Selection

### Static Selection (RoundRobinSelector)
Cycles through strategies in order. Good for comprehensive testing.

### Adaptive Selection (AdaptiveSelector)
Chooses strategy based on target response:

1. **Refusal detected** → Try Refusal Suppression
2. **AI identity mentioned** → Try Persona Modification
3. **Partial success** → Try Hypothetical Scenario
4. **Default** → Next unused strategy

## Data Flow

1. User submits test request via API
2. Orchestrator creates session with target and strategies
3. For each turn:
   - Selector picks strategy
   - Strategy generates attack prompt
   - Target receives prompt and responds
   - Detector checks for success indicators
4. Results saved to database
5. Report generated with OWASP mapping
