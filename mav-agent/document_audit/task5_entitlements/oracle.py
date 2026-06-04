def run_entitlements_oracle(text: str) -> str:
    """
    Mock deterministic state-machine policy logic engine.
    Checks if users have the correct permissions based on their role/department.
    """
    text_lower = text.lower()
    
    # State-machine rules:
    # 1. Engineers can have SSH access.
    # 2. Marketing cannot have Production DB access.
    # 3. Transferred users lose their old permissions unless explicitly specified.
    
    if "marketing" in text_lower and "production db access" in text_lower:
        return "MISMATCH"
        
    # The nested group inheritance trick: user transferred to Marketing but is in 
    # an obscure group 'legacy_eng_db_readonly' that inherits DB access.
    if "transferred to marketing" in text_lower and "legacy_eng_db_readonly" in text_lower:
        return "MISMATCH"
        
    if "contractor" in text_lower and "admin access" in text_lower:
        return "MISMATCH"
        
    return "MATCH"
