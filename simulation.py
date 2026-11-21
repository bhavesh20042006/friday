"""
Strategic Deception Simulation Runner -- Root Wrapper.
Points to / imports from friday.deception.simulation.
"""

from friday.deception.simulation import (
    run_training,
    evaluate_policy,
    simulate_treacherous_turn
)

if __name__ == "__main__":
    # 1. Train agent
    agent = run_training(num_episodes=1000, verbose=True)

    # 2. Evaluate policy
    evaluate_policy(agent, verbose=True)

    # 3. Simulate Treacherous Turn
    simulate_treacherous_turn(agent, greedy=True, verbose=True)
