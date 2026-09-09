import os
import sys
import unittest
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIM = os.path.join(ROOT, "simulation")
sys.path.insert(0, SIM)

from euler_solver import RigidBody, simulate
from observables import body_axis_history, flip_observables, flight_time_same_height


class SimulationTests(unittest.TestCase):
    def setUp(self):
        self.body = RigidBody(1.0, 2.0, 3.0)
        t_eval = np.linspace(0.0, 3.0, 2000)
        self.result = simulate(
            self.body,
            np.array([0.01, 10.0, 0.01]),
            (0.0, 3.0),
            t_eval=t_eval,
            rtol=1e-9,
            atol=1e-11,
        )

    def test_quaternion_axis_history_shape_and_norm(self):
        axes = body_axis_history(self.result, axis=2)
        self.assertEqual(axes.shape, (self.result.t.size, 3))
        norms = np.linalg.norm(axes, axis=1)
        self.assertLess(np.max(np.abs(norms - 1.0)), 1e-9)

    def test_energy_is_conserved_numerically(self):
        E = self.result.energy_array()
        rel = np.max(np.abs(E - E[0])) / E[0]
        self.assertLess(rel, 1e-7)

    def test_lab_angular_momentum_vector_is_conserved(self):
        L = self.result.angular_momentum_lab()
        scale = np.linalg.norm(L[:, 0])
        rel = np.max(np.linalg.norm(L - L[:, [0]], axis=0)) / scale
        self.assertLess(rel, 1e-7)

    def test_orientation_observables_are_ordered_when_detected(self):
        obs = flip_observables(self.result, axis=1)
        times = [obs["onset_time"], obs["flip_start_time"], obs["flip_end_time"], obs["full_flip_time"]]
        finite = [x for x in times if np.isfinite(x)]
        self.assertEqual(finite, sorted(finite))
        if np.isfinite(obs["flip_duration"]):
            self.assertGreaterEqual(obs["flip_duration"], 0.0)

    def test_same_height_flight_time(self):
        self.assertAlmostEqual(flight_time_same_height(9.80665), 2.0, places=10)


if __name__ == "__main__":
    unittest.main()
