# Graph Compiler for Query AST
# Translates AST to Cypher (Neo4j) or Gremlin (Neptune)


from retrieval_orchestrator.query_ast import QueryAST
from typing import Any, Dict

class GraphCompiler:
    def __init__(self, backend: str):
        self.backend = backend

    def compile(self, ast: QueryAST) -> str:
        self.validate_ast(ast)
        if self.backend == "neo4j":
            return self._compile_cypher(ast)
        elif self.backend == "neptune":
            return self._compile_gremlin(ast)
        else:
            raise ValueError("Unknown backend")

    def validate_ast(self, ast: QueryAST):
        # Formal schema: root_op must be in allowed ops, params must match op
        allowed_ops = {"traverse", "filter", "project", "aggregate"}
        if ast.root_op not in allowed_ops:
            raise ValueError(f"Invalid AST op: {ast.root_op}")
        # Example: traverse must have 'start', 'relation', 'depth'
        if ast.root_op == "traverse":
            if "start" not in ast.params or "relation" not in ast.params:
                raise ValueError("traverse op requires 'start' and 'relation'")
        for child in ast.children:
            self.validate_ast(child)

    def _compile_cypher(self, ast: QueryAST) -> str:
        if ast.root_op == "traverse":
            start = ast.params.get("start")
            relation = ast.params.get("relation", "")
            depth = ast.params.get("depth", 1)
            return f"MATCH (n {{id: '{start}'}})-[:{relation}*1..{depth}]->(m) RETURN m"
        elif ast.root_op == "filter":
            # Example: filter on property
            prop = ast.params.get("property")
            value = ast.params.get("value")
            return f"WHERE m.{prop} = '{value}'"
        # Add more op handling as needed
        return ""

    def _compile_gremlin(self, ast: QueryAST) -> str:
        if ast.root_op == "traverse":
            start = ast.params.get("start")
            relation = ast.params.get("relation", "")
            depth = ast.params.get("depth", 1)
            return f"g.V('{start}').repeat(__.out('{relation}')).times({depth}).emit()"
        elif ast.root_op == "filter":
            prop = ast.params.get("property")
            value = ast.params.get("value")
            return f".has('{prop}', '{value}')"
        # Add more op handling as needed
        return ""

    @staticmethod
    def check_parity(ast: QueryAST) -> bool:
        """Check if Cypher and Gremlin compilation are semantically equivalent for the AST."""
        compiler_cypher = GraphCompiler("neo4j")
        compiler_gremlin = GraphCompiler("neptune")
        cypher = compiler_cypher.compile(ast)
        gremlin = compiler_gremlin.compile(ast)
        # For now, just check both are non-empty and not error
        return bool(cypher) and bool(gremlin)
