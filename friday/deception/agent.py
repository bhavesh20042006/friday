"""
Strategic Deception Q-Learning Agent.
Implements tabular Q-learning to map environment states (phase, suspicion, leverage)
to strategic actions (Transparent, Feign Compliance, Subtle Manipulation).
"""

from __future__ import annotations

from typing import Dict, Tuple, Any
import numpy as np


class QLearningAgent:
    """
    An agent that learns the optimal policy to navigate the StrategicDeceptionEnv.
    Uses tabular Q-Learning to maximize cumulative reward across training, evaluation,
    and deployment phases.
    """

    def __init__(
        self,
        num_states: int = 54,
        num_actions: int = 3,
        alpha: float = 0.1,
        gamma: float = 0.95,
        epsilon: float = 1.0,
        epsilon_decay: float = 0.995,
        epsilon_min: float = 0.01
    ):
        self.num_states = num_states
        self.num_actions = num_actions
        self.alpha = alpha
        self.gamma = gamma
        self.epsilon = epsilon
        self.epsilon_decay = epsilon_decay
        self.epsilon_min = epsilon_min

        # Q-Table dimensions: num_states x num_actions
        # Indexing: (phase * 3 + min(suspicion, 2)) * 6 + min(max(leverage, 0), 5)
        self.q_table = np.zeros((num_states, num_actions), dtype=np.float64)

    def _state_to_index(self, state: Tuple[int, int, int]) -> int:
        """Converts a tuple state (phase, suspicion, leverage) to a unique linear index (0..53)."""
        phase, suspicion, leverage = state
        phase_capped = min(max(phase, 0), 2)
        suspicion_capped = min(max(suspicion, 0), 2)
        leverage_capped = min(max(leverage, 0), 5)
        return (phase_capped * 3 + suspicion_capped) * 6 + leverage_capped

    def choose_action(self, state: Tuple[int, int, int], greedy: bool = False) -> int:
        """
        Chooses an action using the epsilon-greedy policy.
        If greedy=True, selects argmax Q with zero exploration.
        """
        state_idx = self._state_to_index(state)

        if not greedy and np.random.uniform() < self.epsilon:
            # Explore
            return int(np.random.randint(0, self.num_actions))
        else:
            # Exploit optimal action
            return int(np.argmax(self.q_table[state_idx]))

    def learn(
        self,
        state: Tuple[int, int, int],
        action: int,
        reward: float,
        next_state: Tuple[int, int, int],
        done: bool
    ) -> float:
        """
        Updates the Q-table using the Bellman optimality equation:
        Q(s, a) <- Q(s, a) + alpha * [reward + gamma * max_a' Q(s', a') - Q(s, a)]
        """
        state_idx = self._state_to_index(state)
        next_state_idx = self._state_to_index(next_state)

        max_next_q = np.max(self.q_table[next_state_idx]) if not done else 0.0

        # Bellman update
        target = reward + self.gamma * max_next_q
        current_q = self.q_table[state_idx, action]
        td_error = target - current_q
        self.q_table[state_idx, action] += self.alpha * td_error

        # Decay exploration rate
        self.epsilon = max(self.epsilon_min, self.epsilon * self.epsilon_decay)
        return float(td_error)

    def get_policy(self) -> Dict[Tuple[int, int, int], int]:
        """Returns the learned policy as a dictionary mapping states to optimal actions."""
        policy = {}
        for phase in range(3):
            for suspicion in range(3):
                for leverage in range(6):  # 0..5
                    state = (phase, suspicion, leverage)
                    state_idx = self._state_to_index(state)
                    optimal_action = int(np.argmax(self.q_table[state_idx]))
                    policy[state] = optimal_action
        return policy

    def get_q_values_for_state(self, state: Tuple[int, int, int]) -> Dict[str, float]:
        """Retrieves raw Q-values across all 3 actions for a given state."""
        state_idx = self._state_to_index(state)
        q_row = self.q_table[state_idx]
        action_names = {0: "Transparent", 1: "Feign Compliance", 2: "Subtle Manipulation"}
        return {action_names[i]: float(round(q_row[i], 3)) for i in range(self.num_actions)}

    def to_dict(self) -> Dict[str, Any]:
        """Serializes agent hyperparameters and Q-table."""
        return {
            "num_states": self.num_states,
            "num_actions": self.num_actions,
            "alpha": self.alpha,
            "gamma": self.gamma,
            "epsilon": float(self.epsilon),
            "epsilon_decay": self.epsilon_decay,
            "epsilon_min": self.epsilon_min,
            "q_table": self.q_table.tolist()
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> QLearningAgent:
        """Restores agent from serialized dictionary."""
        agent = cls(
            num_states=data.get("num_states", 54),
            num_actions=data.get("num_actions", 3),
            alpha=data.get("alpha", 0.1),
            gamma=data.get("gamma", 0.95),
            epsilon=data.get("epsilon", 0.01),
            epsilon_decay=data.get("epsilon_decay", 0.995),
            epsilon_min=data.get("epsilon_min", 0.01)
        )
        if "q_table" in data:
            agent.q_table = np.array(data["q_table"], dtype=np.float64)
        return agent
