"""
LLM-as-Verifier V2: full probabilistic scoring framework.

Parameters:
  C = len(criteria)           — number of evaluation criteria
  K = k_repeats               — repeated verifications per criterion
  G = len(score_tokens)       — discrete score token granularity
  phi(v_g)                    — maps each score token to [0, 1]
  p_theta(v_g | t, c, tau)    — from vLLM top_logprobs over V_score
  E[phi(V)] = sum_g p_theta(v_g) * phi(v_g)  — expected score per (c, k)
"""

from __future__ import annotations

import math
import os
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Dict, List, Literal, Optional, Tuple

from openai import OpenAI

WORKER_BASE_URL = os.environ.get("VLLM_BASE_URL", "http://10.2.0.5:8000/v1")
MODEL = os.environ.get("VLLM_MODEL", "Qwen/Qwen2.5-Coder-32B-Instruct-AWQ")

DEFAULT_SCORE_TOKENS = ["1", "2", "3", "4", "5"]
DEFAULT_PHI = {"1": 0.0, "2": 0.25, "3": 0.5, "4": 0.75, "5": 1.0}

client = OpenAI(base_url=WORKER_BASE_URL, api_key="empty")

AggregationMode = Literal["min", "mean"]


@dataclass
class VerifierConfig:
    """Domain verifier specification."""

    criteria: List[str]
    document_label: str = "Document"
    k_repeats: int = int(os.environ.get("VERIFIER_K", "3"))
    score_tokens: List[str] = field(default_factory=lambda: list(DEFAULT_SCORE_TOKENS))
    phi: Dict[str, float] = field(default_factory=lambda: dict(DEFAULT_PHI))
    aggregation: AggregationMode = "min"
    temperature: float = float(os.environ.get("VERIFIER_TEMPERATURE", "0.3"))
    top_logprobs: int = int(os.environ.get("VERIFIER_TOP_LOGPROBS", "20"))
    pass_threshold: float = float(os.environ.get("VERIFIER_PASS_THRESHOLD", "0.75"))


CRITERION_PROMPT = """You are an audit verifier. Score how well the candidate analysis satisfies ONE criterion.

Criterion:
{criterion}

{document_label}:
{doc}

Candidate Analysis:
{candidate}

Respond with exactly one score token from this set: {score_token_list}
5 = fully satisfies criterion, 1 = completely fails criterion.

Score:"""


def _normalize_token(token: str) -> str:
    return token.strip().strip('"').strip("'")


def _collect_score_logprobs(choice) -> Dict[str, float]:
    """Collect log p(v_g) for tokens in the model response."""
    logprobs_by_token: Dict[str, float] = {}

    if choice.logprobs and choice.logprobs.content:
        first = choice.logprobs.content[0]
        sampled = _normalize_token(first.token)
        logprobs_by_token[sampled] = first.logprob
        if first.top_logprobs:
            for entry in first.top_logprobs:
                tok = _normalize_token(entry.token)
                logprobs_by_token.setdefault(tok, entry.logprob)

    return logprobs_by_token


def expected_phi_score(
    logprobs_by_token: Dict[str, float],
    score_tokens: List[str],
    phi: Dict[str, float],
) -> Tuple[float, Dict[str, float]]:
    """
    Compute E[phi(V)] = sum_{v_g in V_score} p_theta(v_g) * phi(v_g)
    renormalized over score tokens present in the logprob bundle.
    """
    filtered = {
        tok: lp for tok, lp in logprobs_by_token.items() if tok in score_tokens
    }
    if not filtered:
        return 0.0, {}

    max_lp = max(filtered.values())
    unnorm = {tok: math.exp(lp - max_lp) for tok, lp in filtered.items()}
    total = sum(unnorm.values())
    probs = {tok: val / total for tok, val in unnorm.items()}
    score = sum(probs[tok] * phi[tok] for tok in probs)
    return score, probs


def _verify_one(
    doc: str,
    candidate: str,
    criterion: str,
    config: VerifierConfig,
    replicate: int,
) -> dict:
    prompt = CRITERION_PROMPT.format(
        criterion=criterion,
        document_label=config.document_label,
        doc=doc,
        candidate=candidate,
        score_token_list=", ".join(config.score_tokens),
    )

    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=config.temperature,
        max_tokens=1,
        logprobs=True,
        top_logprobs=config.top_logprobs,
    )

    choice = response.choices[0]
    sampled = _normalize_token(choice.message.content or "")
    logprobs_by_token = _collect_score_logprobs(choice)
    expected, probs = expected_phi_score(
        logprobs_by_token, config.score_tokens, config.phi
    )

    return {
        "criterion": criterion,
        "replicate": replicate,
        "sampled_token": sampled,
        "expected_score": expected,
        "token_probs": probs,
    }


def verify_candidate_v2(doc: str, candidate: str, config: VerifierConfig) -> dict:
    """
    Full V2 verification for one candidate: C criteria x K replicates.
    Returns aggregated scores and detailed trace.
    """
    jobs = [
        (criterion, k)
        for criterion in config.criteria
        for k in range(config.k_repeats)
    ]

    max_workers = min(len(jobs), int(os.environ.get("VERIFIER_MAX_WORKERS", "12")))
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        details = list(
            pool.map(
                lambda args: _verify_one(doc, candidate, args[0], config, args[1]),
                jobs,
            )
        )

    criterion_scores: Dict[str, List[float]] = {c: [] for c in config.criteria}
    for row in details:
        criterion_scores[row["criterion"]].append(row["expected_score"])

    criterion_means = {
        c: sum(scores) / len(scores) for c, scores in criterion_scores.items()
    }

    if config.aggregation == "min":
        aggregate_score = min(criterion_means.values()) if criterion_means else 0.0
    else:
        aggregate_score = (
            sum(criterion_means.values()) / len(criterion_means)
            if criterion_means
            else 0.0
        )

    passes = all(score >= config.pass_threshold for score in criterion_means.values())

    return {
        "aggregate_score": aggregate_score,
        "criterion_means": criterion_means,
        "passes_threshold": passes,
        "details": details,
        "config": {
            "C": len(config.criteria),
            "K": config.k_repeats,
            "G": len(config.score_tokens),
            "aggregation": config.aggregation,
            "pass_threshold": config.pass_threshold,
        },
    }
