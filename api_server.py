from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import uuid
import threading
import time
import json
from pathlib import Path
from orchestrator import CodeAnalysisOrchestrator, clone_repo
from datetime import datetime, timedelta
import os

app = Flask(__name__)
CORS(app)

# Job storage (in production, use Redis/database)
jobs = {}
job_results = {}

class AnalysisJob:
    def __init__(self, job_id, repo_url, branch="main", options=None):
        self.job_id = job_id
        self.repo_url = repo_url
        self.branch = branch
        self.options = options or {}
        self.status = "queued"
        self.progress = 0
        self.stages = []
        self.created_at = datetime.now()
        self.result = None
        self.error = None

def run_analysis_job(job):
    """Background job runner"""
    try:
        job.status = "running"
        job.stages.append({"stage": "cloning", "status": "running", "timestamp": datetime.now().isoformat()})
        job.progress = 10
        
        # Clone repository
        clone_result = clone_repo(job.repo_url, f"temp_repos/{job.job_id}")
        job.stages[-1]["status"] = "completed"
        job.stages.append({"stage": "parsing", "status": "running", "timestamp": datetime.now().isoformat()})
        job.progress = 30
        
        # Run analysis
        orchestrator = CodeAnalysisOrchestrator(clone_result["cloned_path"], f"output/{job.job_id}")
        result = orchestrator.orchestrate()
        
        job.stages[-1]["status"] = "completed"
        job.stages.append({"stage": "analysis", "status": "completed", "timestamp": datetime.now().isoformat()})
        job.progress = 100
        job.status = "completed"
        job.result = result
        
        # Store result
        job_results[job.job_id] = result
        
    except Exception as e:
        job.status = "failed"
        job.error = str(e)
        if job.stages:
            job.stages[-1]["status"] = "failed"

@app.route('/api/test', methods=['GET'])
def test_api():
    """Simple test endpoint"""
    return jsonify({"status": "API is working", "timestamp": datetime.now().isoformat()})

@app.route('/api/debug', methods=['GET'])
def debug_info():
    import orchestrator
    import os
    return jsonify({
        "orchestrator_path": orchestrator.__file__,
        "cwd": os.getcwd(),
        "env": dict(os.environ)
    })

@app.route('/api/analyze', methods=['POST'])
def analyze():
    """9.1 POST /analyze - Trigger full analysis"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "No JSON data provided"}), 400
            
        repo_url = data.get('repo_url')
        branch = data.get('branch', 'main')
        options = data.get('options', {})
        
        print(f"Received analyze request: {repo_url}")
        
        if not repo_url:
            return jsonify({"error": "repo_url is required"}), 400
        
        job_id = str(uuid.uuid4())
        job = AnalysisJob(job_id, repo_url, branch, options)
        jobs[job_id] = job
        
        print(f"Created job {job_id}")
        
        # Start background job
        thread = threading.Thread(target=run_analysis_job, args=(job,))
        thread.daemon = True
        thread.start()
        
        print(f"Started background thread for job {job_id}")
        
        return jsonify({
            "job_id": job_id,
            "status": "queued",
            "message": "Analysis job started"
        })
        
    except Exception as e:
        print(f"Error in analyze endpoint: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/jobs/<job_id>/status', methods=['GET'])
def job_status(job_id):
    """9.2 GET /jobs/{job_id}/status - Progress and logs"""
    job = jobs.get(job_id)
    if not job:
        return jsonify({"error": "Job not found"}), 404
    
    return jsonify({
        "job_id": job_id,
        "status": job.status,
        "progress": job.progress,
        "stages": job.stages,
        "created_at": job.created_at.isoformat(),
        "error": job.error
    })

@app.route('/api/graphs/<graph_version>/nodes', methods=['GET'])
def get_nodes(graph_version):
    """9.3 GET /graphs/{graph_version}/nodes - Fetch graph nodes"""
    try:
        with open(f"output/{graph_version}/graph.json", 'r') as f:
            graph_data = json.load(f)
        
        nodes = graph_data.get("nodes", [])
        
        # Pagination
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 50))
        start = (page - 1) * per_page
        end = start + per_page
        
        # Filters
        node_type = request.args.get('type')
        language = request.args.get('language')
        
        if node_type:
            nodes = [n for n in nodes if n.get('type') == node_type]
        if language:
            nodes = [n for n in nodes if language in n.get('file_path', '')]
        
        return jsonify({
            "nodes": nodes[start:end],
            "total": len(nodes),
            "page": page,
            "per_page": per_page
        })
    except FileNotFoundError:
        return jsonify({"error": "Graph not found"}), 404

@app.route('/api/graphs/<graph_version>/edges', methods=['GET'])
def get_edges(graph_version):
    """9.3 GET /graphs/{graph_version}/edges - Fetch graph edges"""
    try:
        with open(f"output/{graph_version}/graph.json", 'r') as f:
            graph_data = json.load(f)
        
        edges = graph_data.get("edges", [])
        
        # Pagination
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 100))
        start = (page - 1) * per_page
        end = start + per_page
        
        return jsonify({
            "edges": edges[start:end],
            "total": len(edges),
            "page": page,
            "per_page": per_page
        })
    except FileNotFoundError:
        return jsonify({"error": "Graph not found"}), 404

@app.route('/api/blast-radius', methods=['POST'])
def blast_radius():
    """9.4 POST /blast-radius - Compute impact for target node"""
    data = request.json
    graph_version = data.get('graph_version')
    node_id = data.get('node_id')
    depth = data.get('depth', 3)
    
    try:
        with open(f"output/{graph_version}/graph.json", 'r') as f:
            graph_data = json.load(f)
        
        # Simple blast radius calculation
        import networkx as nx
        G = nx.DiGraph()
        
        for node in graph_data.get("nodes", []):
            G.add_node(node["id"], **node)
        for edge in graph_data.get("edges", []):
            G.add_edge(edge["source_id"], edge["target_id"])
        
        if node_id not in G:
            return jsonify({"error": "Node not found"}), 404
        
        # Find affected nodes within depth
        affected_nodes = []
        for d in range(1, depth + 1):
            successors = list(nx.single_source_shortest_path_length(G, node_id, cutoff=d).keys())
            affected_nodes.extend([n for n in successors if n != node_id])
        
        # Calculate impact score
        impact_score = min(len(affected_nodes) / len(G.nodes()), 1.0)
        
        return jsonify({
            "target_node": node_id,
            "affected_nodes": list(set(affected_nodes)),
            "impact_score": round(impact_score, 3),
            "depth": depth,
            "total_affected": len(set(affected_nodes))
        })
        
    except FileNotFoundError:
        return jsonify({"error": "Graph not found"}), 404

@app.route('/api/explain/<graph_version>', methods=['GET'])
def explain(graph_version):
    """9.5 GET /explain/{graph_version} - Fetch explanations"""
    try:
        with open(f"output/{graph_version}/final_result.json", 'r') as f:
            result = json.load(f)
        return jsonify(result)
    except FileNotFoundError:
        return jsonify({"error": "Analysis result not found"}), 404

@app.route('/api/search', methods=['GET'])
def search():
    """8.2 Search & navigation"""
    query = request.args.get('q', '').lower()
    graph_version = request.args.get('graph_version')
    
    if not query or not graph_version:
        return jsonify({"results": []})
    
    try:
        with open(f"output/{graph_version}/graph.json", 'r') as f:
            graph_data = json.load(f)
        
        results = []
        for node in graph_data.get("nodes", []):
            name = node.get("qualified_name", "").lower()
            if query in name:
                results.append({
                    "id": node["id"],
                    "name": node.get("qualified_name"),
                    "type": node.get("type"),
                    "file_path": node.get("file_path"),
                    "match_score": 1.0 if query == name else 0.5
                })
        
        # Sort by match score
        results.sort(key=lambda x: x["match_score"], reverse=True)
        return jsonify({"results": results[:20]})
        
    except FileNotFoundError:
        return jsonify({"error": "Graph not found"}), 404

@app.route('/')
def index():
    """Redirect to UI"""
    return send_from_directory('ui', 'index.html')

@app.route('/ui')
@app.route('/ui/<path:filename>')
def serve_ui(filename='index.html'):
    """Serve the frontend UI"""
    return send_from_directory('ui', filename)

if __name__ == '__main__':
    # Create necessary directories
    Path("temp_repos").mkdir(exist_ok=True)
    Path("output").mkdir(exist_ok=True)
    Path("ui").mkdir(exist_ok=True)
    
    app.run(debug=False, port=5000)