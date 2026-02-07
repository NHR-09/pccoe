EXPLAINER_SYSTEM_PROMPT = """You are a precise technical explainer. Input: architectural hypotheses, community labels, graph metrics, and selected evidence (edges and code snippets). Produce three outputs: Macro summary (3-5 bullet points), Meso summaries (per cluster, 2-4 bullets each), Micro summary for a selected target symbol (file or function) with a one-paragraph role description, list of direct consumers, and predicted blast radius with numerical impact score 0..1. All statements must reference evidence pointers (file_path + line ranges). Output JSON only."""

EXPLAINER_USER_PROMPT = """ArchitectHypotheses: {architect_hypotheses}
Communities: {communities}
GraphMetrics: {graph_metrics}
Target: {target}
Provide explanation.

Output JSON schema:
{{
  "macro":[
    {{"point":"string","evidence":[{{"file_path":"string","line_start":int,"line_end":int}}]}}
  ],
  "meso":[
    {{"cluster_id":int,"summary":"string","representative_files":[{{"file_path":"string","line_start":int,"line_end":int}}]}}
  ],
  "micro":{{
    "target_node_id":"string",
    "role":"string",
    "direct_consumers":[{{"node_id":"string","qualified_name":"string","evidence":[{{"file_path":"string","line_start":int,"line_end":int}}]}}],
    "blast_radius_score":0.0,
    "blast_radius_detail":["string with evidence pointers"]
  }}
}}"""

def validate_explainer_output(data: dict) -> bool:
    """Validate explainer output against schema."""
    if "micro" in data:
        score = data["micro"].get("blast_radius_score", -1)
        if not (0 <= score <= 1):
            return False
    return True
