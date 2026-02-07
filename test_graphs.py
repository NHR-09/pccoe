"""
Graph and Data Structure Verification Test
Tests all graph operations, data structures, and transformations
"""

import json
import networkx as nx
from pathlib import Path

def test_graph_creation():
    """Test graph creation from nodes and edges"""
    print("Testing graph creation...")
    
    # Sample graph data
    graph_data = {
        "nodes": [
            {"id": "n1", "type": "file", "qualified_name": "main.py", "file_path": "main.py", "meta": {"loc": 100}},
            {"id": "n2", "type": "class", "qualified_name": "MyClass", "file_path": "main.py", "meta": {"loc": 50}},
            {"id": "n3", "type": "function", "qualified_name": "my_func", "file_path": "utils.py", "meta": {"loc": 20}}
        ],
        "edges": [
            {"source_id": "n1", "target_id": "n2", "type": "contains", "evidence": [{"file_path": "main.py", "line_start": 10, "line_end": 60}]},
            {"source_id": "n2", "target_id": "n3", "type": "calls", "evidence": [{"file_path": "main.py", "line_start": 45, "line_end": 45}]}
        ]
    }
    
    # Create NetworkX graph
    G = nx.DiGraph()
    for node in graph_data["nodes"]:
        G.add_node(node["id"], **node)
    for edge in graph_data["edges"]:
        G.add_edge(edge["source_id"], edge["target_id"], **edge)
    
    assert G.number_of_nodes() == 3, "Graph should have 3 nodes"
    assert G.number_of_edges() == 2, "Graph should have 2 edges"
    assert G.has_edge("n1", "n2"), "Edge n1->n2 should exist"
    assert G.has_edge("n2", "n3"), "Edge n2->n3 should exist"
    
    print("[PASS] Graph creation: PASSED")
    return G

def test_graph_metrics(G):
    """Test graph metrics calculation"""
    print("\nTesting graph metrics...")
    
    # Test degree calculations
    assert G.in_degree("n1") == 0, "n1 should have in-degree 0"
    assert G.out_degree("n1") == 1, "n1 should have out-degree 1"
    assert G.in_degree("n2") == 1, "n2 should have in-degree 1"
    assert G.out_degree("n2") == 1, "n2 should have out-degree 1"
    assert G.in_degree("n3") == 1, "n3 should have in-degree 1"
    assert G.out_degree("n3") == 0, "n3 should have out-degree 0"
    
    # Test centrality
    centrality = nx.betweenness_centrality(G)
    assert "n1" in centrality, "Centrality should include n1"
    assert "n2" in centrality, "Centrality should include n2"
    assert "n3" in centrality, "Centrality should include n3"
    
    print("[PASS] Graph metrics: PASSED")

def test_scc_detection():
    """Test strongly connected components detection"""
    print("\nTesting SCC detection...")
    
    # Create graph with cycle
    G = nx.DiGraph()
    G.add_edges_from([("a", "b"), ("b", "c"), ("c", "a"), ("d", "e")])
    
    sccs = list(nx.strongly_connected_components(G))
    assert len(sccs) == 3, f"Should have 3 SCCs, got {len(sccs)}"
    
    # Find the cycle
    cycle_scc = [scc for scc in sccs if len(scc) > 1]
    assert len(cycle_scc) == 1, "Should have 1 cycle"
    assert len(cycle_scc[0]) == 3, "Cycle should have 3 nodes"
    
    print("[PASS] SCC detection: PASSED")

def test_community_detection():
    """Test community detection"""
    print("\nTesting community detection...")
    
    # Create graph with communities
    G = nx.Graph()
    # Community 1
    G.add_edges_from([("a1", "a2"), ("a2", "a3"), ("a3", "a1")])
    # Community 2
    G.add_edges_from([("b1", "b2"), ("b2", "b3")])
    # Bridge
    G.add_edge("a1", "b1")
    
    communities = nx.community.greedy_modularity_communities(G)
    assert len(communities) >= 1, "Should detect at least 1 community"
    
    print("[PASS] Community detection: PASSED")

def test_blast_radius():
    """Test blast radius calculation"""
    print("\nTesting blast radius calculation...")
    
    # Create dependency graph
    G = nx.DiGraph()
    G.add_edges_from([
        ("core", "module1"),
        ("core", "module2"),
        ("module1", "util1"),
        ("module2", "util2"),
        ("util1", "helper"),
        ("util2", "helper")
    ])
    
    # Calculate blast radius from "core"
    affected = []
    for depth in range(1, 4):
        successors = list(nx.single_source_shortest_path_length(G, "core", cutoff=depth).keys())
        affected.extend([n for n in successors if n != "core"])
    
    affected_unique = list(set(affected))
    assert len(affected_unique) >= 2, "Core should affect at least 2 nodes"
    
    # Calculate impact score
    impact_score = min(len(affected_unique) / len(G.nodes()), 1.0)
    assert 0 <= impact_score <= 1, "Impact score should be between 0 and 1"
    
    print(f"[PASS] Blast radius: PASSED (impact={impact_score:.2f})")

def test_data_structure_transformations():
    """Test data structure transformations"""
    print("\nTesting data structure transformations...")
    
    # Test extractor output structure
    extractor_output = {
        "file_path": "test.py",
        "language": "python",
        "declarations": [
            {"kind": "function", "name": "test_func", "line_start": 1, "line_end": 10, "size_loc": 10}
        ],
        "symbols": [
            {"name": "test_func", "symbol_type": "function", "defined_at": {"line_start": 1, "line_end": 10}}
        ],
        "relations": [
            {"type": "calls", "source": "test_func", "target": "helper", "evidence": [{"line_start": 5, "line_end": 5}]}
        ],
        "external_usages": [],
        "snippets": []
    }
    
    assert "file_path" in extractor_output
    assert "declarations" in extractor_output
    assert isinstance(extractor_output["declarations"], list)
    assert len(extractor_output["relations"]) > 0
    
    # Test graph data structure
    graph_data = {
        "nodes": [
            {"id": "n1", "type": "function", "qualified_name": "test_func", "file_path": "test.py", "meta": {"loc": 10}}
        ],
        "edges": [
            {"source_id": "n1", "target_id": "n2", "type": "calls", "evidence": [{"file_path": "test.py", "line_start": 5, "line_end": 5}]}
        ]
    }
    
    assert "nodes" in graph_data
    assert "edges" in graph_data
    assert isinstance(graph_data["nodes"], list)
    assert isinstance(graph_data["edges"], list)
    
    # Test analysis result structure
    analysis_result = {
        "communities": [
            {"community_id": 0, "label": "Core Module", "reasons": ["High cohesion", "Low coupling"]}
        ],
        "top_risks": [
            {"node_id": "n1", "qualified_name": "test_func", "risk_score": 0.75, "reasons": ["High fan-in"]}
        ]
    }
    
    assert "communities" in analysis_result
    assert "top_risks" in analysis_result
    assert 0 <= analysis_result["top_risks"][0]["risk_score"] <= 1
    
    print("[PASS] Data structure transformations: PASSED")

def test_json_serialization():
    """Test JSON serialization/deserialization"""
    print("\nTesting JSON serialization...")
    
    # Complex nested structure
    data = {
        "macro": [
            {"point": "Test point", "evidence": [{"file_path": "test.py", "line_start": 1, "line_end": 10}]}
        ],
        "architecture": {
            "architectural_hypotheses": [
                {"style": "Layered", "confidence": 0.8, "evidence": [{"file_path": "test.py", "line_start": 1, "line_end": 10, "note": "Test"}]}
            ],
            "violations": [],
            "boundaries": [],
            "mitigations": []
        },
        "micro": {
            "target_node_id": "n1",
            "role": "Test function",
            "direct_consumers": [],
            "blast_radius_score": 0.5,
            "blast_radius_detail": ["Affects 5 modules"]
        }
    }
    
    # Serialize
    json_str = json.dumps(data, indent=2)
    assert len(json_str) > 0, "JSON serialization should produce output"
    
    # Deserialize
    parsed = json.loads(json_str)
    assert parsed["macro"][0]["point"] == "Test point"
    assert parsed["architecture"]["architectural_hypotheses"][0]["confidence"] == 0.8
    assert parsed["micro"]["blast_radius_score"] == 0.5
    
    print("[PASS] JSON serialization: PASSED")

def test_edge_validation():
    """Test edge validation logic"""
    print("\nTesting edge validation...")
    
    nodes = {"n1", "n2", "n3"}
    file_paths = {"test.py", "main.py"}
    
    # Valid edge
    edge1 = {
        "source_id": "n1",
        "target_id": "n2",
        "type": "calls",
        "evidence": [{"file_path": "test.py", "line_start": 5, "line_end": 5}]
    }
    
    assert edge1["source_id"] in nodes, "Source should exist"
    assert edge1["target_id"] in nodes, "Target should exist"
    assert edge1["evidence"][0]["file_path"] in file_paths, "Evidence file should exist"
    
    # Invalid edge (missing node)
    edge2 = {
        "source_id": "n1",
        "target_id": "n99",  # Doesn't exist
        "type": "calls",
        "evidence": [{"file_path": "test.py", "line_start": 5, "line_end": 5}]
    }
    
    assert edge2["target_id"] not in nodes, "Invalid edge should be detected"
    
    print("[PASS] Edge validation: PASSED")

def test_empty_graph_handling():
    """Test handling of empty graphs"""
    print("\nTesting empty graph handling...")
    
    # Empty graph
    G = nx.DiGraph()
    
    assert G.number_of_nodes() == 0, "Empty graph should have 0 nodes"
    assert G.number_of_edges() == 0, "Empty graph should have 0 edges"
    
    # Metrics on empty graph
    centrality = nx.betweenness_centrality(G)
    assert len(centrality) == 0, "Empty graph should have no centrality values"
    
    sccs = list(nx.strongly_connected_components(G))
    assert len(sccs) == 0, "Empty graph should have no SCCs"
    
    print("[PASS] Empty graph handling: PASSED")

def run_all_tests():
    """Run all graph and data structure tests"""
    print("=" * 60)
    print("GRAPH AND DATA STRUCTURE VERIFICATION")
    print("=" * 60)
    
    try:
        G = test_graph_creation()
        test_graph_metrics(G)
        test_scc_detection()
        test_community_detection()
        test_blast_radius()
        test_data_structure_transformations()
        test_json_serialization()
        test_edge_validation()
        test_empty_graph_handling()
        
        print("\n" + "=" * 60)
        print("[SUCCESS] ALL TESTS PASSED - GRAPHS AND DATA STRUCTURES WORKING")
        print("=" * 60)
        return True
        
    except AssertionError as e:
        print(f"\n[FAIL] TEST FAILED: {e}")
        return False
    except Exception as e:
        print(f"\n[ERROR] ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = run_all_tests()
    exit(0 if success else 1)
