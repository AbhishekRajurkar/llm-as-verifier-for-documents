import re


def run_invoice_oracle(text: str) -> str:
    """Deterministic ground truth: sum line items and compare to stated total."""
    amounts = [float(x) for x in re.findall(r"-\s+.*:\s+\$(\d+\.\d+)", text)]
    total_match = re.search(r"Total Due:\s+\$(\d+\.\d+)", text)

    if not total_match:
        return "ERROR"

    stated_total = float(total_match.group(1))
    calculated_total = sum(amounts)

    return "MATCH" if abs(calculated_total - stated_total) < 0.01 else "MISMATCH"
