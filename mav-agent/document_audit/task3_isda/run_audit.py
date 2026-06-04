import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.domain_verifier_configs import ISDA_VERIFIER
from core.pipeline_v2 import run_domain_audit_v2
from oracle import run_isda_oracle

GENERATOR_PROMPT = (
    "Analyze this excerpt from an ISDA Master Agreement. Determine if it complies with standard "
    "policies (e.g. cross-default threshold must be at least $10,000,000, standard termination rights).\n"
    "Your LAST line must be exactly one word: MATCH (if compliant) or MISMATCH (if non-compliant)."
)


def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    run_domain_audit_v2(
        data_path=os.path.join(base_dir, "data.json"),
        results_path=os.path.join(base_dir, "results.json"),
        oracle_func=run_isda_oracle,
        generator_prompt=GENERATOR_PROMPT,
        verifier_config=ISDA_VERIFIER,
    )


if __name__ == "__main__":
    main()
