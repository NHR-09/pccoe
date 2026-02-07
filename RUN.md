# How to Run the Code Analysis Pipeline

## Prerequisites

- Python 3.8 or higher
- Groq API key (get from https://console.groq.com)

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment

Copy the example environment file and add your API key:

```bash
# On Windows
copy .env.example .env

# On Unix/Linux/macOS
cp .env.example .env
```

Edit `.env` and replace `your-groq-api-key-here` with your actual Groq API key:

```
GROQ_API_KEY=gsk_your_actual_api_key_here
```

## Running the Pipeline

### Basic Usage

Analyze a repository:

```bash
python orchestrator.py
```

By default, it analyzes the `./repo` directory. To analyze a different directory, modify the last line in `orchestrator.py`:

```python
orchestrator = CodeAnalysisOrchestrator("./your-repo-path")
```

### What Happens

The pipeline will:

1. **Detect languages** - Scans for .py, .js, .java, .cpp, .c, .go, .rs files
2. **Parse ASTs** - Extracts abstract syntax trees using tree-sitter
3. **Extract facts** - LLM extracts entities, relations, and evidence (parallel)
4. **Normalize graph** - Creates canonical nodes and edges
5. **Analyze graph** - Computes metrics, clusters, and risk scores
6. **Infer architecture** - Identifies architectural patterns and violations
7. **Generate explanations** - Creates macro/meso/micro explanations with impact analysis
8. **Render UI** - Generates HTML report with clickable evidence

## Outputs

After running, check these files:

- `output/graph.json` - Canonical graph structure (nodes + edges)
- `output/final_result.json` - Complete analysis results
- `output/report.html` - **Open this in browser** for interactive report
- `logs/*.json` - Provenance logs of all LLM calls

## Example

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Set up API key
echo "GROQ_API_KEY=gsk_your_key_here" > .env

# 3. Run analysis
python orchestrator.py

# 4. Open report
# Windows: start output/report.html
# macOS: open output/report.html
# Linux: xdg-open output/report.html
```

## Troubleshooting

### "GROQ_API_KEY not found"
- Ensure `.env` file exists in the project root
- Verify the API key is correctly set in `.env`

### "No module named 'groq'"
- Run `pip install -r requirements.txt`

### "No files found"
- Check that your repository path contains supported file types
- Verify the path in `orchestrator.py` is correct

## Advanced Configuration

### Analyze Specific Repository

```python
from orchestrator import CodeAnalysisOrchestrator

orchestrator = CodeAnalysisOrchestrator(
    repo_path="path/to/your/repo",
    output_dir="custom_output"
)
result = orchestrator.orchestrate()
```

### Parallel Extraction Workers

Modify in `orchestrator.py`:

```python
with ThreadPoolExecutor(max_workers=10) as executor:  # Increase from 5
```

## Performance Notes

- Extractor calls run in parallel (default: 5 workers)
- Architect and Explainer run single-threaded for consistency
- Large repositories (>100 files) may take several minutes
- All LLM calls are logged to `logs/` for audit
