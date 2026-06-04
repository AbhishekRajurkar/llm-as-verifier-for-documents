# LLM as Verifier for Documents

Monorepo for document verification using LLMs, SWE-bench agent tooling, and audit pipelines.

## Layout

| Directory | Description |
|-----------|-------------|
| `mav-agent/` | Agent code, document audit pipelines, and evaluation harness |
| `mav-agent/document_audit/` | Multi-domain document verification tasks (invoice, financials, ISDA, SEC, entitlements) |
| `repo/` | Target repository workspace (e.g. astropy fork for SWE-bench tasks) |
| `SWE-bench/` | SWE-bench evaluation framework |
| `mav-env/` | Local Python virtualenv (not committed — created during setup) |

## Run this code in the future

### 1. Clone the repo

```bash
git clone https://github.com/AbhishekRajurkar/llm-as-verifier-for-documents.git
cd llm-as-verifier-for-documents
```

### 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env` and set at minimum:

```bash
WORKSPACE_DIR=/absolute/path/to/llm-as-verifier-for-documents
VLLM_BASE_URL=http://your-vllm-host:8000/v1
```

`WORKSPACE_DIR` must be the **absolute path** to the cloned repo root. All other paths (`repo/`, `mav-env/`) are derived from it automatically.

Optional overrides:

```bash
VLLM_MODEL=Qwen/Qwen2.5-Coder-32B-Instruct-AWQ
VLLM_API_KEY=empty
```

Never commit `.env` — it is gitignored. Use `.env.example` as the template.

### 3. Create a virtualenv and install dependencies

```bash
python3 -m venv mav-env
source mav-env/bin/activate
pip install -r requirements.txt
pip install -e ./repo   # only needed for the SWE-bench coding agent
```

### 4. Start vLLM (required)

This project expects a running [vLLM](https://docs.vllm.ai/) server with an OpenAI-compatible API. Point `VLLM_BASE_URL` in `.env` at that server before running any pipeline.

Example (on your GPU machine):

```bash
vllm serve Qwen/Qwen2.5-Coder-32B-Instruct-AWQ --host 0.0.0.0 --port 8000
```

### 5. Run the document audit pipelines

From the repo root:

```bash
source mav-env/bin/activate
cd mav-agent/document_audit
python run_all_dashboards.py
```

Run a single task:

```bash
cd mav-agent/document_audit/task1_invoice
python run_audit.py
```

Available tasks: `task1_invoice/`, `task2_financials/`, `task3_isda/`, `task4_sec/`, `task5_entitlements/`.

Results are written to each task's `results.json` and `risk_curve.json`.

### 6. Run the SWE-bench coding agent (optional)

This uses the agent in `mav-agent/` to fix a bug from the SWE-bench Lite dataset against the target repo in `repo/`.

```bash
source mav-env/bin/activate
cd mav-agent
python setup_workspace.py   # resets repo/ to the SWE-bench issue commit
python main.py              # runs the LangGraph agent loop
```

Requires Docker (for test verification) and a running vLLM server.

---

## Environment variables

| Variable | Required | Description |
|----------|----------|-------------|
| `WORKSPACE_DIR` | Yes | Absolute path to this monorepo root |
| `VLLM_BASE_URL` | Yes | vLLM OpenAI-compatible API endpoint (e.g. `http://localhost:8000/v1`) |
| `VLLM_MODEL` | No | Model name served by vLLM (default: `Qwen/Qwen2.5-Coder-32B-Instruct-AWQ`) |
| `VLLM_API_KEY` | No | API key for vLLM (default: `empty`) |

Configuration is loaded by `mav-agent/config.py` via [python-dotenv](https://github.com/theskumar/python-dotenv).

## Document audit

```bash
cd mav-agent/document_audit
python run_all_dashboards.py
```

Individual tasks live under `task1_invoice/`, `task2_financials/`, etc.

## SWE-bench agent

```bash
cd mav-agent
python setup_workspace.py   # clones/resets target repo into repo/
python main.py              # runs the coding agent
```
