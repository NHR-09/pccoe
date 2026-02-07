import os
import json
import time
import subprocess
from pathlib import Path
from typing import Dict, List, Any
from concurrent.futures import ThreadPoolExecutor, as_completed
import networkx as nx
from llm_client import GroqLLMClient
from ui_generator import generate_traceability_html
from dynamic_detector import detect_dynamic_calls
from ast_parser import ASTParser
from fallback_extractor import FallbackExtractor
from prompts.extractor_prompt import EXTRACTOR_SYSTEM_PROMPT, EXTRACTOR_USER_PROMPT, validate_extractor_output
from prompts.normalizer_prompt import NORMALIZER_SYSTEM_PROMPT, NORMALIZER_USER_PROMPT, validate_normalizer_output
from prompts.analyzer_prompt import ANALYZER_SYSTEM_PROMPT, ANALYZER_USER_PROMPT, validate_analyzer_output
from prompts.architect_prompt import ARCHITECT_SYSTEM_PROMPT, ARCHITECT_USER_PROMPT, validate_architect_output
from prompts.explainer_prompt import EXPLAINER_SYSTEM_PROMPT, EXPLAINER_USER_PROMPT, validate_explainer_output

class CodeAnalysisOrchestrator:
    def __init__(self, repo_path: str, output_dir: str = "output"):
        self.repo_path = Path(repo_path)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        with open(r"c:\Users\user\Desktop\PCCOE\analyzer_debug.log", "a") as f:
            f.write(f"Orchestrator initialized with output_dir: {self.output_dir.absolute()}\n")
        self.llm = GroqLLMClient()
        self.ast_parser = ASTParser()
        self.fallback_extractor = FallbackExtractor()
        
    def detect_languages(self) -> Dict[str, Any]:
        """Detect programming languages and group files with ignore patterns."""
        lang_map = {'.py': 'python', '.js': 'javascript', '.jsx': 'javascript', 
                    '.ts': 'typescript', '.tsx': 'typescript', '.java': 'java', 
                    '.cpp': 'cpp', '.c': 'c', '.go': 'go', '.rs': 'rust', '.kt': 'kotlin'}
        
        # Ignore patterns
        ignore_dirs = {'node_modules', 'venv', '__pycache__', 'target', '.gradle', 
                      'dist', 'build', '.git', '.vscode', '.idea', 'coverage'}
        ignore_files = {'.pyc', '.class', '.jar', '.war', '.exe', '.dll', '.so'}
        
        files_by_lang = {}
        ignored_files = []
        total_files = 0
        
        for file_path in self.repo_path.rglob('*'):
            if file_path.is_file():
                total_files += 1
                
                # Check if in ignored directory
                if any(ignore_dir in file_path.parts for ignore_dir in ignore_dirs):
                    ignored_files.append(str(file_path))
                    continue
                
                # Check file extension
                suffix = file_path.suffix.lower()
                if suffix in ignore_files:
                    ignored_files.append(str(file_path))
                    continue
                
                # Check if it's a supported language
                if suffix in lang_map:
                    lang = lang_map[suffix]
                    files_by_lang.setdefault(lang, []).append(str(file_path))
                else:
                    # Check if it's a text file (basic heuristic)
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            f.read(100)  # Try to read first 100 chars
                        ignored_files.append(str(file_path))  # Text but unsupported
                    except (UnicodeDecodeError, PermissionError):
                        ignored_files.append(str(file_path))  # Binary file
        
        # Detect top languages
        top_languages = sorted(files_by_lang.items(), key=lambda x: len(x[1]), reverse=True)[:3]
        
        print(f"Detected {len(files_by_lang)} languages, {total_files} total files, {len(ignored_files)} ignored")
        
        return {
            "files_by_language": files_by_lang,
            "ignored_files": ignored_files[:50],  # Limit for output
            "top_languages": [lang for lang, files in top_languages],
            "file_counts": {lang: len(files) for lang, files in files_by_lang.items()}
        }
    
    def parse_to_ast(self, file_path: str, language: str) -> Dict[str, Any]:
        """Parse source file to AST using tree-sitter."""
        return self.ast_parser.parse_file(file_path, language)
    
    def extract_imports(self, file_path: str) -> List[Dict[str, Any]]:
        """Extract import statements using regex patterns."""
        imports = []
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            import re
            # Python imports
            if file_path.endswith('.py'):
                # from module import something
                from_imports = re.findall(r'^from\s+([\w\.]+)\s+import\s+([\w\s,]+)', content, re.MULTILINE)
                for module, items in from_imports:
                    imports.append({
                        "type": "import",
                        "source": file_path,
                        "target": module,
                        "items": [item.strip() for item in items.split(',')],
                        "line": content[:content.find(f'from {module}')].count('\n') + 1
                    })
                
                # import module
                direct_imports = re.findall(r'^import\s+([\w\.]+)', content, re.MULTILINE)
                for module in direct_imports:
                    imports.append({
                        "type": "import",
                        "source": file_path,
                        "target": module,
                        "items": [module],
                        "line": content[:content.find(f'import {module}')].count('\n') + 1
                    })
            
            # JavaScript imports
            elif file_path.endswith(('.js', '.jsx', '.ts', '.tsx')):
                # import ... from '...'
                js_imports = re.findall(r'import\s+.*?from\s+["\']([^"\'\']+)["\']', content)
                for module in js_imports:
                    imports.append({
                        "type": "import",
                        "source": file_path,
                        "target": module,
                        "items": [module],
                        "line": content[:content.find(module)].count('\n') + 1
                    })
                
                # require('...')
                require_imports = re.findall(r'require\(["\']([^"\'\']+)["\']\)', content)
                for module in require_imports:
                    imports.append({
                        "type": "import",
                        "source": file_path,
                        "target": module,
                        "items": [module],
                        "line": content[:content.find(module)].count('\n') + 1
                    })
        
        except Exception as e:
            print(f"Error extracting imports from {file_path}: {e}")
        
        return imports

    def call_extractor_llm(self, ast_data: Dict[str, Any]) -> Dict[str, Any]:
        """Call Extractor LLM on AST export with fallback."""
        try:
            prompt = EXTRACTOR_USER_PROMPT.format(
                file_path=ast_data["file"],
                language=ast_data["language"],
                ast_json=json.dumps(ast_data["ast"])
            )
            result = self.llm.call(
                EXTRACTOR_SYSTEM_PROMPT, prompt,
                lambda r: validate_extractor_output(r, ast_data["file"]),
                max_tokens=512
            )
        except Exception as e:
            print(f"LLM extraction failed for {ast_data['file']}, using fallback: {e}")
            # 3.2 Local deterministic fallback extractor
            result = self.fallback_extractor.extract_facts(ast_data["file"], ast_data["language"])
        
        # Augment with import detection
        imports = self.extract_imports(ast_data["file"])
        if imports:
            result.setdefault("imports", []).extend(imports)
        
        # Augment with dynamic call detection
        dynamic_calls = detect_dynamic_calls(ast_data["file"])
        if dynamic_calls:
            result.setdefault("dynamic_calls", []).extend(dynamic_calls)
        
        return result
    
    def call_normalizer_llm(self, extractor_outputs: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Call Normalizer LLM to create canonical graph."""
        prompt = NORMALIZER_USER_PROMPT.format(
            extractor_outputs=json.dumps(extractor_outputs)
        )
        return self.llm.call(
            NORMALIZER_SYSTEM_PROMPT, prompt,
            validate_normalizer_output,
            max_tokens=1024
        )
    
    def aggregate_to_graph_db(self, graph_data: Dict[str, Any]) -> None:
        """Aggregate normalized graph into Neo4j."""
        with open(self.output_dir / "graph.json", "w") as f:
            json.dump(graph_data, f, indent=2)
    
    def run_graph_analysis(self, graph_data: Dict[str, Any]) -> Dict[str, Any]:
        """Run NetworkX analysis on graph."""
        G = nx.DiGraph()
        
        # Handle missing nodes/edges gracefully
        nodes = graph_data.get("nodes", [])
        edges = graph_data.get("edges", [])
        
        if not nodes:
            print("Warning: No nodes found in graph data")
            return {"nodes": [], "sccs": [], "communities": []}
        
        for node in nodes:
            G.add_node(node["id"], **node)
        
        for edge in edges:
            G.add_edge(edge["source_id"], edge["target_id"], **edge)
        
        metrics = {"nodes": []}
        for node_id in G.nodes():
            node_data = G.nodes[node_id]
            metrics["nodes"].append({
                "node_id": node_id,
                "qualified_name": node_data.get("qualified_name", ""),
                "fan_in": G.in_degree(node_id),
                "fan_out": G.out_degree(node_id),
                "betweenness": nx.betweenness_centrality(G).get(node_id, 0),
                "size_loc": node_data.get("meta", {}).get("loc", 0)
            })
        
        sccs = list(nx.strongly_connected_components(G))
        metrics["sccs"] = [{"id": i, "nodes": list(scc)} for i, scc in enumerate(sccs)]
        
        # Detect cycles (SCCs with more than 1 node)
        cycles = [scc for scc in sccs if len(scc) > 1]
        metrics["cycles"] = [
            {
                "id": i, 
                "nodes": list(cycle), 
                "size": len(cycle),
                "severity": "high" if len(cycle) > 3 else "medium"
            } 
            for i, cycle in enumerate(cycles)
        ]
        
        if G.number_of_nodes() > 0:
            communities = nx.community.greedy_modularity_communities(G.to_undirected())
            metrics["communities"] = [{"id": i, "nodes": list(comm)} for i, comm in enumerate(communities)]
        else:
            metrics["communities"] = []
        
        return metrics
    
    def call_analyzer_llm(self, graph_metrics: Dict[str, Any]) -> Dict[str, Any]:
        """Call Analyzer LLM to label clusters and identify risks."""
        prompt = ANALYZER_USER_PROMPT.format(graph_metrics=json.dumps(graph_metrics))
        return self.llm.call(
            ANALYZER_SYSTEM_PROMPT, prompt,
            validate_analyzer_output,
            max_tokens=1024
        )
    
    def call_architect_llm(self, graph_data: Dict[str, Any], analysis_result: Dict[str, Any]) -> Dict[str, Any]:
        """Call Architect LLM with graph summary and evidence."""
        evidence_samples = []
        edges = graph_data.get("edges", [])
        
        for edge in edges[:20]:  # Limit to first 20 edges
            if edge.get("evidence"):
                ev = edge["evidence"][0]
                evidence_samples.append({
                    "type": "edge",
                    "source": edge["source_id"],
                    "target": edge["target_id"],
                    "file_path": ev["file_path"],
                    "line_start": ev["line_start"],
                    "line_end": ev["line_end"]
                })
        
        graph_summary = {
            "communities": analysis_result.get("communities", []),
            "top_risks": analysis_result.get("top_risks", []),
            "node_count": len(graph_data.get("nodes", [])),
            "edge_count": len(edges)
        }
        
        prompt = ARCHITECT_USER_PROMPT.format(
            graph_summary=json.dumps(graph_summary),
            evidence_samples=json.dumps(evidence_samples)
        )
        return self.llm.call(
            ARCHITECT_SYSTEM_PROMPT, prompt,
            validate_architect_output,
            max_tokens=1500
        )
    
    def call_explainer_llm(self, architecture: Dict[str, Any], analysis_result: Dict[str, Any], 
                          graph_metrics: Dict[str, Any], target_node: Dict[str, str] = None) -> Dict[str, Any]:
        """Call Explainer LLM for multi-scale explanations and impact analysis."""
        if not target_node:
            nodes = graph_metrics.get("nodes", [])
            target_node = {"node_id": nodes[0]["node_id"], "qualified_name": nodes[0]["qualified_name"]} if nodes else {"node_id": "unknown", "qualified_name": "unknown"}
        
        prompt = EXPLAINER_USER_PROMPT.format(
            architect_hypotheses=json.dumps(architecture.get("architectural_hypotheses", [])),
            communities=json.dumps(analysis_result.get("communities", [])),
            graph_metrics=json.dumps(graph_metrics),
            target=json.dumps(target_node)
        )
        return self.llm.call(
            EXPLAINER_SYSTEM_PROMPT, prompt,
            validate_explainer_output,
            max_tokens=1500
        )
    
    def orchestrate(self) -> Dict[str, Any]:
        """Main orchestration pipeline with error handling and validation."""
        try:
            # Step 1: Language detection
            lang_detection = self.detect_languages()
            files_by_lang = lang_detection["files_by_language"]
            
            if not files_by_lang:
                return {
                    "error": "No supported source files found",
                    "ignored_files_count": len(lang_detection["ignored_files"]),
                    "status": "failed"
                }
            
            # Step 2-3: Parse and extract for each file (parallelized)
            extractor_outputs = []
            failed_files = []
            
            with ThreadPoolExecutor(max_workers=5) as executor:
                futures = []
                for lang, files in files_by_lang.items():
                    for file_path in files:  # Removed demo limit
                        try:
                            ast_data = self.parse_to_ast(file_path, lang)
                            if ast_data:  # Only process if AST parsing succeeded
                                futures.append(executor.submit(self.call_extractor_llm, ast_data))
                        except Exception as e:
                            failed_files.append({"file": file_path, "error": str(e)})
                
                for future in as_completed(futures):
                    try:
                        result = future.result(timeout=30)  # 30 second timeout per file
                        if result:  # Only add valid results
                            extractor_outputs.append(result)
                    except Exception as e:
                        failed_files.append({"file": "unknown", "error": str(e)})
            
            if not extractor_outputs:
                return {
                    "error": "No files could be processed successfully",
                    "failed_files": failed_files,
                    "status": "failed"
                }
            
            # Step 3.5: Normalize to canonical graph
            graph_data = self.call_normalizer_llm(extractor_outputs)
            
            # Validate graph structure
            if not isinstance(graph_data, dict):
                return {"error": "Invalid graph data from normalizer", "status": "failed"}
            
            nodes = graph_data.get("nodes", [])
            edges = graph_data.get("edges", [])
            
            # Debug: Print graph structure
            print(f"Graph created with {len(nodes)} nodes and {len(edges)} edges")
            if not edges:
                print("Warning: No edges detected - checking extractor outputs for imports...")
                for output in extractor_outputs:
                    if output.get('imports'):
                        print(f"Found imports in {output.get('file_path', 'unknown')}: {output['imports']}")
            
            # Step 4: Aggregate to graph DB
            self.aggregate_to_graph_db(graph_data)
            
            # Step 5: Graph analysis
            graph_metrics = self.run_graph_analysis(graph_data)
            analysis_result = self.call_analyzer_llm(graph_metrics)
            
            # Step 6: Architecture inference
            architecture = self.call_architect_llm(graph_data, analysis_result)
            
            # Step 7: Generate explanations
            result = self.call_explainer_llm(architecture, analysis_result, graph_metrics)
            
            # Add metadata and merged insights to final result
            result.update({
                "architecture": architecture,
                "analysis_metrics": graph_metrics,
                "top_risks": analysis_result.get("top_risks", []),
                "metadata": {
                    "processed_files": len(extractor_outputs),
                    "failed_files": len(failed_files),
                    "languages_detected": lang_detection["top_languages"],
                    "graph_stats": {
                        "nodes": len(nodes),
                        "edges": len(edges)
                    }
                },
                "status": "success"
            })
            
            # Save final output
            target_path = self.output_dir / "final_result.json"
            with open(r"c:\Users\user\Desktop\PCCOE\analyzer_debug.log", "a") as f:
                f.write(f"Saving final result to: {target_path.absolute()}\n")
            with open(target_path, "w") as f:
                json.dump(result, f, indent=2)
            
            # Generate traceability UI
            generate_traceability_html(result, str(self.output_dir / "report.html"))
            
            return result
            
        except Exception as e:
            error_result = {
                "error": f"Pipeline failed: {str(e)}",
                "status": "failed"
            }
            
            # Save error result
            with open(self.output_dir / "final_result.json", "w") as f:
                json.dump(error_result, f, indent=2)
            
            return error_result

def clone_repo(github_url: str, target_dir: str = "repo") -> Dict[str, Any]:
    """Clone GitHub repository to local directory with size limits and metadata."""
    import subprocess
    import shutil
    import os
    from datetime import datetime
    
    # Remove existing repo if it exists
    if Path(target_dir).exists():
        try:
            shutil.rmtree(target_dir)
        except Exception as e:
            time.sleep(1) # Wait for file release
            shutil.rmtree(target_dir, ignore_errors=True)
    
    try:
        env = os.environ.copy()
        env["GIT_TERMINAL_PROMPT"] = "0"
        
        with open(r"c:\Users\user\Desktop\PCCOE\analyzer_debug.log", "a") as f:
            f.write(f"Cloning {github_url} to {target_dir}...\n")

        # Clone the repository
        result = subprocess.run(["git", "clone", github_url, target_dir], 
                              capture_output=True, text=True, check=True, timeout=600, env=env)
        
        with open(r"c:\Users\user\Desktop\PCCOE\analyzer_debug.log", "a") as f:
            f.write(f"Clone successful. Getting metadata...\n")

        # Get commit metadata
        commit_result = subprocess.run(
            ["git", "log", "-1", "--format=%H|%an|%ad", "--date=iso"],
            cwd=target_dir, capture_output=True, text=True
        )
        
        commit_info = commit_result.stdout.strip().split('|') if commit_result.returncode == 0 else ['unknown', 'unknown', 'unknown']
        
        # Count files and check size
        file_count = 0
        total_size = 0
        MAX_REPO_SIZE = 100 * 1024 * 1024  # 100MB limit
        
        for root, dirs, files in os.walk(target_dir):
            # Skip common build directories
            dirs[:] = [d for d in dirs if d not in {'.git', 'node_modules', 'venv', '__pycache__', 'target', '.gradle', 'dist', 'build'}]
            
            for file in files:
                file_path = os.path.join(root, file)
                try:
                    size = os.path.getsize(file_path)
                    total_size += size
                    file_count += 1
                    
                    if total_size > MAX_REPO_SIZE:
                        shutil.rmtree(target_dir)
                        raise Exception(f"Repository too large (>{MAX_REPO_SIZE/1024/1024:.1f}MB). Aborting.")
                except OSError:
                    continue
        
        return {
            "repo_url": github_url,
            "commit_sha": commit_info[0],
            "author": commit_info[1],
            "date": commit_info[2],
            "cloned_path": target_dir,
            "files_count": file_count,
            "total_size_mb": round(total_size / 1024 / 1024, 2),
            "status": "success"
        }
        
    except subprocess.TimeoutExpired:
        if Path(target_dir).exists():
            shutil.rmtree(target_dir)
        raise Exception("Clone timeout (>5 minutes). Repository may be too large.")
    except subprocess.CalledProcessError as e:
        if "Authentication failed" in e.stderr or "403" in e.stderr:
            raise Exception("Authentication failed. Check repository access or provide valid token.")
        elif "not found" in e.stderr or "404" in e.stderr:
            raise Exception("Repository not found. Check URL validity.")
        else:
            raise Exception(f"Clone failed: {e.stderr}")
    except Exception as e:
        if Path(target_dir).exists():
            shutil.rmtree(target_dir)
        raise

if __name__ == "__main__":
    try:
        # Ask user for GitHub URL
        github_url = input("Enter GitHub repository URL: ").strip()
        
        if github_url:
            print(f"Cloning {github_url}...")
            clone_result = clone_repo(github_url)
            print(f"Repository cloned successfully:")
            print(f"  - Commit: {clone_result['commit_sha'][:8]}")
            print(f"  - Files: {clone_result['files_count']}")
            print(f"  - Size: {clone_result['total_size_mb']}MB")
            repo_path = clone_result["cloned_path"]
        else:
            repo_path = "./repo"
            print("Using existing ./repo directory")
        
        print("\nStarting code analysis...")
        orchestrator = CodeAnalysisOrchestrator(repo_path)
        result = orchestrator.orchestrate()
        
        if result.get("status") == "success":
            print("\n✅ Analysis completed successfully!")
            print(f"📊 Results: {result['metadata']['processed_files']} files processed")
            print(f"🏗️  Architecture: {len(result.get('macro', []))} macro insights")
            print(f"📁 Output saved to: output/")
            print(f"🌐 View report: output/report.html")
        else:
            print(f"\n❌ Analysis failed: {result.get('error')}")
            
    except Exception as e:
        print(f"\n💥 Fatal error: {str(e)}")
        print("Check your API key and repository URL")
