from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

class GraphDBInterface(ABC):
    @abstractmethod
    def connect(self):
        pass

    @abstractmethod
    def add_entity(self, entity: Dict[str, Any]) -> Any:
        pass

    @abstractmethod
    def add_edge(self, source_id: str, target_id: str, edge_type: str, properties: Optional[Dict[str, Any]] = None) -> Any:
        pass

    @abstractmethod
    def execute_traversal(self, query: str, params: Optional[Dict[str, Any]] = None) -> Any:
        pass

    @abstractmethod
    def map_to_graph_model(self, data: Any) -> Any:
        pass
