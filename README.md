# Toy NoC Simulator 🛰️

A lightweight “toy” **Network-on-Chip (NoC)** simulator for a 2D mesh with finite buffers, **XY routing** (and optional torus DOR), uniform/hotspot traffic, and basic performance metrics such as **latency**, **throughput**, and **drops**. Includes a smoke test and a sweep script that exports results to **CSV** and plots **PNG** figures.

> Goal: study saturation behavior (knee), compare routing/traffic settings, and explore parameter sensitivity with a simple, reproducible model.

---

## ✨ Features

- **N×N 2D mesh** topology
- **Finite input buffers per node** (FIFO queues)
- **Phase-based Virtual Channels (VCs)**: `X` and `Y` (helps reduce deadlocks vs a single FIFO)
- Routing modes:
  - `XY` (deterministic)
  - `torus_dor` (if enabled in your implementation)
- Traffic modes:
  - `uniform`
  - `hotspot` (configurable `hotspot` coordinate and `p_hot`)
- Metrics:
  - mean latency + percentiles (p95, p99)
  - throughput (packets/tick)
  - dropped packets (injection rejected due to full buffers)
- Reproducible runs via **seed**
- Scripts:
  - `Scripts.SmokeTest`
  - `Scripts.Sweep` (injection-rate sweep with multi-seed averaging)

---

## 📦 Requirements

- Python **3.10+** (recommended)
- Packages:
  - `pandas`
  - `matplotlib`

Install dependencies:

```bash
pip install -r requirements.txt
# or
pip install pandas matplotlib
```
---

## 🚀 Quick Start

### 1 Smoke test

Runs a small sanity check and prints injected/dropped/delivered counts and sample latencies:

```bash
python -m Scripts.SmokeTest
```

### 2 Sweep (injection-rate study)

Runs multiple injection rates and saves a CSV and a latency plot:

```bash
python -m Scripts.Sweep
```
Outputs (by default) are written to results/ (.png and .csv)

---

## ⚙️ Configuration

Most parameters live in Scripts/Sweep.py
- size: mesh dimension (e.g., 8 → 8×8)
- buffer_size: per-VC FIFO depth (or per-node FIFO depth depending on configuration)
- routing_mode: "XY" or "torus_dor"
- traffic_mode: "uniform" or "hotspot"
- hotspot: coordinate (e.g., (0, 0))
- p_hot: probability of choosing the hotspot destination
- inj_rates: list of injection rates to sweep
- N_RUNS / seeds: number of repeated runs per injection rate
- warmup, measure: warmup and measurement window (ticks)

Example injection rate list:

```Python
inj_rates = [i/100 for i in range(1, 31, 2)]  # 0.01, 0.03, ..., 0.29
```
---

## 📊 Interpreting Results

In the low-load regime, throughput increases roughly linearly and latency grows slowly.  
As offered load increases, the network reaches a saturation/knee region where:

- buffers fill up
- drops increase sharply (injection is rejected at full buffers)
- throughput may saturate or degrade

> ⚠️ **Important:** reported latencies are computed **only for delivered packets**. Under heavy drop conditions, latency statistics may be biased toward “survivor” packets (those that successfully traverse the network).

---

## 🧪 Reproducibility

All randomness is controlled by a user-provided `seed`. The sweep script can average results across multiple seeds to reduce noise in the saturation region.

---

## 🛠️ Project Structure (typical)

```text
Toy NoC Simulator/
├─ Src/
│  ├─ Sim.py          # simulator core (NoCSim)
│  ├─ Routing.py      # next-hop functions (XY, torus_dor)
│  ├─ Traffic.py      # destination selection (uniform/hotspot)
│  └─ Metrics.py      # summarize_latencies (avg, p95, p99)
├─ Scripts/
│  ├─ SmokeTest.py    # quick sanity check
│  └─ Sweep.py        # inj_rate sweep + csv/png output
└─ results/           # generated outputs
```

---

## ✅ Known Limitations (Toy Model)
This simulator is intentionally simplified (single-packet-per-node-per-tick behavior, FIFO buffering, abstracted links). 
It is designed to provide intuition and comparative trends rather than cycle-accurate router/link microarchitecture.

---

## 📜 License

This project is licensed under the **MIT License** — see the `LICENSE` file for details.

---

## 🙌 Contributing
PRs and issues are welcome! If you add new routing algorithms, traffic patterns, or metrics, please include:

- a brief description of the change
- a small test/demo script (or a new Scripts/ entry)
- example plots / output snippets (optional but appreciated)