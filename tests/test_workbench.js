const test = require('node:test');
const assert = require('node:assert/strict');
const core = require('../3d-model/physics-core.js');
const controls = require('../3d-model/research-controls.js');
const base = {version:2,moments:[1,2,2.5],omega0:[0,10,0],q0:[.5,.5,.5,.5],axis:1,
  duration:3,sample_dt:.005,fixed_h:1/1440,rtol:1e-10,atol:1e-12,thresholds_deg:[15,45,135,170]};
test('parameter editing preserves frame and defines relative perturbation for both spin signs',()=>{
  for(const omega of [-10,10])for(const axis of [0,1,2]){
    const c=controls.configFromFields(base,{moments:[1,2,2.5],omega,axis,epsilon:.03,phi:37,duration:4});
    core.create(c);
    assert.deepEqual(c.q0,base.q0);
    const transverse=c.omega0.filter((_,i)=>i!==axis);
    assert.ok(Math.abs(Math.hypot(...transverse)/Math.abs(omega)-.03)<1e-12);
    assert.equal(c.omega0[axis],omega);
  }
  assert.deepEqual(base.omega0,[0,10,0]);
});
test('invalid edits fail without mutating the original configuration',()=>{
  assert.throws(()=>core.create(controls.configFromFields(base,{moments:[1,1,3],omega:10,axis:1,epsilon:.01,phi:0,duration:3})));
  assert.throws(()=>controls.configFromFields(base,{moments:[1,2,2.5],omega:0,axis:1,epsilon:.01,phi:0,duration:3}));
  assert.throws(()=>controls.checkBudget({...base,duration:121}));
  assert.throws(()=>controls.checkBudget({...base,sample_dt:1e-9}));
  assert.throws(()=>controls.checkBudget({...base,fixed_h:1e-9}));
  assert.equal(base.duration,3);
});
test('growing direction gives exponential growth initially for either spin sign',()=>{
  for(const omega of [-10,10]){
    const phi=controls.growingPhi(base.moments,omega,1);
    const c=controls.configFromFields(base,{moments:base.moments,omega,axis:1,epsilon:.0001,phi,duration:3});
    const s=core.create(c), initial=Math.hypot(s.w[0],s.w[2]);
    for(let i=0;i<144;i++)core.step(s);
    const expected=Math.exp(Math.abs(omega)*Math.sqrt(.2)*.1);
    assert.ok(Math.abs(Math.hypot(s.w[0],s.w[2])/initial-expected)<1e-6);
  }
});
test('seeking snaps to actual timestamps with bounded endpoints',()=>{
  const rows=[[0],[.01],[.022],[.03]];
  assert.equal(controls.nearestIndex(rows,-1),0);
  assert.equal(controls.nearestIndex(rows,100),3);
  assert.equal(controls.nearestIndex(rows,.02),2);
  assert.equal(controls.nearestIndex(rows,.012),1);
  assert.equal(controls.nearestIndex([[0]],2),0);
});
