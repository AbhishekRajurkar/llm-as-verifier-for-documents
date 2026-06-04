"""
LangGraph audit pipeline V2 — uses full LLM-as-verifier scoring (C, K, G, phi).
"""

import json
import os
from concurrent.futures import ThreadPoolExecutor
from typing import Callable, List, Optional, TypedDict

from langgraph.graph import END, StateGraph
from openai import OpenAI

from core.verifier_v2 import VerifierConfig, verify_candidate_v2

WORKER_BASE_URL = os.environ.get("VLLM_BASE_URL", "http://10.2.0.5:8000/v1")
MODEL = os.environ.get("VLLM_MODEL", "Qwen/Qwen2.5-Coder-32B-Instruct-AWQ")
N_CANDIDATES = int(os.environ.get("N_CANDIDATES", "3"))
MAX_GENERATION_ATTEMPTS = int(os.environ.get("MAX_GENERATION_ATTEMPTS", "3"))
MAX_TOKENS = int(os.environ.get("MAX_TOKENS", "256"))

client = OpenAI(base_url=WORKER_BASE_URL, api_key="empty")


class AuditStateV2(TypedDict):
    document_id: str
    document_text: str
    candidates: List[str]
    verification_results: List[dict]
    selected_candidate_index: int
    final_decision: str
    confidence_score: float
    generator_prompt: str
    verifier_config: VerifierConfig


def _get_explicit_label(candidate_text: str) -> Optional[str]:
    lines = [line.strip() for line in candidate_text.strip().split("\n") if line.strip()]
    if not lines:
        return None
    last_line = lines[-1].upper().strip("*").strip()
    if last_line in ("MATCH", "MISMATCH"):
        return last_line
    return None


def _generate_one_candidate(doc: str, prompt_template: str) -> str:
    prompt = f"{prompt_template}\n\n{doc}"
    last_text = ""
    for _ in range(MAX_GENERATION_ATTEMPTS):
        response = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=MAX_TOKENS,
        )
        last_text = response.choices[0].message.content.strip()
        if _get_explicit_label(last_text):
            return last_text
    return last_text


def generate_candidates(state: AuditStateV2):
    doc = state["document_text"]
    prompt_template = state["generator_prompt"]

    with ThreadPoolExecutor(max_workers=N_CANDIDATES) as pool:
        candidates = list(
            pool.map(lambda _: _generate_one_candidate(doc, prompt_template), range(N_CANDIDATES))
        )

    return {"candidates": candidates}


def _extract_decision(candidate_text: str) -> str:
    label = _get_explicit_label(candidate_text)
    return label if label else "MISMATCH"


def verify_candidates_v2(state: AuditStateV2):
    doc = state["document_text"]
    candidates = state["candidates"]
    config: VerifierConfig = state["verifier_config"]

    verification_results: List[dict] = []
    for candidate in candidates:
        result = verify_candidate_v2(doc, candidate, config)
        result["candidate_label"] = _extract_decision(candidate)
        verification_results.append(result)

    valid_indices = [
        i for i, c in enumerate(candidates) if _get_explicit_label(c) is not None
    ]

    if not valid_indices:
        return {
            "verification_results": verification_results,
            "selected_candidate_index": 0,
            "final_decision": "MISMATCH",
            "confidence_score": 0.0,
        }

    passing = [
        i
        for i in valid_indices
        if verification_results[i]["passes_threshold"]
    ]

    if passing:
        best_index = max(
            passing,
            key=lambda i: verification_results[i]["aggregate_score"],
        )
    else:
        mismatch_indices = [
            i
            for i in valid_indices
            if _extract_decision(candidates[i]) == "MISMATCH"
        ]
        if mismatch_indices:
            best_index = max(
                mismatch_indices,
                key=lambda i: verification_results[i]["aggregate_score"],
            )
        else:
            best_index = max(
                valid_indices,
                key=lambda i: verification_results[i]["aggregate_score"],
            )

    final_decision = _extract_decision(candidates[best_index])
    confidence_score = verification_results[best_index]["aggregate_score"]

    return {
        "verification_results": verification_results,
        "selected_candidate_index": best_index,
        "final_decision": final_decision,
        "confidence_score": confidence_score,
    }


workflow_v2 = StateGraph(AuditStateV2)
workflow_v2.add_node("generator", generate_candidates)
workflow_v2.add_node("verifier", verify_candidates_v2)
workflow_v2.set_entry_point("generator")
workflow_v2.add_edge("generator", "verifier")
workflow_v2.add_edge("verifier", END)
app_v2 = workflow_v2.compile()


def audit_document_v2(
    document_id: str,
    document_text: str,
    generator_prompt: str,
    verifier_config: VerifierConfig,
) -> dict:
    output = app_v2.invoke(
        {
            "document_id": document_id,
            "document_text": document_text,
            "generator_prompt": generator_prompt,
            "verifier_config": verifier_config,
            "candidates": [],
            "verification_results": [],
            "selected_candidate_index": 0,
            "final_decision": "",
            "confidence_score": 0.0,
        }
    )

    selected_idx = output.get("selected_candidate_index", 0)

    return {
        "document_id": document_id,
        "verifier_version": "v2",
        "final_decision": output["final_decision"],
        "confidence_score": output["confidence_score"],
        "candidates": output["candidates"],
        "verification_results": output["verification_results"],
        "selected_candidate_index": selected_idx,
        "verifier_config_summary": (
            output["verification_results"][selected_idx]["config"]
            if output["verification_results"]
            else {
                "C": len(verifier_config.criteria),
                "K": verifier_config.k_repeats,
                "G": len(verifier_config.score_tokens),
            }
        ),
    }


def run_domain_audit_v2(
    data_path: str,
    results_path: str,
    oracle_func: Callable[[str], str],
    generator_prompt: str,
    verifier_config: VerifierConfig,
) -> List[dict]:
    with open(data_path, "r") as f:
        dataset = json.load(f)

    cfg = verifier_config
    print(
        f"V2 Verifier: C={len(cfg.criteria)} criteria, K={cfg.k_repeats} repeats, "
        f"G={len(cfg.score_tokens)} score tokens, aggregation={cfg.aggregation}"
    )

    results = []
    for item in dataset:
        print(f"\n--- Auditing Instance: {item['id']} ---")
        output = audit_document_v2(item["id"], item["text"], generator_prompt, verifier_config)
        oracle_verdict = oracle_func(item["text"])

        selected = output["selected_candidate_index"]
        v_result = output["verification_results"][selected] if output["verification_results"] else {}

        record = {
            **output,
            "expected_status": item["expected_status"],
            "oracle_verdict": oracle_verdict,
            "valid_candidates": sum(
                1 for c in output["candidates"] if _get_explicit_label(c) is not None
            ),
            "criterion_means": v_result.get("criterion_means", {}),
            "passes_threshold": v_result.get("passes_threshold", False),
        }
        results.append(record)

        print(f"Model Final Decision: {output['final_decision']}")
        print(f"V2 Aggregate Score (confidence): {output['confidence_score']:.4f}")
        print(f"Passes threshold ({cfg.pass_threshold}): {record['passes_threshold']}")
        if record["criterion_means"]:
            for crit, score in record["criterion_means"].items():
                short = crit[:60] + ("..." if len(crit) > 60 else "")
                print(f"  - {short}: {score:.3f}")
        print(f"Valid Candidates: {record['valid_candidates']}/{len(output['candidates'])}")
        print(f"Expected Label: {item['expected_status']}")
        print(f"Oracle Ground Truth: {oracle_verdict}")
        if output["final_decision"] == item["expected_status"]:
            print("Status: SUCCESS")
        else:
            print("Status: FAILURE")

    with open(results_path, "w") as f:
        json.dump(results, f, indent=2)

    print(f"\nSaved results to {results_path}")
    return results
