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

  let physics, importedConfig=null, records=[];
  let replayIndex=null, replayClock=0, chartDirty=true, lastTrailKey='', eventSignature='';
  function syncLive(){
    sim.w=physics.w;sim.q=physics.q;sim.t=physics.t;
    sim.flips=physics.events.length;sim.firstFlip=physics.first[3];
  }
  function seek(index){
    sim.paused=true;sim.accumulator=0;
    replayIndex=clamp(index,0,records.length-1);replayClock=records[replayIndex][0];
    displayRecord();chartDirty=true;renderMetrics();
  }
  function displayRecord(){
    const row=records[replayIndex];
    sim.t=row[0];sim.w=row.slice(1,4);sim.q=row.slice(4,8);
    sim.flips=physics.events.filter(t=>t<=sim.t+1e-12).length;
    sim.firstFlip=physics.first[3]!==null && physics.first[3]<=sim.t+1e-12?physics.first[3]:null;
  }
  function stepRK4(h){
    RigidPhysics.step(physics,h);
    syncLive();
    if(sim.t-records[records.length-1][0]>=physics.config.sample_dt-1e-12 || sim.t>=physics.config.duration-1e-12){
      records.push(RigidPhysics.sample(physics));chartDirty=true;
    }
  }

  function energy(){ const [a,b,c]=sim.I,[x,y,z]=sim.w; return .5*(a*x*x+b*y*y+c*z*z); }
  function Lbody(){ return sim.I.map((I,i)=>I*sim.w[i]); }

  function applyPreset(key){
    importedConfig=null;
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
    const others=[0,1,2].filter(i=>i!==sim.mainAxis);
    const a=(sim.I[2]-sim.I[1])/sim.I[0],b=(sim.I[1]-sim.I[0])/sim.I[2];
    const phi=sim.mainAxis===1?Math.atan2(-Math.sign(sim.Omega)*Math.sqrt(b),Math.sqrt(a)):0;
    sim.w[others[0]]=sim.Omega*sim.epsilon*Math.cos(phi);
    sim.w[others[1]]=sim.Omega*sim.epsilon*Math.sin(phi);
    physics=RigidPhysics.create(importedConfig || {version:2,moments:sim.I.slice(),omega0:sim.w.slice(),q0:sim.q.slice(),axis:sim.mainAxis,
      duration:10,sample_dt:1/240,rtol:1e-10,atol:1e-12,fixed_h:1/1440,thresholds_deg:[15,45,135,170]});
    sim.I=physics.config.moments.slice();sim.mainAxis=physics.config.axis;
    sim.w=physics.w;sim.q=physics.q;sim.fixedH=physics.config.fixed_h;
    records=[RigidPhysics.sample(physics)];
    replayIndex=null;replayClock=0;chartDirty=true;lastTrailKey='';eventSignature='';
    sim.paused=false;
    fillResearchForm();
    $('stepReadout').textContent='h = '+sim.fixedH.toPrecision(4)+' s';
    document.querySelectorAll('#omega,#epsilon,[data-axis],#preset').forEach(el=>el.disabled=!!importedConfig);
    $('mass').textContent=importedConfig?'研究設定（示意形狀）':sim.mass.toFixed(3)+' kg';
    $('dims').textContent=importedConfig?'由設定指定慣量；形狀不代表質量分布':sim.dims.map(v=>(v*1000).toFixed(1)).join(' × ')+' mm';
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
      const end=replayIndex===null?records.length-1:replayIndex;
      const key=end+':'+records.length;
      if(key!==lastTrailKey){
        const [a,b,c]=sim.dims,s=1.8/Math.max(a,b,c);
        const markerBody=[a*s*.34,b*s*.34,c*s*.66+.08];
        trail=records.slice(Math.max(0,end-MAX_TRAIL+1),end+1).map(row=>new THREE.Vector3(...qRot(row.slice(4,8),markerBody)));
        trailLine.geometry.setFromPoints(trail);lastTrailKey=key;
      }
      trailLine.visible=true;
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
    const degenerate=sim.I[0]===sim.I[1]||sim.I[1]===sim.I[2];
    const stable=sim.mainAxis!==1;
    $('stability').textContent=degenerate?'對稱極限':(stable?'線性穩定':'中主軸不穩定');
    $('stability').className='value '+(stable?'status-good':'status-warn');
    $('timeline').max=records.length-1;
    $('timeline').value=replayIndex===null?records.length-1:replayIndex;
    $('replayTime').textContent=sim.t.toFixed(3)+' / '+physics.t.toFixed(3)+' s';
    const finished=physics.t>=physics.config.duration-1e-12;
    $('playbackStatus').textContent=replayIndex!==null?(sim.paused?'回放已暫停':'回放中'):(finished?'觀察完成':(sim.paused?'計算已暫停':'即時計算'));
    $('pause').textContent=sim.paused?'播放':(finished&&replayIndex===null?'重播':'暫停');
    $('stepBack').disabled=sim.t<=0;
    $('stepForward').disabled=replayIndex===null||replayIndex>=records.length-1;
    renderEventList();
  }

  function readResearchFields(){
    const number=id=>$(id).value.trim()===''?NaN:Number($(id).value);
    return {moments:[1,2,3].map(i=>number('moment'+i)),omega:number('researchOmega'),epsilon:number('researchEpsilon'),
      phi:number('researchPhi'),duration:number('researchDuration'),axis:Number($('researchAxis').value)};
  }

  function fillResearchForm(){
    const c=physics.config,w=c.omega0,omega=w[c.axis],others=[0,1,2].filter(i=>i!==c.axis);
    c.moments.forEach((v,i)=>$('moment'+(i+1)).value=String(v));
    $('researchAxis').value=c.axis;
    $('researchOmega').value=omega;
    $('researchEpsilon').value=omega?Math.hypot(w[others[0]],w[others[1]])/Math.abs(omega):0;
    $('researchPhi').value=omega?Math.atan2(w[others[1]]/omega,w[others[0]]/omega)*180/Math.PI:0;
    $('researchDuration').value=c.duration;
    $('parameterStatus').textContent=omega===0&&Math.hypot(...w)>0?'此初態的主軸分量為零；套用相對擾動參數會重新建立角速度。':'目前欄位對應已載入設定。修改後需按套用。';
    $('parameterStatus').classList.remove('status-bad');
    $('initialReadout').textContent='ω₀ = ['+w.map(v=>v.toPrecision(5)).join(', ')+'] rad/s；q₀ = ['+c.q0.join(', ')+']';
    const [a,b,d]=c.moments,kappa=Math.sqrt((b-a)*(d-b)/(a*d));
    $('lambdaReadout').textContent=c.axis===1?'中間軸線性預測：κ = '+kappa.toPrecision(4)+'，λ = '+(Math.abs(omega)*kappa).toPrecision(4)+' s⁻¹（小擾動近似）':'λ 不適用：目前選擇最小／最大慣量軸。';
    document.querySelectorAll('[data-axis]').forEach(el=>el.classList.toggle('active',Number(el.dataset.axis)===c.axis));
  }

  function applyResearch(event){
    event.preventDefault();
    try{
      const candidate=ResearchControls.configFromFields(physics.config,readResearchFields());
      RigidPhysics.create(candidate);
      importedConfig=candidate;reset();
      $('configStatus').textContent='自訂研究設定：顯示形狀僅為姿態示意。';
    }catch(error){
      $('parameterStatus').textContent=error.message.includes('moments')?'慣量需符合 0 < I₁ ≤ I₂ ≤ I₃ ≤ I₁ + I₂。':error.message;
      $('parameterStatus').classList.add('status-bad');
    }
  }

  function renderEventList(){
    const signature=physics.first.join(',');
    if(signature===eventSignature)return;
    eventSignature=signature;$('eventList').replaceChildren();
    ['Onset','快速翻轉開始','快速翻轉結束','完整翻轉'].forEach((label,i)=>{
      const time=physics.first[i],button=document.createElement('button');
      button.className='btn';button.disabled=time===null;
      button.textContent=label+' '+(time===null?'未觀察':time.toFixed(3)+' s');
      button.onclick=()=>seek(ResearchControls.nearestIndex(records,time));
      $('eventList').appendChild(button);
    });
  }

  function chartContext(id){
    const c=$(id),rect=c.getBoundingClientRect(),dpr=Math.min(devicePixelRatio,2);
    const W=Math.max(1,Math.round(rect.width*dpr)),H=Math.max(1,Math.round(rect.height*dpr));
    if(c.width!==W||c.height!==H){c.width=W;c.height=H;}
    const ctx=c.getContext('2d');ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,rect.width,rect.height);
    return {ctx,w:rect.width,h:rect.height};
  }

  function drawTimeChart(id,angle){
    const {ctx:x,w,h}=chartContext(id);if(w<50)return;
    const left=36,right=w-8,top=8,bottom=h-23,tmax=Math.max(physics.t,physics.config.sample_dt);
    let limit=1;
    if(!angle)for(const r of records)for(let i=1;i<=3;i++)limit=Math.max(limit,Math.abs(r[i]));
    limit*=1.08;
    const px=t=>left+t/tmax*(right-left),py=v=>angle?bottom-v/180*(bottom-top):bottom-(v+limit)/(2*limit)*(bottom-top);
    x.font='10px monospace';x.fillStyle='#8c98aa';x.strokeStyle='#242d3b';
    for(const value of angle?[0,90,180]:[-limit,0,limit]){
      const y=py(value);x.beginPath();x.moveTo(left,y);x.lineTo(right,y);x.stroke();x.fillText(value.toFixed(angle?0:1),0,y+3);
    }
    x.fillText('0 s',left,bottom+17);x.fillText(tmax.toFixed(2)+' s',Math.max(left,right-52),bottom+17);
    if(angle){
      const colors=['#b9a1ff','#ffc857','#ff986b','#64d8ff'];
      physics.config.thresholds_deg.forEach((value,i)=>{
        x.strokeStyle=colors[i];x.globalAlpha=.25;x.setLineDash([2,4]);x.beginPath();x.moveTo(left,py(value));x.lineTo(right,py(value));x.stroke();
        const time=physics.first[i];
        if(time!==null){x.globalAlpha=.85;x.beginPath();x.moveTo(px(time),top);x.lineTo(px(time),bottom);x.stroke();}
      });
      x.globalAlpha=1;x.setLineDash([]);
    }
    // Limit drawing work to approximately one point per horizontal pixel.
    const stride=Math.max(1,Math.floor(records.length/Math.max(1,right-left)));
    const channels=angle?[8]:[1,2,3];
    channels.forEach((channel,i)=>{
      x.strokeStyle=angle?'#ffc857':['#ff6b6b','#74e2a7','#64d8ff'][i];x.lineWidth=1.4;x.beginPath();let started=false;
      const draw=r=>{const value=angle?Math.acos(clamp(r[8],-1,1))*180/Math.PI:r[channel];
        if(!Number.isFinite(value)){started=false;return;}if(started)x.lineTo(px(r[0]),py(value));else{x.moveTo(px(r[0]),py(value));started=true;}};
      for(let j=0;j<records.length;j+=stride)draw(records[j]);draw(records[records.length-1]);x.stroke();
    });
    x.lineWidth=1;x.strokeStyle='#edf2f7';x.beginPath();x.moveTo(px(sim.t),top);x.lineTo(px(sim.t),bottom);x.stroke();
    if(angle&&!Number.isFinite(records[0][8])){x.fillStyle='#8c98aa';x.fillText('零角動量：角度未定義',left,top+20);}
  }

  function drawPhase(){
    const c=$('phaseCanvas'), dpr=Math.min(devicePixelRatio,2), rect=c.getBoundingClientRect();
    const W=Math.max(1,Math.floor(rect.width*dpr)), H=Math.max(1,Math.floor(rect.height*dpr));
    if(c.width!==W||c.height!==H){c.width=W;c.height=H;}
    const x=c.getContext('2d'); x.clearRect(0,0,W,H); x.save(); x.scale(dpr,dpr);
    const w=rect.width,h=rect.height; x.strokeStyle='#202937'; x.lineWidth=1; x.beginPath(); x.moveTo(0,h/2);x.lineTo(w,h/2);x.moveTo(w/2,0);x.lineTo(w/2,h);x.stroke();
    let span=.5;for(const row of records)span=Math.max(span,Math.abs(row[1]),Math.abs(row[3]));
    const sx=(w*.42)/span, sy=(h*.42)/span;
    const end=replayIndex===null?records.length-1:replayIndex,stride=Math.max(1,Math.floor(end/500));
    x.strokeStyle='#74e2a7';x.globalAlpha=.45;x.beginPath();
    for(let i=0;i<=end;i+=stride){const row=records[i];if(i===0)x.moveTo(w/2+row[1]*sx,h/2-row[3]*sy);else x.lineTo(w/2+row[1]*sx,h/2-row[3]*sy);}
    x.lineTo(w/2+sim.w[0]*sx,h/2-sim.w[2]*sy);x.stroke();x.globalAlpha=1;
    const a=sim.w[0], b=sim.w[2]; x.fillStyle='#74e2a7'; x.beginPath(); x.arc(w/2+a*sx,h/2-b*sy,4,0,Math.PI*2);x.fill();
    x.fillStyle='#7f8b9c'; x.font='10px system-ui'; x.fillText('ω₁',w-22,h/2-6); x.fillText('ω₃',w/2+6,12); x.restore();
  }

  function setupUI(){
    $('researchForm').addEventListener('submit',applyResearch);
    $('researchForm').addEventListener('input',()=>{$('parameterStatus').textContent='參數尚未套用；現有軌跡保持原設定。';});
    $('growingMode').onclick=()=>{
      const fields=readResearchFields();
      const phi=ResearchControls.growingPhi(fields.moments,fields.omega,fields.axis);
      if(Number.isFinite(phi)){$('researchPhi').value=phi;$('parameterStatus').textContent='已填入方向；請按套用重新計算。';}
      else $('parameterStatus').textContent='請先輸入合法且已排序的慣量。';
    };
    $('timeline').oninput=e=>seek(Number(e.target.value));
    $('stepBack').onclick=()=>seek((replayIndex===null?records.length-1:replayIndex)-1);
    $('stepForward').onclick=()=>seek((replayIndex===null?records.length-1:replayIndex)+1);
    $('live').onclick=()=>{replayIndex=null;syncLive();chartDirty=true;renderMetrics();};
    ['omegaCanvas','angleCanvas'].forEach(id=>$(id).onclick=e=>{
      const rect=$(id).getBoundingClientRect();
      const time=clamp((e.clientX-rect.left-36)/(rect.width-44),0,1)*physics.t;
      seek(ResearchControls.nearestIndex(records,time));
    });
    window.addEventListener('resize',()=>{chartDirty=true;});
    const download=(name,text,type)=>{const url=URL.createObjectURL(new Blob([text],{type}));const a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
    $('exportConfig').onclick=()=>download('config.json',JSON.stringify(physics.config,null,2),'application/json');
    $('exportData').onclick=()=>download('timeseries.csv','time_s,w1,w2,w3,qw,qx,qy,qz,alignment,energy_relative_error,L_vector_relative_error\n'+records.map(r=>r.map(v=>Number.isFinite(v)?v:'').join(',')).join('\n'),'text/csv');
    $('exportEvents').onclick=()=>download('events.json',JSON.stringify({definition_version:2,thresholds_deg:physics.config.thresholds_deg,onset_time:physics.first[0],flip_start_time:physics.first[1],flip_end_time:physics.first[2],full_flip_time:physics.first[3],flip_duration:physics.first[1]!==null&&physics.first[2]!==null?physics.first[2]-physics.first[1]:null,reversal_times:physics.events,reversal_intervals:physics.events.slice(1).map((t,i)=>t-physics.events[i]),zero_crossing_times:physics.zeros,observation_end_s:physics.t,status:norm3(physics.L0)===0?'undefined_zero_momentum':(physics.events.length?'observed':'not_observed_within_window')},null,2),'application/json');
    $('importConfig').onchange=async e=>{if(!e.target.files.length)return;try{const c=JSON.parse(await e.target.files[0].text());RigidPhysics.create(c);ResearchControls.checkBudget(c);importedConfig=c;reset();$('configStatus').textContent='已載入研究設定；顯示形狀僅為姿態示意。';}catch(error){$('configStatus').textContent=error.message;}};
    $('clearConfig').onclick=()=>{importedConfig=null;applyPreset(sim.preset);$('configStatus').textContent='使用幾何預設';};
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
    $('pause').addEventListener('click',()=>{
      if(replayIndex===null&&physics.t>=physics.config.duration-1e-12){seek(0);sim.paused=false;}
      else sim.paused=!sim.paused;
      renderMetrics();
    });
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
      if(replayIndex!==null){
        replayClock+=real*sim.speed;
        replayIndex=ResearchControls.nearestIndex(records,Math.min(replayClock,physics.t));
        displayRecord();chartDirty=true;
        if(replayClock>=physics.t){replayIndex=null;syncLive();}
      }else{
        sim.accumulator+=real*sim.speed;
        let guard=0;
        while(sim.accumulator>=sim.fixedH && guard<240 && physics.t<physics.config.duration-1e-12){const h=Math.min(sim.fixedH,physics.config.duration-physics.t);stepRK4(h);sim.accumulator-=h;guard++;}
        if(physics.t>=physics.config.duration-1e-12)sim.accumulator=0;
      }
    }
    update3D(); controls.update(); renderer.render(scene,camera);
    if(now-metricClock>80){
      renderMetrics();
      if(chartDirty){drawTimeChart('omegaCanvas',false);drawTimeChart('angleCanvas',true);drawPhase();chartDirty=false;}
      metricClock=now;
    }
  }

  init3D(); setupUI(); applyPreset('cuboid'); requestAnimationFrame(frame);
})();
