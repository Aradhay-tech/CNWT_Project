"""
trust_engine.py - Trust Scoring Engine
========================================
Maintains per-node trust scores and applies the update rules:
  - Successful forward:  T = T + 0.1  (capped at 1.0)
  - Detected packet drop: T = T - 0.3  (floored at 0.0)
"""


class TrustEngine:
    """
    Manages trust scores for all nodes in the MANET.

    Each node starts with an initial trust score (default 0.5).
    Scores are updated based on observed packet forwarding behavior.
    """

    # Class-level constants for trust update values
    REWARD = 0.1    # Trust increase for successful forwarding
    PENALTY = 0.3   # Trust decrease for detected packet drop
    MAX_TRUST = 1.0
    MIN_TRUST = 0.0
    DEFAULT_INITIAL_TRUST = 0.5

    def __init__(self, num_nodes: int, initial_trust: float = 0.5):
        """
        Initialize trust scores for all nodes.

        Args:
            num_nodes: Total number of nodes in the network.
            initial_trust: Starting trust score for all nodes.
        """
        self.num_nodes = num_nodes
        self.initial_trust = initial_trust

        # Trust score dictionary: {node_id: trust_score}
        self.trust_scores: dict[int, float] = {
            node_id: initial_trust for node_id in range(num_nodes)
        }

        # History for tracking trust evolution over time
        # {node_id: [score_at_t0, score_at_t1, ...]}
        self.trust_history: dict[int, list[float]] = {
            node_id: [initial_trust] for node_id in range(num_nodes)
        }

    def get_trust(self, node_id: int) -> float:
        """
        Get the current trust score of a node.

        Args:
            node_id: The ID of the node.

        Returns:
            Current trust score (0.0 to 1.0).
        """
        return self.trust_scores.get(node_id, self.DEFAULT_INITIAL_TRUST)

    def reward(self, node_id: int) -> None:
        """
        Increase trust score for successful packet forwarding.
        T = T + 0.1, capped at 1.0.

        Args:
            node_id: The node that successfully forwarded a packet.
        """
        current = self.trust_scores.get(node_id, self.DEFAULT_INITIAL_TRUST)
        new_score = min(self.MAX_TRUST, current + self.REWARD)
        self.trust_scores[node_id] = round(new_score, 4)

    def penalize(self, node_id: int) -> None:
        """
        Decrease trust score for detected packet drop.
        T = T - 0.3, floored at 0.0.

        Args:
            node_id: The node that dropped a packet.
        """
        current = self.trust_scores.get(node_id, self.DEFAULT_INITIAL_TRUST)
        new_score = max(self.MIN_TRUST, current - self.PENALTY)
        self.trust_scores[node_id] = round(new_score, 4)

    def record_snapshot(self) -> None:
        """
        Record the current trust scores into the history.
        Call this at the end of each simulation round.
        """
        for node_id in range(self.num_nodes):
            self.trust_history[node_id].append(self.trust_scores[node_id])

    def get_history(self, node_id: int) -> list[float]:
        """Get the trust score history for a specific node."""
        return self.trust_history.get(node_id, [])

    def get_all_scores(self) -> dict[int, float]:
        """Return a copy of all current trust scores."""
        return dict(self.trust_scores)

    def is_trusted(self, node_id: int, threshold: float = 0.2) -> bool:
        """
        Check if a node's trust is above the given threshold.

        Args:
            node_id: The node to check.
            threshold: Minimum trust to be considered trusted.

        Returns:
            True if the node's trust score >= threshold.
        """
        return self.get_trust(node_id) >= threshold

    def reset(self) -> None:
        """Reset all trust scores to the initial value."""
        self.trust_scores = {
            node_id: self.initial_trust for node_id in range(self.num_nodes)
        }
        self.trust_history = {
            node_id: [self.initial_trust] for node_id in range(self.num_nodes)
        }
