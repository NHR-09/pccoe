import json
from pathlib import Path
from typing import Dict, Any
import shutil

def generate_traceability_html(result: Dict[str, Any], output_path: str = "output/report.html") -> None:
    """Generate HTML report with clickable file+line anchors."""
    output_dir = Path(output_path).parent
    output_dir.mkdir(exist_ok=True)
    
    # Copy template files
    template_dir = Path(__file__).parent / "templates"
    if template_dir.exists():
        for file in ["report.html", "report.css", "report.js"]:
            src = template_dir / file
            if src.exists():
                shutil.copy(src, output_dir / file)
    
    # Save data for JavaScript to load
    with open(output_dir / "final_result.json", "w") as f:
        json.dump(result, f, indent=2)
