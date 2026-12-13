import route from './reveal.json';
const ease=t=>t*t*(3-2*t);
function sample(t,key) {
  const marks=route.marks;
  let i=marks.findIndex(({t:k})=>k>t)-1;
  if(i<0)i=t>=1?marks.length-2:0;
  const a=marks[i], b=marks[i+1], pre=marks[Math.max(0,i-1)], post=marks[Math.min(marks.length-1,i+2)];
  const v=Math.max(0,Math.min(1,(t-a.t)/(b.t-a.t))),v2=v*v,v3=v2*v;
  const p=a[key],q=b[key],m=pre[key],n=post[key],span=b.t-a.t;
  const left=span/(b.t-pre.t),right=span/(post.t-a.t);
  return p.map((x,j)=>(2*v3-3*v2+1)*x+(v3-2*v2+v)*(q[j]-m[j])*left
    +(-2*v3+3*v2)*q[j]+(v3-v2)*(n[j]-x)*right);
}
let running=0, frames=0, started=0, previousOrbit=false, lastT=0, state='stopped';
function setup(){
  const f=window.frostscale;
  const hud=document.getElementById('fsk'),canvas=f?.renderer?.domElement,nav=hud?.querySelector('nav');
  if(!nav||!canvas||nav.querySelector('#fsk-guide'))return;
  const btn=document.createElement('button');
  btn.id='fsk-guide';btn.type='button';btn.textContent='导览';btn.title='沿石桥穿门楼，回望银翼内庭（T）';btn.setAttribute('aria-pressed','false');
  nav.prepend(btn);
  const label=document.createElement('output');
  label.id='fsk-guide-caption';label.hidden=true;label.setAttribute('aria-hidden','true');hud.append(label);
  const css=document.createElement('style');css.textContent='#fsk-guide-caption{position:absolute;pointer-events:none;inset:auto 12% calc(5.7rem + var(--gap)) 12%;text-align:center;color:#f8efd7;font:15px/1.25 Georgia,serif;letter-spacing:.13em;text-shadow:0 2px 10px #000}#fsk-guide[aria-pressed=true]{border-color:#ebd29b}';document.head.append(css);
  function paint(t) {
    const e= t<.08 ? .08*ease(t/.08) : t>.92 ? .92+.08*ease((t-.92)/.08) : t;
    const p=sample(e,'p'),a=sample(e,'at');
    f.camera.position.set(...p);
    f.controls.target.set(...a);
    f.camera.lookAt(...a);
    label.textContent=route.marks.filter(x=>x.t<=t).at(-1)?.label??'石桥';
    lastT=t;
  }
  function stop(completed=false){
    if(!running)return;
    running=0;cancelAnimationFrame(frames);state=completed?'completed':'cancelled';
    f.controls.enabled=previousOrbit;
    btn.setAttribute('aria-pressed','false');btn.textContent='导览';label.hidden=true;
    window.dispatchEvent(new CustomEvent('frostscale-guide-finished',{detail:{completed,t:lastT}}));
  }
  function start(){
    if(running){stop();return;}
    f.preset(1);previousOrbit=f.controls.enabled;f.controls.enabled=false;
    f.camera.fov=57;f.camera.updateProjectionMatrix();
    label.hidden=false;btn.textContent='结束';btn.setAttribute('aria-pressed','true');running=1;state='running';started=performance.now();paint(0);
    function loop(time){
      if(!running)return;
      const t=Math.max(0,Math.min(1,(time-started)/(1000*route.duration)));
      paint(t);if(t>=1)stop(true);else frames=requestAnimationFrame(loop);
    }
    frames=requestAnimationFrame(loop);
  }
  btn.addEventListener('click',()=>{start();btn.blur()});
  canvas.addEventListener('pointerdown',()=>stop(),{capture:true});
  canvas.addEventListener('wheel',()=>stop(),{capture:true,passive:true});
  hud.addEventListener('click',e=>{const chosen=e.target.closest('button');if(chosen&&chosen!==btn)stop()},{capture:true});
  window.addEventListener('keydown',e=>{
    if(e.altKey||e.ctrlKey||e.metaKey)return;
    if(e.code==='KeyT'&&!e.repeat){e.preventDefault();start();}
    else if(/^Digit[1-5]$|^Key[RWASDQEX]$|^Escape$/.test(e.code))stop();
  },{capture:true});
  window.addEventListener('resize',()=>stop(),{capture:true});
  f.guide={start,stop,state:()=>({state,t:lastT}),sample:(t)=>[sample(t,'p'),sample(t,'at')]};
}
if(window.frostscale && document.documentElement.dataset.ready==='true')setup();
else window.addEventListener('frostscale-ready',setup,{once:true});
