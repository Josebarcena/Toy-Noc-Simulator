from __future__ import annotations
import os
import pandas as pd
import matplotlib.pyplot as plt

from Src.Sim import NoCSim
from Src.Metrics import summarize_latencies

N_RUNS = 10

def drain_until_below(sim, threshold=10, max_ticks=20000, check_every=200):
    old = sim.injection_rate
    sim.injection_rate = 0.0

    for ticks in range(0, max_ticks, check_every):
        sim.run(check_every)
        inflight = (sum(len(q) for q in sim.buffers_x.values()) +
                    sum(len(q) for q in sim.buffers_y.values()))
        if inflight <= threshold:
            sim.injection_rate = old
            return True, inflight, ticks + check_every

    sim.injection_rate = old
    return False, inflight, max_ticks


def run_one(
    size: int,
    buffer_size: int,
    injection_rate: float,
    routing_mode: str,
    traffic_mode: str,
    seed: int,
    hotspot=(0, 0),
    p_hot: float = 0.4,
    warmup: int = 1000,
    measure: int = 10000,
):
    sim = NoCSim(
        size=size,
        buffer_size=buffer_size,
        injection_rate=injection_rate,
        routing_mode=routing_mode,
        traffic_mode=traffic_mode,
        hotspot=hotspot,
        p_hot=p_hot,
        seed=seed,
    )

    # Warmup
    sim.run(warmup)

    # Drain adaptive 
    drain_ok, inflight_drain, drain_ticks = drain_until_below(sim)

    # Window metrics
    sim.reset_stats()
    sim.run(measure)

    # Metrics
    summ = summarize_latencies(sim.delivered_latencies)
    throughput = len(sim.delivered_latencies) / max(1, measure)

    return {
        "inj_rate": injection_rate,
        "routing": routing_mode,
        "traffic": traffic_mode,
        "avg_lat": summ["avg"],
        "p95_lat": summ["p95"],
        "p99_lat": summ["p99"],
        "throughput": throughput,
        "delivered": len(sim.delivered_latencies),
        "dropped": sim.dropped,
        "drain_ok": drain_ok,
        "drain_ticks": drain_ticks,
        "inflight_after_drain": inflight_drain,
    }

def main():
    size = 8
    buffer_size = 8
    seeds = list(range(1, N_RUNS + 1)) 

    routing_mode = "XY"          # or "torus_dor"
    traffic_mode = "uniform"     # or "hotspot"
    hotspot = (0, 0)
    p_hot = 0.4

    inj_rates = [i/100 for i in range(1, 31, 2)]  # 0.01, 0.03, ..., 0.29

    rows = []
    for inj in inj_rates:
        runs = [
            run_one(size, buffer_size, inj, routing_mode, traffic_mode, seed=s,
                    hotspot=hotspot, p_hot=p_hot)
            for s in seeds
        ]
        df_runs = pd.DataFrame(runs)

        row = {
            "inj_rate": inj,
            "routing": routing_mode,
            "traffic": traffic_mode,

            "avg_lat": df_runs["avg_lat"].mean(),
            "p95_lat": df_runs["p95_lat"].mean(),
            "p99_lat": df_runs["p99_lat"].mean(),
            "throughput": df_runs["throughput"].mean(),
            "delivered": df_runs["delivered"].mean(),
            "dropped": df_runs["dropped"].mean(),
        }
        for col in ["avg_lat", "p95_lat", "p99_lat", "throughput", "delivered", "dropped"]:
            row[f"std_{col}"] = df_runs[col].std(ddof=1)

        if "drain_ok" in df_runs.columns:
            row["drain_ok_rate"] = df_runs["drain_ok"].mean() # fraction of runs that successfully drained
        if "inflight_after_drain" in df_runs.columns:
            row["inflight_after_drain"] = df_runs["inflight_after_drain"].mean()

        rows.append(row)

    df = pd.DataFrame(rows)
    out_csv = f"results/sweep_{routing_mode}_{traffic_mode}_n{size}_b{buffer_size}.csv"

    os.makedirs("results", exist_ok=True)
    df.to_csv(out_csv, index=False)
    print(df)

    # Plot: avg + p99 latency vs injection rate
    plt.figure()
    plt.plot(df["inj_rate"], df["avg_lat"], label="avg latency")
    plt.plot(df["inj_rate"], df["p99_lat"], label="p99 latency")
    plt.xlabel("Injection rate")
    plt.ylabel("Latency (ticks)")
    plt.title(f"{routing_mode} / {traffic_mode} (N={size}, B={buffer_size})")
    plt.legend()
    plt.tight_layout()

    out_png = out_csv.replace(".csv", ".png")
    plt.savefig(out_png, dpi=160)
    print("Saved:", out_csv, out_png)

if __name__ == "__main__":
    main()