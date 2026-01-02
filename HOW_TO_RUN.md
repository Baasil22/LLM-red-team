# How to Run PromptArmor

## Quick Start

### Prerequisites
- Python 3.11+
- pip (Python package manager)

### Installation

```bash
# Install dependencies
pip install -r requirements.txt

# (Optional) Configure environment variables
cp .env.example .env
```

### Running the Application

```bash
python app.py
```

This will display:
```
============================================================
🛡️  PromptArmor – AI Security Testing Platform
============================================================
Dashboard: http://localhost:5000
WebSocket: Enabled
Edition:   Enterprise
============================================================
```

**Open http://localhost:5000** in your browser.

---

## Alternative Methods

| Method | Command | URL |
|--------|---------|-----|
| **Flask (Default)** | `python app.py` | http://localhost:5000 |
| **Docker** | `docker run -p 5000:5000 promptarmor` | http://localhost:5000 |
