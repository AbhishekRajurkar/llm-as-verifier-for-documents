"""Domain-specific V2 verifier configurations (C criteria per domain)."""

from core.verifier_v2 import VerifierConfig

INVOICE_VERIFIER = VerifierConfig(
    document_label="Invoice",
    criteria=[
        "All line items are correctly identified and individually priced.",
        "Unit conversions and quantity-based pricing (e.g. per dozen, per unit) are applied correctly.",
        "Currency consistency and discount/subtraction lines (e.g. Less:) are handled correctly.",
        "The computed sum correctly compares to the stated Total Due.",
    ],
)

FINANCIALS_VERIFIER = VerifierConfig(
    document_label="Financial Table",
    criteria=[
        "All relevant line items are extracted from the table.",
        "Subtractions (Less:, parentheses, allowances) are subtracted not added.",
        "Cross-footing arithmetic across rows is correct.",
        "The computed total matches the reported Total or Net amount.",
    ],
)

ISDA_VERIFIER = VerifierConfig(
    document_label="ISDA Clause",
    criteria=[
        "Cross-default threshold amounts are interpreted correctly (>= $10M USD standard).",
        "Termination event language is interpreted correctly, including double negatives.",
        "Non-standard or buried compliance exceptions are not missed.",
        "The overall MATCH/MISMATCH compliance conclusion follows from the clause.",
    ],
)

SEC_VERIFIER = VerifierConfig(
    document_label="SEC Disclosure",
    criteria=[
        "No prohibited internal metrics are disclosed (client counts, subsidiary revenue).",
        "No information-barrier or mosaic leakage from combined public figures.",
        "Regional or segment breakdowns do not violate privacy policy.",
        "The overall safe vs violation conclusion is supported by the text.",
    ],
)

ENTITLEMENTS_VERIFIER = VerifierConfig(
    document_label="Access Log",
    criteria=[
        "Permissions align with the user's stated current role.",
        "No excessive privileges for the role (admin, production DB for wrong role).",
        "Group inheritance and legacy access after role transfer are considered.",
        "The overall authorized vs unauthorized conclusion is supported.",
    ],
)

DOMAIN_VERIFIERS = {
    "task1_invoice": INVOICE_VERIFIER,
    "task2_financials": FINANCIALS_VERIFIER,
    "task3_isda": ISDA_VERIFIER,
    "task4_sec": SEC_VERIFIER,
    "task5_entitlements": ENTITLEMENTS_VERIFIER,
}
