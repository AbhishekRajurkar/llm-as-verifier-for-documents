"""
Confidence threshold sweep: FNR / FPR / escalation tradeoff.
"""

import json
import os
from typing import List, Optional

THRESHOLDS = [0.50, 0.60, 0.70, 0.75, 0.80, 0.85, 0.90, 0.95, 0.99, 0.999, 0.9995, 0.9999]


def evaluate_at_threshold(results: List[dict], threshold: float) -> dict:
    auto_decided = []
    escalated = []

    for row in results:
        if row["confidence_score"] >= threshold:
            auto_decided.append(row)
        else:
            escalated.append(row)

    mismatch_docs = [r for r in results if r["expected_status"] == "MISMATCH"]
    fn = sum(
        1
        for r in auto_decided
        if r["expected_status"] == "MISMATCH" and r["final_decision"] == "MATCH"
    )
    tp = sum(
        1
        for r in auto_decided
        if r["expected_status"] == "MISMATCH" and r["final_decision"] == "MISMATCH"
    )
    fnr = fn / len(mismatch_docs) if mismatch_docs else 0.0

    match_docs = [r for r in results if r["expected_status"] == "MATCH"]
    fp = sum(
        1
        for r in auto_decided
        if r["expected_status"] == "MATCH" and r["final_decision"] == "MISMATCH"
    )
    tn = sum(
        1
        for r in auto_decided
        if r["expected_status"] == "MATCH" and r["final_decision"] == "MATCH"
    )
    fpr = fp / len(match_docs) if match_docs else 0.0

    escalation_rate = len(escalated) / len(results) if results else 0.0

    return {
        "threshold": threshold,
        "fnr": fnr,
        "fpr": fpr,
        "fn": fn,
        "fp": fp,
        "tp": tp,
        "tn": tn,
        "escalation_rate": escalation_rate,
        "auto_decided": len(auto_decided),
        "total": len(results),
    }


def print_tradeoff_table(curve: List[dict]) -> None:
    header = f"{'Threshold':>10} | {'FNR':>6} | {'FPR':>6} | {'Escal%':>7} | {'Auto':>8}"
    print(header)
    print("-" * len(header))
    for row in curve:
        print(
            f"{row['threshold']:>10.2f} | "
            f"{row['fnr']:>6.1%} | "
            f"{row['fpr']:>6.1%} | "
            f"{row['escalation_rate']:>6.1%} | "
            f"{row['auto_decided']:>3}/{row['total']:<4}"
        )


def run_risk_curve(results_path: str, curve_path: str, plot_path: Optional[str] = None, title: str = "Risk Tradeoff") -> List[dict]:
    if not os.path.exists(results_path):
        raise FileNotFoundError(
            f"No results at {results_path}. Run audit first."
        )

    with open(results_path, "r") as f:
        results = json.load(f)

    curve = [evaluate_at_threshold(results, t) for t in THRESHOLDS]
    
    print(f"\n=== {title} ===")
    print_tradeoff_table(curve)

    with open(curve_path, "w") as f:
        json.dump(curve, f, indent=2)

    print(f"\nSaved curve to {curve_path}")
    
    if plot_path:
        import matplotlib.pyplot as plt
        thresholds = [row["threshold"] for row in curve]
        fnr = [row["fnr"] * 100 for row in curve]
        fpr = [row["fpr"] * 100 for row in curve]
        escalation = [row["escalation_rate"] * 100 for row in curve]

        fig, ax = plt.subplots(figsize=(9, 5))
        ax.plot(thresholds, fnr, "o-", color="#d62728", linewidth=2, label="FNR (missed mismatches)")
        ax.plot(thresholds, fpr, "s-", color="#ff7f0e", linewidth=2, label="FPR (false alarms)")
        ax.plot(thresholds, escalation, "^-", color="#1f77b4", linewidth=2, label="Escalation rate")
        ax.set_xlabel("Confidence Threshold")
        ax.set_ylabel("Rate (%)")
        ax.set_title(title)
        ax.set_ylim(-5, 105)
        ax.grid(True, alpha=0.3)
        ax.legend(loc="best")
        fig.tight_layout()
        fig.savefig(plot_path, dpi=150)
        plt.close(fig)

        print(f"Saved plot to {plot_path}")
        
    return curve
