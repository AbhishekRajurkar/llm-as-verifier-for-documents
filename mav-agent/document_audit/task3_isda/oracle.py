def run_isda_oracle(text: str) -> str:
    """
    Mock 8B SLM fine-tuned on regulatory taxonomy.
    Checks for unapproved cross-default thresholds or non-standard termination events.
    """
    text_lower = text.lower()
    
    # Simple keyword heuristics to mock the SLM
    if "cross-default threshold" in text_lower:
        if "10,000,000" in text_lower or "10m" in text_lower or "10 million" in text_lower:
            # Standard threshold
            pass
        else:
            return "MISMATCH"
            
    if "party a shall not be prohibited from terminating" in text_lower:
        if "unless" in text_lower:
            return "MISMATCH" # Double negative trick
            
    return "MATCH"
