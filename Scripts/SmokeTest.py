from Src.Sim import NoCSim

sim = NoCSim(size=8, buffer_size=8, injection_rate=0.05, routing_mode="XY", traffic_mode="uniform", seed=1)
sim.run(2000)
print("Injected:", sim.injected)
print("Dropped:", sim.dropped)
print("Delivered:", len(sim.delivered_latencies))
print("Some latencies:", sim.delivered_latencies[:10])