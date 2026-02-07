# Integration Checklist

## Pipeline Steps

### 1. Extract ASTs with tree-sitter
- [ ] Install tree-sitter parsers for target languages
- [ ] Parse each source file to AST JSON
- [ ] Store AST exports for LLM consumption
- **Implementation**: `orchestrator.py::parse_to_ast()`

### 2. Run Extractor LLM on each AST export
- [ ] Format AST as JSON input to Extractor prompt
- [ ] Call Groq API with temperature=0.0, max_tokens=512
- [ ] Validate output with `validate_extractor_output()`
- [ ] Augment with dynamic call detection
- [ ] Parallelize across files (ThreadPoolExecutor)
- **Implementation**: `orchestrator.py::call_extractor_llm()`

### 3. Normalize via Graph Builder prompt
- [ ] Aggregate all Extractor outputs
- [ ] Call Normalizer LLM to create canonical nodes/edges
- [ ] Validate with `validate_normalizer_output()`
- [ ] Ensure unique nodes by type+qualified_name
- **Implementation**: `orchestrator.py::call_normalizer_llm()`

### 4. Insert into Neo4j and compute NetworkX metrics
- [ ] Save graph to `output/graph.json`
- [ ] Load into NetworkX DiGraph
- [ ] Compute: fan-in, fan-out, betweenness centrality
- [ ] Detect: strongly connected components, communities
- **Implementation**: `orchestrator.py::run_graph_analysis()`

### 5. Run Graph Analyzer prompt to label clusters
- [ ] Pass computed metrics to Analyzer LLM
- [ ] Generate labels for each community (≤120 chars)
- [ ] Identify top-10 high-risk nodes
- [ ] Validate risk scores (0-1 range)
- **Implementation**: `orchestrator.py::call_analyzer_llm()`

### 6. Run Architect prompt with top evidence subset
- [ ] Sample up to 20 edges with evidence
- [ ] Pass graph summary + evidence to Architect LLM
- [ ] Infer architectural styles with confidence scores
- [ ] Detect violations with evidence citations
- [ ] Validate: ≥3 evidence for confidence > 0.7
- **Implementation**: `orchestrator.py::call_architect_llm()`

### 7. Run Explainer prompt for UI output and change impact
- [ ] Pass architecture + communities + metrics to Explainer LLM
- [ ] Generate macro/meso/micro explanations
- [ ] Compute blast radius for target node
- [ ] Validate blast_radius_score (0-1 range)
- **Implementation**: `orchestrator.py::call_explainer_llm()`

### 8. Render in React/Cytoscape and include clickable evidence links
- [ ] Generate HTML report with `ui_generator.py`
- [ ] Include clickable file:line anchors for all evidence
- [ ] Display violations, risks, and architectural insights
- [ ] Optional: Build React frontend with Cytoscape.js for graph visualization
- **Implementation**: `ui_generator.py::generate_traceability_html()`

## Validation Points

- ✓ JSON schema validation at each LLM call
- ✓ Evidence-first: all claims cite file_path + line ranges
- ✓ Auto-retry once on validation failure
- ✓ Provenance logging to `logs/` directory

## Outputs

- `output/graph.json` - Canonical graph
- `output/final_result.json` - Complete analysis
- `output/report.html` - Traceability UI
- `logs/*.json` - LLM call provenance

## Quick Start

```bash
pip install -r requirements.txt
export GROQ_API_KEY="your-api-key"
python orchestrator.py
```
