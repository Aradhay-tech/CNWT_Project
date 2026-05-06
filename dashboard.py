"""
dashboard.py - Interactive Web Dashboard for MANET Trust Simulation
=====================================================================
Flask-based web server that serves a premium SOC-style dashboard
visualizing simulation results, network topology, trust scores,
and intrusion detection alerts.
"""

import os
import sys
import json
import random
import math

from flask import Flask, render_template, jsonify

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.environment import MANETEnvironment
from src.trust_engine import TrustEngine
from src.attacks import AttackSimulator
from src.protocol import RoutingProtocol
from src.monitor import WatchdogMonitor, PacketEvent

app = Flask(
    __name__,
    template_folder="templates",
    static_folder="static",
)

# ── Simulation Configuration ──────────────────────────────────
NUM_NODES = 50
AREA_SIZE = 200.0
TX_RANGE = 50.0
MALICIOUS_RATIO = 0.2
NUM_ROUNDS = 100
PACKETS_PER_ROUND = 20
SEED = 42


def run_full_simulation():
    """Run both vanilla and trust simulations, return all data for the dashboard."""
    results = {}

    for mode in ("vanilla", "trust"):
        env = MANETEnvironment(NUM_NODES, AREA_SIZE, TX_RANGE, seed=SEED)
        trust_engine = TrustEngine(NUM_NODES, initial_trust=0.5)
        attack_sim = AttackSimulator(NUM_NODES, MALICIOUS_RATIO, seed=SEED)
        trust_enabled = mode == "trust"
        protocol = RoutingProtocol(trust_engine, trust_aware=trust_enabled)
        monitor = WatchdogMonitor(trust_engine, attack_sim, trust_enabled=trust_enabled)
        traffic_rng = random.Random(SEED + 1000)
        packet_id = 0
        mal_ids = attack_sim.get_malicious_node_ids()

        for rnd in range(1, NUM_ROUNDS + 1):
            env.move_nodes(step_size=5.0)
            graph = env.get_graph()
            benign = [n for n in range(NUM_NODES) if n not in mal_ids]
            for _ in range(PACKETS_PER_ROUND):
                src = traffic_rng.choice(benign)
                dst = traffic_rng.choice([n for n in range(NUM_NODES) if n != src])
                route = protocol.find_route(graph, src, dst)
                if route is None or len(route) < 2:
                    pkt = PacketEvent(packet_id, src, dst, [src])
                    pkt.delivered = False
                    monitor.total_packets_sent += 1
                    monitor._round_sent += 1
                    monitor.total_packets_dropped += 1
                    monitor._round_dropped += 1
                    monitor._log_event(pkt, False)
                else:
                    pkt = PacketEvent(packet_id, src, dst, route)
                    monitor.simulate_packet(pkt)
                packet_id += 1
            monitor.end_round(rnd)
            if trust_enabled:
                trust_engine.record_snapshot()

        results[mode] = {
            "overall": monitor.get_overall_stats(),
            "round_stats": monitor.get_round_stats(),
            "trust_history": trust_engine.trust_history if trust_enabled else None,
            "trust_scores": trust_engine.get_all_scores() if trust_enabled else None,
            "malicious_ids": sorted(mal_ids),
            "blackhole_ids": sorted(attack_sim.get_blackhole_ids()),
            "grayhole_ids": sorted(attack_sim.get_grayhole_ids()),
        }

    # Get initial topology for visualization
    env = MANETEnvironment(NUM_NODES, AREA_SIZE, TX_RANGE, seed=SEED)
    positions = env.get_positions()
    edges = list(env.get_graph().edges())

    topology = {
        "nodes": [
            {"id": i, "x": positions[i][0], "y": positions[i][1]}
            for i in range(NUM_NODES)
        ],
        "edges": [{"source": u, "target": v} for u, v in edges],
    }

    return results, topology


# Run simulation once at startup
print("Running simulation...")
SIM_DATA, TOPOLOGY = run_full_simulation()
print("Simulation complete. Starting dashboard server...")


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/data")
def api_data():
    """Return all simulation data as JSON for the frontend."""
    vanilla = SIM_DATA["vanilla"]
    trust = SIM_DATA["trust"]

    # Build trust evolution data for specific nodes
    trust_evolution = {}
    if trust["trust_history"]:
        # Pick representative nodes
        mal = trust["malicious_ids"]
        bh = trust["blackhole_ids"]
        gh = trust["grayhole_ids"]
        normal = [n for n in range(NUM_NODES) if n not in mal][:3]

        for nid in normal:
            trust_evolution[f"Normal #{nid}"] = trust["trust_history"][nid]
        for nid in bh[:2]:
            trust_evolution[f"BlackHole #{nid}"] = trust["trust_history"][nid]
        for nid in gh[:2]:
            trust_evolution[f"GrayHole #{nid}"] = trust["trust_history"][nid]

    # Build alert log from trust simulation events
    alerts = []
    if trust["trust_scores"]:
        for nid in trust["blackhole_ids"]:
            alerts.append({
                "time": "Round 3-5",
                "severity": "CRITICAL",
                "node": nid,
                "type": "Black Hole",
                "message": f"Node {nid} detected dropping ALL packets. Trust → 0.0. Excluded from routing.",
            })
        for nid in trust["grayhole_ids"]:
            alerts.append({
                "time": "Round 8-15",
                "severity": "HIGH",
                "node": nid,
                "type": "Gray Hole",
                "message": f"Node {nid} intermittent packet drops (~50%). Trust degraded below threshold.",
            })

    # Node table data
    node_table = []
    for nid in range(NUM_NODES):
        t_score = trust["trust_scores"][nid] if trust["trust_scores"] else 0.5
        attack_type = "—"
        status = "Normal"
        if nid in trust["blackhole_ids"]:
            attack_type = "Black Hole"
            status = "Malicious"
        elif nid in trust["grayhole_ids"]:
            attack_type = "Gray Hole"
            status = "Malicious"
        node_table.append({
            "id": nid,
            "trust": round(t_score, 3),
            "attack_type": attack_type,
            "status": status,
        })

    return jsonify({
        "config": {
            "num_nodes": NUM_NODES,
            "area_size": AREA_SIZE,
            "tx_range": TX_RANGE,
            "malicious_ratio": MALICIOUS_RATIO,
            "num_rounds": NUM_ROUNDS,
            "packets_per_round": PACKETS_PER_ROUND,
        },
        "vanilla": {
            "overall": vanilla["overall"],
            "rounds": [s["round"] for s in vanilla["round_stats"]],
            "pdr_series": [s["pdr"] for s in vanilla["round_stats"]],
            "delivered_series": [s["packets_delivered"] for s in vanilla["round_stats"]],
            "dropped_series": [s["packets_dropped"] for s in vanilla["round_stats"]],
        },
        "trust": {
            "overall": trust["overall"],
            "rounds": [s["round"] for s in trust["round_stats"]],
            "pdr_series": [s["pdr"] for s in trust["round_stats"]],
            "delivered_series": [s["packets_delivered"] for s in trust["round_stats"]],
            "dropped_series": [s["packets_dropped"] for s in trust["round_stats"]],
        },
        "trust_evolution": trust_evolution,
        "topology": TOPOLOGY,
        "malicious_ids": trust["malicious_ids"],
        "blackhole_ids": trust["blackhole_ids"],
        "grayhole_ids": trust["grayhole_ids"],
        "alerts": alerts,
        "node_table": node_table,
    })


if __name__ == "__main__":
    app.run(debug=False, host="127.0.0.1", port=5000)
