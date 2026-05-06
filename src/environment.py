"""
environment.py - Simulation Environment for MANET
===================================================
Handles node creation, positioning, connectivity based on
transmission range, and Random Walk mobility model.
"""

import random
import math
import networkx as nx


class MANETEnvironment:
    """
    Manages the MANET simulation environment.

    - Creates `num_nodes` at random (x, y) coordinates.
    - Builds a connectivity graph based on transmission range.
    - Implements Random Walk mobility (bounded).
    """

    def __init__(
        self,
        num_nodes: int = 50,
        area_size: float = 200.0,
        transmission_range: float = 50.0,
        seed: int = 42,
    ):
        """
        Initialize the MANET environment.

        Args:
            num_nodes: Number of nodes in the network.
            area_size: Side length of the square simulation area (meters).
            transmission_range: Maximum distance for two nodes to communicate.
            seed: Random seed for reproducibility.
        """
        self.num_nodes = num_nodes
        self.area_size = area_size
        self.transmission_range = transmission_range
        self.rng = random.Random(seed)

        # Node positions: {node_id: (x, y)}
        self.positions: dict[int, tuple[float, float]] = {}

        # The connectivity graph
        self.graph = nx.Graph()

        # Initialize node positions randomly
        self._init_nodes()

        # Build initial connectivity graph
        self.update_connectivity()

    def _init_nodes(self) -> None:
        """Place all nodes at random positions within the area."""
        for node_id in range(self.num_nodes):
            x = self.rng.uniform(0, self.area_size)
            y = self.rng.uniform(0, self.area_size)
            self.positions[node_id] = (x, y)
            self.graph.add_node(node_id, pos=(x, y))

    def _distance(self, node_a: int, node_b: int) -> float:
        """Calculate Euclidean distance between two nodes."""
        ax, ay = self.positions[node_a]
        bx, by = self.positions[node_b]
        return math.sqrt((ax - bx) ** 2 + (ay - by) ** 2)

    def update_connectivity(self) -> None:
        """
        Rebuild the connectivity graph based on current positions.
        An edge exists between two nodes if their distance <= transmission_range.
        """
        # Clear all edges but keep nodes
        self.graph.remove_edges_from(list(self.graph.edges()))

        for i in range(self.num_nodes):
            for j in range(i + 1, self.num_nodes):
                dist = self._distance(i, j)
                if dist <= self.transmission_range:
                    self.graph.add_edge(i, j, weight=1.0)

        # Update node position attributes
        for node_id, pos in self.positions.items():
            self.graph.nodes[node_id]["pos"] = pos

    def move_nodes(self, step_size: float = 5.0) -> None:
        """
        Apply Random Walk mobility model.
        Each node moves by a random offset in [-step_size, +step_size] for both x and y.
        Positions are clamped to the simulation area boundaries.

        Args:
            step_size: Maximum movement per axis per time step (meters).
        """
        for node_id in range(self.num_nodes):
            x, y = self.positions[node_id]
            dx = self.rng.uniform(-step_size, step_size)
            dy = self.rng.uniform(-step_size, step_size)

            # Clamp to area boundaries
            new_x = max(0.0, min(self.area_size, x + dx))
            new_y = max(0.0, min(self.area_size, y + dy))

            self.positions[node_id] = (new_x, new_y)

        # Rebuild connectivity after movement
        self.update_connectivity()

    def get_neighbors(self, node_id: int) -> list[int]:
        """Get all nodes within transmission range of the given node."""
        return list(self.graph.neighbors(node_id))

    def is_connected(self, node_a: int, node_b: int) -> bool:
        """Check if two nodes are within transmission range."""
        return self.graph.has_edge(node_a, node_b)

    def get_graph(self) -> nx.Graph:
        """Return the current connectivity graph."""
        return self.graph

    def get_positions(self) -> dict[int, tuple[float, float]]:
        """Return current node positions."""
        return dict(self.positions)
