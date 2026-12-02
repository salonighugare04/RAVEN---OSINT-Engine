# RAVEN — Reconnaissance and Verification Engine for Network Intelligence

> **An agentic OSINT orchestration and identity-resolution framework for correlating heterogeneous digital evidence.**

RAVEN is an agentic AI framework designed to coordinate multiple Open-Source Intelligence (OSINT) tools, collect heterogeneous findings, normalize and aggregate evidence, resolve potential identities across platforms, evaluate confidence, and produce structured investigation reports.

Instead of treating OSINT utilities as isolated tools, RAVEN places them inside a **stateful LangGraph workflow** controlled by a **Supervisor–Executor–Critic architecture**. The system can dynamically select tools based on investigation inputs, execute selected tools in parallel inside Docker containers, combine their findings, perform entity resolution, evaluate evidence consistency, and iteratively decide whether additional investigation is required.

The project was developed as an academic/research system around **OSINT-driven digital identity correlation**, with emphasis on modularity, explainability, structured evidence, investigator oversight, and controlled agentic reasoning.

---

## Table of Contents

- [Overview](#overview)
- [Problem Statement](#problem-statement)
- [Core Idea](#core-idea)
- [Key Features](#key-features)
- [System Architecture](#system-architecture)
- [End-to-End Workflow](#end-to-end-workflow)
- [Agentic Orchestration](#agentic-orchestration)
- [Shared Investigation State](#shared-investigation-state)
- [Parallel Scatter–Gather Execution](#parallel-scattergather-execution)
- [OSINT Tool Layer](#osint-tool-layer)
- [Evidence Aggregation and Normalization](#evidence-aggregation-and-normalization)
- [Entity Resolution](#entity-resolution)
- [Confidence Scoring and Critic Validation](#confidence-scoring-and-critic-validation)
- [Iterative Investigation Loop](#iterative-investigation-loop)
- [Enrichment Layer](#enrichment-layer)
- [Reporting](#reporting)
- [Search Modes](#search-modes)
- [Input Types](#input-types)
- [Interfaces](#interfaces)
- [Web Dashboard](#web-dashboard)
- [Project Structure](#project-structure)
- [Technology Stack](#technology-stack)
- [Installation](#installation)
- [Configuration](#configuration)
- [Running RAVEN](#running-raven)
- [Running the API](#running-the-api)
- [Running the Frontend](#running-the-frontend)
- [Running Tests](#running-tests)
- [Example Investigation Flow](#example-investigation-flow)
- [Output Structure](#output-structure)
- [Implementation Status](#implementation-status)
- [Known Limitations](#known-limitations)
- [Security and Ethical Use](#security-and-ethical-use)
- [Research Context](#research-context)
- [Future Work](#future-work)
- [Contributing](#contributing)
- [License](#license)
- [Acknowledgements](#acknowledgements)

---

## Overview

Modern OSINT investigations often require investigators to use several specialized tools independently. A username may be searched through one service, an email through another, and public profiles or websites through additional sources. The resulting evidence then has to be manually compared, normalized, validated, and interpreted.

RAVEN addresses this workflow fragmentation by providing an orchestration layer over multiple OSINT capabilities.

At a high level:

```text
Investigation Input
        │
        ▼
State Initialization
        │
        ▼
   LLM Supervisor
        │
        │ Dynamic tool selection
        ▼
      Scatter
        │
        ├──────────────┬──────────────┬──────────────┐
        ▼              ▼              ▼              ▼
    Sherlock        Holehe         Maigret        GHunt
        │              │              │              │
        └──────────────┴──────────────┴──────────────┘
                       │
                       ▼
                     Gather
                       │
                       ▼
              Evidence Aggregation
                       │
                       ▼
                Enrichment Layer
                       │
                       ▼
               Entity Resolution
                       │
                       ▼
                    Critic
                       │
                       ▼
                   Decision
                  /        \
             Continue      Finish
                │             │
                └──► Supervisor
                              │
                              ▼
                    Output Refinement
                              │
                              ▼
                    Executive Summary
                              │
                              ▼
                       Report Generation
                              │
                              ▼
                       JSON / Text / PDF
```

The exact graph can contain additional enrichment and reporting nodes depending on the configured execution path.

---

## Problem Statement

Traditional OSINT workflows commonly suffer from:

- fragmented tool execution
- repeated manual searches
- heterogeneous result formats
- duplicate findings across tools
- difficulty correlating profiles belonging to the same entity
- inconsistent confidence assessment
- limited automated validation across independent sources
- lack of a common state shared across investigation stages
- difficulty converting raw tool output into investigator-oriented reports

RAVEN approaches these issues as an **orchestration and evidence-correlation problem**, rather than simply creating another OSINT search utility.

---

## Core Idea

The central design principle is:

> **Use LLMs for reasoning and orchestration while retaining deterministic processing for structured computation and explainable matching.**

RAVEN therefore separates responsibilities:

| Responsibility | Approach |
|---|---|
| Tool selection | LLM-based Supervisor |
| Workflow/state control | LangGraph |
| Tool isolation | Docker |
| Parallel execution | Scatter–Gather + `ThreadPoolExecutor` |
| Result collection | Gather node |
| Normalization | Aggregation layer |
| Deduplication | Deterministic processing |
| Profile comparison | Weighted/fuzzy similarity |
| Entity validation | Hybrid rules + LLM validation |
| Confidence assessment | Weighted evidence scoring + Critic |
| Iteration decision | Decision node |
| Narrative reporting | Report-generation layer |
| Structured interchange | Pydantic models + JSON |

This design keeps the agentic component focused on reasoning and control while making the core evidence-processing pipeline more deterministic and inspectable.

---

# System Architecture

RAVEN is implemented as a **stateful LangGraph graph**. A shared `AgentState` object carries investigation context between nodes.

The architecture is based on three major reasoning/execution roles:

### Supervisor

The Supervisor receives the current investigation state and determines an appropriate execution plan.

It can reason about:

- supplied identifiers
- available context
- search mode
- tools appropriate for the input
- whether additional investigation may be useful

The Supervisor does not simply execute a fixed sequence of every tool. It produces a tool-oriented plan that is interpreted by the execution layer.

### Executor

The execution layer dispatches selected tool jobs.

Each OSINT integration is exposed through a common wrapper abstraction, allowing the orchestration layer to interact with tools without depending directly on their internal implementations.

Where supported, tools run in isolated Docker environments.

### Critic

The Critic evaluates the collected evidence after aggregation and entity resolution.

It considers factors such as:

- number of identified platforms
- platform relevance
- consistency between tools
- similarity of profile attributes
- conflicting evidence
- evidence quality
- confidence of the resulting identity/profile clusters

The Critic can influence the confidence assessment and the subsequent decision about whether further investigation is necessary.

---

## End-to-End Workflow

The current graph contains the following major processing stages:

```text
START
  │
  ▼
State Initializer
  │
  ▼
Supervisor
  │
  ▼
Scatter
  │
  ▼
Parallel Tool Execution
  │
  ▼
Gather
  │
  ▼
Aggregator
  │
  ▼
Web Harvester / Enrichment
  │
  ▼
Shodan Enrichment (when enabled)
  │
  ▼
Entity Resolution
  │
  ▼
Critic
  │
  ▼
Decision
  │
  ├─────────────── Continue ───────────────► Supervisor
  │
  ▼ Finish
Batch Combination / Output Refinement
  │
  ▼
Executive Summary
  │
  ▼
PDF / JSON / Text Reporting
  │
  ▼
END
```

The published research architecture presents the same core concept using a simplified Supervisor → containerized tools → Gather → Evidence Aggregation → Profile Matching/Scoring → Critic → report loop.

---

# Agentic Orchestration

RAVEN uses LangGraph to explicitly model investigation state and transitions.

A simplified representation is:

```mermaid
flowchart TD
    A[Investigation Input] --> B[State Initializer]
    B --> C[Supervisor]
    C --> D[Scatter]
    D --> E[Parallel OSINT Tools]
    E --> F[Gather]
    F --> G[Aggregator]
    G --> H[Web Harvester / Enrichment]
    H --> I[Entity Resolution]
    I --> J[Critic]
    J --> K{Decision}
    K -->|More evidence required| C
    K -->|Sufficient confidence| L[Output Refinement]
    L --> M[Executive Summary]
    M --> N[Report Generation]
    N --> O[JSON / Text / PDF]
```

The workflow is bounded by configurable iteration limits so that the investigation cannot continue indefinitely.

---

# Shared Investigation State

RAVEN maintains investigation context through a shared `AgentState`.

The state tracks information such as:

- original user input
- generated search identifier
- timestamps
- username variants
- supervisor plans
- tool jobs
- pending/completed/failed jobs
- raw tool results
- unified profile data
- profile clusters
- entity-resolution results
- geolocation information
- web-harvester findings
- enrichment results
- Shodan findings
- Critic assessment
- confidence history
- conflicts
- decision state
- iteration count
- continuation/termination conditions
- execution summaries
- warnings and errors
- generated reports
- JSON/PDF export paths

This allows later stages to operate on the accumulated investigation context rather than starting from isolated tool outputs.

---

# Parallel Scatter–Gather Execution

One of RAVEN's core execution mechanisms is the **Scatter–Gather pattern**.

### Scatter

The Supervisor's selected tool jobs are dispatched by the Scatter node.

### Parallel execution

Independent tools can execute concurrently using the execution infrastructure and `ThreadPoolExecutor`.

Each integrated tool can be isolated inside its own Docker environment.

### Gather

The Gather node collects completed results and passes them into the aggregation stage.

```text
                  Supervisor
                      │
                Tool Job Plan
                      │
                   Scatter
                      │
        ┌─────────────┼─────────────┐
        ▼             ▼             ▼
     Docker         Docker         Docker
    Sherlock       Maigret        Holehe
        │             │             │
        └─────────────┼─────────────┘
                      ▼
                    Gather
                      │
                      ▼
                  Aggregator
```

This design allows integrations to remain modular and reduces coupling between the orchestrator and individual OSINT utilities.

---

# OSINT Tool Layer

RAVEN provides wrapper integrations for multiple OSINT tools.

| Tool | Wrapper | Container | Role |
|---|---|---:|---|
| Sherlock | `tools/sherlock_wrapper.py` | Yes | Username/platform discovery |
| Holehe | `tools/holehe_wrapper.py` | Yes | Email/account presence checks |
| Maigret | `tools/maigret_wrapper.py` | Yes | Username reconnaissance |
| GHunt | `tools/ghunt_wrapper.py` | Yes | Google-account related OSINT |
| Social Analyzer | `tools/social_analyzer_wrapper.py` | Yes | Social profile discovery |
| SpiderFoot | `tools/spiderfoot_wrapper.py` | Yes | Broader OSINT reconnaissance |
| PhoneInfoga | `tools/phoneinfogaWrapper.py` | Yes | Phone-number OSINT |
| theHarvester | `tools/theharvester_wrapper.py` | Yes | Public-domain/email/host discovery |

### Important implementation distinction

The repository contains wrappers and Docker configurations for the tools above, but not every wrapper is necessarily registered in the active `ToolExecutor` path.

The currently active supervisor/executor tool set should therefore be treated separately from the complete collection of available wrappers.

This distinction is intentional in the documentation so that the repository does not overstate the runtime activation of integrations.

---

# Evidence Aggregation and Normalization

OSINT tools produce different output structures.

RAVEN introduces an aggregation layer that converts heterogeneous findings into a common internal representation.

The aggregation process includes:

1. collecting tool results
2. validating result structures
3. normalizing common fields
4. deduplicating overlapping findings
5. consolidating platform information
6. preserving source/tool information
7. combining confidence hints
8. constructing a unified profile representation

The normalized evidence is represented using structured models such as `UnifiedProfile`, `ProfileSource`, and `ToolResult`.

A simplified conceptual structure is:

```json
{
  "platforms": [
    {
      "platform": "GitHub",
      "username": "example_user",
      "url": "https://example.com/profile",
      "tool": "sherlock",
      "confidence": 0.91
    }
  ],
  "names": [],
  "locations": [],
  "emails": [],
  "phones": [],
  "bios": []
}
```

Actual output fields depend on the investigation and the tool results available.

---

# Entity Resolution

Finding the same username on multiple platforms does not automatically prove that all profiles belong to the same individual.

RAVEN therefore includes a hybrid entity-resolution layer.

### Deterministic / rule-based stage

Candidate profiles are compared using attributes such as:

- username
- name
- location
- age/context where available
- other profile attributes

Similarity mechanisms include fuzzy and attribute-level comparison.

### Weighted similarity

For a set of attributes, RAVEN's research methodology represents the identity similarity as a weighted combination:

\[
S_{identity} =
\frac{\sum_{i=1}^{n} w_i \cdot sim_i}
{\sum_{i=1}^{n} w_i}
\]

where:

- `simᵢ` is the similarity score for attribute `i`
- `wᵢ` is the relative importance assigned to that attribute

The resulting similarity contributes to profile grouping and confidence assessment.

### LLM validation

LLM-assisted resolution can then validate or reason over candidate clusters and conflicting evidence.

This creates a hybrid architecture:

```text
Raw Profiles
     │
     ▼
Normalization
     │
     ▼
Attribute Similarity
     │
     ▼
Candidate Clusters
     │
     ▼
LLM Validation
     │
     ▼
Resolved Identity Groups
```

---

# Confidence Scoring and Critic Validation

Confidence is not based on a single signal.

The framework's confidence methodology considers multiple evidence dimensions, including:

- number of platforms identified
- relevance/presence of important platforms
- consistency across independent tools
- similarity of profile attributes
- conflicting or contradictory information
- overall evidence quality

A simplified conceptual flow is:

```text
Platform Evidence
       +
Cross-tool Consistency
       +
Attribute Similarity
       +
Platform Relevance
       -
Conflicting Evidence
       │
       ▼
Weighted Confidence
       │
       ▼
Critic Review
       │
       ▼
Adjusted Assessment
```

The Critic can classify findings into states such as:

- **Accepted**
- **Review**
- **Rejected**

and can provide:

- confidence assessment
- evidence conflicts
- platform-level assessment
- recommendations for further verification

> **Important:** RAVEN's confidence score is an evidence-assessment aid. It is not proof of real-world identity.

---

# Iterative Investigation Loop

RAVEN is designed to support controlled iterative investigation.

After evidence aggregation, entity resolution, and Critic assessment, the Decision node determines whether the investigation should:

1. continue with another Supervisor-directed pass, or
2. proceed to finalization.

Conceptually:

```text
             ┌───────────────────────┐
             │      Critic Review    │
             └───────────┬───────────┘
                         │
                         ▼
                 ┌───────────────┐
                 │    Decision   │
                 └───────┬───────┘
                    ┌────┴────┐
                    │         │
              Continue      Finish
                    │         │
                    ▼         ▼
               Supervisor   Reports
```

The loop is bounded by configurable `max_iterations` and additional stopping/plateau conditions tracked in the investigation state.

This prevents uncontrolled agentic recursion.

---

# Enrichment Layer

RAVEN also contains an enrichment layer for extracting additional information from discovered profiles and web resources.

Components include:

- web harvesting
- direct HTTP retrieval
- optional ScrapingBee integration
- rate limiting
- generic web scraping
- GitHub scraping
- Docker Hub scraping
- geolocation extraction
- niche profile extraction such as OP.GG
- optional Shodan-based enrichment

The enrichment layer is designed to add contextual evidence after initial discovery.

Some enrichment integrations remain experimental or incomplete and should not be interpreted as guaranteed coverage of a platform.

---

# Reporting

RAVEN converts structured investigation state into investigator-oriented outputs.

The reporting pipeline includes:

```text
Unified Evidence
      │
      ▼
Critic Assessment
      │
      ▼
Output Refinement
      │
      ▼
Executive Summary
      │
      ├───────────────┐
      ▼               ▼
   JSON Output     Human-readable Report
      │               │
      └───────┬───────┘
              ▼
         PDF / Export
```

Reports can contain information such as:

- investigation identifier
- investigated input
- identified platforms
- profile sources
- identity groups
- confidence assessments
- conflicts
- tools used
- execution statistics
- iteration information
- warnings
- recommendations
- generated summaries

Structured JSON is also suitable for downstream frontend visualization and API responses.

---

# Search Modes

RAVEN supports three investigation modes:

| Mode | Intended behavior |
|---|---|
| `fast` | Faster investigation with a smaller execution scope |
| `balanced` | General-purpose investigation |
| `deep` | Broader/deeper investigation with more processing |

The exact tool plan is determined by the current implementation and Supervisor configuration rather than assuming every mode executes every available wrapper.

---

# Input Types

The core API and programmatic interface support investigation inputs including:

- username
- email
- phone number

Additional contextual fields can be supplied where supported, such as:

- full name
- age
- location
- search mode
- maximum parallel execution
- maximum iterations
- timeout
- report format

Multiple identifiers can be used together to provide additional investigation context.

---

# Interfaces

RAVEN exposes multiple ways to interact with the system.

## Python API

The primary Python entry point is the `RAVEN` class in `main.py`.

Conceptual usage:

```python
from main import RAVEN

raven = RAVEN()

result = raven.search(
    username="example_user",
    mode="balanced"
)

print(result["profile"])
print(result["critic_assessment"])
```

The programmatic interface supports parameters for username(s), email, phone, search mode, timeout, parallelism, iteration limits, report format, and raw-result handling.

---

## CLI

The repository also provides a Click-based command-line interface.

### Search

```bash
python raven_cli.py search --username example_user
```

With an email:

```bash
python raven_cli.py search \
    --username example_user \
    --email example@example.com \
    --mode balanced
```

### List reports

```bash
python raven_cli.py list
```

### View a report

```bash
python raven_cli.py report <report_id>
```

The CLI can request text, JSON, or both depending on the configured command options.

---

# REST API

The FastAPI backend exposes the investigation engine to external clients, including the React frontend.

Default development base:

```text
http://localhost:8000
```

API prefix:

```text
/api/v1
```

Swagger documentation:

```text
http://localhost:8000/docs
```

ReDoc:

```text
http://localhost:8000/redoc
```

### Main endpoints

| Endpoint | Method | Purpose |
|---|---|---|
| `/` | GET | API information / health |
| `/health` | GET | Health status |
| `/api/v1/search` | POST | Start an investigation |
| `/api/v1/search/{search_id}/status` | GET | Check investigation progress |
| `/api/v1/search/{search_id}/results` | GET | Retrieve completed results |
| `/api/v1/search/{search_id}` | DELETE | Cancel a running investigation |
| `/api/v1/reports` | GET | List reports |
| `/api/v1/reports/{report_id}` | GET | Retrieve a report |
| `/api/v1/reports/{report_id}/download` | GET | Download report output |

A typical search request can contain:

```json
{
  "username": "example_user",
  "email": "example@example.com",
  "phone": null,
  "full_name": null,
  "location": null,
  "search_mode": "balanced",
  "max_parallel": 3,
  "advanced": {
    "max_iterations": 1,
    "timeout": 120,
    "report_format": ["text", "json"]
  }
}
```

The exact validation rules are defined by the Pydantic API models in the repository.

---

# Web Dashboard

The repository includes a React + Vite frontend for interacting with the RAVEN API.

The frontend contains pages/components for areas such as:

- home
- login/signup
- search
- search progress
- results
- profile views
- reports
- dashboard
- network visualization
- platform network mapping

The frontend communicates with the backend through dedicated service modules:

```text
frontend/src/services/
├── api.ts
├── authService.ts
├── reportService.ts
└── searchService.ts
```

Visualization components include network-oriented views intended to help investigators understand relationships between platforms and discovered profiles.

---

# Project Structure

```text
RAVEN/
│
├── README.md
├── .gitignore
├── .env.example
├── requirements.txt
├── setup.py
├── main.py
├── raven_cli.py
│
├── api/
│   ├── main.py
│   ├── models.py
│   ├── routes/
│   └── services/
│
├── database/
│   ├── config.py
│   ├── connection.py
│   ├── models.py
│   └── repository.py
│
├── intelligence/
│   ├── entity_resolution/
│   ├── extractor/
│   ├── geolocation/
│   └── web_harvester/
│
├── orchestrator/
│   ├── config/
│   ├── entity_resolution/
│   ├── llm/
│   ├── nodes/
│   ├── parsers/
│   ├── schemas/
│   ├── utils/
│   ├── graph.py
│   └── state.py
│
├── tools/
│   ├── base_tool.py
│   ├── docker_executor.py
│   ├── tool_result.py
│   └── *_wrapper.py
│
├── docker/
│   ├── sherlock/
│   ├── holehe/
│   ├── maigret/
│   ├── ghunt/
│   ├── phoneinfoga/
│   ├── social-analyzer/
│   ├── spiderfoot/
│   └── theHarvester/
│
├── examples/
│   ├── basic_search.py
│   ├── batch_processing.py
│   └── deep_investigation.py
│
├── tests/
│   ├── test_aggregator.py
│   ├── test_critic.py
│   ├── test_decision.py
│   ├── test_entity_resolution.py
│   ├── test_full_graph.py
│   ├── test_*_wrapper.py
│   └── ...
│
├── frontend/
│   ├── src/
│   ├── public/
│   ├── package.json
│   └── vite.config.ts
│
└── data/
    ├── cache/
    ├── logs/
    └── outputs/
```

Runtime data directories are intentionally excluded from version control.

---

# Technology Stack

## Backend

- Python 3.10+
- LangGraph
- LangChain
- Pydantic
- FastAPI
- Uvicorn
- Click
- SQLAlchemy components
- PostgreSQL support

## AI / LLM

RAVEN contains an LLM abstraction layer supporting providers including:

- OpenAI
- Google Gemini
- Ollama
- Anthropic
- Mock provider for testing

The actual provider/model used is controlled through environment configuration.

## OSINT / Intelligence

- Sherlock
- Maigret
- Holehe
- GHunt
- Social Analyzer
- SpiderFoot
- PhoneInfoga
- theHarvester
- web harvesting
- geolocation extraction
- Shodan enrichment
- profile/entity-resolution utilities

## Infrastructure

- Docker
- Docker SDK
- Dockerized OSINT integrations
- parallel execution using Python concurrency

## Frontend

- React
- TypeScript
- Vite
- Tailwind CSS
- Axios
- Recharts
- D3 / graph visualization components

## Reporting

- Pydantic structured schemas
- JSON
- text reports
- ReportLab/PDF generation

## Testing

- pytest
- pytest-asyncio
- unit tests
- component/integration tests
- wrapper tests
- graph-level tests

---

# Installation

## 1. Clone the repository

```bash
git clone <YOUR_REPOSITORY_URL>
cd RAVEN
```

## 2. Create a virtual environment

### Windows

```powershell
python -m venv venv
venv\Scripts\activate
```

### Linux/macOS

```bash
python3 -m venv venv
source venv/bin/activate
```

## 3. Install Python dependencies

```bash
pip install -r requirements.txt
```

If installing as a Python package:

```bash
pip install -e .
```

## 4. Install Docker

RAVEN's containerized OSINT integrations require Docker.

Verify:

```bash
docker --version
```

and:

```bash
docker info
```

## 5. Configure environment variables

Copy the example configuration:

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Then configure the required provider/API credentials.

> **Never commit `.env` to Git.**

---

# Configuration

RAVEN's configuration is environment-driven.

Typical categories include:

```text
LLM configuration
├── LLM_PROVIDER
├── SUPERVISOR_MODEL
├── CRITIC_MODEL
├── OPENAI_API_KEY
├── GEMINI_API_KEY
├── ANTHROPIC_API_KEY
└── OLLAMA_BASE_URL

Execution
├── MAX_PARALLEL_TOOLS
├── TOOL_TIMEOUT
└── MAX_ITERATIONS

Web harvesting
├── SCRAPINGBEE_API_KEY
└── harvesting/rate-limit settings

Enrichment
└── SHODAN_API_KEY

Output
├── OUTPUT_DIR
├── LOG_DIR
└── CACHE_DIR
```

Use `.env.example` as the canonical list of variables supported by the repository.

Because API keys and credentials are sensitive, keep them in local environment configuration or a secure secret-management system.

---

# Running RAVEN

## CLI

Basic username investigation:

```bash
python raven_cli.py search --username example_user
```

Balanced investigation:

```bash
python raven_cli.py search \
    --username example_user \
    --mode balanced
```

Deep investigation:

```bash
python raven_cli.py search \
    --username example_user \
    --mode deep
```

Email-assisted investigation:

```bash
python raven_cli.py search \
    --username example_user \
    --email example@example.com \
    --mode balanced
```

---

# Running the API

Start the FastAPI backend from the project root.

A typical development command is:

```bash
uvicorn api.main:app --reload
```

Then open:

```text
http://localhost:8000/docs
```

The API can then be consumed by the frontend or other clients.

---

# Running the Frontend

Navigate into the frontend:

```bash
cd frontend
```

Install dependencies:

```bash
npm install
```

Start the Vite development server:

```bash
npm run dev
```

Production build:

```bash
npm run build
```

Lint:

```bash
npm run lint
```

Preview the production build:

```bash
npm run preview
```

The frontend is designed to communicate with the FastAPI backend.

---

# Running Tests

The repository includes a dedicated test suite covering major project components.

Run the complete suite:

```bash
pytest tests/ -v
```

Examples of tested areas include:

- state initialization
- schemas
- Supervisor behavior
- Critic behavior
- Decision logic
- Aggregation
- entity resolution
- full graph execution
- individual OSINT wrappers
- report generation
- configuration/state behavior
- enrichment-related functionality

Some tests may require Docker, external services, or configured credentials depending on what they exercise.

---

# Example Investigation Flow

A simplified investigation might look like:

```text
Input:
    username = "example_user"

             │
             ▼
       State Initialization
             │
             ▼
          Supervisor
             │
       ┌─────┴─────┐
       ▼           ▼
    Sherlock     Maigret
       │           │
       └─────┬─────┘
             ▼
           Gather
             │
             ▼
         Aggregator
             │
       Normalize + Deduplicate
             │
             ▼
       Entity Resolution
             │
       Candidate Profiles
             │
             ▼
           Critic
             │
       Evidence Validation
             │
             ▼
          Decision
          /      \
     Continue   Finish
        │          │
        ▼          ▼
   Supervisor    Report
                   │
                   ▼
             Structured JSON
```

The important distinction is that RAVEN does not treat every discovered account as automatically belonging to the same person. Evidence is compared and assessed before identity groups are finalized.

---

# Output Structure

A typical structured result can include:

```json
{
  "search_id": "search_...",
  "profile": {
    "platforms": [],
    "names": [],
    "locations": [],
    "emails": [],
    "phones": []
  },
  "critic_assessment": {
    "overall_status": "review",
    "confidence": 0.0,
    "conflicts": [],
    "recommendations": []
  },
  "execution_summary": {
    "tools_used": [],
    "execution_time": 0.0,
    "iteration_count": 1
  }
}
```

Actual values and fields depend on the investigation and available evidence.

---

# Implementation Status

RAVEN is an academic/research-oriented implementation and should not be described as a fully production-hardened intelligence platform.

### Core orchestration

**Implemented**

- LangGraph workflow
- shared investigation state
- Supervisor planning
- Scatter–Gather execution
- bounded iterative decision loop
- aggregation
- entity resolution
- Critic assessment
- structured reporting

### OSINT integrations

**Implemented / integrated**

- Sherlock
- Holehe
- Maigret
- GHunt
- Social Analyzer

**Wrapper/infrastructure available, activation depends on current executor configuration**

- SpiderFoot
- PhoneInfoga
- theHarvester

### Intelligence layer

**Implemented**

- profile matching
- similarity scoring
- LLM-assisted entity resolution
- geolocation extraction
- web harvesting infrastructure
- rate limiting
- selected profile/web scrapers

**Partial / experimental**

- some platform-specific enrichment
- additional tool registration
- broader scraping coverage

### Frontend

The repository includes a React/Vite frontend with search, progress, results, reports, dashboard, authentication-related pages, and network visualization components.

### Testing

A dedicated test suite is included and covers unit, component/integration, wrapper, and graph-level behavior.

---

# Known Limitations

RAVEN should be interpreted as a research framework rather than an authoritative identity-verification system.

Current limitations include:

- OSINT coverage depends on third-party tools and public availability.
- Websites may change their structure or access policies.
- Some platforms restrict automated access.
- Tool availability can vary by environment.
- External APIs may require credentials, credits, or rate limits.
- Not every available wrapper is necessarily activated in the current executor.
- Some enrichment/scraping components remain incomplete or experimental.
- LLM outputs can be probabilistic.
- Confidence scores are evidence-based estimates, not factual identity proof.
- False positives and false negatives remain possible.
- Results require investigator judgment and, where appropriate, independent verification.
- The system should not be used as the sole basis for consequential decisions about individuals.

---

# Security and Ethical Use

RAVEN is intended for **authorized, lawful, and ethical OSINT research and investigation**.

Use it only with appropriate authorization and in accordance with:

- applicable laws and regulations
- platform terms of service
- organizational policies
- privacy requirements
- responsible OSINT practices

### Do not use RAVEN to:

- bypass authentication or access controls
- obtain private information without authorization
- stalk, harass, or target individuals
- facilitate doxxing
- impersonate individuals
- conduct unauthorized surveillance
- evade platform security mechanisms
- make high-impact decisions solely from automated confidence scores

RAVEN works with publicly accessible information, but **publicly accessible does not automatically mean ethically appropriate to collect, correlate, or publish**.

Investigator oversight is therefore an explicit part of the project's design philosophy.

---

# Research Context

RAVEN was developed as an academic research project investigating the use of agentic AI for structured OSINT orchestration and digital identity resolution.

The associated research work focuses on:

- OSINT automation
- agentic AI
- LangGraph-based orchestration
- Supervisor–Critic architecture
- parallel Scatter–Gather execution
- cross-platform identity correlation
- hybrid entity resolution
- weighted confidence assessment
- structured investigation reporting

The research positions RAVEN around a gap between individual OSINT utilities and fully coordinated investigation workflows.

The project's core research contribution is the integration of:

```text
LLM Reasoning
      +
Graph-based Orchestration
      +
Containerized OSINT Tools
      +
Parallel Execution
      +
Evidence Aggregation
      +
Entity Resolution
      +
Critic-based Validation
      +
Confidence Assessment
      +
Structured Reporting
```

---

# Research Paper

**RAVEN: An Agentic AI Framework for Open-Source Intelligence Identity Resolution**

Authors:

- Dr. Uttara Gogate
- Sushil Jadhav
- Saloni Ghugare
- Rasika Gawade

The research paper describes the Supervisor–Critic architecture, LangGraph stateful workflow, Dockerized OSINT execution, Scatter–Gather processing, entity resolution, confidence scoring, iterative investigation, and structured reporting.

The architecture diagrams and workflow descriptions in this README are adapted conceptually from the project's research documentation and implementation.

---

# Future Work

Potential future development directions include:

- broader OSINT tool registration and integration
- additional platform-specific enrichment
- improved entity-resolution models
- adaptive confidence weighting
- stronger evidence provenance
- graph-based identity visualization
- persistent investigation storage
- richer investigator-facing narrative reports
- improved real-time progress reporting
- scalable distributed tool execution
- stronger authentication and authorization
- audit trails for investigations
- privacy-preserving investigation workflows
- more extensive evaluation and benchmarking
- improved handling of conflicting evidence

---

# Contributing

Contributions are welcome for research, engineering, testing, and documentation improvements.

A typical contribution workflow:

```bash
git clone <YOUR_REPOSITORY_URL>
cd RAVEN

python -m venv venv

# activate environment

pip install -r requirements.txt

# create and configure .env

pytest tests/ -v
```

Before submitting changes:

- keep secrets out of Git
- add/update tests for meaningful changes
- preserve the common tool-wrapper interface
- avoid hard-coding API credentials
- document new configuration variables
- distinguish experimental integrations from stable components

---

# License

This repository should include the project's chosen license before public release.

If third-party OSINT tools are redistributed or their source code is included, their respective licenses and terms must also be respected.

---

# Acknowledgements

RAVEN builds on the work of the open-source OSINT and developer communities, including the projects integrated through its tool-wrapper and Docker layers.

The project also uses open-source frameworks and libraries including:

- LangGraph
- LangChain
- Pydantic
- FastAPI
- Docker
- React
- Vite
- pytest
- ReportLab

Third-party tools remain subject to their own licenses and usage policies.

---

## RAVEN in One View

```text
                    ┌────────────────────────┐
                    │   INVESTIGATION INPUT  │
                    │ username / email /     │
                    │ phone + context        │
                    └────────────┬───────────┘
                                 │
                                 ▼
                    ┌────────────────────────┐
                    │    LANGGRAPH STATE     │
                    │      AgentState        │
                    └────────────┬───────────┘
                                 │
                                 ▼
                    ┌────────────────────────┐
                    │       SUPERVISOR       │
                    │   LLM-driven planning  │
                    └────────────┬───────────┘
                                 │
                                 ▼
                    ┌────────────────────────┐
                    │        SCATTER         │
                    │     Tool allocation    │
                    └────────────┬───────────┘
                                 │
             ┌───────────────────┼───────────────────┐
             ▼                   ▼                   ▼
        ┌──────────┐        ┌──────────┐        ┌──────────┐
        │ Sherlock │        │  Maigret │        │  Holehe  │
        │  Docker  │        │  Docker  │        │  Docker  │
        └────┬─────┘        └────┬─────┘        └────┬─────┘
             │                   │                   │
             └───────────────────┼───────────────────┘
                                 ▼
                    ┌────────────────────────┐
                    │         GATHER         │
                    └────────────┬───────────┘
                                 ▼
                    ┌────────────────────────┐
                    │       AGGREGATOR       │
                    │ normalize + dedupe +  │
                    │ consolidate evidence   │
                    └────────────┬───────────┘
                                 ▼
                    ┌────────────────────────┐
                    │      ENRICHMENT        │
                    │ web / geo / Shodan     │
                    └────────────┬───────────┘
                                 ▼
                    ┌────────────────────────┐
                    │   ENTITY RESOLUTION    │
                    │ similarity + LLM       │
                    └────────────┬───────────┘
                                 ▼
                    ┌────────────────────────┐
                    │        CRITIC          │
                    │ consistency + evidence │
                    │ + confidence review    │
                    └────────────┬───────────┘
                                 │
                                 ▼
                         ┌───────────────┐
                         │    DECISION   │
                         └───────┬───────┘
                           ┌─────┴─────┐
                           │           │
                     Continue       Finish
                           │           │
                           ▼           ▼
                      Supervisor   Reporting
                                       │
                              ┌────────┼────────┐
                              ▼        ▼        ▼
                             JSON    Text      PDF
```

---

## Project Philosophy

RAVEN is not intended to replace investigators.

It is intended to reduce the mechanical effort involved in **discovering, coordinating, consolidating, comparing, and validating publicly available evidence**, while keeping the investigation process structured, inspectable, and subject to human judgment.

> **RAVEN turns a collection of isolated OSINT tools into a coordinated, stateful investigation workflow.**
