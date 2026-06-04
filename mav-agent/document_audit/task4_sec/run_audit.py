import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.domain_verifier_configs import SEC_VERIFIER
from core.pipeline_v2 import run_domain_audit_v2
from oracle import run_sec_oracle

GENERATOR_PROMPT = (
    "Analyze this SEC disclosure text. Determine if it violates internal data privacy "
    "or information barrier policies (e.g., disclosing client counts, or mosaic data leakage).\n"
    "Your LAST line must be exactly one word: MATCH (if safe) or MISMATCH (if policy violation)."
)


def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    run_domain_audit_v2(
        data_path=os.path.join(base_dir, "data.json"),
        results_path=os.path.join(base_dir, "results.json"),
        oracle_func=run_sec_oracle,
        generator_prompt=GENERATOR_PROMPT,
        verifier_config=SEC_VERIFIER,
    )


if __name__ == "__main__":
    main()
