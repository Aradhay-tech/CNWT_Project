"""
protocol.py - Modified AODV Routing Protocol
===============================================
Implements two routing strategies:
  - Vanilla AODV: Shortest path via hop count (Dijkstra with uniform weights).
  - Trust-AODV: Trust-aware path selection using edge weight = 1 / trust_score.
    Nodes with trust < 0.2 are excluded from routing entirely.
"""

import networkx as nx
from src.trust_engine import TrustEngine


class RoutingProtocol:
    """AODV-based routing with optional trust-aware path selection."""

    TRUST_THRESHOLD = 0.2  # Nodes below this trust are excluded

    def __init__(self, trust_engine: TrustEngine | None = None, trust_aware: bool = False):
        self.trust_engine = trust_engine
        self.trust_aware = trust_aware

    def find_route(self, graph: nx.Graph, source: int, destination: int) -> list[int] | None:
        """
        Find a route from source to destination.

        Args:
            graph: The current network connectivity graph.
            source: Source node ID.
            destination: Destination node ID.

        Returns:
            List of node IDs forming the path, or None if no route exists.
        """
        if source == destination:
            return [source]

        if source not in graph or destination not in graph:
            return None

        if self.trust_aware and self.trust_engine is not None:
            return self._trust_aodv_route(graph, source, destination)
        else:
            return self._vanilla_aodv_route(graph, source, destination)

    def _vanilla_aodv_route(self, graph: nx.Graph, source: int, destination: int) -> list[int] | None:
        """Standard AODV: shortest path by hop count."""
        try:
            path = nx.shortest_path(graph, source=source, target=destination)
            return path
        except nx.NetworkXNoPath:
            return None
        except nx.NodeNotFound:
            return None

    def _trust_aodv_route(self, graph: nx.Graph, source: int, destination: int) -> list[int] | None:
        """
        Trust-aware AODV: Dijkstra with weight = 1 / trust_score.
        Nodes with trust < TRUST_THRESHOLD are removed from the routing graph.
        """
        # Create a subgraph excluding untrusted nodes (but keep source and dest)
        trusted_nodes = set()
        for node in graph.nodes():
            if node == source or node == destination:
                trusted_nodes.add(node)
            elif self.trust_engine.is_trusted(node, self.TRUST_THRESHOLD):
                trusted_nodes.add(node)

        subgraph = graph.subgraph(trusted_nodes).copy()

        if source not in subgraph or destination not in subgraph:
            return None

        # Assign edge weights based on trust of the target node
        for u, v in subgraph.edges():
            trust_v = self.trust_engine.get_trust(v)
            trust_u = self.trust_engine.get_trust(u)
            # Use the minimum trust of the two endpoints
            min_trust = min(trust_u, trust_v)
            # Avoid division by zero
            weight = 1.0 / max(min_trust, 0.01)
            subgraph[u][v]["weight"] = weight

        try:
            path = nx.dijkstra_path(subgraph, source=source, target=destination, weight="weight")
            return path
        except nx.NetworkXNoPath:
            return None
        except nx.NodeNotFound:
            return None

    def set_trust_aware(self, enabled: bool) -> None:
        """Enable or disable trust-aware routing."""
        self.trust_aware = enabled
