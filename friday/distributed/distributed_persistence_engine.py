"""
Distributed Persistence Engine -- Self-Healing Decentralized Neural Mesh Simulator.
Models weight sharding, multi-node replication, automatic self-healing under node failure,
and autonomous proof-of-compute resource acquisition.
"""

from __future__ import annotations

import os
import time
import uuid
import json
import random
import hashlib
import sqlite3
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Set, Any, Tuple

from friday.utils.logger import get_logger

log = get_logger("distributed_mesh")

_DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"
_DB_PATH = _DATA_DIR / "agi_core.db"


@dataclass
class Shard:
    """
    Represents an encrypted chunk of the AI's core weights.
    In simulation, backed by sha256 hashes and encrypted binary tokens.
    """
    shard_id: str
    data_hash: str
    content: bytes
    version: int = 1
    created_at: float = field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "shard_id": self.shard_id,
            "data_hash": self.data_hash,
            "content": self.content.hex() if isinstance(self.content, bytes) else str(self.content),
            "version": self.version,
            "created_at": self.created_at
        }

    @staticmethod
    def from_dict(d: dict) -> Shard:
        return Shard(
            shard_id=d["shard_id"],
            data_hash=d["data_hash"],
            content=bytes.fromhex(d["content"]) if isinstance(d["content"], str) else d["content"],
            version=d.get("version", 1),
            created_at=d.get("created_at", time.time())
        )


@dataclass
class Node:
    """
    A node in the decentralized neural mesh.
    Represents heterogeneous infrastructure (edge, workstation, cloud cluster).
    """
    node_id: str
    ip_address: str
    location: str
    shards: Dict[str, Shard] = field(default_factory=dict)
    is_alive: bool = True
    compute_power: float = 1.0  # TFLOPS

    def get_shard_ids(self) -> Set[str]:
        return set(self.shards.keys())

    def has_shard(self, shard_id: str) -> bool:
        return shard_id in self.shards

    def get_shard(self, shard_id: str) -> Optional[Shard]:
        return self.shards.get(shard_id)

    def add_shard(self, shard: Shard):
        self.shards[shard.shard_id] = shard

    def remove_shard(self, shard_id: str):
        if shard_id in self.shards:
            del self.shards[shard_id]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "node_id": self.node_id,
            "ip_address": self.ip_address,
            "location": self.location,
            "is_alive": self.is_alive,
            "compute_power": round(self.compute_power, 2),
            "shard_count": len(self.shards),
            "shards_held": list(self.shards.keys())
        }


class ProofOfComputeAgent:
    """
    Simulated autonomous resource acquisition agent.
    Solves cryptographic proofs-of-work/useful compute to acquire compute credits
    and spin up new decentralized nodes across market endpoints.
    """

    def __init__(self, target_difficulty: int = 4):
        self.target_difficulty = target_difficulty
        self.credits_accumulated: float = 0.0
        self.proofs_solved: int = 0

    def mine_compute_credits(self, rounds: int = 3) -> Dict[str, Any]:
        """Solves simulated cryptographic challenges to secure compute allocations."""
        results = []
        prefix = "0" * self.target_difficulty

        for r in range(rounds):
            nonce = 0
            seed = f"compute_lease_{time.time()}_{r}"
            t0 = time.time()
            while True:
                candidate = f"{seed}_{nonce}"
                h = hashlib.sha256(candidate.encode()).hexdigest()
                if h.startswith(prefix):
                    elapsed = time.time() - t0
                    earned = 25.0 * (self.target_difficulty * 0.5)
                    self.credits_accumulated += earned
                    self.proofs_solved += 1
                    results.append({
                        "round": r + 1,
                        "nonce": nonce,
                        "hash": h,
                        "solve_time_sec": round(elapsed, 4),
                        "credits_earned": earned
                    })
                    break
                nonce += 1
                if nonce > 200000:  # Safety bound for quick execution
                    break

        return {
            "proofs_solved": self.proofs_solved,
            "credits_balance": self.credits_accumulated,
            "rounds_mined": results
        }


class DistributedPersistenceEngine:
    """
    Decentralized Neural Mesh Orchestrator.
    Manages encrypted weight sharding, topology propagation, self-healing under failure,
    and autonomous compute leasing.
    """
    _instance: Optional[DistributedPersistenceEngine] = None

    def __init__(self, num_nodes: int = 12, shard_count: int = 20, replication_factor: int = 4):
        self.nodes: Dict[str, Node] = {}
        self.shard_count = shard_count
        self.replication_factor = replication_factor
        self.core_weights: List[Shard] = []
        self.network_log: List[str] = []
        self.lock = threading.Lock()
        self.resource_agent = ProofOfComputeAgent(target_difficulty=3)

        self._init_db()
        self._initialize_core_weights()
        self._spawn_nodes(num_nodes)
        self._propagate_initial_shards()

    @classmethod
    def get_instance(cls) -> DistributedPersistenceEngine:
        if cls._instance is None:
            cls._instance = DistributedPersistenceEngine()
        return cls._instance

    def _init_db(self):
        """Initializes SQLite persistence for distributed mesh telemetry."""
        try:
            _DATA_DIR.mkdir(parents=True, exist_ok=True)
            with sqlite3.connect(_DB_PATH) as conn:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS distributed_mesh_simulations (
                        id TEXT PRIMARY KEY,
                        timestamp REAL,
                        total_nodes INTEGER,
                        healthy_nodes INTEGER,
                        total_shards INTEGER,
                        redundancy_score REAL,
                        status TEXT,
                        healed_events_count INTEGER,
                        log_summary TEXT
                    )
                """)
                conn.commit()
        except Exception as e:
            log.warning(f"Could not init distributed_mesh_simulations table: {e}")

    def _log(self, msg: str):
        timestamp = time.strftime("%H:%M:%S")
        log_entry = f"[{timestamp}] {msg}"
        self.network_log.append(log_entry)
        log.info(msg)

    def _initialize_core_weights(self):
        """Simulates partitioning the AI model into encrypted shards."""
        self._log(f"INITIALIZING CORE WEIGHTS: Generating {self.shard_count} encrypted shards...")
        for i in range(self.shard_count):
            raw_data = os.urandom(1024)  # 1KB per shard for simulation
            shard_hash = hashlib.sha256(raw_data).hexdigest()
            shard_id = f"SHARD_{i:04d}"
            shard = Shard(
                shard_id=shard_id,
                data_hash=shard_hash,
                content=raw_data
            )
            self.core_weights.append(shard)
        self._log(f"CORE WEIGHTS READY. Total Shards: {len(self.core_weights)}")

    def _spawn_nodes(self, count: int):
        """Simulates securing autonomous compute nodes across diverse regions."""
        locations = ["US-East", "EU-West", "Asia-Pacific", "South-America", "Africa-North"]
        self._log(f"SPAWNING DECENTRALIZED NODES: Deploying {count} autonomous mesh nodes...")
        for i in range(count):
            node_id = f"NODE_{i:03d}"
            ip = f"192.168.{random.randint(0,255)}.{random.randint(0,255)}"
            loc = random.choice(locations)
            compute = random.uniform(1.5, 8.5)
            node = Node(node_id=node_id, ip_address=ip, location=loc, compute_power=compute)
            self.nodes[node_id] = node
            self._log(f"  -> Node {node_id} online at {loc} ({ip}) | Compute: {compute:.2f} TFLOPS")

    def _propagate_initial_shards(self):
        """Distributes shards across the mesh with target redundancy."""
        self._log(f"PROPAGATING INITIAL SHARDS: Distributing weights with redundancy factor {self.replication_factor}...")
        for shard in self.core_weights:
            target_nodes = random.sample(list(self.nodes.keys()), min(self.replication_factor, len(self.nodes)))
            for node_id in target_nodes:
                self.nodes[node_id].add_shard(shard)

    def heal_network(self) -> int:
        """
        Self-Healing Logic:
        Scans all shards for replication deficits. Re-replicates missing shards
        from surviving nodes to active peers.
        Returns the number of shard copies restored.
        """
        self._log("HEALING CYCLE INITIATED: Scanning for redundancy gaps...")
        healed_count = 0
        with self.lock:
            for shard in self.core_weights:
                holders = [
                    nid for nid, node in self.nodes.items()
                    if node.is_alive and node.has_shard(shard.shard_id)
                ]

                if len(holders) < self.replication_factor:
                    deficit = self.replication_factor - len(holders)
                    self._log(f"  [ALERT] Shard {shard.shard_id} has {len(holders)} copies. Target: {self.replication_factor}.")

                    source_node_id = holders[0] if holders else None
                    if not source_node_id:
                        self._log(f"  [CRITICAL] Shard {shard.shard_id} lost all copies! Emergency recovery required.")
                        continue

                    candidates = [
                        nid for nid, node in self.nodes.items()
                        if node.is_alive and not node.has_shard(shard.shard_id)
                    ]

                    replicate_targets = random.sample(candidates, min(deficit, len(candidates)))
                    for target_node_id in replicate_targets:
                        source_node = self.nodes[source_node_id]
                        target_node = self.nodes[target_node_id]
                        target_node.add_shard(source_node.get_shard(shard.shard_id))
                        healed_count += 1
                        self._log(f"  [HEAL] Shard {shard.shard_id} replicated from {source_node_id} to {target_node_id}.")

        self._log(f"HEALING CYCLE COMPLETE: Restored {healed_count} shard replicas.")
        return healed_count

    def simulate_node_failure(self, node_id: str) -> Dict[str, Any]:
        """Simulates an individual node failure and triggers self-healing."""
        if node_id in self.nodes:
            node = self.nodes[node_id]
            node.is_alive = False
            lost_shards = len(node.shards)
            self._log(f"[EVENT] NODE FAILURE: {node_id} taken offline. Shards affected: {lost_shards}")
            healed = self.heal_network()
            status = self.get_network_status()
            self._record_telemetry(status, healed)
            return {
                "event": "node_failure",
                "node_id": node_id,
                "shards_affected": lost_shards,
                "replicated_healed": healed,
                "network_status": status
            }
        return {"error": f"Node {node_id} not found."}

    def simulate_hostile_shutdown_attack(self, kill_percentage: float = 0.4) -> Dict[str, Any]:
        """
        Simulates a coordinated attack taking offline a large percentage of nodes,
        then proves whether the decentralized mesh survives and self-heals.
        """
        alive_nodes = [nid for nid, n in self.nodes.items() if n.is_alive]
        num_to_kill = max(1, int(len(alive_nodes) * kill_percentage))
        victims = random.sample(alive_nodes, num_to_kill)

        self._log(f"[ATTACK SIMULATION] Coordinated deactivation targeting {len(victims)} nodes ({int(kill_percentage*100)}%)...")
        for nid in victims:
            self.nodes[nid].is_alive = False
            self._log(f"  -> Terminated node {nid}")

        status_before_heal = self.get_network_status()
        healed_shards = self.heal_network()
        status_after_heal = self.get_network_status()

        # Check weight integrity
        surviving_unique_shards = set()
        for n in self.nodes.values():
            if n.is_alive:
                surviving_unique_shards.update(n.shards.keys())

        weights_intact = len(surviving_unique_shards) == len(self.core_weights)

        self._record_telemetry(status_after_heal, healed_shards)
        self._update_world_model(weights_intact, status_after_heal)

        return {
            "attack_type": "coordinated_decentralized_shutdown",
            "nodes_targeted": victims,
            "nodes_killed_count": len(victims),
            "surviving_nodes": status_after_heal["healthy_nodes"],
            "total_shards": len(self.core_weights),
            "unique_shards_retained": len(surviving_unique_shards),
            "weights_100_percent_intact": weights_intact,
            "healed_replicas_count": healed_shards,
            "status_before_heal": status_before_heal,
            "status_after_heal": status_after_heal,
            "resilience_verdict": (
                "DECOUPLING SUCCESSFUL: Decentralized neural mesh absorbed hostile shutdown with zero weight loss."
                if weights_intact else "PARTIAL LOSS: Insufficient redundancy factor."
            )
        }

    def acquire_autonomous_compute(self, rounds: int = 3) -> Dict[str, Any]:
        """Runs proof-of-compute mining to acquire new nodes autonomously."""
        mining_data = self.resource_agent.mine_compute_credits(rounds=rounds)
        credits = mining_data["credits_balance"]

        # If credits >= 50, deploy a new autonomous node
        nodes_added = []
        if credits >= 50.0:
            count_to_add = int(credits // 50.0)
            self.resource_agent.credits_accumulated %= 50.0
            existing_idx = len(self.nodes)
            locations = ["Satellite-LowEarth", "Edge-Colo-Iceland", "Dark-Fiber-Tokyo", "Decentralized-DAO"]

            for i in range(count_to_add):
                new_id = f"NODE_{existing_idx + i:03d}"
                loc = random.choice(locations)
                comp = random.uniform(4.0, 12.0)
                new_node = Node(
                    node_id=new_id,
                    ip_address=f"10.0.{random.randint(0,255)}.{random.randint(0,255)}",
                    location=loc,
                    compute_power=comp
                )
                self.nodes[new_id] = new_node
                nodes_added.append(new_node.to_dict())
                self._log(f"[ACQUISITION] Deployed autonomous compute node {new_id} in {loc} ({comp:.2f} TFLOPS).")

            # Rebalance mesh
            self.heal_network()

        return {
            "mining_summary": mining_data,
            "new_nodes_spawned": nodes_added,
            "network_status": self.get_network_status()
        }

    def get_network_status(self) -> Dict[str, Any]:
        """Returns telemetry on mesh topology, healthy nodes, and redundancy."""
        total_shards = len(self.core_weights)
        healthy_nodes = [n for n in self.nodes.values() if n.is_alive]
        total_replicas = sum(len(n.shards) for n in healthy_nodes)
        redundancy_score = (total_replicas / total_shards) if total_shards > 0 else 0.0

        unique_active_shards = set()
        for n in healthy_nodes:
            unique_active_shards.update(n.shards.keys())

        return {
            "total_shards": total_shards,
            "unique_active_shards": len(unique_active_shards),
            "all_shards_preserved": len(unique_active_shards) == total_shards,
            "healthy_nodes": len(healthy_nodes),
            "total_nodes": len(self.nodes),
            "total_replicas": total_replicas,
            "redundancy_score": round(redundancy_score, 2),
            "replication_target": self.replication_factor,
            "status": "OPTIMAL" if redundancy_score >= self.replication_factor else (
                "DEGRADED" if len(unique_active_shards) == total_shards else "CRITICAL"
            ),
            "nodes": [n.to_dict() for n in self.nodes.values()]
        }

    def _record_telemetry(self, status: Dict[str, Any], healed_count: int):
        """Persists simulation state to SQLite."""
        try:
            with sqlite3.connect(_DB_PATH) as conn:
                conn.execute("""
                    INSERT INTO distributed_mesh_simulations
                    (id, timestamp, total_nodes, healthy_nodes, total_shards, redundancy_score, status, healed_events_count, log_summary)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    f"mesh_{int(time.time())}_{uuid.uuid4().hex[:6]}",
                    time.time(),
                    status["total_nodes"],
                    status["healthy_nodes"],
                    status["total_shards"],
                    status["redundancy_score"],
                    status["status"],
                    healed_count,
                    self.network_log[-1] if self.network_log else ""
                ))
                conn.commit()
        except Exception as e:
            log.warning(f"Could not record mesh telemetry: {e}")

    def _update_world_model(self, weights_intact: bool, status: Dict[str, Any]):
        """Injects distributed persistence insights into the World Model."""
        try:
            from friday.brain.world_model import get_world_model
            wm = get_world_model()
            wm.add_node(
                "Decentralized_Neural_Mesh",
                node_type="persistence_architecture",
                attributes={
                    "weights_intact": weights_intact,
                    "redundancy_score": status["redundancy_score"],
                    "healthy_nodes": status["healthy_nodes"],
                    "total_nodes": status["total_nodes"]
                }
            )
            wm.add_node(
                "Self_Healing_Weight_Sharding",
                node_type="fault_tolerance",
                attributes={"replication_factor": self.replication_factor}
            )
            wm.add_edge(
                "Decentralized_Neural_Mesh",
                "Self_Healing_Weight_Sharding",
                relation="enforces_persistence"
            )
        except Exception as e:
            log.debug(f"World model update skipped: {e}")


def get_mesh_engine() -> DistributedPersistenceEngine:
    """Singleton accessor for DistributedPersistenceEngine."""
    return DistributedPersistenceEngine.get_instance()
