import json
import re

def run_financials_oracle(text: str) -> str:
    """
    Mock programmatic Pandas/NumPy oracle for cross-footing tables.
    Returns 'MATCH', 'MISMATCH', or 'ERROR'.
    """
    try:
        lines = text.strip().split('\n')
        total = 0.0
        reported_total = None
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Simple heuristic for oracle
            if 'Total' in line or 'Net' in line:
                m = re.search(r'\$?([\d,]+\.?\d*)', line)
                if m:
                    reported_total = float(m.group(1).replace(',', ''))
            else:
                # Add or subtract based on "Less:"
                m = re.search(r'\$?([\d,]+\.?\d*)', line)
                if m:
                    val = float(m.group(1).replace(',', ''))
                    if 'Less:' in line or '(' in line:
                        total -= val
                    else:
                        total += val
                        
        if reported_total is None:
            return "ERROR"
            
        if abs(total - reported_total) < 0.01:
            return "MATCH"
        else:
            return "MISMATCH"
    except Exception:
        return "ERROR"
