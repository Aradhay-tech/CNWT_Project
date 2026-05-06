"""
monitor.py - Watchdog Mechanism
=================================
Monitors packet forwarding behavior along each path hop.
"""

from src.trust_engine import TrustEngine
from src.attacks import AttackSimulator


class PacketEvent:
    """Represents a single packet transmission event."""
    def __init__(self, packet_id: int, source: int, destination: int, path: list[int]):
        self.packet_id = packet_id
        self.source = source
        self.destination = destination
        self.path = path
        self.delivered = False
        self.dropped_at: int | None = None
        self.hops_completed = 0


class WatchdogMonitor:
    """Watchdog mechanism for behavioral analysis of packet forwarding."""

    def __init__(self, trust_engine: TrustEngine, attack_sim: AttackSimulator, trust_enabled: bool = True):
        self.trust_engine = trust_engine
        self.attack_sim = attack_sim
        self.trust_enabled = trust_enabled
        self.total_packets_sent = 0
        self.total_packets_delivered = 0
        self.total_packets_dropped = 0
        self.event_log: list[dict] = []
        self.round_stats: list[dict] = []
        self._round_sent = 0
        self._round_delivered = 0
        self._round_dropped = 0

    def simulate_packet(self, packet: PacketEvent) -> bool:
        """Simulate forwarding of a single packet along its path."""
        self.total_packets_sent += 1
        self._round_sent += 1
        path = packet.path

        for hop_index in range(1, len(path) - 1):
            current_node = path[hop_index]
            if self.attack_sim.should_drop_packet(current_node):
                packet.delivered = False
                packet.dropped_at = current_node
                packet.hops_completed = hop_index
                self.total_packets_dropped += 1
                self._round_dropped += 1
                if self.trust_enabled:
                    self.trust_engine.penalize(current_node)
                self._log_event(packet, False, current_node)
                return False
            else:
                packet.hops_completed = hop_index
                if self.trust_enabled:
                    self.trust_engine.reward(current_node)

        packet.delivered = True
        packet.hops_completed = len(path) - 1
        self.total_packets_delivered += 1
        self._round_delivered += 1
        self._log_event(packet, True)
        return True

    def _log_event(self, packet: PacketEvent, success: bool, failed_node: int | None = None):
        self.event_log.append({
            "packet_id": packet.packet_id,
            "source": packet.source,
            "destination": packet.destination,
            "path": list(packet.path),
            "delivered": success,
            "dropped_at": failed_node,
            "hops_completed": packet.hops_completed,
            "path_length": len(packet.path),
        })

    def end_round(self, round_num: int) -> dict:
        pdr = 0.0
        if self._round_sent > 0:
            pdr = (self._round_delivered / self._round_sent) * 100.0
        stats = {
            "round": round_num,
            "packets_sent": self._round_sent,
            "packets_delivered": self._round_delivered,
            "packets_dropped": self._round_dropped,
            "pdr": round(pdr, 2),
        }
        self.round_stats.append(stats)
        self._round_sent = 0
        self._round_delivered = 0
        self._round_dropped = 0
        return stats

    def get_overall_pdr(self) -> float:
        if self.total_packets_sent == 0:
            return 0.0
        return round((self.total_packets_delivered / self.total_packets_sent) * 100.0, 2)

    def get_overall_stats(self) -> dict:
        return {
            "total_packets_sent": self.total_packets_sent,
            "total_packets_delivered": self.total_packets_delivered,
            "total_packets_dropped": self.total_packets_dropped,
            "overall_pdr": self.get_overall_pdr(),
        }

    def get_round_stats(self) -> list[dict]:
        return list(self.round_stats)

    def reset(self):
        self.total_packets_sent = 0
        self.total_packets_delivered = 0
        self.total_packets_dropped = 0
        self.event_log.clear()
        self.round_stats.clear()
        self._round_sent = 0
        self._round_delivered = 0
        self._round_dropped = 0
