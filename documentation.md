# SmartTrust (Safey) — AI-Powered Link Safety Guard

## 1. Executive Summary
**SmartTrust (Safey)** is a multi-layered security ecosystem designed to provide real-time protection against phishing, malware, and deceptive web links. Unlike traditional blocklists that often lag behind new threats, SmartTrust combines **instant heuristics**, **global threat intelligence**, and **predictive AI analysis** to deliver a "Security-as-a-Service" experience directly within the browser.

Our mission is to make the internet safer for everyone, from casual browsers to high-stakes enterprise environments, by providing transparent, reasoning-based security verdicts.

---

## 2. The Problem & Solution

### The Problem
- **Rapid Phishing Evolution**: New phishing domains are registered every minute, bypassing traditional static blacklists.
- **Human Error**: Users often fail to notice subtle domain changes (e.g., `googIe.com` vs `google.com`).
- **Opaque Security**: Most security tools tell you a site is "Blocked" without explaining *why*, leading to user frustration and "block fatigue."

### The SmartTrust Solution
- **Predictive Intelligence**: AI models analyze the *intent* and *structure* of a link, not just its presence on a list.
- **Frictionless UI**: Subtle color-coded markers and "Risk Meters" provide immediate situational awareness without interrupting the workflow.
- **Transparent Reasoning**: Detailed tooltips explain exactly what triggered a warning (e.g., "Suspicious TLD", "Known Typosquatting Pattern").

---

## 3. Core Features & Capabilities

### A. Multi-Tiered Scanning Pipeline
1.  **Tier 1: Heuristic Engine (Instant)**
    - **Typosquatting Detection**: Uses Levenshtein distance to detect variations of top 500 global brands.
    - **Homoglyph Analysis**: Detects internationalized domain names (IDN) used to mimic ASCII characters.
    - **TLD Risk Scoring**: Flags domains using high-risk Top-Level Domains (e.g., `.zip`, `.mov`, `.click`).
    - **URL Expansion**: Automatically follows shortened links (bit.ly, tinyurl) to scan the final destination.

2.  **Tier 2: Threat Intel Integration (Sub-second)**
    - **Google Safe Browsing**: Real-time lookup against millions of known malicious URLs.
    - **VirusTotal**: Aggregate verdicts from 70+ antivirus engines and website scanners.

3.  **Tier 3: AI Intent Analysis (Advanced)**
    - **Behavioral Analysis**: LLMs (GPT-4o or local Llama3) analyze the URL and surrounding text context to determine if the link is deceptive.
    - **PII Protection**: Automatically strips Personally Identifiable Information before sending data to cloud AI providers.
    - **Local-First Option**: Support for Ollama allows privacy-conscious users to run AI analysis entirely on their own hardware.

### B. User Experience (Extension)
- **Risk Meter**: A visual gauge (0-100) showing the calculated threat level.
- **Color-Coded Badges**:
    - <span style="color:#2ecc71">●</span> **Low Risk**: Verified or highly reputable sites.
    - <span style="color:#f39c12">●</span> **Medium Risk**: Needs caution; heuristic indicators present.
    - <span style="color:#e74c3c">●</span> **High Risk**: Confirmed malicious or extreme deceptive patterns.
- **Interception Screen**: Hard stop for high-risk links with a "Return to Safety" recommendation.
- **History View**: Review past scans with detailed AI reports and timestamps.

---

## 4. Business Plan & Monetization

SmartTrust employs a **Freemium** model designed for rapid user acquisition followed by conversion to high-value features.

### A. Subscription Tiers

| Feature | Free (Community) | Pro (Individual) | Enterprise (Org) |
| :--- | :---: | :---: | :---: |
| **Heuristic Scanning** | ✅ | ✅ | ✅ |
| **Google Safe Browsing** | ✅ | ✅ | ✅ |
| **Visual Markers** | ✅ | ✅ | ✅ |
| **AI Verdicts (Cloud)** | ❌ | ✅ | ✅ |
| **VirusTotal Intel** | ❌ | ✅ | ✅ |
| **Full History & Reports** | 24h only | Unlimited | Unlimited |
| **Admin Dashboard** | ❌ | ❌ | ✅ |
| **SIEM / API Access** | ❌ | ❌ | ✅ |
| **Custom Whitelists** | Local only | Cloud Sync | Centralized/Enforced |

### B. Target Audience
1.  **Consumer Market**: Families, seniors, and non-technical users seeking a "safety net."
2.  **Enterprise Market**: IT departments looking to reduce the "Human Firewall" risk.
3.  **Educational Institutions**: Protecting students from age-inappropriate or deceptive content.
4.  **Developers & Researchers**: Using the API for automated link verification in apps.

---

## 5. Use Cases
- **Email Defense**: Scanning links in webmail (Gmail/Outlook) to prevent "CEO Fraud" or credential harvesting.
- **Social Media Safety**: Identifying "Scammy" links in Twitter/X or Facebook feeds before clicking.
- **Search Result Verification**: Pre-scanning search results to identify "SEO Poisoning" attacks.
- **Corporate Compliance**: Ensuring employees only visit approved or safe domains during work hours.

---

## 6. Technical Architecture

### Backend Stack
- **Framework**: FastAPI (Python 3.10+)
- **Database**: PostgreSQL (Production) / SQLite (Dev/Test)
- **Caching**: Redis (for sub-millisecond verdict retrieval)
- **Asynchronous Processing**: Fully async pipeline for parallel Intel lookups.

### Frontend/Extension
- **Runtime**: Chrome Extension Manifest V3
- **UI**: React + Tailwind CSS
- **Communication**: Secure JWT-based authentication with the backend.

---

## 7. Roadmap
- **Q3 2026**: Mobile extension support for Firefox/Safari on iOS/Android.
- **Q4 2026**: Community-driven "SmartReport" system for rapid crowd-sourced threat detection.
- **Q1 2027**: ML-powered image analysis to detect visually identical phishing login pages.

---

## 8. Getting Started

### Installation
1.  **Backend**: Follow instructions in `setup.md`.
2.  **Extension**: Load the `extension/dist` folder into Chrome.
3.  **Sign Up**: Create an account via the extension popup to unlock history and basic tiers.

### Documentation & Support
- **Setup Guide**: [setup.md](./setup.md)
- **API Docs**: `http://localhost:8321/docs` (once backend is running)
