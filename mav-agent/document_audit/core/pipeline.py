import json
import math
import os
from concurrent.futures import ThreadPoolExecutor
from typing import Callable, List, Optional, TypedDict

from langgraph.graph import END, StateGraph
from openai import OpenAI

WORKER_BASE_URL = os.environ.get("VLLM_BASE_URL", "http://10.2.0.5:8000/v1")
MODEL = os.environ.get("VLLM_MODEL", "Qwen/Qwen2.5-Coder-32B-Instruct-AWQ")
N_CANDIDATES = int(os.environ.get("N_CANDIDATES", "3"))
MAX_GENERATION_ATTEMPTS = int(os.environ.get("MAX_GENERATION_ATTEMPTS", "3"))
MAX_TOKENS = int(os.environ.get("MAX_TOKENS", "256"))

client = OpenAI(base_url=WORKER_BASE_URL, api_key="empty")


class AuditState(TypedDict):
    document_id: str
    document_text: str
    candidates: List[str]
    verdicts: List[str]
    confidences: List[float]
    final_decision: str
    confidence_score: float
    generator_prompt: str
    verifier_prompt_template: str


def _get_explicit_label(candidate_text: str) -> Optional[str]:
    """Return MATCH/MISMATCH only if the last non-empty line is an explicit label."""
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


def generate_candidates(state: AuditState):
    """Sampler node: generate N independent candidate analyses in parallel."""
    doc = state["document_text"]
    prompt_template = state["generator_prompt"]

    with ThreadPoolExecutor(max_workers=N_CANDIDATES) as pool:
        candidates = list(pool.map(lambda _: _generate_one_candidate(doc, prompt_template), range(N_CANDIDATES)))

    return {"candidates": candidates}


def _verify_one_candidate(doc: str, candidate: str, verifier_prompt_template: str):
    verifier_prompt = verifier_prompt_template.format(doc=doc, candidate=candidate)

    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": verifier_prompt}],
        temperature=0.0,
        max_tokens=1,
        logprobs=True,
        top_logprobs=5,
    )

    choice = response.choices[0]
    verdict = (choice.message.content or "").strip().upper()

    confidence = 0.0
    if choice.logprobs and choice.logprobs.content:
        confidence = math.exp(choice.logprobs.content[0].logprob)

    return verdict, confidence


def _extract_decision(candidate_text: str) -> str:
    """Extract decision only from an explicit final-line label."""
    label = _get_explicit_label(candidate_text)
    return label if label else "MISMATCH"


def verify_candidates(state: AuditState):
    """Verifier node: score each candidate with token logprobs."""
    doc = state["document_text"]
    candidates = state["candidates"]
    verifier_prompt_template = state["verifier_prompt_template"]

    verdicts: List[str] = []
    confidences: List[float] = []

    for candidate in candidates:
        verdict, confidence = _verify_one_candidate(doc, candidate, verifier_prompt_template)
        verdicts.append(verdict)
        confidences.append(confidence)

    valid_indices = [i for i, c in enumerate(candidates) if _get_explicit_label(c) is not None]

    if not valid_indices:
        # No well-formed candidates — force low confidence so risk curve escalates
        return {
            "verdicts": verdicts,
            "confidences": confidences,
            "final_decision": "MISMATCH",
            "confidence_score": 0.0,
        }

    yes_indices = [i for i in valid_indices if verdicts[i] == "YES"]
    if yes_indices:
        best_index = max(yes_indices, key=lambda i: confidences[i])
    else:
        mismatch_indices = [
            i for i in valid_indices if _extract_decision(candidates[i]) == "MISMATCH"
        ]
        if mismatch_indices:
            best_index = max(mismatch_indices, key=lambda i: confidences[i])
        else:
            best_index = max(valid_indices, key=lambda i: confidences[i])

    final_decision = _extract_decision(candidates[best_index])

    return {
        "verdicts": verdicts,
        "confidences": confidences,
        "final_decision": final_decision,
        "confidence_score": confidences[best_index],
    }


workflow = StateGraph(AuditState)
workflow.add_node("generator", generate_candidates)
workflow.add_node("verifier", verify_candidates)
workflow.set_entry_point("generator")
workflow.add_edge("generator", "verifier")
workflow.add_edge("verifier", END)
app = workflow.compile()


def audit_document(document_id: str, document_text: str, generator_prompt: str, verifier_prompt_template: str) -> dict:
    output = app.invoke(
        {
            "document_id": document_id,
            "document_text": document_text,
            "generator_prompt": generator_prompt,
            "verifier_prompt_template": verifier_prompt_template,
            "candidates": [],
            "verdicts": [],
            "confidences": [],
            "final_decision": "",
            "confidence_score": 0.0,
        }
    )
    return {
        "document_id": document_id,
        "final_decision": output["final_decision"],
        "confidence_score": output["confidence_score"],
        "candidates": output["candidates"],
        "verdicts": output["verdicts"],
        "confidences": output["confidences"],
    }


def run_domain_audit(
    data_path: str,
    results_path: str,
    oracle_func: Callable[[str], str],
    generator_prompt: str,
    verifier_prompt_template: str
) -> List[dict]:
    with open(data_path, "r") as f:
        dataset = json.load(f)

    results = []
    for item in dataset:
        print(f"\n--- Auditing Instance: {item['id']} ---")
        output = audit_document(item["id"], item["text"], generator_prompt, verifier_prompt_template)
        oracle_verdict = oracle_func(item["text"])

        record = {
            **output,
            "expected_status": item["expected_status"],
            "oracle_verdict": oracle_verdict,
            "valid_candidates": sum(
                1 for c in output["candidates"] if _get_explicit_label(c) is not None
            ),
        }
        results.append(record)

        print(f"Model Final Decision: {output['final_decision']}")
        print(f"Model Verifier Confidence: {output['confidence_score']:.4f}")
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
