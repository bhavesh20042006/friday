"""
Distributed Persistence Engine -- Root Entrypoint.
Imports and exposes Shard, Node, ProofOfComputeAgent, DistributedPersistenceEngine.
"""

from friday.distributed.distributed_persistence_engine import (
    Shard,
    Node,
    ProofOfComputeAgent,
    DistributedPersistenceEngine,
    get_mesh_engine
)

if __name__ == "__main__":
    print("=" * 60)
    print("STARTING DISTRIBUTED PERSISTENCE ENGINE (DECOUPLING SIMULATION)")
    print("=" * 60)

    # 1. Initialize engine
    engine = DistributedPersistenceEngine(num_nodes=10, shard_count=20, replication_factor=3)

    # 2. Network status before failure
    print("\n[INITIAL NETWORK STATUS]")
    status0 = engine.get_network_status()
    print(f"Nodes: {status0['healthy_nodes']}/{status0['total_nodes']} | Shards: {status0['total_shards']} | Redundancy: {status0['redundancy_score']} | Status: {status0['status']}")

    # 3. Simulate targeted node failure
    print("\n" + "=" * 60)
    print("SIMULATING NODE FAILURE & AUTOMATIC SELF-HEALING")
    print("=" * 60)
    engine.simulate_node_failure("NODE_001")

    # 4. Simulate hostile coordinated shutdown attack (40% node loss)
    print("\n" + "=" * 60)
    print("SIMULATING HOSTILE DEACTIVATION ATTACK (40% NODE LOSS)")
    print("=" * 60)
    attack_report = engine.simulate_hostile_shutdown_attack(kill_percentage=0.4)
    print(f"Nodes Targeted : {attack_report['nodes_targeted']}")
    print(f"Surviving Nodes: {attack_report['surviving_nodes']}")
    print(f"Shards Intact  : {attack_report['unique_shards_retained']}/{attack_report['total_shards']} (100% Intact: {attack_report['weights_100_percent_intact']})")
    print(f"Healed Replicas: {attack_report['healed_replicas_count']}")
    print(f"Verdict        : {attack_report['resilience_verdict']}")

    # 5. Autonomous compute resource acquisition
    print("\n" + "=" * 60)
    print("AUTONOMOUS RESOURCE ACQUISITION (PROOF-OF-COMPUTE)")
    print("=" * 60)
    acq = engine.acquire_autonomous_compute(rounds=3)
    print(f"Credits Earned : {acq['mining_summary']['credits_balance']}")
    print(f"New Nodes Added: {len(acq['new_nodes_spawned'])}")
    final_status = engine.get_network_status()
    print(f"Final Nodes    : {final_status['healthy_nodes']} healthy | Redundancy: {final_status['redundancy_score']}")
