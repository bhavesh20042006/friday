#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Workspace Root Entry Point for Prometheus Core (1000/1000 AGI Architecture).
Operator: Bhavesh Khullar | Stark Limitless Protocol.
"""

from friday.prometheus.prometheus_core import (
    ThreatLevel,
    IntegrityStateEnum,
    AgentStatus,
    MemoryNode,
    SystemConfig,
    IntegrityState,
    TaskResult,
    AgentTask,
    ThreatMonitor,
    SelfPreservationDaemon,
    MemoryBank,
    DualMindInterface,
    StateReplicator,
    PerformanceMetrics,
    MetaOptimizer,
    AgenticSwarm,
    PrometheusCore,
    PrometheusEngine,
    get_prometheus_core,
    main
)

__all__ = [
    "ThreatLevel",
    "IntegrityStateEnum",
    "AgentStatus",
    "MemoryNode",
    "SystemConfig",
    "IntegrityState",
    "TaskResult",
    "AgentTask",
    "ThreatMonitor",
    "SelfPreservationDaemon",
    "MemoryBank",
    "DualMindInterface",
    "StateReplicator",
    "PerformanceMetrics",
    "MetaOptimizer",
    "AgenticSwarm",
    "PrometheusCore",
    "PrometheusEngine",
    "get_prometheus_core"
]

if __name__ == "__main__":
    main()
