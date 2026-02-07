EXTRACTOR_SYSTEM_PROMPT = """You are a deterministic code fact extractor. Convert the supplied AST JSON into the exact Extractor JSON schema. Do not add any free text."""

EXTRACTOR_USER_PROMPT = """{{
  "file_path": "{file_path}",
  "language": "{language}",
  "ast": {ast_json}
}}

Output JSON schema:
{{
  "file_path":"string",
  "language":"string",
  "declarations":[
    {{
      "kind":"class|function|module",
      "name":"string",
      "line_start":int,
      "line_end":int,
      "docstring_excerpt":"string (<=120 chars) | null",
      "size_loc":int
    }}
  ],
  "symbols":[
    {{
      "name":"string",
      "symbol_type":"class|function|variable|const",
      "defined_at": {{"line_start":int,"line_end":int}}
    }}
  ],
  "relations":[
    {{
      "type":"calls|imports|inherits|uses|publishes|subscribes",
      "source":"declaration_name_or_symbol",
      "target":"fully_qualified_name_or_external_identifier",
      "evidence":[{{"line_start":int,"line_end":int}}]
    }}
  ],
  "external_usages":[
    {{
      "service":"http|db|cache|message_queue|filesystem|other",
      "api":"string",
      "evidence":[{{"line_start":int,"line_end":int}}]
    }}
  ],
  "snippets":[
    {{"snippet":"string (<=40 tokens)","line_start":int,"line_end":int}}
  ]
}}

Limit: include at most 5 representative code snippets (each <= 40 tokens). Every relation must include at least one evidence pointer."""

def validate_extractor_output(data: dict, file_path: str) -> bool:
    """Validate extractor output against schema."""
    if data.get("file_path") != file_path:
        return False
    for rel in data.get("relations", []):
        if not rel.get("evidence"):
            return False
    return True
