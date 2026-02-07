import ast
import json
from pathlib import Path
from typing import Dict, List, Any

class FallbackExtractor:
    """3.2 Local deterministic fallback extractor"""
    
    def extract_python_facts(self, file_path: str) -> Dict[str, Any]:
        """Extract basic facts from Python files using AST"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            tree = ast.parse(content)
            
            result = {
                "file_path": file_path,
                "language": "python",
                "declarations": [],
                "relations": [],
                "imports": [],
                "external_usages": []
            }
            
            # Extract imports
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        result["imports"].append({
                            "type": "import",
                            "module": alias.name,
                            "line": node.lineno
                        })
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        result["imports"].append({
                            "type": "from_import",
                            "module": node.module,
                            "names": [alias.name for alias in node.names],
                            "line": node.lineno
                        })
            
            # Extract class and function definitions
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    result["declarations"].append({
                        "type": "class",
                        "name": node.name,
                        "line_start": node.lineno,
                        "line_end": getattr(node, 'end_lineno', node.lineno),
                        "methods": [n.name for n in node.body if isinstance(n, ast.FunctionDef)]
                    })
                elif isinstance(node, ast.FunctionDef):
                    # Only top-level functions (not methods)
                    if not any(isinstance(parent, ast.ClassDef) for parent in ast.walk(tree) 
                              if hasattr(parent, 'body') and node in getattr(parent, 'body', [])):
                        result["declarations"].append({
                            "type": "function",
                            "name": node.name,
                            "line_start": node.lineno,
                            "line_end": getattr(node, 'end_lineno', node.lineno),
                            "args": [arg.arg for arg in node.args.args]
                        })
            
            return result
            
        except Exception as e:
            return {
                "file_path": file_path,
                "language": "python",
                "error": str(e),
                "declarations": [],
                "relations": [],
                "imports": [],
                "external_usages": []
            }
    
    def extract_javascript_facts(self, file_path: str) -> Dict[str, Any]:
        """Extract basic facts from JavaScript files using regex"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            import re
            
            result = {
                "file_path": file_path,
                "language": "javascript",
                "declarations": [],
                "relations": [],
                "imports": [],
                "external_usages": []
            }
            
            # Extract imports
            import_patterns = [
                r'import\s+.*?\s+from\s+["\']([^"\']+)["\']',
                r'require\(["\']([^"\']+)["\']\)',
                r'import\(["\']([^"\']+)["\']\)'
            ]
            
            for pattern in import_patterns:
                matches = re.finditer(pattern, content, re.MULTILINE)
                for match in matches:
                    line_num = content[:match.start()].count('\n') + 1
                    result["imports"].append({
                        "type": "import",
                        "module": match.group(1),
                        "line": line_num
                    })
            
            # Extract function declarations
            func_pattern = r'function\s+(\w+)\s*\([^)]*\)'
            matches = re.finditer(func_pattern, content, re.MULTILINE)
            for match in matches:
                line_num = content[:match.start()].count('\n') + 1
                result["declarations"].append({
                    "type": "function",
                    "name": match.group(1),
                    "line_start": line_num,
                    "line_end": line_num
                })
            
            # Extract class declarations
            class_pattern = r'class\s+(\w+)'
            matches = re.finditer(class_pattern, content, re.MULTILINE)
            for match in matches:
                line_num = content[:match.start()].count('\n') + 1
                result["declarations"].append({
                    "type": "class",
                    "name": match.group(1),
                    "line_start": line_num,
                    "line_end": line_num
                })
            
            return result
            
        except Exception as e:
            return {
                "file_path": file_path,
                "language": "javascript",
                "error": str(e),
                "declarations": [],
                "relations": [],
                "imports": [],
                "external_usages": []
            }
    
    def extract_facts(self, file_path: str, language: str) -> Dict[str, Any]:
        """Main extraction method with language detection"""
        if language == "python":
            return self.extract_python_facts(file_path)
        elif language in ["javascript", "typescript"]:
            return self.extract_javascript_facts(file_path)
        else:
            # Generic fallback
            return {
                "file_path": file_path,
                "language": language,
                "declarations": [],
                "relations": [],
                "imports": [],
                "external_usages": [],
                "note": "Unsupported language - minimal extraction"
            }