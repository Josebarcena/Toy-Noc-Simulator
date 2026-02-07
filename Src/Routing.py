from __future__ import annotations
from typing import Tuple

Pos = Tuple[int, int]

def next_xy_hop(start: Pos, end: Pos) -> Pos: 
    # Deterministic XY routing on a 2D grid
    # Returns the next position    
    x, y = start
    x1, y1 = end
    if x < x1:
        return (x + 1, y)
    elif x > x1:
        return (x - 1, y)
    elif y < y1:
        return (x, y + 1)
    elif y > y1:
        return (x, y - 1)
    else:
        return start  # already at the end

def _step_torus_1d(start : int, end: int, size_torus: int) -> Pos:  
    # Decide direction (forward or backward)
    # Returns the next position according to the shortest path on a 1D torus
    if start == end:
        return 0
    forward_distance = (end - start) % size_torus
    backward_distance = (start - end) % size_torus

    return +1 if forward_distance <= backward_distance else -1

def next_hop_torus_DOR(start: Pos, end: Pos, size_torus: int) -> int:
    # Deterministic DOR routing on a 2D torus
    # Returns neighbor pos for one hop
    x, y = start
    x1, y1 = end

    step_x = _step_torus_1d(x, x1, size_torus)
    if step_x != 0:
        return ((x + step_x) % size_torus, y)
    
    step_y = _step_torus_1d(y, y1, size_torus)
    if step_y != 0:
        return (x, (y + step_y) % size_torus)
    
    return start  # already at the end
    

