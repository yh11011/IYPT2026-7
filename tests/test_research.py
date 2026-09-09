import json
from pathlib import Path
import subprocess
import sys
import unittest
import tempfile

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'simulation'))
from euler_solver import RigidBody, simulate
from observables import flip_observables
from research import default_config, run, initial_omega, export


class ResearchTests(unittest.TestCase):
    def test_export_and_missing_event_roundtrip(self):
        c=default_config();c['duration']=.05
        with tempfile.TemporaryDirectory() as directory:
            out=Path(directory)/'run'
            export(c,out)
            self.assertEqual(json.loads((out/'config.json').read_text()),c)
            event=json.loads((out/'events.json').read_text())
            self.assertIsNone(event['full_flip_time'])
            self.assertEqual(event['status'],'not_observed_within_window')
            with self.assertRaises(FileExistsError):export(c,out)

    def test_rk4_step_convergence(self):
        c=default_config();c['sample_dt']=.05
        r,_=run(c); errors=[]
        for h in [.02,.01,.005]:
            c['fixed_h']=h
            output=subprocess.run(['node',str(ROOT/'tests/run_core.js')],input=json.dumps(c),text=True,capture_output=True,check=True)
            rows=np.array(json.loads(output.stdout)['rows'])
            errors.append(np.max(np.abs(rows[:,1:4]-r.omega.T)))
        self.assertLess(errors[1],errors[0]/5)
        self.assertLess(errors[2],errors[1]/5)

    def test_invalid_and_symmetric_moments(self):
        for moments in [(1,1,3), (2,1,2), (0,1,1), (1,2,float('nan'))]:
            with self.assertRaises(ValueError):
                RigidBody(*moments)
        RigidBody(1,1,1.5)
        RigidBody(1,2,3)

    def test_pure_axis_does_not_flip(self):
        for axis in range(3):
            for sign in [-1,1]:
                c=default_config(); c['axis']=axis; c['omega0']=[0,0,0]; c['omega0'][axis]=sign*10
                r,o=run(c)
                self.assertEqual(o['reversal_times'], [])
                self.assertTrue(np.isnan(o['full_flip_time']))
                exact=np.zeros_like(r.quaternions); exact[0]=np.cos(5*r.t); exact[axis+1]=sign*np.sin(5*r.t)
                self.assertLess(np.max(np.abs(exact-r.quaternions)),1e-7)

    def test_zero_momentum(self):
        c=default_config(); c['omega0']=[0,0,0]
        self.assertEqual(run(c)[1]['status'],'undefined_zero_momentum')

    def test_symmetric_analytic(self):
        r=simulate(RigidBody(1,1,1.5),np.array([1,0,5]),(0,4),t_eval=np.linspace(0,4,501))
        self.assertLess(np.max(np.abs(r.omega[0]-np.cos(2.5*r.t))),1e-8)
        self.assertLess(np.max(np.abs(r.omega[1]-np.sin(2.5*r.t))),1e-8)

    def test_frame_invariance_and_speed_scaling(self):
        c=default_config(); _,base=run(c)
        c['q0']=[.5,.5,.5,.5]
        self.assertAlmostEqual(run(c)[1]['full_flip_time'],base['full_flip_time'],places=7)
        c['omega0']=(np.array(c['omega0'])*2).tolist();c['duration']/=2;c['sample_dt']/=2
        self.assertAlmostEqual(2*run(c)[1]['full_flip_time'],base['full_flip_time'],places=7)

    def test_cross_language(self):
        for moments,omega,q in [([1,2,2.5],10,[1,0,0,0]),([1,2,2.5],-10,[.5,.5,.5,.5]),([1,1.001,1.5],10,[1,0,0,0])]:
            c=default_config();c.update(moments=moments,omega0=initial_omega(RigidBody(*moments),omega,.01).tolist(),q0=q,sample_dt=.005)
            r,o=run(c)
            output=subprocess.run(['node',str(ROOT/'tests/run_core.js')],input=json.dumps(c),text=True,capture_output=True,check=True)
            js=json.loads(output.stdout); rows=np.array(js['rows'])
            self.assertLess(np.max(np.abs(rows[:,1:4]-r.omega.T))/abs(omega),1e-5)
            dots=np.abs(np.sum(rows[:,4:8]*r.quaternions.T,axis=1))
            self.assertLess(np.max(2*np.arccos(np.clip(dots,0,1))),1e-4)
            self.assertLess(np.max(rows[:,-2:]),1e-7)
            self.assertEqual(len(js['events']),len(o['reversal_times']))
            if o['reversal_times']:
                self.assertLess(np.max(np.abs(np.array(js['events'])-o['reversal_times'])),1e-3)
                self.assertLess(abs(js['first'][3]-o['full_flip_time']),1e-3)


if __name__=='__main__':
    unittest.main()
