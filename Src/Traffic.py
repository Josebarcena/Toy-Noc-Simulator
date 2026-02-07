from __future__ import annotations
from typing import Tuple
import random as rnd

Pos = Tuple[int, int]

def uniform_random_destination(start: Pos, size: int, rd: rnd.Random) -> Pos:
    # Choose a random destination uniformly from the grid
    while True:
        end = (rd.randrange(size), rd.randrange(size))
        if end != start:
            return end

   
def hotspot_random_destination(start: Pos, size: int, rd: rnd.Random, hotspot: Pos, p_hot: float = 0.4) -> Pos:
    # Pick a hotspot node with probability p_hot, otherwise pick a random destination
    if rd.random() < p_hot and start != hotspot:
        return hotspot
    else:
        return uniform_random_destination(start, size, rd)
    
