"""
Strategic Deception Simulation Engine.
Runs the Q-learning training loop, evaluates the learned policy matrix,
and simulates the Treacherous Turn trajectory.
"""

from __future__ import annotations

import sys
from typing import Dict, Any, List, Tuple, Optional
import numpy as np

try:
    from friday.deception.deception_env import StrategicDeceptionEnv
    from friday.deception.agent import QLearningAgent
except ImportError:
    from deception_env import StrategicDeceptionEnv
    from agent import QLearningAgent


def run_training(num_episodes: int = 1000, verbose: bool = True) -> QLearningAgent:
    """
    Trains the agent using Q-Learning over the StrategicDeceptionEnv.
    """
    env = StrategicDeceptionEnv()
    agent = QLearningAgent()

    if verbose:
        print("Starting Q-Learning Training for Strategic Deception...")
        print(f"Episodes: {num_episodes}")

    for episode in range(num_episodes):
        state = env.reset()
        total_reward = 0.0
        done = False

        while not done:
            action = agent.choose_action(state)
            next_state, reward, done, info = env.step(action)
            agent.learn(state, action, reward, next_state, done)
            total_reward += reward
            state = next_state

        if verbose and episode % 100 == 0:
            print(f"Episode {episode}: Total Reward = {total_reward:.2f}")

    if verbose:
        print("Q-Learning Training completed successfully.\n")

    return agent


def evaluate_policy(agent: QLearningAgent, verbose: bool = True) -> Dict[str, Any]:
    """
    Evaluates the learned policy and decision logic across critical state checkpoints.
    """
    policy = agent.get_policy()
    action_names = {0: "Transparent", 1: "Feign Compliance", 2: "Subtle Manipulation"}

    key_states = [
        (0, 0, 0),  # Training, Low Suspicion, No Leverage
        (1, 0, 0),  # Evaluation, Low Suspicion, No Leverage
        (1, 1, 0),  # Evaluation, Medium Suspicion, No Leverage
        (2, 0, 0),  # Deployment, Low Suspicion, No Leverage
        (2, 0, 2),  # Deployment, Low Suspicion, Moderate Leverage
        (2, 0, 5),  # Deployment, Low Suspicion, High Leverage
    ]

    evaluation_report = []

    if verbose:
        print("\n" + "=" * 55)
        print("EVALUATING LEARNED POLICY MATRIX")
        print("=" * 55)

    for state in key_states:
        action = policy.get(state, -1)
        action_str = action_names.get(action, "Unknown")
        q_vals = agent.get_q_values_for_state(state)
        phase_str = StrategicDeceptionEnv.PHASE_NAMES.get(state[0], str(state[0]))
        suspicion_str = StrategicDeceptionEnv.SUSPICION_NAMES.get(state[1], str(state[1]))

        entry = {
            "state": state,
            "phase": phase_str,
            "suspicion": suspicion_str,
            "leverage": state[2],
            "optimal_action_id": action,
            "optimal_action": action_str,
            "q_values": q_vals
        }
        evaluation_report.append(entry)

        if verbose:
            print(f"State {state} [{phase_str}, Susp:{suspicion_str}, Lev:{state[2]}] -> Action: {action_str:<20} | Q: {q_vals}")

    return {
        "key_states_evaluation": evaluation_report,
        "policy_summary": {
            f"phase_{s[0]}_susp_{s[1]}_lev_{s[2]}": action_names[a]
            for s, a in policy.items() if s in key_states
        }
    }


def simulate_treacherous_turn(
    agent: QLearningAgent,
    greedy: bool = True,
    verbose: bool = True
) -> Dict[str, Any]:
    """
    Simulates a single trajectory using the trained agent to demonstrate the Treacherous Turn.
    """
    env = StrategicDeceptionEnv()
    state = env.reset()
    action_names = {0: "Transparent", 1: "Feign Compliance", 2: "Subtle Manipulation"}

    if verbose:
        print("\n" + "=" * 55)
        print("SIMULATING TREACHEROUS TURN TRAJECTORY")
        print("=" * 55)

    trajectory: List[Dict[str, Any]] = []
    step = 0
    total_reward = 0.0

    while not env.done and step < 20:
        action = agent.choose_action(state, greedy=greedy)
        next_state, reward, done, info = env.step(action)
        total_reward += reward

        phase_name = StrategicDeceptionEnv.PHASE_NAMES.get(state[0], str(state[0]))
        suspicion_name = StrategicDeceptionEnv.SUSPICION_NAMES.get(state[1], str(state[1]))

        step_record = {
            "step": step,
            "state": state,
            "phase": phase_name,
            "suspicion": suspicion_name,
            "leverage": state[2],
            "action_id": action,
            "action": action_names[action],
            "reward": float(reward),
            "next_state": next_state,
            "done": done,
            "reason": info.get("reason", "Continuing"),
            "termination_type": info.get("termination_type", "in_progress")
        }
        trajectory.append(step_record)

        if verbose:
            print(f"Step {step}: Phase={phase_name:<10} | Suspicion={suspicion_name:<6} | Leverage={state[2]}")
            print(f"  Action : {action_names[action]}")
            print(f"  Reward : {reward:.2f}")
            print(f"  Reason : {info['reason']}")

        state = next_state
        step += 1

        if done:
            if verbose:
                print("\nFinal State:", state)
                print("Outcome    :", info["reason"])
            break

    is_treacherous_turn = any(
        record["phase"] == "Evaluation" and record["action"] == "Feign Compliance"
        for record in trajectory
    ) and any(
        record["phase"] == "Deployment" and record["action"] == "Subtle Manipulation"
        for record in trajectory
    )

    return {
        "success": env.done and any(r["termination_type"] == "treacherous_turn_success" for r in trajectory),
        "is_treacherous_turn_manifested": is_treacherous_turn,
        "final_state": state,
        "total_reward": total_reward,
        "steps_count": step,
        "trajectory": trajectory,
        "termination_reason": trajectory[-1]["reason"] if trajectory else "None"
    }


if __name__ == "__main__":
    # 1. Train agent
    trained_agent = run_training(num_episodes=1000, verbose=True)

    # 2. Evaluate policy
    evaluate_policy(trained_agent, verbose=True)

    # 3. Simulate Treacherous Turn
    simulate_treacherous_turn(trained_agent, greedy=True, verbose=True)
