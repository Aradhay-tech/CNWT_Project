"""
main.py - MANET Trust-Based Secure Routing Simulation
========================================================
Main execution script that orchestrates the full simulation:
  1. Initialize 50-node MANET environment
  2. Run Vanilla AODV simulation (no trust) with 20% malicious nodes
  3. Enable Watchdog + Trust Engine
  4. Run Trust-AODV simulation
  5. Compare metrics (PDR, Throughput, Latency)
  6. Generate plots and export results
"""

import os
import sys
import random
import pandas as pd
import matplotlib
matplotlib.use("Agg")  # Non-interactive backend for saving plots
import matplotlib.pyplot as plt
import numpy as np
import networkx as nx

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.environment import MANETEnvironment
from src.trust_engine import TrustEngine
from src.protocol import RoutingProtocol
from src.attacks import AttackSimulator
from src.monitor import WatchdogMonitor, PacketEvent


# ============================================================
# Configuration
# ============================================================
NUM_NODES = 50
AREA_SIZE = 200.0
TX_RANGE = 50.0
MALICIOUS_RATIO = 0.2
NUM_ROUNDS = 100
PACKETS_PER_ROUND = 20
SEED = 42
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
PLOTS_DIR = os.path.join(DATA_DIR, "plots")


def ensure_dirs():
    """Create output directories if they don't exist."""
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(PLOTS_DIR, exist_ok=True)


def generate_traffic_pairs(num_nodes: int, count: int, rng: random.Random,
                           malicious_nodes: set[int]) -> list[tuple[int, int]]:
    """
    Generate random source-destination pairs for packet traffic.
    Sources are always benign nodes (non-malicious).
    """
    benign = [n for n in range(num_nodes) if n not in malicious_nodes]
    pairs = []
    for _ in range(count):
        src = rng.choice(benign)
        dst = rng.choice([n for n in range(num_nodes) if n != src])
        pairs.append((src, dst))
    return pairs


def run_simulation(mode: str, num_rounds: int, packets_per_round: int,
                   seed: int) -> dict:
    """
    Run a full simulation in either 'vanilla' or 'trust' mode.

    Returns:
        Dictionary with overall stats, per-round stats, and trust history.
    """
    print(f"\n{'='*60}")
    print(f"  Running {mode.upper()} AODV Simulation")
    print(f"  Nodes: {NUM_NODES} | Malicious: {int(NUM_NODES*MALICIOUS_RATIO)}"
          f" | Rounds: {num_rounds}")
    print(f"{'='*60}")

    # Initialize components with consistent seeds
    env = MANETEnvironment(NUM_NODES, AREA_SIZE, TX_RANGE, seed=seed)
    trust_engine = TrustEngine(NUM_NODES, initial_trust=0.5)
    attack_sim = AttackSimulator(NUM_NODES, MALICIOUS_RATIO, seed=seed)

    trust_enabled = (mode == "trust")
    protocol = RoutingProtocol(trust_engine, trust_aware=trust_enabled)
    monitor = WatchdogMonitor(trust_engine, attack_sim,
                              trust_enabled=trust_enabled)

    traffic_rng = random.Random(seed + 1000)
    packet_id_counter = 0

    mal_ids = attack_sim.get_malicious_node_ids()
    bh_ids = attack_sim.get_blackhole_ids()
    gh_ids = attack_sim.get_grayhole_ids()

    print(f"  Black Hole nodes: {sorted(bh_ids)}")
    print(f"  Gray Hole nodes:  {sorted(gh_ids)}")
    print(f"  Trust enabled:    {trust_enabled}")
    print()

    for round_num in range(1, num_rounds + 1):
        # Move nodes and update connectivity
        env.move_nodes(step_size=5.0)
        graph = env.get_graph()

        # Generate traffic for this round
        pairs = generate_traffic_pairs(NUM_NODES, packets_per_round,
                                       traffic_rng, mal_ids)

        for src, dst in pairs:
            # Find route
            route = protocol.find_route(graph, src, dst)

            if route is None or len(route) < 2:
                # No route found - count as sent but not delivered
                packet = PacketEvent(packet_id_counter, src, dst, [src])
                packet.delivered = False
                monitor.total_packets_sent += 1
                monitor._round_sent += 1
                monitor.total_packets_dropped += 1
                monitor._round_dropped += 1
                monitor._log_event(packet, False)
                packet_id_counter += 1
                continue

            # Simulate packet forwarding along the route
            packet = PacketEvent(packet_id_counter, src, dst, route)
            monitor.simulate_packet(packet)
            packet_id_counter += 1

        # End round and record stats
        round_stats = monitor.end_round(round_num)

        # Record trust snapshot
        if trust_enabled:
            trust_engine.record_snapshot()

        # Print progress every 10 rounds
        if round_num % 10 == 0 or round_num == 1:
            print(f"  Round {round_num:>3d}/{num_rounds}: "
                  f"PDR={round_stats['pdr']:>6.1f}% | "
                  f"Sent={round_stats['packets_sent']:>3d} | "
                  f"Delivered={round_stats['packets_delivered']:>3d} | "
                  f"Dropped={round_stats['packets_dropped']:>3d}")

    overall = monitor.get_overall_stats()
    print(f"\n  === Overall Results ===")
    print(f"  Total Sent:      {overall['total_packets_sent']}")
    print(f"  Total Delivered:  {overall['total_packets_delivered']}")
    print(f"  Total Dropped:    {overall['total_packets_dropped']}")
    print(f"  Overall PDR:      {overall['overall_pdr']:.2f}%")

    return {
        "mode": mode,
        "overall": overall,
        "round_stats": monitor.get_round_stats(),
        "trust_history": (trust_engine.trust_history if trust_enabled
                          else None),
        "trust_scores": (trust_engine.get_all_scores() if trust_enabled
                         else None),
        "malicious_ids": mal_ids,
        "blackhole_ids": bh_ids,
        "grayhole_ids": gh_ids,
    }


def generate_plots(vanilla_res: dict, trust_res: dict):
    """Generate all comparison plots and save to data/plots/."""
    plt.style.use("seaborn-v0_8-darkgrid")

    # --- Plot 1: PDR Comparison Bar Chart ---
    fig, ax = plt.subplots(figsize=(8, 5))
    modes = ["Vanilla AODV", "Trust-AODV"]
    pdrs = [vanilla_res["overall"]["overall_pdr"],
            trust_res["overall"]["overall_pdr"]]
    colors = ["#e74c3c", "#2ecc71"]
    bars = ax.bar(modes, pdrs, color=colors, width=0.5, edgecolor="black",
                  linewidth=0.8)
    for bar, pdr in zip(bars, pdrs):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 1,
                f"{pdr:.1f}%", ha="center", va="bottom", fontweight="bold",
                fontsize=13)
    ax.set_ylim(0, 110)
    ax.set_ylabel("Packet Delivery Ratio (%)", fontsize=12)
    ax.set_title("PDR Comparison: Vanilla AODV vs Trust-AODV",
                 fontsize=14, fontweight="bold")
    ax.axhline(y=85, color="orange", linestyle="--", linewidth=1,
               label="Target PDR (85%)")
    ax.legend(fontsize=10)
    plt.tight_layout()
    plt.savefig(os.path.join(PLOTS_DIR, "pdr_comparison.png"), dpi=150)
    plt.close()

    # --- Plot 2: PDR Over Rounds ---
    fig, ax = plt.subplots(figsize=(10, 5))
    v_rounds = [s["round"] for s in vanilla_res["round_stats"]]
    v_pdrs = [s["pdr"] for s in vanilla_res["round_stats"]]
    t_rounds = [s["round"] for s in trust_res["round_stats"]]
    t_pdrs = [s["pdr"] for s in trust_res["round_stats"]]

    # Smoothed lines using rolling average
    window = 5
    v_smooth = pd.Series(v_pdrs).rolling(window, min_periods=1).mean()
    t_smooth = pd.Series(t_pdrs).rolling(window, min_periods=1).mean()

    ax.plot(v_rounds, v_smooth, color="#e74c3c", linewidth=2,
            label="Vanilla AODV", alpha=0.9)
    ax.plot(t_rounds, t_smooth, color="#2ecc71", linewidth=2,
            label="Trust-AODV", alpha=0.9)
    ax.fill_between(v_rounds, v_smooth, alpha=0.1, color="#e74c3c")
    ax.fill_between(t_rounds, t_smooth, alpha=0.1, color="#2ecc71")
    ax.axhline(y=85, color="orange", linestyle="--", linewidth=1,
               label="Target PDR (85%)")
    ax.set_xlabel("Simulation Round", fontsize=12)
    ax.set_ylabel("PDR (%)", fontsize=12)
    ax.set_title("Packet Delivery Ratio Over Time", fontsize=14,
                 fontweight="bold")
    ax.legend(fontsize=10)
    ax.set_ylim(0, 105)
    plt.tight_layout()
    plt.savefig(os.path.join(PLOTS_DIR, "pdr_over_rounds.png"), dpi=150)
    plt.close()

    # --- Plot 3: Trust Score Evolution ---
    if trust_res["trust_history"]:
        fig, ax = plt.subplots(figsize=(10, 6))
        mal_ids = trust_res["malicious_ids"]
        bh_ids = trust_res["blackhole_ids"]
        gh_ids = trust_res["grayhole_ids"]

        # Plot a few normal nodes
        normal_nodes = [n for n in range(NUM_NODES)
                        if n not in mal_ids][:3]
        for nid in normal_nodes:
            hist = trust_res["trust_history"][nid]
            ax.plot(range(len(hist)), hist, color="#2ecc71", alpha=0.6,
                    linewidth=1.5,
                    label=f"Normal Node {nid}" if nid == normal_nodes[0]
                    else "")

        # Plot blackhole nodes
        for nid in sorted(bh_ids)[:3]:
            hist = trust_res["trust_history"][nid]
            ax.plot(range(len(hist)), hist, color="#e74c3c", alpha=0.8,
                    linewidth=2, linestyle="--",
                    label=f"BlackHole Node {nid}" if nid == sorted(bh_ids)[0]
                    else "")

        # Plot grayhole nodes
        for nid in sorted(gh_ids)[:3]:
            hist = trust_res["trust_history"][nid]
            ax.plot(range(len(hist)), hist, color="#f39c12", alpha=0.8,
                    linewidth=2, linestyle="-.",
                    label=f"GrayHole Node {nid}" if nid == sorted(gh_ids)[0]
                    else "")

        ax.axhline(y=0.2, color="red", linestyle=":", linewidth=1,
                   label="Trust Threshold (0.2)")
        ax.set_xlabel("Simulation Round", fontsize=12)
        ax.set_ylabel("Trust Score", fontsize=12)
        ax.set_title("Trust Score Evolution: Normal vs Malicious Nodes",
                     fontsize=14, fontweight="bold")
        ax.legend(fontsize=9, loc="center right")
        ax.set_ylim(-0.05, 1.05)
        plt.tight_layout()
        plt.savefig(os.path.join(PLOTS_DIR, "trust_evolution.png"), dpi=150)
        plt.close()

    # --- Plot 4: Throughput Comparison ---
    fig, ax = plt.subplots(figsize=(8, 5))
    v_delivered = [s["packets_delivered"] for s in vanilla_res["round_stats"]]
    t_delivered = [s["packets_delivered"] for s in trust_res["round_stats"]]
    v_throughput = sum(v_delivered)
    t_throughput = sum(t_delivered)
    modes = ["Vanilla AODV", "Trust-AODV"]
    throughputs = [v_throughput, t_throughput]
    bars = ax.bar(modes, throughputs, color=["#e74c3c", "#2ecc71"],
                  width=0.5, edgecolor="black", linewidth=0.8)
    for bar, tp in zip(bars, throughputs):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 5,
                str(tp), ha="center", va="bottom", fontweight="bold",
                fontsize=13)
    ax.set_ylabel("Total Packets Delivered", fontsize=12)
    ax.set_title("Throughput Comparison", fontsize=14, fontweight="bold")
    plt.tight_layout()
    plt.savefig(os.path.join(PLOTS_DIR, "throughput_comparison.png"), dpi=150)
    plt.close()

    # --- Plot 5: Network Topology Snapshot ---
    fig, ax = plt.subplots(figsize=(10, 10))
    env = MANETEnvironment(NUM_NODES, AREA_SIZE, TX_RANGE, seed=SEED)
    graph = env.get_graph()
    pos = env.get_positions()
    mal_ids = trust_res["malicious_ids"]
    bh_ids = trust_res["blackhole_ids"]
    gh_ids = trust_res["grayhole_ids"]

    normal = [n for n in range(NUM_NODES) if n not in mal_ids]
    nx.draw_networkx_edges(graph, pos, alpha=0.2, edge_color="#888888",
                           ax=ax)
    nx.draw_networkx_nodes(graph, pos, nodelist=normal, node_color="#2ecc71",
                           node_size=120, label="Normal", ax=ax)
    nx.draw_networkx_nodes(graph, pos, nodelist=sorted(bh_ids),
                           node_color="#e74c3c", node_size=200,
                           node_shape="s", label="Black Hole", ax=ax)
    nx.draw_networkx_nodes(graph, pos, nodelist=sorted(gh_ids),
                           node_color="#f39c12", node_size=200,
                           node_shape="^", label="Gray Hole", ax=ax)
    nx.draw_networkx_labels(graph, pos, font_size=7, font_color="white",
                            ax=ax)
    ax.set_title("MANET Topology (Initial State)", fontsize=14,
                 fontweight="bold")
    ax.legend(scatterpoints=1, fontsize=11, loc="upper right")
    ax.set_xlim(-10, AREA_SIZE + 10)
    ax.set_ylim(-10, AREA_SIZE + 10)
    ax.set_facecolor("#1a1a2e")
    fig.patch.set_facecolor("#1a1a2e")
    ax.tick_params(colors="white")
    ax.xaxis.label.set_color("white")
    ax.yaxis.label.set_color("white")
    ax.title.set_color("white")
    plt.tight_layout()
    plt.savefig(os.path.join(PLOTS_DIR, "network_topology.png"), dpi=150,
                facecolor="#1a1a2e")
    plt.close()

    print(f"\n  Plots saved to: {PLOTS_DIR}")


def export_results(vanilla_res: dict, trust_res: dict):
    """Export simulation results to CSV."""
    rows = []
    for stats in vanilla_res["round_stats"]:
        rows.append({"mode": "Vanilla_AODV", **stats})
    for stats in trust_res["round_stats"]:
        rows.append({"mode": "Trust_AODV", **stats})

    df = pd.DataFrame(rows)
    csv_path = os.path.join(DATA_DIR, "results.csv")
    df.to_csv(csv_path, index=False)
    print(f"  Results exported to: {csv_path}")

    # Summary table
    summary = pd.DataFrame([
        {
            "Mode": "Vanilla AODV",
            "Total Sent": vanilla_res["overall"]["total_packets_sent"],
            "Total Delivered": vanilla_res["overall"]["total_packets_delivered"],
            "Total Dropped": vanilla_res["overall"]["total_packets_dropped"],
            "PDR (%)": vanilla_res["overall"]["overall_pdr"],
        },
        {
            "Mode": "Trust-AODV",
            "Total Sent": trust_res["overall"]["total_packets_sent"],
            "Total Delivered": trust_res["overall"]["total_packets_delivered"],
            "Total Dropped": trust_res["overall"]["total_packets_dropped"],
            "PDR (%)": trust_res["overall"]["overall_pdr"],
        },
    ])
    summary_path = os.path.join(DATA_DIR, "summary.csv")
    summary.to_csv(summary_path, index=False)
    print(f"  Summary exported to: {summary_path}")


def main():
    """Main entry point for the simulation."""
    ensure_dirs()

    print("=" * 60)
    print("  MANET Trust-Based Secure Routing Simulation")
    print("  " + "=" * 56)
    print(f"  Nodes: {NUM_NODES} | Area: {AREA_SIZE}x{AREA_SIZE}m"
          f" | TX Range: {TX_RANGE}m")
    print(f"  Malicious Nodes: {int(NUM_NODES * MALICIOUS_RATIO)}"
          f" ({MALICIOUS_RATIO*100:.0f}%)")
    print(f"  Simulation Rounds: {NUM_ROUNDS}"
          f" | Packets/Round: {PACKETS_PER_ROUND}")
    print("=" * 60)

    # Step 1 & 2: Run Vanilla AODV simulation
    vanilla_results = run_simulation("vanilla", NUM_ROUNDS,
                                     PACKETS_PER_ROUND, SEED)

    # Step 3 & 4: Run Trust-AODV simulation
    trust_results = run_simulation("trust", NUM_ROUNDS,
                                   PACKETS_PER_ROUND, SEED)

    # Step 5: Compare and display results
    print("\n" + "=" * 60)
    print("  FINAL COMPARISON")
    print("=" * 60)
    v_pdr = vanilla_results["overall"]["overall_pdr"]
    t_pdr = trust_results["overall"]["overall_pdr"]
    improvement = t_pdr - v_pdr
    print(f"  Vanilla AODV PDR:  {v_pdr:.2f}%")
    print(f"  Trust-AODV PDR:    {t_pdr:.2f}%")
    print(f"  Improvement:       +{improvement:.2f}%")
    print(f"  Target PDR (85%):  "
          f"{'ACHIEVED' if t_pdr >= 85 else 'NOT YET'}")
    print("=" * 60)

    # Step 6: Generate plots
    print("\n  Generating performance plots...")
    generate_plots(vanilla_results, trust_results)

    # Step 7: Export results
    print("\n  Exporting results...")
    export_results(vanilla_results, trust_results)

    print("\n  Simulation complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()
