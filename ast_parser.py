from tree_sitter import Language, Parser
import tree_sitter_python
import tree_sitter_javascript
import tree_sitter_java
from pathlib import Path
from typing import Dict, Any
import json

class ASTParser:
    """Tree-sitter AST parser with multi-language support."""
    
    def __init__(self):
        self.languages = {
            "python": Language(tree_sitter_python.language()),
            "javascript": Language(tree_sitter_javascript.language()),
            "typescript": Language(tree_sitter_javascript.language()),
            "java": Language(tree_sitter_java.language())
        }
        self.parsers = {}

    def get_parser(self, language: str) -> Parser:
        """Get or create a parser for the specified language."""
        if language not in self.parsers:
            if language in self.languages:
                parser = Parser(self.languages[language])
                self.parsers[language] = parser
            else:
                return None
        return self.parsers[language]

    def parse_file(self, file_path: str, language: str) -> Dict[str, Any]:
        """Parse source file to AST JSON using tree-sitter."""
        try:
            parser = self.get_parser(language)
            if not parser:
                return {
                    "file": file_path,
                    "language": language,
                    "ast": {"error": f"Unsupported language: {language}"}
                }

            with open(file_path, 'rb') as f:
                code = f.read()
            
            tree = parser.parse(code)
            ast_json = self._tree_to_dict(tree.root_node, code)
            
            return {
                "file": file_path,
                "language": language,
                "ast": ast_json
            }
        except Exception as e:
            return {
                "file": file_path,
                "language": language,
                "ast": {"error": str(e)}
            }
    
    def _tree_to_dict(self, node, code_bytes: bytes) -> Dict[str, Any]:
        """Convert tree-sitter node to dict with essential info for LLM."""
        # We only want to include nodes that have meaningful types or children
        # to keep the AST JSON size reasonable for LLM context.
        result = {
            "type": node.type,
            "start_point": [node.start_point[0], node.start_point[1]],
            "end_point": [node.end_point[0], node.end_point[1]],
        }
        
        # Include text for named nodes like identifiers or specific literals
        if node.is_named and not node.children:
            try:
                result["text"] = code_bytes[node.start_byte:node.end_byte].decode('utf-8')
            except:
                pass

        if node.children:
            # Filter children to keep AST shallow/dense for LLM
            # focusing on declarations and structures
            important_types = {
                'function_definition', 'class_definition', 'method_definition',
                'import_statement', 'import_from_statement', 'call',
                'attribute', 'identifier', 'module', 'program'
            }
            
            children = []
            for c in node.children:
                if c.is_named:
                    children.append(self._tree_to_dict(c, code_bytes))
            
            if children:
                result["children"] = children
                
        return result
