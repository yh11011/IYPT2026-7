/* Pure helpers shared by the browser workbench and Node regression tests. */
(function(root) {
  'use strict';
  const maxSteps=500000, maxSamples=60000;
  function checkBudget(config) {
    if(config.duration>120 || Math.ceil(config.duration/config.fixed_h)>maxSteps ||
        Math.ceil(config.duration/config.sample_dt)>maxSamples) {
      throw Error('瀏覽器單次上限：120 秒、500,000 積分步與 60,000 樣本；更長研究請使用 Python。');
    }
  }
  function growingPhi(moments, omega, axis) {
    if(axis!==1) return 0;
    const [a,b,c]=moments;
    return Math.atan2(-Math.sign(omega)*Math.sqrt((b-a)/c),Math.sqrt((c-b)/a))*180/Math.PI;
  }
  function configFromFields(base, values) {
    const {moments, omega, epsilon, phi, duration, axis}=values;
    if(![...moments,omega,epsilon,phi,duration].every(Number.isFinite) || epsilon<0 ||
        duration<=0 || ![0,1,2].includes(axis)) throw Error('請輸入有限數值，ε ≥ 0，觀察時間 > 0。');
    if(omega===0 && epsilon!==0) throw Error('Ω = 0 時請將 ε 設為 0；相對擾動不能定義非零橫向角速度。');
    const other=[0,1,2].filter(i=>i!==axis), w=[0,0,0], radians=phi*Math.PI/180;
    w[axis]=omega; w[other[0]]=omega*epsilon*Math.cos(radians);w[other[1]]=omega*epsilon*Math.sin(radians);
    const config={...base,moments: moments.slice(),omega0:w,axis,duration};
    checkBudget(config);
    return config;
  }
  function nearestIndex(rows, time) {
    let lo=0,hi=rows.length-1;
    while(lo<hi){const mid=Math.floor((lo+hi)/2);if(rows[mid][0]<time)lo=mid+1;else hi=mid;}
    return lo>0 && time-rows[lo-1][0]<rows[lo][0]-time ? lo-1 : lo;
  }
  const api={checkBudget,growingPhi,configFromFields,nearestIndex};
  if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.ResearchControls=api;
})(typeof globalThis!=='undefined'?globalThis:this);
