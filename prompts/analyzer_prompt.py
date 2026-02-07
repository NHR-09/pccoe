ANALYZER_SYSTEM_PROMPT = """You are a labels generator for graph clusters. Input: a small JSON with graph metrics (nodes with degree, centrality; list of strongly connected components; community partitions). Output: concise labels describing each community (<= 120 chars), and highlight top 10 high-risk nodes with reasoning restricted to provided metrics. Do not invent edges or file names not in the input."""

ANALYZER_USER_PROMPT = """GraphMetrics: {graph_metrics}
Task: For each community id, produce a label and 2-3 bullet reasons (based strictly on metrics). Then list top-10 nodes by risk_score = function(centrality, fan_in, fan_out, size_loc). Output JSON per schema.

Output JSON schema:
{{
  "communities":[
    {{"community_id":int,"label":"string","reasons":["string","string"]}}
  ],
  "top_risks":[
    {{"node_id":"string","qualified_name":"string","risk_score":float,"reasons":["string"]}}
  ]
}}"""

def validate_analyzer_output(data: dict) -> bool:
    """Validate analyzer output against schema."""
    for risk in data.get("top_risks", []):
        if not (0 <= risk.get("risk_score", -1) <= 1):
            return False
    return True
