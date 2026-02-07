from __future__ import annotations
from dataclasses import dataclass
from collections import defaultdict, deque
from typing import Deque, Dict, List, Tuple, Optional
import random as rnd

from Src.Routing import next_xy_hop, next_hop_torus_DOR
from Src.Traffic import uniform_random_destination, hotspot_random_destination

Pos = Tuple[int, int]

@dataclass(frozen=True)
class Packet:
    pid: int
    src: Pos
    dst: Pos
    t_inject: int

class NoCSim:
    def __init__(
            self,
            size: int,
            buffer_size: int,
            injection_rate: float,
            routing_mode: str = 'XY',
            traffic_mode: str = 'uniform',
            hotspot: Optional[Pos] = (0, 0),
            p_hot: float = 0.4,
            seed: Optional[int] = 33
    ) -> None:
        self.size = size
        self.buffer_size = buffer_size
        self.injection_rate = injection_rate
        self.routing_mode = routing_mode
        self.traffic_mode = traffic_mode
        self.hotspot = hotspot
        self.p_hot = p_hot


        self.rd = rnd.Random(seed)

        #########VALIDATION
        self._validate_config()

        self.t = 0
        self.next_pid = 0

        self.buffers_x: Dict[Pos, Deque[Packet]] = {(x, y): deque() for x in range(size) for y in range(size)}
        self.buffers_y: Dict[Pos, Deque[Packet]] = {(x, y): deque() for x in range(size) for y in range(size)}

        self.injected = 0
        self.dropped = 0
        self.delivered_latencies: List[int] = []

    def _validate_config(self) -> None:
        if not (0.0 <= self.injection_rate <= 1.0):
            raise ValueError(f"inj_rate must be in [0,1], got {self.injection_rate}")

        if self.buffer_size <= 0:
            raise ValueError(f"buffer_size must be > 0, got {self.buffer_size}")

        if self.routing_mode not in ("XY", "torus_dor"):
            raise ValueError(f"Unknown routing_mode: {self.routing_mode}")

        if self.traffic_mode not in ("uniform", "hotspot"):
            raise ValueError(f"Unknown traffic_mode: {self.traffic_mode}")

        if self.traffic_mode == "hotspot":
            hx, hy = self.hotspot
            if not (0 <= hx < self.size and 0 <= hy < self.size):
                raise ValueError(f"Hotspot out of bounds: {self.hotspot} for size={self.size}")
            if not (0.0 <= self.p_hot <= 1.0):
                raise ValueError(f"p_hot must be in [0,1], got {self.p_hot}")
              
    def _pick_destination(self, src: Pos) -> Pos:
        if self.traffic_mode == "uniform":
            return uniform_random_destination(src, self.size, self.rd)
        else:  # hotspot
            return hotspot_random_destination(src, self.size, self.rd, self.hotspot, self.p_hot)

    def _next_hop(self, curr: Pos, dst: Pos) -> Pos:
        if self.routing_mode == "XY":
            return next_xy_hop(curr, dst)
        else:  # torus_dor
            return next_hop_torus_DOR(curr, dst, self.size)
            
    def _inject(self) -> None:
        for x in range(self.size):
            for y in range(self.size):
                src = (x, y)
                if self.rd.random() < self.injection_rate:
                    dst = self._pick_destination(src)
                    dx, dy = dst

                    # decide VC inicial
                    if x != dx:
                        q = self.buffers_x[src]
                    else:
                        q = self.buffers_y[src]

                    if len(q) >= self.buffer_size:
                        self.dropped += 1
                        continue

                    pkt = Packet(
                        pid=self.next_pid,
                        src=src,
                        dst=dst,
                        t_inject=self.t,
                    )
                    self.next_pid += 1
                    q.append(pkt)
                    self.injected += 1

    def _forward_and_deliver(self) -> None:
        # moves: (from_vc, curr, to_vc, nxt, pkt)
        # from_vc / to_vc: "X" o "Y"
        moves = []
        deliveries = []  # (curr, pkt)

        # Reservas de entradas por VC destino
        res_x = defaultdict(int)  # pos -> count
        res_y = defaultdict(int)

        for curr in self.buffers_x.keys():  # mismo set de nodos
            # 1) Prioridad: VC-Y
            qy = self.buffers_y[curr]
            if qy:
                pkt = qy[0]
                if curr == pkt.dst:
                    deliveries.append((curr, pkt))
                    continue

                # mover en Y (solo cambia y)
                nxt = self._next_hop(curr, pkt.dst)  # tu XY ya decidirá Y si X ya coincide
                # pero para estar seguros, puedes imponer aquí que solo se mueva en Y:
                # (opcional si tu next_xy_hop ya hace DOR)
                if len(self.buffers_y[nxt]) + res_y[nxt] < self.buffer_size:
                    res_y[nxt] += 1
                    moves.append(("Y", curr, "Y", nxt, pkt))
                continue  # si Y tenía algo, no procesamos X este tick

            # 2) Si no había Y, procesamos VC-X
            qx = self.buffers_x[curr]
            if not qx:
                continue
            pkt = qx[0]
            dx, dy = pkt.dst

            # Si ya completó X, pasa a VC-Y localmente
            if curr[0] == dx:
                if len(self.buffers_y[curr]) + res_y[curr] < self.buffer_size:
                    res_y[curr] += 1
                    moves.append(("X", curr, "Y", curr, pkt))  # "nxt==curr": solo cambio de VC
                # si no cabe en Y local, se bloquea
                continue

            # Si no, mover en X
            nxt = self._next_hop(curr, pkt.dst)
            if len(self.buffers_x[nxt]) + res_x[nxt] < self.buffer_size:
                res_x[nxt] += 1
                moves.append(("X", curr, "X", nxt, pkt))

        # Aplicar entregas (desde Y)
        for curr, pkt in deliveries:
            # confirm head
            if self.buffers_y[curr] and self.buffers_y[curr][0].pid == pkt.pid:
                self.buffers_y[curr].popleft()
                self.delivered_latencies.append(self.t - pkt.t_inject)

        # Aplicar movimientos
        for from_vc, curr, to_vc, nxt, pkt in moves:
            src_q = self.buffers_x[curr] if from_vc == "X" else self.buffers_y[curr]
            if not src_q or src_q[0].pid != pkt.pid:
                continue
            src_q.popleft()

            # Cambio de VC local (X->Y en el mismo nodo)
            if curr == nxt and from_vc == "X" and to_vc == "Y":
                # ya reservamos hueco
                self.buffers_y[curr].append(pkt)
                continue

            dst_q = self.buffers_x[nxt] if to_vc == "X" else self.buffers_y[nxt]
            if len(dst_q) >= self.buffer_size:
                # defensa: si se llenó entre decisión y aplicación, bloquea (opcional revert)
                # src_q.appendleft(pkt)  # revertir si quieres
                continue
            dst_q.append(pkt)

    def step(self) -> None:
        #Advance simulation by one tick.
        self._forward_and_deliver()
        self._inject()
        self.t += 1

    def reset_stats(self) -> None:
        #Reset counters/latencies (useful after warm-up).
        self.injected = 0
        self.dropped = 0
        self.delivered_latencies.clear()

    def run(self, ticks: int) -> None:
        for _ in range(ticks):
            self.step()