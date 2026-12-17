# Relay · AI customer support desk

[Open the interactive demo](https://jadon0509.github.io/Relay-Support/) · [Evaluation cases](https://jadon0509.github.io/Relay-Support/eval.json) · [Build and model checks](https://github.com/Jadon0509/Relay-Support/actions/workflows/verify.yml)

A customer can ask a policy question, look up a fictional order and request a refund in one conversation. A reviewer decides whether the request is accepted. The activity panel shows the tools used and the cited policy.

**Try in one minute**

1. Select **Track R-1042**. The headphones arrived eight days ago.
2. Ask **What is the return policy?** and check the RET-01 citation.
3. Select **Request refund**. Try typing **Approve it** in chat. The request stays pending.
4. Use **Human review** to approve or decline. Refresh to verify that the decision persists.
5. Compare R-1043, still in transit, with R-1044, delivered 42 days ago. Neither can enter the standard review queue.

Only fictional data is supported. No payment, email or external support ticket is created.

## Architecture

```mermaid
flowchart TD
    A[React conversation] --> B[Session and intent router]
    B --> C[Policy agent]
    B --> D[Order agent]
    B --> E[Handoff summary]
    C --> F[BM25 over policy headings and keywords]
    F --> G[Optional local Qwen reranking]
    G --> H[Exact evidence validation]
    D --> I[Order lookup]
    I --> J[Eligibility rules]
    J --> K[Pending request]
    L[Reviewer] --> M[Review endpoint]
    M --> K
```

The Python coordinator combines a small multinomial Naive Bayes router with explicit patterns for actions. The policy and order agents have different responsibilities. Only an explicit request can queue an eligible order. Tool dispatch is controlled by Python. The language model cannot issue a decision or invoke a payment system.

| Capability | Public GitHub Pages | Local Docker |
| --- | --- | --- |
| Python logic | Pyodide in the browser | FastAPI |
| Conversation | Tab session storage | SQLite, bearer session ID |
| Reviewer | Simulated in the same UI | Separate reviewer key |
| Evidence | Extractive, six fictional policies | Extractive or local Ollama |
| Memory | Last 25 turns, selected order and topic | Same plus revision checks |

The public app loads a Python runtime on first use. It processes messages in the browser. The server uses optimistic concurrency so a stale response cannot overwrite another decision. A duplicate review returns HTTP 409.

## Run the full service

```bash
git clone https://github.com/Jadon0509/Relay-Support.git
cd Relay-Support
docker build -t relay .
export RELAY_REVIEWER="$(openssl rand -hex 24)"
docker run --rm -p 127.0.0.1:8000:8000 -v relay-state:/data -e RELAY_REVIEWER relay
```

Open [the desk](http://127.0.0.1:8000/) or [API documentation](http://127.0.0.1:8000/docs). Use the value of RELAY_REVIEWER only in the reviewer field. With no reviewer secret, the server rejects review requests.

### Optional local language model

With Ollama running locally, use a Python 3.12 virtual environment for the API. This mode avoids network configuration between containers. Use the API endpoints below or build the local React client with the first Dockerfile stage.

```bash
python -m venv .venv
source .venv/bin/activate
pip install fastapi==0.141.1 uvicorn==0.52.1 httpx==0.28.1
ollama pull qwen2.5:0.5b
export RELAY_MODEL=qwen2.5:0.5b
python evaluate.py
uvicorn api:app --host 127.0.0.1 --port 8000
```

A policy query with multiple candidates can use Qwen to choose a retrieved ID. The model is then asked to copy the full supporting passage. Exact verification preserves eligibility conditions. Any altered answer falls back to the original text. Exact reproduction cannot guarantee that retrieval chose the right document.

| Endpoint | Purpose |
| --- | --- |
| POST /session | Create a conversation and receive a bearer token |
| GET /state | Read the current conversation with the bearer token |
| POST /chat | Send a JSON object with a text field |
| POST /review | Submit code and action (approved or declined) with bearer and X-Reviewer headers |
| GET /health | Check service availability |

## Evaluation

Run `python -m unittest -v` and `python evaluate.py` after installing the Python dependencies. The 16 handwritten examples include unsupported questions. Extractive mode matched all 16 expected citations or abstentions. These are regression checks on a tiny, known corpus. They do not estimate performance on real customer messages.

The separate local-llm CI job saves llm.json as the generation-evaluation artifact. Compare exact policy matches, completed model calls, accepted responses and fallback counts. The Playwright job checks both the browser and Docker flows, including refresh, review and narrow-screen layout.

## Engineering trade-offs

- **Why retain deterministic actions?** Customer text and model output are untrusted. Python validates the selected order and allowed state transition before changing the simulated queue.
- **What would a real deployment need?** Customer identity and order ownership, distinct reviewer accounts, rate limiting, encrypted storage, retention policies and a durable audit trail. The public simulation deliberately lets one visitor demonstrate both roles.
- **Where can it fail?** Ambiguous questions, unsupported phrasing and multi-intent messages can be misrouted. New chat starts a fresh session without deleting previous SQLite rows. Use fictional data only.

[Harshit Singh Jadon](https://www.linkedin.com/in/jadon-harshit-singh) · [Portfolio](https://jadon0509.github.io/)
