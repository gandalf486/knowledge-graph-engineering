from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

class GraphDBInterface(ABC):
    @abstractmethod
    def connect(self):
        pass

    @abstractmethod
    def add_node(self, node_type: str, properties: Dict[str, Any]) -> Any:
        pass

    @abstractmethod
    def add_edge(self, source_id: str, target_id: str, edge_type: str, properties: Optional[Dict[str, Any]] = None) -> Any:
        pass

    @abstractmethod
    def query(self, query: str, params: Dict[str, Any] = None) -> Any:
        pass


class Neo4jAdapter(GraphDBInterface):
    def __init__(self, uri, user, password):
        self.uri = uri
        self.user = user
        self.password = password
        self.driver = None

    def connect(self):
        from neo4j import GraphDatabase
        self.driver = GraphDatabase.driver(self.uri, auth=(self.user, self.password))

    def add_node(self, node_type: str, properties: Dict[str, Any]) -> Any:
        with self.driver.session() as session:
            result = session.run("CREATE (n:%s $props) RETURN id(n) as id" % node_type, props=properties)
            return result.single()["id"]

    def add_edge(self, source_id: str, target_id: str, edge_type: str, properties: Optional[Dict[str, Any]] = None) -> Any:
        props = properties or {}
        with self.driver.session() as session:
            result = session.run(
                "MATCH (a),(b) WHERE id(a)=$src AND id(b)=$tgt CREATE (a)-[r:%s $props]->(b) RETURN id(r) as id" % edge_type,
                src=int(source_id), tgt=int(target_id), props=props
            )
            return result.single()["id"]

    def query(self, query: str, params: Dict[str, Any] = None) -> Any:
        with self.driver.session() as session:
            result = session.run(query, params or {})
            return [r.data() for r in result]


class GremlinAdapter(GraphDBInterface):
    def __init__(self):
        self.client = None

    def connect(self):
        # stub for gremlin client
        from gremlin_python.driver import client
        self.client = client.Client('ws://neptune:8182/gremlin', 'g')

    def add_node(self, node_type: str, properties: Dict[str, Any]) -> Any:
        # implement via Gremlin stub
        return None

    def add_edge(self, source_id: str, target_id: str, edge_type: str, properties: Optional[Dict[str, Any]] = None) -> Any:
        return None

    def query(self, query: str, params: Dict[str, Any] = None) -> Any:
        return None
