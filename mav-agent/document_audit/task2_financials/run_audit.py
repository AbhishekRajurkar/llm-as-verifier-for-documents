import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.domain_verifier_configs import FINANCIALS_VERIFIER
from core.pipeline_v2 import run_domain_audit_v2
from oracle import run_financials_oracle

GENERATOR_PROMPT = (
    "Analyze this financial statement table. Extract line items, perform cross-footing "
    "(sum them up accounting for subtractions like 'Less:'), and compare the computed sum "
    "to the reported Total or Net amount.\n"
    "Your LAST line must be exactly one word: MATCH or MISMATCH."
)


def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    run_domain_audit_v2(
        data_path=os.path.join(base_dir, "data.json"),
        results_path=os.path.join(base_dir, "results.json"),
        oracle_func=run_financials_oracle,
        generator_prompt=GENERATOR_PROMPT,
        verifier_config=FINANCIALS_VERIFIER,
    )


if __name__ == "__main__":
    main()
