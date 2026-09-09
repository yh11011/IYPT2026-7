"""Version 2 reproducible torque-free studies. All quantities use SI units."""
import argparse
import csv
import importlib.metadata
import json
import platform
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from euler_solver import RigidBody, simulate, theoretical_growth_rate
from observables import flip_observables


def initial_omega(body, Omega, epsilon, phi=None, axis=1):
    if axis not in (0, 1, 2) or not np.isfinite([Omega, epsilon]).all() or epsilon < 0:
        raise ValueError('Invalid initial conditions.')
    if phi is None:
        a = (body.I3-body.I2)/body.I1
        b = (body.I2-body.I1)/body.I3
        phi = np.arctan2(-np.sign(Omega)*np.sqrt(b), np.sqrt(a)) if axis == 1 else 0.0
    if not np.isfinite(phi):
        raise ValueError('phi must be finite.')
    other = [i for i in range(3) if i != axis]
    w = np.zeros(3)
    w[axis] = Omega
    w[other] = Omega * epsilon * np.array([np.cos(phi), np.sin(phi)])
    return w


def default_config():
    body = RigidBody(1, 2, 2.5)
    return dict(version=2, moments=body.I.tolist(), omega0=initial_omega(body, 10, .01).tolist(),
                q0=[1, 0, 0, 0], axis=1, duration=3.0, sample_dt=.001,
                rtol=1e-10, atol=1e-12, fixed_h=1/1440, thresholds_deg=[15, 45, 135, 170])


def run(config):
    if config['version'] != 2:
        raise ValueError('Only configuration version 2 is supported.')
    duration, dt = config['duration'], config['sample_dt']
    if not np.isfinite([duration, dt, config['fixed_h']]).all() or min(duration, dt, config['fixed_h']) <= 0:
        raise ValueError('Duration and time steps must be finite and positive.')
    body = RigidBody(*config['moments'])
    t = np.linspace(0, duration, int(np.ceil(duration / dt)) + 1)
    result = simulate(body, config['omega0'], (0, duration), t_eval=t, q0=config['q0'],
                      rtol=config['rtol'], atol=config['atol'])
    obs = flip_observables(result, config['axis'], *config['thresholds_deg'])
    return result, obs


def clean(value):
    if isinstance(value, np.ndarray):
        return clean(value.tolist())
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [clean(v) for v in value]
    if isinstance(value, (float, np.floating)):
        return float(value) if np.isfinite(value) else None
    return value


def write_json(path, value):
    path.write_text(json.dumps(clean(value), indent=2, allow_nan=False) + '\n', encoding='utf-8')


def export(config, output):
    output.mkdir(parents=True, exist_ok=False)
    result, obs = run(config)
    write_json(output/'config.json', config)
    write_json(output/'events.json', {k: v for k, v in obs.items() if k not in ('coordinate', 'angle_deg')})
    E = result.energy_array()
    L = result.angular_momentum_lab()
    eerr = np.abs(E-E[0]) / max(abs(E[0]), np.finfo(float).tiny)
    lerr = np.linalg.norm(L-L[:, :1], axis=0) / max(np.linalg.norm(L[:, 0]), np.finfo(float).tiny)
    with (output/'timeseries.csv').open('w', newline='') as handle:
        writer = csv.writer(handle)
        writer.writerow(['time_s', 'w1', 'w2', 'w3', 'qw', 'qx', 'qy', 'qz', 'alignment', 'energy_relative_error', 'L_vector_relative_error'])
        writer.writerows(np.column_stack([result.t, result.omega.T, result.quaternions.T, obs['coordinate'], eerr, lerr]))
    revision = subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True, text=True)
    dirty = subprocess.run(['git', 'status', '--porcelain'], capture_output=True, text=True)
    write_json(output/'provenance.json', dict(utc=datetime.now(timezone.utc).isoformat(),
        revision=revision.stdout.strip(), dirty=bool(dirty.stdout), python=platform.python_version(),
        dependencies={p: importlib.metadata.version(p) for p in ['numpy', 'scipy', 'matplotlib']},
        max_energy_error=float(max(eerr)), max_L_vector_error=float(max(lerr))))
    return result, obs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path)
    parser.add_argument('--output', type=Path, default=Path(__file__).parent/'output'/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%f'))
    args = parser.parse_args()
    config = json.loads(args.config.read_text()) if args.config else default_config()
    export(config, args.output)
    print(args.output)


if __name__ == '__main__':
    main()
