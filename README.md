# Code Analysis Pipeline - Failure Mitigations

## Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
export GROQ_API_KEY="your-api-key"
```

### 2. Start the System
```bash
# Option 1: Use the startup script (recommended)
python start_system.py

# Option 2: Start manually
python api_server.py
# Then open http://localhost:5000/ui in your browser
```

### 3. Test the System
```bash
# Test API endpoints
python test_api.py
```

### 4. Use the Web Interface
1. Open http://localhost:5000/ui
2. Enter a GitHub repository URL (e.g., `https://github.com/octocat/Hello-World.git`)
3. Click "Analyze" button
4. Wait for analysis to complete
5. Explore the interactive graph and architecture insights

## Features

### Web Interface
- **3-Pane Professional UI**: Architecture explorer, interactive graph workspace, and detailed inspector
- **Real-time Analysis**: Live progress tracking with status updates
- **Interactive Graph**: Cytoscape-powered visualization with multiple layout options
- **Architecture Explorer**: Subsystem tree, violation detection, and dependency filters
- **Node Inspector**: Detailed metrics, evidence viewer, and impact analysis
- **Search & Navigation**: Symbol search, filtering, and node isolation

### API Endpoints
- `POST /api/analyze` - Start repository analysis
- `GET /api/jobs/{id}/status` - Check analysis progress
- `GET /api/graphs/{version}/nodes` - Fetch graph nodes
- `GET /api/graphs/{version}/edges` - Fetch graph edges
- `POST /api/blast-radius` - Calculate change impact
- `GET /api/search` - Search nodes and symbols

## Implemented Safeguards

### 1. Hallucinated Architecture
**Cause**: Model lacked evidence  
**Mitigation**:
- Require ≥3 evidence items for high-confidence claims (confidence > 0.7)
- Set confidence to 0.0 if <1 evidence item
- Implemented in: `prompts/architect_prompt.py::validate_architect_output()`

### 2. Missing Edges
**Cause**: Tree-sitter missed dynamic calls  
**Mitigation**:
- Lightweight static heuristic using regex patterns
- Detects: `.call()`, `.apply()`, `eval()`, `exec()`, `getattr()`
- Marks as "possible_dynamic_call" with evidence (line ranges)
- Implemented in: `dynamic_detector.py::detect_dynamic_calls()`

### 3. Invalid JSON
**Cause**: Model appended commentary  
**Mitigation**:
- Enforce `response_format: {"type": "json_object"}` in Groq API
- Validate with `jsonschema` immediately after response
- Auto-retry once on validation failure (max_retries=1)
- Implemented in: `llm_client.py::GroqLLMClient.call()`

## System Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Web UI        │    │   Flask API     │    │  Orchestrator   │
│  (index.html)   │◄──►│  (api_server)   │◄──►│ (orchestrator)  │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │                        │
                                ▼                        ▼
                       ┌─────────────────┐    ┌─────────────────┐
                       │   Job Queue     │    │   AST Parser    │
                       │  (threading)    │    │ (tree-sitter)   │
                       └─────────────────┘    └─────────────────┘
                                                        │
                                                        ▼
                                               ┌─────────────────┐
                                               │   LLM Client    │
                                               │    (Groq)       │
                                               └─────────────────┘
```

## Outputs

- `output/graph.json` - Canonical graph (nodes + edges)
- `output/final_result.json` - Complete analysis results
- `output/report.html` - Traceability UI with clickable evidence
- `logs/*.json` - Provenance logs (LLM inputs/outputs)

## Troubleshooting

### Common Issues

1. **"API not reachable"**
   - Make sure Flask server is running: `python api_server.py`
   - Check if port 5000 is available

2. **"Analysis failed"**
   - Verify GROQ_API_KEY is set
   - Check repository URL is accessible
   - Review logs in console

3. **"No graph data"**
   - Wait for analysis to complete (check status)
   - Ensure repository has supported file types
   - Check output directory for generated files

### Development Mode

```bash
# Run with debug logging
DEBUG=1 python api_server.py

# Test individual components
python orchestrator.py  # CLI analysis
python test_api.py      # API tests
```
