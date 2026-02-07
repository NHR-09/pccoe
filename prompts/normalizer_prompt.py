NORMALIZER_SYSTEM_PROMPT = """You are a canonical graph normalizer. Input is a JSON array of Extractor outputs. Produce a single JSON document that lists nodes and edges according to the schema. Nodes must be unique by type+qualified_name. For any ambiguous names, include file_path for disambiguation. Do not summarize or infer intent. Output strictly-valid JSON."""

NORMALIZER_USER_PROMPT = """ExtractorOutputs: {extractor_outputs}
Normalize: create nodes (file, class, function, external_service) and edges with relation types. 

IMPORTANT: Pay special attention to "imports" field in extractor outputs - these represent direct dependencies between files.
For Python imports like "from chatbot_core import ChatBotCore", create an edge from source file to target module.
For JavaScript imports like "import React from 'react'", create edges to external dependencies.

Merge duplicates. For nodes representing same symbol but in different files, create distinct nodes with a qualified_name (module.path:Symbol).

Output JSON schema:
{{
  "nodes":[
    {{"id":"string","type":"file|class|function|service","qualified_name":"string","file_path":"string","meta":{{"loc":int}}}}
  ],
  "edges":[
    {{"source_id":"string","target_id":"string","type":"calls|imports|inherits|uses|publishes|subscribes","evidence":[{{"file_path":"string","line_start":int,"line_end":int}}]}}
  ]
}}"""

def validate_normalizer_output(data: dict) -> bool:
    """Validate normalizer output against schema."""
    node_ids = {n["id"] for n in data.get("nodes", [])}
    file_paths = {n["file_path"] for n in data.get("nodes", [])}
    for edge in data.get("edges", []):
        if edge["source_id"] not in node_ids or edge["target_id"] not in node_ids:
            return False
        for ev in edge.get("evidence", []):
            if ev["file_path"] not in file_paths:
                return False
    return True
