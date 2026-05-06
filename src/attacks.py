"""
attacks.py - Attack Simulator
===============================
Defines malicious node behaviors:
  - Black Hole: Always claims to have a route, never forwards packets (100% drop).
  - Gray Hole: Selectively drops packets with a configurable probability (default 50%).
"""

import random


class AttackSimulator:
    """
    Manages malicious nodes in the MANET simulation.

    Designates a percentage of nodes as malicious and determines
    their behavior during packet forwarding.
    """

    # Attack type constants
    BLACKHOLE = "blackhole"
    GRAYHOLE = "grayhole"

    def __init__(
        self,
        num_nodes: int,
        malicious_ratio: float = 0.2,
        gray_drop_prob: float = 0.5,
        seed: int = 42,
    ):
        """
        Initialize the attack simulator.

        Args:
            num_nodes: Total number of nodes in the network.
            malicious_ratio: Fraction of nodes that are malicious (0.0 to 1.0).
            gray_drop_prob: Probability of a Gray Hole node dropping a packet.
            seed: Random seed for reproducibility.
        """
        self.num_nodes = num_nodes
        self.malicious_ratio = malicious_ratio
        self.gray_drop_prob = gray_drop_prob
        self.rng = random.Random(seed)

        # Sets of malicious node IDs
        self.blackhole_nodes: set[int] = set()
        self.grayhole_nodes: set[int] = set()

        # All malicious node IDs combined
        self.malicious_nodes: set[int] = set()

        # Assign malicious roles
        self._assign_malicious_nodes()

    def _assign_malicious_nodes(self) -> None:
        """
        Randomly designate nodes as malicious.
        Half of malicious nodes are Black Holes, the other half are Gray Holes.
        """
        num_malicious = int(self.num_nodes * self.malicious_ratio)
        all_node_ids = list(range(self.num_nodes))

        # Shuffle and pick malicious nodes
        self.rng.shuffle(all_node_ids)
        malicious_ids = all_node_ids[:num_malicious]

        # Split into Black Hole and Gray Hole
        split_point = len(malicious_ids) // 2
        self.blackhole_nodes = set(malicious_ids[:split_point])
        self.grayhole_nodes = set(malicious_ids[split_point:])
        self.malicious_nodes = self.blackhole_nodes | self.grayhole_nodes

    def is_malicious(self, node_id: int) -> bool:
        """Check if a node is malicious."""
        return node_id in self.malicious_nodes

    def is_blackhole(self, node_id: int) -> bool:
        """Check if a node is a Black Hole attacker."""
        return node_id in self.blackhole_nodes

    def is_grayhole(self, node_id: int) -> bool:
        """Check if a node is a Gray Hole attacker."""
        return node_id in self.grayhole_nodes

    def get_attack_type(self, node_id: int) -> str | None:
        """
        Get the attack type for a node.

        Returns:
            'blackhole', 'grayhole', or None if the node is benign.
        """
        if node_id in self.blackhole_nodes:
            return self.BLACKHOLE
        elif node_id in self.grayhole_nodes:
            return self.GRAYHOLE
        return None

    def should_drop_packet(self, node_id: int) -> bool:
        """
        Determine if a given node should drop a packet.

        - Black Hole nodes ALWAYS drop packets.
        - Gray Hole nodes drop packets with probability `gray_drop_prob`.
        - Benign nodes NEVER drop packets.

        Args:
            node_id: The node that is supposed to forward the packet.

        Returns:
            True if the packet should be dropped, False if it should be forwarded.
        """
        if node_id in self.blackhole_nodes:
            return True  # Always drop
        elif node_id in self.grayhole_nodes:
            return self.rng.random() < self.gray_drop_prob  # Probabilistic drop
        return False  # Benign node - never drop

    def claims_route(self, node_id: int) -> bool:
        """
        Check if a malicious node falsely claims to have a route.
        Black Hole nodes always claim to have a route to attract traffic.

        Args:
            node_id: The node responding to a route request.

        Returns:
            True if the node claims to have a route (always True for Black Holes).
        """
        if node_id in self.blackhole_nodes:
            return True  # Black Hole always advertises a route
        return False  # Other nodes don't lie about routes

    def get_malicious_node_ids(self) -> set[int]:
        """Return the set of all malicious node IDs."""
        return set(self.malicious_nodes)

    def get_blackhole_ids(self) -> set[int]:
        """Return the set of Black Hole node IDs."""
        return set(self.blackhole_nodes)

    def get_grayhole_ids(self) -> set[int]:
        """Return the set of Gray Hole node IDs."""
        return set(self.grayhole_nodes)

    def get_summary(self) -> dict:
        """Return a summary of the attack configuration."""
        return {
            "total_nodes": self.num_nodes,
            "malicious_ratio": self.malicious_ratio,
            "num_malicious": len(self.malicious_nodes),
            "num_blackhole": len(self.blackhole_nodes),
            "num_grayhole": len(self.grayhole_nodes),
            "blackhole_ids": sorted(self.blackhole_nodes),
            "grayhole_ids": sorted(self.grayhole_nodes),
            "gray_drop_probability": self.gray_drop_prob,
        }
