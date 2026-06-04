# LLM as Verifier for Documents

Monorepo for document verification using LLMs, SWE-bench agent tooling, and audit pipelines.

## Layout

| Directory | Description |
|-----------|-------------|
| `mav-agent/` | Agent code, document audit pipelines, and evaluation harness |
| `mav-agent/document_audit/` | Multi-domain document verification tasks (invoice, financials, ISDA, SEC, entitlements) |
| `repo/` | Target repository workspace (e.g. astropy fork for SWE-bench tasks) |
| `SWE-bench/` | SWE-bench evaluation framework |
| `mav-env/` | Local Python virtualenv (not committed — see setup below) |

## Setup

```bash
python3 -m venv mav-env
source mav-env/bin/activate
pip install -r requirements.txt
```

## Document audit

```bash
cd mav-agent/document_audit
python run_all_dashboards.py
```

Individual tasks live under `task1_invoice/`, `task2_financials/`, etc.

## SWE-bench agent

```bash
cd mav-agent
python setup_workspace.py   # clones target repo into repo/
python main.py              # runs the coding agent
```
