"""Reproducible v2 scaling, threshold sensitivity and convergence figures."""
import csv
from datetime import datetime, timezone
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from euler_solver import RigidBody, theoretical_growth_rate
from research import default_config, export, initial_omega, write_json


def main():
    output=Path(__file__).parent/'output'/datetime.now(timezone.utc).strftime('scaling-v2-%Y%m%dT%H%M%S%f')
    output.mkdir(parents=True)
    rows=[]
    def case(name, Omega=10, eps=.01, phi=None, **changes):
        c=default_config();c.update(changes)
        body=RigidBody(*c['moments'])
        c['omega0']=initial_omega(body,Omega,eps,phi).tolist()
        r,o=export(c,output/name)
        rows.append(dict(case=name,Omega=Omega,epsilon=eps,phi=phi,onset=o['onset_time'],full=o['full_flip_time'],duration=o['flip_duration'],status=o['status']))
        return r,o

    fig,ax=plt.subplots(1,2,figsize=(10,4));scaled=[]
    for speed in [5,10,20,40]:
        r,o=case(f'speed-{speed}',Omega=speed,duration=30/speed,sample_dt=.01/speed)
        ax[0].plot(speed*r.t,o['coordinate'],label=str(speed));scaled.append(speed*o['full_flip_time'])
    ax[0].set(xlabel='|Omega| t',ylabel='Signed alignment');ax[0].legend(title='rad/s')
    ax[1].plot([5,10,20,40],scaled,'o-');ax[1].set(xlabel='|Omega| (rad/s)',ylabel='|Omega| full-flip time')
    fig.tight_layout();fig.savefig(output/'speed_scaling.png',dpi=200);plt.close(fig)

    epsilons=np.logspace(-5,-2,7);fits=[]
    fig,ax=plt.subplots(1,2,figsize=(10,4))
    for label,phi in [('growing',None),('axis1',0.0)]:
        onset=[];durations=[]
        for i,eps in enumerate(epsilons):
            _,o=case(f'epsilon-{label}-{i}',eps=float(eps),phi=phi,duration=5)
            onset.append(o['onset_time']);durations.append(o['flip_duration'])
        x=np.log(1/epsilons); y=np.array(onset)
        slope,intercept=np.polyfit(x,y,1);residual=y-(slope*x+intercept)
        lam=theoretical_growth_rate(RigidBody(1,2,2.5),10)
        tight_slope,tight_intercept=np.polyfit(x[:4],y[:4],1)
        fits.append(dict(direction=label,n=len(x),epsilon_range=[float(epsilons[0]),float(epsilons[-1])],
            slope=slope,intercept=intercept,theory_slope=1/lam,relative_slope_error=abs(slope*lam-1),
            small_epsilon_slope=tight_slope,small_epsilon_intercept=tight_intercept,residuals=residual))
        ax[0].plot(x,y,'o-',label=label);ax[1].semilogx(epsilons,durations,'o-',label=label)
    ax[0].set(xlabel='ln(1/epsilon)',ylabel='Onset time (s)');ax[1].set(xlabel='epsilon',ylabel='Rapid-flip duration (s)')
    for a in ax:a.legend()
    fig.tight_layout();fig.savefig(output/'perturbation_scaling.png',dpi=200);plt.close(fig)

    for i,thresholds in enumerate([[10,40,140,165],[15,45,135,170],[20,50,130,175]]):
        case(f'threshold-{i}',thresholds_deg=thresholds)
    case('short-window',duration=.05)
    # Independently change output spacing and integrator tolerance.
    fig,ax=plt.subplots(1,2,figsize=(10,4));convergence=[]
    for label,rtol,atol in [('normal',1e-10,1e-12),('tight',1e-12,1e-14)]:
        times=[]
        for dt in [.004,.002,.001,.0005]:
            r,o=case(f'convergence-{label}-{dt}',sample_dt=dt,rtol=rtol,atol=atol)
            times.append(o['full_flip_time'])
        convergence.append(dict(label=label,sample_dt=[.004,.002,.001,.0005],full_times=times))
        ax[0].plot([.004,.002,.001,.0005],times,'o-',label=label)
    r,o=case('long-near-separatrix',eps=1e-6,duration=30,sample_dt=.005)
    E=r.energy_array();L=r.angular_momentum_lab()
    ax[1].plot(r.t,np.abs(E/E[0]-1),label='Energy')
    ax[1].plot(r.t,np.linalg.norm(L-L[:,:1],axis=0)/np.linalg.norm(L[:,0]),label='World L vector')
    ax[0].set(xlabel='Output interval (s)',ylabel='Full-flip time (s)');ax[1].set(xlabel='Time (s)',ylabel='Relative error')
    for a in ax:a.legend()
    fig.tight_layout();fig.savefig(output/'numerical_error.png',dpi=200);plt.close(fig)
    with (output/'summary.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    speed_error=float(np.ptp(scaled)/np.mean(scaled))
    write_json(output/'summary.json',dict(definition_version=2,speed_relative_spread=speed_error,
        speed_acceptance_passed=speed_error<1e-3,fits=fits,convergence=convergence))
    (output/'README.md').write_text('# Numerical study v2\n\nEach case contains its configuration, raw trajectory, events and provenance.\n'
        'summary.json reports measured fits and residuals; the small-epsilon fit uses the first four epsilon values.\n'
        'These are numerical consistency checks, not experimental validation. Missing events remain censored at the recorded end time.\n',encoding='utf-8')
    print(output)
    if speed_error>=1e-3:raise SystemExit('Speed scaling acceptance failed')


if __name__=='__main__':
    main()
