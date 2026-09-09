const fs=require('node:fs');
const core=require('../3d-model/physics-core.js');
const c=JSON.parse(fs.readFileSync(0,'utf8'));
const s=core.create(c), rows=[core.sample(s)];
const n=Math.ceil(c.duration/c.sample_dt);
for(let i=1;i<=n;i++){
  const target=c.duration*i/n;
  while(s.t<target-1e-13)core.step(s,Math.min(c.fixed_h,target-s.t));
  rows.push(core.sample(s));
}
process.stdout.write(JSON.stringify({rows,events:s.events,first:s.first}));
