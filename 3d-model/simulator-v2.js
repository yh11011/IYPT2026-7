(() => {
  'use strict';

  const $ = (id) => document.getElementById(id);
  const clamp = (v,a,b) => Math.max(a,Math.min(b,v));
  const norm3 = (v) => Math.hypot(v[0],v[1],v[2]);
  const dot3 = (a,b) => a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
  const scale3 = (v,s) => [v[0]*s,v[1]*s,v[2]*s];

  function qMul(a,b){
    return [
      a[0]*b[0]-a[1]*b[1]-a[2]*b[2]-a[3]*b[3],
      a[0]*b[1]+a[1]*b[0]+a[2]*b[3]-a[3]*b[2],
      a[0]*b[2]-a[1]*b[3]+a[2]*b[0]+a[3]*b[1],
      a[0]*b[3]+a[1]*b[2]-a[2]*b[1]+a[3]*b[0]
    ];
  }
  function qNorm(q){ const n=Math.hypot(...q)||1; return q.map(x=>x/n); }
  function qConj(q){ return [q[0],-q[1],-q[2],-q[3]]; }
  function qRot(q,v){ const r=qMul(qMul(q,[0,...v]),qConj(q)); return [r[1],r[2],r[3]]; }

  function cuboidMoments(m,a,b,c){
    // body axes e1/e2/e3 are aligned with cuboid dimensions a/b/c.
    return [m*(b*b+c*c)/12, m*(a*a+c*c)/12, m*(a*a+b*b)/12];
  }

  const presets = {
    cuboid:{name:'非對稱長方體',mass:1,dims:[1.60,0.95,0.32]},
    phone:{name:'手機（均勻長方體近似）',mass:0.191,dims:[0.1523,0.0712,0.00808]}
  };

  const sim = {
    preset:'cuboid', mass:1, dims:[1.6,.95,.32], I:[1,2,3],
    mainAxis:1, Omega:10, epsilon:.015,
    w:[0,10,0], q:[1,0,0,0], t:0, paused:false, speed:1,
    fixedH:1/720, accumulator:0,
    initialEnergy:0, initialLmag:0, initialLworld:[0,1,0],
    attitudeState:1, flips:0, firstFlip:null,
    showAxes:true, showOmega:true, showL:true, showTrail:true
  };

  let scene,camera,renderer,controls,bodyRoot,bodyMesh;
  let omegaArrow,LArrow,principalAxes=[];
  let trailLine,trail=[];
  const MAX_TRAIL=500;

  function deriv(w,q){
    const [I1,I2,I3]=sim.I;
    const [w1,w2,w3]=w;
    const dw=[
      ((I2-I3)/I1)*w2*w3,
      ((I3-I1)/I2)*w3*w1,
      ((I1-I2)/I3)*w1*w2
    ];
    // q maps body coordinates -> inertial/world coordinates.
    // Therefore qdot = 1/2 q ⊗ [0, omega_body].
    const dq=qMul(q,[0,w1,w2,w3]).map(v=>.5*v);
    return {dw,dq};
  }

  function addState(base,k,s){
    return base.map((v,i)=>v+s*k[i]);
  }

  function stepRK4(h){
    const w0=sim.w.slice(), q0=sim.q.slice();
    const k1=deriv(w0,q0);
    const k2=deriv(addState(w0,k1.dw,h/2), qNorm(addState(q0,k1.dq,h/2)));
    const k3=deriv(addState(w0,k2.dw,h/2), qNorm(addState(q0,k2.dq,h/2)));
    const k4=deriv(addState(w0,k3.dw,h), qNorm(addState(q0,k3.dq,h)));
    for(let i=0;i<3;i++) sim.w[i]=w0[i]+h*(k1.dw[i]+2*k2.dw[i]+2*k3.dw[i]+k4.dw[i])/6;
    const qn=[];
    for(let i=0;i<4;i++) qn[i]=q0[i]+h*(k1.dq[i]+2*k2.dq[i]+2*k3.dq[i]+k4.dq[i])/6;
    sim.q=qNorm(qn);
    sim.t+=h;
    detectAttitudeFlip();
  }

  function energy(){ const [a,b,c]=sim.I,[x,y,z]=sim.w; return .5*(a*x*x+b*y*y+c*z*z); }
  function Lbody(){ return sim.I.map((I,i)=>I*sim.w[i]); }

  function detectAttitudeFlip(){
    // Pose-based quantity: cosine between the selected body principal axis and
    // the conserved inertial angular momentum direction.
    const axis=[0,0,0]; axis[sim.mainAxis]=1;
    const axisWorld=qRot(sim.q,axis);
    const Lhat=scale3(sim.initialLworld,1/(norm3(sim.initialLworld)||1));
    const c=dot3(axisWorld,Lhat);
    // Hysteresis avoids counting numerical chatter at the separatrix.
    const hi=.45;
    if(sim.attitudeState>=0 && c<-hi){
      sim.attitudeState=-1; sim.flips++;
      if(sim.firstFlip===null) sim.firstFlip=sim.t;
    } else if(sim.attitudeState<=0 && c>hi){
      sim.attitudeState=1; sim.flips++;
      if(sim.firstFlip===null) sim.firstFlip=sim.t;
    }
  }

  function applyPreset(key){
    sim.preset=key;
    const p=presets[key];
    sim.mass=p.mass; sim.dims=p.dims.slice();
    sim.I=cuboidMoments(sim.mass,...sim.dims);
    $('mass').textContent=sim.mass.toFixed(3)+' kg';
    $('dims').textContent=sim.dims.map(v=>(v*1000).toFixed(1)).join(' × ')+' mm';
    buildBody();
    reset();
  }

  function reset(){
    sim.t=0; sim.accumulator=0; sim.flips=0; sim.firstFlip=null; sim.q=[1,0,0,0];
    sim.w=[0,0,0];
    sim.w[sim.mainAxis]=sim.Omega;
    const p1=(sim.mainAxis+1)%3, p2=(sim.mainAxis+2)%3;
    sim.w[p1]=sim.Omega*sim.epsilon;
    sim.w[p2]=sim.Omega*sim.epsilon*.63;
    sim.initialEnergy=energy();
    const L0=Lbody();
    sim.initialLworld=qRot(sim.q,L0);
    sim.initialLmag=norm3(L0);
    const axis=[0,0,0]; axis[sim.mainAxis]=1;
    sim.attitudeState=dot3(qRot(sim.q,axis),scale3(sim.initialLworld,1/(sim.initialLmag||1)))>=0?1:-1;
    trail=[]; if(trailLine) trailLine.geometry.setFromPoints([]);
    renderMetrics();
  }

  function buildBody(){
    if(bodyRoot) scene.remove(bodyRoot);
    bodyRoot=new THREE.Group();
    const [a,b,c]=sim.dims;
    const max=Math.max(a,b,c), s=1.8/max;
    const geo=new THREE.BoxGeometry(a*s,b*s,c*s);
    const mats=[
      new THREE.MeshStandardMaterial({color:0x8da2bd,roughness:.42,metalness:.15}),
      new THREE.MeshStandardMaterial({color:0x63758c,roughness:.46,metalness:.12}),
      new THREE.MeshStandardMaterial({color:0xd6b25e,roughness:.38,metalness:.18}),
      new THREE.MeshStandardMaterial({color:0xa98235,roughness:.42,metalness:.15}),
      new THREE.MeshStandardMaterial({color:0x587a89,roughness:.38,metalness:.18}),
      new THREE.MeshStandardMaterial({color:0x354752,roughness:.45,metalness:.12})
    ];
    bodyMesh=new THREE.Mesh(geo,mats);
    bodyMesh.castShadow=true;
    bodyRoot.add(bodyMesh);

    // An asymmetric marker makes the 180° attitude reversal visually unambiguous.
    const marker=new THREE.Mesh(new THREE.SphereGeometry(.075,24,16),new THREE.MeshStandardMaterial({color:0xffd166,emissive:0x4a3100}));
    marker.position.set(a*s*.34,b*s*.34,c*s*.66+.08);
    bodyRoot.add(marker);

    principalAxes.forEach(a=>scene.remove(a)); principalAxes=[];
    const cols=[0xff6b6b,0x74e2a7,0x64d8ff];
    for(let i=0;i<3;i++){
      const d=new THREE.Vector3(i===0?1:0,i===1?1:0,i===2?1:0);
      const ar=new THREE.ArrowHelper(d,new THREE.Vector3(0,0,0),1.25,cols[i],.16,.09);
      bodyRoot.add(ar); principalAxes.push(ar);
    }
    scene.add(bodyRoot);
  }

  function init3D(){
    scene=new THREE.Scene(); scene.background=new THREE.Color(0x07090d);
    camera=new THREE.PerspectiveCamera(38,$('canvas-container').clientWidth/$('canvas-container').clientHeight,.05,100);
    camera.position.set(4.4,3.0,5.2);
    renderer=new THREE.WebGLRenderer({antialias:true,alpha:false});
    renderer.setPixelRatio(Math.min(devicePixelRatio,2));
    renderer.setSize($('canvas-container').clientWidth,$('canvas-container').clientHeight);
    renderer.outputEncoding=THREE.sRGBEncoding;
    renderer.shadowMap.enabled=true;
    $('canvas-container').appendChild(renderer.domElement);
    controls=new THREE.OrbitControls(camera,renderer.domElement); controls.enableDamping=true; controls.dampingFactor=.06; controls.target.set(0,0,0);

    scene.add(new THREE.HemisphereLight(0xcdd9e8,0x141820,.72));
    const key=new THREE.DirectionalLight(0xffffff,1.1); key.position.set(4,7,5); key.castShadow=true; scene.add(key);
    const rim=new THREE.DirectionalLight(0x6ebee8,.35); rim.position.set(-5,2,-4); scene.add(rim);
    const grid=new THREE.GridHelper(12,24,0x202734,0x151b24); grid.position.y=-2; scene.add(grid);

    omegaArrow=new THREE.ArrowHelper(new THREE.Vector3(0,1,0),new THREE.Vector3(),1.4,0xff6b6b,.18,.1); scene.add(omegaArrow);
    LArrow=new THREE.ArrowHelper(new THREE.Vector3(0,1,0),new THREE.Vector3(),1.8,0x64d8ff,.18,.1); scene.add(LArrow);
    trailLine=new THREE.Line(new THREE.BufferGeometry(),new THREE.LineBasicMaterial({color:0xffc857,transparent:true,opacity:.75})); scene.add(trailLine);

    buildBody();
    new ResizeObserver(()=>{
      const el=$('canvas-container'); if(!el.clientWidth||!el.clientHeight) return;
      camera.aspect=el.clientWidth/el.clientHeight; camera.updateProjectionMatrix(); renderer.setSize(el.clientWidth,el.clientHeight);
    }).observe($('canvas-container'));
  }

  function update3D(){
    const qt=new THREE.Quaternion(sim.q[1],sim.q[2],sim.q[3],sim.q[0]); bodyRoot.quaternion.copy(qt);
    principalAxes.forEach(a=>a.visible=sim.showAxes);

    const wWorld=qRot(sim.q,sim.w), wn=norm3(wWorld);
    omegaArrow.visible=sim.showOmega;
    if(wn>1e-9){ omegaArrow.setDirection(new THREE.Vector3(...wWorld).normalize()); omegaArrow.setLength(clamp(wn*.12,.7,2.5),.18,.1); }

    // The cyan arrow is the conserved inertial L from t=0, not a frame-dependent body vector.
    const Ln=norm3(sim.initialLworld);
    LArrow.visible=sim.showL;
    if(Ln>1e-9){ LArrow.setDirection(new THREE.Vector3(...sim.initialLworld).normalize()); LArrow.setLength(1.85,.18,.1); }

    if(sim.showTrail){
      const markerBody=[.7,.45,.25]; const p=qRot(sim.q,markerBody);
      trail.push(new THREE.Vector3(...p)); if(trail.length>MAX_TRAIL) trail.shift();
      trailLine.geometry.setFromPoints(trail); trailLine.visible=true;
    } else trailLine.visible=false;
  }

  function renderMetrics(){
    const E=energy(), Lb=Lbody(), Lw=qRot(sim.q,Lb), Lmag=norm3(Lb);
    const eErr=Math.abs(E-sim.initialEnergy)/(Math.abs(sim.initialEnergy)||1);
    const lErr=Math.abs(Lmag-sim.initialLmag)/(Math.abs(sim.initialLmag)||1);
    const l0n=norm3(sim.initialLworld)||1, lwn=norm3(Lw)||1;
    const ang=Math.acos(clamp(dot3(sim.initialLworld,Lw)/(l0n*lwn),-1,1))*180/Math.PI;
    $('timeMetric').textContent=sim.t.toFixed(3)+' s';
    $('flipMetric').textContent=String(sim.flips);
    $('firstFlipMetric').textContent=sim.firstFlip===null?'—':sim.firstFlip.toFixed(3)+' s';
    $('energyMetric').textContent=(eErr*1e6).toFixed(2)+' ppm';
    $('lMetric').textContent=(lErr*1e6).toFixed(2)+' ppm';
    $('dirMetric').textContent=ang.toFixed(4)+'°';
    $('omegaReadout').textContent=sim.w.map(v=>v.toFixed(3)).join(', ');
    $('inertiaReadout').textContent=sim.I.map(v=>v.toExponential(3)).join(', ');
    const stable=sim.mainAxis!==1;
    $('stability').textContent=stable?'線性穩定':'中主軸不穩定';
    $('stability').className='value '+(stable?'status-good':'status-warn');
  }

  function drawPhase(){
    const c=$('phaseCanvas'), dpr=Math.min(devicePixelRatio,2), rect=c.getBoundingClientRect();
    const W=Math.max(1,Math.floor(rect.width*dpr)), H=Math.max(1,Math.floor(rect.height*dpr));
    if(c.width!==W||c.height!==H){c.width=W;c.height=H;}
    const x=c.getContext('2d'); x.clearRect(0,0,W,H); x.save(); x.scale(dpr,dpr);
    const w=rect.width,h=rect.height; x.strokeStyle='#202937'; x.lineWidth=1; x.beginPath(); x.moveTo(0,h/2);x.lineTo(w,h/2);x.moveTo(w/2,0);x.lineTo(w/2,h);x.stroke();
    const span=Math.max(sim.Omega*.25,.5), sx=(w*.42)/span, sy=(h*.42)/span;
    const a=sim.w[0], b=sim.w[2]; x.fillStyle='#74e2a7'; x.beginPath(); x.arc(w/2+a*sx,h/2-b*sy,4,0,Math.PI*2);x.fill();
    x.fillStyle='#7f8b9c'; x.font='10px system-ui'; x.fillText('ω₁',w-22,h/2-6); x.fillText('ω₃',w/2+6,12); x.restore();
  }

  function setupUI(){
    $('preset').addEventListener('change',e=>applyPreset(e.target.value));
    const bindRange=(id,key,fmt)=>$(id).addEventListener('input',e=>{sim[key]=parseFloat(e.target.value);$(id+'Val').textContent=fmt(sim[key]);reset();});
    bindRange('omega','Omega',v=>v.toFixed(1)+' rad/s');
    bindRange('epsilon','epsilon',v=>v.toFixed(3));
    document.querySelectorAll('[data-axis]').forEach(b=>b.addEventListener('click',()=>{
      sim.mainAxis=+b.dataset.axis; document.querySelectorAll('[data-axis]').forEach(x=>x.classList.toggle('active',x===b)); reset();
    }));
    document.querySelectorAll('[data-speed]').forEach(b=>b.addEventListener('click',()=>{
      sim.speed=+b.dataset.speed; document.querySelectorAll('[data-speed]').forEach(x=>x.classList.toggle('active',x===b));
    }));
    $('pause').addEventListener('click',()=>{sim.paused=!sim.paused;$('pause').textContent=sim.paused?'繼續':'暫停';});
    $('reset').addEventListener('click',reset);
    $('axesToggle').addEventListener('change',e=>sim.showAxes=e.target.checked);
    $('omegaToggle').addEventListener('change',e=>sim.showOmega=e.target.checked);
    $('lToggle').addEventListener('change',e=>sim.showL=e.target.checked);
    $('trailToggle').addEventListener('change',e=>sim.showTrail=e.target.checked);
    $('menu').addEventListener('click',()=>$('side').classList.toggle('open'));
  }

  let last=performance.now(), metricClock=0;
  function frame(now){
    requestAnimationFrame(frame);
    const real=clamp((now-last)/1000,0,.05); last=now;
    if(!sim.paused){
      sim.accumulator+=real*sim.speed;
      let guard=0;
      while(sim.accumulator>=sim.fixedH && guard<240){stepRK4(sim.fixedH);sim.accumulator-=sim.fixedH;guard++;}
    }
    update3D(); controls.update(); renderer.render(scene,camera); drawPhase();
    if(now-metricClock>80){renderMetrics();metricClock=now;}
  }

  init3D(); setupUI(); applyPreset('cuboid'); requestAnimationFrame(frame);
})();