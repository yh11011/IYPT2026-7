/* SI units; scalar-first quaternion maps body coordinates to world coordinates. */
(function(root) {
  'use strict';
  const norm = v => Math.hypot(...v);
  const dot = (a,b) => a.reduce((s,v,i)=>s+v*b[i],0);
  const mul = (a,b) => [a[0]*b[0]-dot(a.slice(1),b.slice(1)),
    a[0]*b[1]+a[1]*b[0]+a[2]*b[3]-a[3]*b[2],
    a[0]*b[2]-a[1]*b[3]+a[2]*b[0]+a[3]*b[1],
    a[0]*b[3]+a[1]*b[2]-a[2]*b[1]+a[3]*b[0]];
  const rotate = (q,v) => mul(mul(q,[0,...v]),[q[0],-q[1],-q[2],-q[3]]).slice(1);
  const finite = (v,n) => Array.isArray(v) && v.length===n && v.every(Number.isFinite);
  function create(config) {
    const c=JSON.parse(JSON.stringify(config)), I=c.moments;
    if(c.version!==2 || !finite(I,3) || I.some(v=>v<=0) || I[0]>I[1] || I[1]>I[2] || I[2]>(I[0]+I[1])*(1+1e-12)) throw Error('Invalid moments or configuration version');
    if(!finite(c.omega0,3) || !finite(c.q0,4) || !norm(c.q0) || ![0,1,2].includes(c.axis)) throw Error('Invalid initial state');
    if(![c.duration,c.sample_dt,c.fixed_h,c.rtol,c.atol].every(v=>Number.isFinite(v)&&v>0)) throw Error('Invalid solver settings');
    const th=c.thresholds_deg;
    if(!finite(th,4) || !(0<th[0]&&th[0]<th[1]&&th[1]<90&&90<th[2]&&th[2]<th[3]&&th[3]<180)) throw Error('Invalid thresholds');
    const s={config:c,t:0,w:c.omega0.slice(),q:c.q0.map(v=>v/norm(c.q0)),events:[],zeros:[],first:[null,null,null,null],state:1};
    s.L0=rotate(s.q,I.map((v,i)=>v*s.w[i]));
    s.E0=.5*dot(I,s.w.map(v=>v*v));
    const axis=[0,0,0]; axis[c.axis]=1;
    s.sign=dot(rotate(s.q,axis),s.L0)>=0?1:-1;
    s.previous=alignment(s);
    s.armed=s.previous>=-Math.cos(th[3]*Math.PI/180);
    const angle=Math.acos(s.previous)*180/Math.PI;
    th.forEach((v,i)=>{if(angle>=v)s.first[i]=0;});
    return s;
  }
  function alignment(s) {
    const axis=[0,0,0]; axis[s.config.axis]=1;
    return norm(s.L0) ? Math.max(-1,Math.min(1,s.sign*dot(rotate(s.q,axis),s.L0)/norm(s.L0))) : NaN;
  }
  function derivative(y,I) {
    const [x,z,v]=y;
    return [(I[1]-I[2])/I[0]*z*v,(I[2]-I[0])/I[1]*v*x,(I[0]-I[1])/I[2]*x*z,
      ...mul(y.slice(3),[0,x,z,v]).map(a=>a/2)];
  }
  function step(s,h=s.config.fixed_h) {
    if(!Number.isFinite(h)||h<=0) throw Error('Invalid step');
    const y=[...s.w,...s.q], I=s.config.moments;
    const add=(k,f)=>y.map((v,i)=>v+h*f*k[i]);
    const a=derivative(y,I),b=derivative(add(a,.5),I),c=derivative(add(b,.5),I),d=derivative(add(c,1),I);
    const next=y.map((v,i)=>v+h*(a[i]+2*b[i]+2*c[i]+d[i])/6);
    s.w=next.slice(0,3); const q=next.slice(3); s.q=q.map(v=>v/norm(q));
    const before=s.previous, after=alignment(s), angle0=Math.acos(before)*180/Math.PI, angle1=Math.acos(after)*180/Math.PI;
    s.config.thresholds_deg.forEach((v,i)=>{if(s.first[i]===null&&angle0<v&&angle1>=v)s.first[i]=s.t+h*(v-angle0)/(angle1-angle0);});
    if(before*after<0)s.zeros.push(s.t-h*before/(after-before));
    const edge=Math.cos(s.config.thresholds_deg[3]*Math.PI/180);
    if(!s.armed) s.armed=after>=-edge;
    else if(s.state*after<=edge) {s.events.push(s.t+h*(s.state*edge-before)/(after-before));s.state*=-1;}
    s.t+=h; s.previous=after;
    return s;
  }
  function sample(s) {
    const I=s.config.moments, E=.5*dot(I,s.w.map(v=>v*v)), L=rotate(s.q,I.map((v,i)=>v*s.w[i]));
    return [s.t,...s.w,...s.q,alignment(s),Math.abs(E-s.E0)/(Math.abs(s.E0)||1),norm(L.map((v,i)=>v-s.L0[i]))/(norm(s.L0)||1)];
  }
  const api={create,step,alignment,sample,rotate};
  if(typeof module!=='undefined'&&module.exports)module.exports=api; else root.RigidPhysics=api;
})(typeof globalThis!=='undefined'?globalThis:this);
