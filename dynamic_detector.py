import re
from typing import List, Dict, Any
from pathlib import Path

def detect_dynamic_calls(file_path: str) -> List[Dict[str, Any]]:
    """Detect dynamic call patterns missed by tree-sitter."""
    patterns = [
        (r'\.call\(', 'dynamic_call'),
        (r'\.apply\(', 'dynamic_apply'),
        (r'eval\(', 'eval_call'),
        (r'exec\(', 'exec_call'),
        (r'getattr\(', 'dynamic_getattr')
    ]
    
    results = []
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            for line_num, line in enumerate(lines, 1):
                for pattern, call_type in patterns:
                    if re.search(pattern, line):
                        results.append({
                            "type": "possible_dynamic_call",
                            "call_type": call_type,
                            "file_path": file_path,
                            "line_start": line_num,
                            "line_end": line_num,
                            "snippet": line.strip()[:80]
                        })
    except Exception:
        pass
    return results
