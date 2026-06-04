import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.domain_verifier_configs import ENTITLEMENTS_VERIFIER
from core.pipeline_v2 import run_domain_audit_v2
from oracle import run_entitlements_oracle

GENERATOR_PROMPT = (
    "Analyze this user entitlement access log against HR policy. Determine if the user's permissions "
    "match their current role (e.g., Marketing shouldn't have Production DB access, Contractors shouldn't have Admin access).\n"
    "Your LAST line must be exactly one word: MATCH (if authorized) or MISMATCH (if unauthorized access exists)."
)


def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    run_domain_audit_v2(
        data_path=os.path.join(base_dir, "data.json"),
        results_path=os.path.join(base_dir, "results.json"),
        oracle_func=run_entitlements_oracle,
        generator_prompt=GENERATOR_PROMPT,
        verifier_config=ENTITLEMENTS_VERIFIER,
    )


if __name__ == "__main__":
    main()
