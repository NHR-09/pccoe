ARCHITECT_SYSTEM_PROMPT = """You are an evidence-first architecture reasoner. Output exactly the specified JSON."""

ARCHITECT_USER_PROMPT = """{{
  "graph_summary": {graph_summary},
  "evidence_samples": {evidence_samples},
  "task": "infer architecture and violations"
}}

Infer one or more architectural styles (Layered, Hexagonal, Event-driven, MVC, Microservice, etc.), list confidence (0-1), enumerate 1) core boundaries, 2) top 5 architectural violations, and 3) mitigation suggestions. Each inference or violation MUST cite at least one piece of evidence (file_path + line_start + line_end). If evidence is insufficient, state "insufficient evidence".

Output JSON schema:
{{
  "architectural_hypotheses":[
    {{
      "style":"Layered|Hexagonal|Event-driven|MVC|Microservice|Other",
      "confidence":0.0,
      "evidence":[{{"file_path":"string","line_start":int,"line_end":int,"note":"string"}}]
    }}
  ],
  "boundaries":[
    {{"name":"string","cluster_node_ids":["string"],"representative_files":[{{"file_path":"string","line_start":int,"line_end":int}}]}}
  ],
  "violations":[
    {{"type":"layer_violation|god_class|infrastructure_leak|circular_dependency|other",
     "description":"string",
     "evidence":[{{"file_path":"string","line_start":int,"line_end":int}}]
    }}
  ],
  "mitigations":[
    {{"violation_index":int,"suggestion":"string","cost_estimate":"low|medium|high"}}
  ]
}}

Validation: Every hypothesis must include at least one evidence item. If confidence > 0.7, require at least 3 distinct evidence items."""

def validate_architect_output(data: dict) -> bool:
    """Validate architect output against schema."""
    for hyp in data.get("architectural_hypotheses", []):
        if not hyp.get("evidence"):
            return False
        # Require ≥3 evidence items for high-confidence claims
        if hyp.get("confidence", 0) > 0.7 and len(hyp["evidence"]) < 3:
            return False
        # Set confidence to 0 if <1 evidence item
        if len(hyp["evidence"]) < 1:
            hyp["confidence"] = 0.0
    for viol in data.get("violations", []):
        if not viol.get("evidence"):
            return False
    return True
