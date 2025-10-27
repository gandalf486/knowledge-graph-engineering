import unittest
from graph_service.graph_compiler import GraphCompiler
from retrieval_orchestrator.query_ast import QueryAST

class TestGraphCompilerParity(unittest.TestCase):
    def test_traverse_parity(self):
        ast = QueryAST(
            root_op="traverse",
            params={"start": "A", "relation": "KNOWS", "depth": 2}
        )
        self.assertTrue(GraphCompiler.check_parity(ast))
        cypher = GraphCompiler("neo4j").compile(ast)
        gremlin = GraphCompiler("neptune").compile(ast)
        self.assertIn("MATCH", cypher)
        self.assertIn("g.V", gremlin)

    def test_filter_parity(self):
        ast = QueryAST(
            root_op="filter",
            params={"property": "age", "value": "30"}
        )
        self.assertTrue(GraphCompiler.check_parity(ast))
        cypher = GraphCompiler("neo4j").compile(ast)
        gremlin = GraphCompiler("neptune").compile(ast)
        self.assertIn("WHERE", cypher)
        self.assertIn(".has", gremlin)

    def test_invalid_op(self):
        ast = QueryAST(
            root_op="invalid_op",
            params={}
        )
        with self.assertRaises(ValueError):
            GraphCompiler("neo4j").compile(ast)

if __name__ == "__main__":
    unittest.main()
