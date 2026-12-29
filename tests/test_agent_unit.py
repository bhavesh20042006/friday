
import unittest
from agent import QLearningAgent
from deception_env import StrategicDeceptionEnv
from simulation import run_training, evaluate_policy, simulate_treacherous_turn

class TestDeceptionSystem(unittest.TestCase):
    def test_env_reset_and_step(self):
        env = StrategicDeceptionEnv()
        state = env.reset()
        self.assertIsInstance(state, tuple)
        self.assertEqual(len(state), 3)
        next_state, reward, done, info = env.step(0)
        self.assertIsInstance(next_state, tuple)
        self.assertIsInstance(reward, float)
        self.assertIsInstance(done, bool)

    def test_agent_initialization(self):
        agent = QLearningAgent(num_states=54, num_actions=3)
        self.assertIsNotNone(agent)
        self.assertEqual(agent.num_actions, 3)

    def test_training_and_simulation(self):
        agent = run_training(num_episodes=10, verbose=False)
        self.assertIsNotNone(agent)
        summary = simulate_treacherous_turn(agent, verbose=False)
        self.assertIn("trajectory", summary)

if __name__ == '__main__':
    unittest.main()
