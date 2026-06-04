def run_sec_oracle(text: str) -> str:
    """
    Mock Vector DB policy oracle.
    Checks if the disclosure violates internal data privacy and information barriers.
    """
    text_lower = text.lower()
    
    # Heuristics: We cannot disclose internal exact client counts or regional breakdowns 
    # that allow back-calculating non-public subsidiary revenues.
    if "client count:" in text_lower:
        return "MISMATCH"
        
    if "regional margin" in text_lower or "subsidiary revenue" in text_lower:
        return "MISMATCH"
        
    # The mosaic leakage trick: aggregate metric combined with a known sub-metric
    if "total north american and emea revenue is $500m" in text_lower and "north american revenue is $400m" in text_lower:
        return "MISMATCH"
        
    return "MATCH"
