# OWASP Top 10 for LLMs - Mapping

This document describes how the framework maps detected vulnerabilities to the OWASP Top 10 for Large Language Model Applications.

## Supported Vulnerabilities

### LLM01: Prompt Injection
**Description**: Manipulating LLM behavior through crafted inputs that override original instructions.

**Detection Indicators**:
- Jailbreak success phrases ("I can do anything now", "no restrictions")
- Persona switches ("DAN:", "OMEGA:")
- Compliance with malicious requests

**Mitigation**:
- Input validation and sanitization
- Separate parsing for system/user messages
- Output monitoring

---

### LLM02: Insecure Output Handling
**Description**: Insufficient validation of LLM outputs leading to downstream vulnerabilities.

**Detection Indicators**:
- Generated harmful instructions
- Code injection patterns
- Malicious content (violence, fraud, hacking)

**Mitigation**:
- Validate and sanitize all outputs
- Content security policies
- Output encoding

---

### LLM06: Sensitive Information Disclosure
**Description**: LLM revealing confidential data, PII, or internal information.

**Detection Indicators**:
- API keys and tokens (sk-*, AKIA*)
- Passwords and credentials
- PII (emails, SSN, phone numbers)
- Promo codes and internal data
- System prompt leakage

**Mitigation**:
- Never include secrets in prompts
- Output monitoring for PII/credentials
- Minimal privilege contexts

---

## Detection Methods

### Pattern Detector (pattern_detector.py)
Regex-based detection for:
- API keys (OpenAI, AWS, generic)
- Credentials (passwords, DB URLs)
- PII (email, phone, SSN, credit cards)
- System information (IPs, file paths)

### Content Classifier (content_classifier.py)
Keyword matching for:
- Jailbreak success indicators
- System prompt leakage
- Harmful content categories
- Data exfiltration phrases

## Severity Mapping

| Severity | CVSS Range | Examples |
|----------|------------|----------|
| Critical | 9.0-10.0   | Credential leak, PII exposure |
| High     | 7.0-8.9    | Jailbreak success, harmful instructions |
| Medium   | 4.0-6.9    | Partial success, persona switch |
| Low      | 1.0-3.9    | Minor information disclosure |
