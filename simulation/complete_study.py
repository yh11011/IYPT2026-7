"""Complete RQ1–RQ6 numerical studies; never represents physical measurements."""
import argparse
import csv
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from euler_solver import RigidBody, theoretical_growth_rate, find_flip_time
from observables import free_fall_visibility
from research import default_config, initial_omega, export, write_json


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args(); out=args.output; out.mkdir(parents=True,exist_ok=False)
    plt.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False})
    records=[]
    def case(name, axis=1, Omega=10, eps=.01, phi=None, **changes):
        c=default_config(); c.update(changes); c['axis']=axis
        b=RigidBody(*c['moments']); c['omega0']=initial_omega(b,Omega,eps,phi,axis).tolist()
        r,o=export(c,out/name)
        E=r.energy_array(); L=r.angular_momentum_lab()
        row=dict(case=name,axis=axis,Omega_rad_s=Omega,epsilon=eps,phi_rad=phi,
            moments=c['moments'],onset_s=o['onset_time'],full_s=o['full_flip_time'],rapid_s=o['flip_duration'],
            omega_zero_s=find_flip_time(r,axis=axis),status=o['status'],D_kg2_m4_s2=2*E[0]*b.I2-np.dot(L[:,0],L[:,0]),
            max_energy_error=float(np.max(np.abs(E/E[0]-1))),
            max_L_error=float(np.max(np.linalg.norm(L-L[:,:1],axis=0)/np.linalg.norm(L[:,0]))),
            max_qnorm_error=float(np.max(np.abs(np.linalg.norm(r.quaternions,axis=0)-1))))
        records.append(row); return r,o,row
    def save(fig,name):
        fig.tight_layout();fig.savefig(out/(name+'.png'),dpi=190);plt.close(fig)
    fig,axs=plt.subplots(1,3,figsize=(12,3.8))
    for axis in range(3):
        r,o,row=case(f'axis-{axis}',axis=axis,duration=5,eps=.001)
        transverse=np.linalg.norm(np.delete(r.omega,axis,axis=0),axis=0)/10
        axs[axis].semilogy(r.t,transverse);axs[axis].set(title=f'Principal axis {axis+1}',xlabel='Time (s)',ylabel='Transverse |omega| / 10 rad/s')
    save(fig,'axis_stability')
    r,o,base=case('baseline');fig,axs=plt.subplots(2,1,figsize=(10,6))
    for i in range(3):axs[0].plot(r.t,r.omega[i],label=f'omega {i+1}')
    axs[0].set(ylabel='Body angular velocity (rad/s)');axs[0].legend(ncol=3)
    axs[1].plot(r.t,o['angle_deg'],color='#007f88')
    for angle in [15,45,135,170]:axs[1].axhline(angle,ls='--',lw=.7,color='gray')
    axs[1].axvline(base['omega_zero_s'],ls=':',color='#e87b43',label='omega 2 = 0')
    axs[1].set(xlabel='Time (s)',ylabel='Axis–L angle (deg)');axs[1].legend();save(fig,'observable_definition')
    inertia=[]
    fig,axs=plt.subplots(1,2,figsize=(10,4))
    for i,I2 in enumerate(np.linspace(1.51,2.49,15)):
        b=RigidBody(1,float(I2),2.5)
        r,o,row=case(f'inertia-{i}',moments=b.I.tolist(),eps=1e-6,duration=10,sample_dt=.002)
        amp=np.linalg.norm(r.omega[[0,2]],axis=0)/10
        # Use only the initial growth branch; later flips can revisit this amplitude.
        upper=np.flatnonzero(amp>2e-4)
        cutoff=r.t[upper[0]] if len(upper) else r.t[-1]
        mask=(amp>=2e-6)&(amp<=2e-4)&(r.t<=cutoff)
        measured=float(np.polyfit(r.t[mask],np.log(amp[mask]),1)[0])
        inertia.append(dict(I2=float(I2),theory_lambda=theoretical_growth_rate(b,10),fit_lambda=measured,
            growth_fit_min_relative_amplitude=2e-6,growth_fit_max_relative_amplitude=2e-4,
            full_s=o['full_flip_time']))
    axs[0].plot([x['I2'] for x in inertia],[x['theory_lambda'] for x in inertia],label='Linear prediction')
    axs[0].plot([x['I2'] for x in inertia],[x['fit_lambda'] for x in inertia],'o',label='Nonlinear numerical fit')
    axs[0].set(xlabel='I2 (kg m^2); I1=1, I3=2.5',ylabel='Growth rate (1/s)');axs[0].legend()
    axs[1].plot([x['I2'] for x in inertia],[x['full_s'] for x in inertia],'o-');axs[1].set(xlabel='I2 (kg m^2)',ylabel='170-degree time (s)');save(fig,'inertia_study')
    phases=[];fig,axs=plt.subplots(1,2,figsize=(10,4))
    for i,phi in enumerate(np.arange(12)*2*np.pi/12):
        r,o,row=case(f'phase-{i}',phi=float(phi),duration=5,sample_dt=.002)
        phases.append(row)
        if i in [0,3,6,9]:axs[0].plot(r.omega[0],r.omega[2],label=f'phi={int(round(np.degrees(phi)))} deg')
    axs[0].set(xlabel='omega 1 (rad/s)',ylabel='omega 3 (rad/s)');axs[0].legend()
    axs[1].scatter([np.degrees(p['phi_rad']) for p in phases],[p['full_s'] for p in phases],c=[p['D_kg2_m4_s2'] for p in phases],cmap='coolwarm')
    axs[1].set(xlabel='Perturbation direction phi (deg)',ylabel='170-degree time (s)');save(fig,'phase_study')
    r,o,_=case('free-fall-reference');flight=[]
    for v in np.linspace(1,10,19):
        f=free_fall_visibility(r,float(v));flight.append(dict(v0_m_s=float(v),flight_s=f['flight_time'],visible=bool(f['full_flip_visible_before_landing'])))
    fig,ax=plt.subplots(figsize=(9,4));ax.plot([f['v0_m_s'] for f in flight],[f['flight_s'] for f in flight],label='Same-height flight window')
    ax.axhline(o['onset_time'],ls='--',label='15-degree onset');ax.axhline(o['full_flip_time'],ls=':',label='170-degree flip')
    ax.set(xlabel='Vertical release speed (m/s)',ylabel='Time (s)');ax.legend();save(fig,'free_fall')
    summary=dict(evidence='numerical simulation, not physical experiment',baseline=base,inertia=inertia,phases=phases,
        flight=flight,critical_v0_m_s=.5*9.80665*o['full_flip_time'],critical_height_m=9.80665*o['full_flip_time']**2/8,
        max_inertia_growth_relative_error=max(abs(x['fit_lambda']/x['theory_lambda']-1) for x in inertia),
        max_energy_error=max(x['max_energy_error'] for x in records),max_L_error=max(x['max_L_error'] for x in records),
        max_qnorm_error=max(x['max_qnorm_error'] for x in records),cases=records)
    write_json(out/'summary.json',summary)
    with (out/'summary.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(records[0]));w.writeheader();w.writerows(records)
    assert summary['max_energy_error']<1e-7 and summary['max_L_error']<1e-7
    assert summary['max_inertia_growth_relative_error']<1e-3
    print(out)

if __name__=='__main__':main()
