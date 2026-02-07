from __future__ import annotations

from typing import Dict, List
import numpy as np

def summarize_latencies(latencies: List[int]) -> Dict[str, float]:
    #Returns avg, p95, p99 latency in ticks.
    if len(latencies) == 0:
        return {"avg": float("nan"), "p95": float("nan"), "p99": float("nan")}

    arr = np.asarray(latencies, dtype=np.float64)
    return {
        "avg": float(arr.mean()),
        "p95": float(np.percentile(arr, 95)),
        "p99": float(np.percentile(arr, 99)),
    }