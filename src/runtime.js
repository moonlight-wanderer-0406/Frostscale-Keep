// Frostscale Keep | offline Three.js runtime | Blender (x,y,z) -> Three (x,z,-y).
import * as T from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import modelURL from './model.js';

const root = document.documentElement;
root.lang = 'zh-CN';
root.dataset.ready = 'false';
document.title = '霜鳞堡 · Frostscale Keep';
const style = document.createElement('style');
style.textContent = `
*{box-sizing:border-box}html,body{margin:0;height:100%;overflow:hidden;background:#101d29;color:#f7f3e8;font-family:"Segoe UI","Microsoft YaHei",sans-serif}
#fsk-canvas{width:100%;height:100%;display:block;touch-action:none;outline:none;cursor:grab}#fsk-canvas:active{cursor:grabbing}
#fsk{position:absolute;inset:0;pointer-events:none;--g:#ebd29b;--gap:clamp(16px,3vw,39px);z-index:2;background:linear-gradient(180deg,#09162166,transparent 22%,transparent 76%,#04122257);user-select:none}
#fsk[hidden],#fsk [hidden]{display:none!important}
#fsk header{position:absolute;top:max(var(--gap),env(safe-area-inset-top));left:var(--gap);display:flex;align-items:center;gap:13px;filter:drop-shadow(0 1px 6px #021222a8)}
#fsk header svg{height:48px;color:var(--g)} #fsk h1{font:500 25px/1.1 "Songti SC","STSong","SimSun",serif;letter-spacing:.23em;margin:0 0 7px;color:#fffdf4} 
#fsk small{display:block;color:#ffebbf;letter-spacing:.22em;font:10px/1.15 Georgia,serif;letter-spacing:.22em}
#fsk button,#fsk aside{pointer-events:auto;background:#091824ba;border:1px solid #dae7f435;color:#f6f7f8;border-radius:5px;font:13px/1.1 "Segoe UI","Microsoft YaHei",sans-serif;backdrop-filter:blur(14px)}
#fsk button{cursor:pointer;height:38px;padding:0 12px;touch-action:manipulation;transition:background .14s,color .14s,border-color .14s}
#fsk button:focus-visible{outline:2px solid var(--g);outline-offset:3px}
#fsk button:hover{background:#283843cf;color:#fff3ce}#fsk button[aria-pressed=true]{color:#ffebbb;border-color:#efd095b8;background:#233239ef}
#fsk nav{position:absolute;right:var(--gap);top:max(var(--gap),env(safe-area-inset-top));display:flex;gap:6px}
#fsk nav .icon{width:38px;font-size:17px;padding:0}#fsk nav svg{display:block;margin:auto;width:17px}
#fsk footer{position:absolute;bottom:max(var(--gap),env(safe-area-inset-bottom));left:50%;transform:translateX(-50%);display:flex;flex-direction:column;align-items:center;gap:13px;white-space:nowrap}
#fsk footer section{display:flex;gap:5px}#fsk footer button{height:43px;padding:0 13px;letter-spacing:.11em}
#fsk footer b{font:italic 14px Georgia;color:var(--g);margin-right:9px;opacity:.83}
#fsk .hint{color:#fffef6dd;font-size:12px;letter-spacing:.06em;text-shadow:0 1px 4px #081728,0 1px 7px #081728}
#fsk aside{position:absolute;right:var(--gap);top:calc(max(var(--gap),env(safe-area-inset-top)) + 47px);padding:20px;line-height:1.9;width:min(302px,88vw);background:#0a1b29ed;max-height:57vh;overflow:auto}
#fsk aside strong{color:var(--g);font-size:15px}#fsk aside p{margin:9px 0 0}#fsk .touch{display:none}
#fsk-error{position:fixed;inset:0;display:grid;place-items:center;text-align:center;z-index:4;padding:26px;background:#0d1926;font-family:serif;color:#efe5cb;line-height:2;letter-spacing:.08em}
@media(pointer:coarse){#fsk .touch{display:block}#fsk .desktop{display:none}}
@media(max-width:680px){#fsk{--gap:14px}#fsk header{gap:8px}#fsk header svg{height:32px}#fsk h1{font-size:20px;margin-bottom:4px}#fsk small{font-size:8px;letter-spacing:.1em}#fsk nav{gap:4px}#fsk nav button{height:35px;padding:0 8px;font-size:12px}#fsk nav .icon{width:35px}#fsk footer section{gap:3px}#fsk footer button{height:42px;font-size:12px;padding:0 clamp(4px,1.42vw,10px);letter-spacing:.03em}#fsk footer b{display:none}#fsk .hint{font-size:11px}#fsk .desktop{display:none}#fsk .touch{display:block}}
@media(max-width:400px){#fsk header svg,#fsk header small{display:none}#fsk header{top:21px}#fsk nav button{padding:0 6px}}
@media(max-width:365px){#fsk footer button{font-size:11px;letter-spacing:0;padding:0 5px}#fsk nav button{padding:0 5px}#fsk small{display:none}}
@media(max-height:480px){#fsk{--gap:12px}#fsk footer button{height:34px}#fsk .hint{display:none!important}#fsk header svg{height:35px}#fsk h1{font-size:19px;margin-bottom:4px}}
`;
document.head.append(style);
const loading = document.createElement('div');
loading.id = 'fsk-error'; loading.textContent = '霜鳞堡　·　正在载入山谷…'; document.body.append(loading);
function fail(err) {
  root.dataset.ready = 'error'; console.error(err);
  loading.textContent = '场景未能启动。请使用支持 WebGL 2 的浏览器并开启硬件加速。' + (err?.message ? '　' + err.message.slice(0,130) : '');
  document.body.append(loading);
}
const views = [
  {name:'峡湾全景',pos:[18.35,16.75,46.85],at:[-.8,13.25,.5], fov:41},
  {name:'龙纹门楼',pos:[0,9.78,21.5],at:[0,13.84,11.35],fov:53},
  {name:'银翼门塔',pos:[10.3,22.5,33.8],at:[0,17,8.75],fov:39},
  {name:'北岭俯瞰',pos:[25.5,38.5,-33],at:[-.6,11.85,-.8],fov:45},
  {name:'东墙回望',pos:[14.15,15.1,-7.45],at:[4.55,8.7,-5.05],fov:56}
];
const hud = document.createElement('div'); hud.id='fsk';
hud.innerHTML = `
<header>
<svg viewBox="0 0 44 56" fill="none" stroke="currentColor" stroke-width="1.35" aria-hidden="true">
<path d="M22 1 42 15 39 36 22 54 5 36 2 15ZM22 1V9L11 17 6 14 M22 9 33 17 38 14M22 54V46"/>
<path d="M22 20 9 16 13 24 17 25 11 26 16 31 20 33 22 41 24 33 28 31 33 26 27 25 31 24 35 16 22 20Z" fill="currentColor" fill-opacity=".13"/>
<path d="M14 20 22 25 30 20M17 28 22 31 27 28M22 15V37" fill="none"/></svg>
<div><h1>霜鳞堡</h1><small>FROSTSCALE KEEP</small></div></header>
<nav>
<button id="fsk-mode" aria-pressed="false" title="切换环绕和自由飞行（X）">环绕</button>
<button id="fsk-quality" title="切换渲染精度">标准</button>
<button id="fsk-full" class="icon" aria-label="全屏" title="全屏（F）"><svg viewBox="0 0 18 18" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M2 7V2H7M11 2H16V7M16 11V16H11M7 16H2V11"/></svg></button>
<button id="fsk-help" class="icon" aria-label="操作说明" title="操作说明（?）" aria-expanded="false">?</button>
</nav>
<aside hidden><strong>探索霜鳞堡</strong><p>环绕：拖动旋转，滚轮缩放，右键拖动平移。触屏可用双指缩放和移动。</p>
<p>按 X 切换自由飞行：拖动转头，滚轮或双指缩放前进后退。WASD 移动，Q / E 降低或升高，Shift 加速。</p>
<p>1–5 切换机位　R 回到全景<br>T 播放或结束导览<br>H 隐藏或显示界面　F 全屏<br>Esc 关闭说明　空格暂停动态</p></aside>
<footer><span class="hint desktop" id="fsk-tip">拖动环绕　·　滚轮缩放　·　WASD 移动　·　H 隐藏界面</span>
<span class="hint touch">拖动探索　·　双指缩放　·　轻触机位切换视角</span><section>${views.map((v,i)=>'<button data-preset="'+i+'"><b>0'+(i+1)+'</b>'+v.name+'</button>').join('')}</section></footer>`;
const by = q => hud.querySelector(q);
const V = (x,y,z)=>new T.Vector3(x,y,z), clamp=T.MathUtils.clamp;
let seed=817;
function rng(){seed=Math.imul(1664525,seed)+1013904223|0;return (seed>>>0)/4294967296;}

// A seamless alpine sky also provides the reflections in the overlapping metal roof tiles.
function skyMap(){
  const c=document.createElement('canvas'), w=c.width=1536,h=c.height=768, g=c.getContext('2d');
  const grad=g.createLinearGradient(0,0,0,h);
  for(const [t,color] of [[0,'#132038'],[.24,'#405674'],[.375,'#7e90aa'],[.42,'#b2bbca'],[.465,'#b6bdc4'],[.49,'#e0c5ae'],[.53,'#8f969f'],[.65,'#3f4c5c'],[1,'#161e27']])grad.addColorStop(t,color);
  g.fillStyle=grad;g.fillRect(0,0,w,h);
  const glow=(x,y,r,a,b)=>{const l=g.createRadialGradient(x,y,0,x,y,r);l.addColorStop(0,a);l.addColorStop(1,b);g.fillStyle=l;g.fillRect(x-r,y-r,r*2,r*2);};
  for(let i=0;i<720;i++){const x=rng()*w,y=rng()*.36*h;g.fillStyle='rgba(238,247,255,'+rng()*.78+')';g.fillRect(x,y,1,1);}
  // Direction from the east of the keep, near the long end of the glacier.
  const mX=.259*w,mY=.45*h; glow(mX,mY,205,'#f6c5aab7','#f7c8ac00');glow(mX,mY,54,'#ffdbbd99','#ffc9a900');
  g.beginPath();g.arc(mX,mY,7,0,Math.PI*2);g.fillStyle='#fffbf0';g.fill();
  const buf=g.getImageData(0,0,w,h),pix=buf.data;
  const N=256, noise=Float32Array.from({length:N*N},rng),smooth=x=>x*x*(3-2*x);
  const sample=(x,y,n)=>{let ix=Math.floor(x),iy=Math.floor(y),a=smooth(x-ix),b=smooth(y-iy);
    const i=ix&(n-1),j=(ix+1)&(n-1),k=(iy&255)*N,l=((iy+1)&255)*N;
    return((1-a)*noise[k+i]+a*noise[k+j])*(1-b)+((1-a)*noise[l+i]+a*noise[l+j])*b;};
  for(let y=110;y<h*.514;y++)for(let x=0;x<w;x++){
    let sum=0;
    for(let f=4;f<=128;f*=2)sum+=sample(x/w*f,y/h*f*4.2,f)*2.12/f;
    const a=clamp((sum-.36)*3.15,0,.68)*clamp((y/h-.14)*5,0,1)*clamp((.5-y/h)*19,0,1);
    const i=(y*w+x)*4,s=clamp((y/h-.12)*2,0,1);
    for(let k=0;k<3;k++)pix[i+k]=pix[i+k]*(1-a)+(50+12*k+s*51+24*sum)*a;
  }
  g.putImageData(buf,0,0);const t=new T.CanvasTexture(c);t.mapping=T.EquirectangularReflectionMapping;t.colorSpace=T.SRGBColorSpace;return t;
}

// Reflected skylight and cold mineral color. Do not move vertices here: the
// edited, twelve-second Blender tide remains the only source of wave motion.
function tidalGlass(mat){
  mat.roughness=.15;mat.metalness=.11;mat.envMapIntensity=1.18;
  mat.color.setRGB(.009,.061,.078);
  mat.customProgramCacheKey=()=> 'frostscale-tide-v3';
  mat.onBeforeCompile=shader=>{
    shader.vertexShader='varying vec3 fjordPos;\n'+shader.vertexShader.replace('#include <project_vertex>',
      '#include <project_vertex>\n fjordPos=(modelMatrix*vec4(transformed,1.)).xyz;');
    shader.fragmentShader='varying vec3 fjordPos;\n'+shader.fragmentShader.replace('#include <normal_fragment_maps>',`
    #include <normal_fragment_maps>
    vec3 worldNormal = inverseTransformDirection( normal, viewMatrix );
    // The normal of the animated mesh supplies the tilt. Static sub-texel
    // roughness catches the late sun as those normals cross the view vector.
    vec2 at=fjordPos.xz;
    float sub=sin(dot(at,vec2(11.15,35.52))+.8*sin(at.y*8.01)) + .65*cos(dot(at,vec2(18.34,19.5)));
    float nearDetail=1.-smoothstep(9.,55.,length(vViewPosition));
    worldNormal.xz+=vec2(.023,.034)*sub*nearDetail;
    worldNormal.xz*=1.42;
    normal=normalize(mat3(viewMatrix)*worldNormal);
    float fres=pow(1.-clamp(dot(normalize(vViewPosition),normal),0.,1.),3.);
    diffuseColor.rgb*=.62+.46*smoothstep(-4.12,-3.92,fjordPos.y);
    diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.15,.208,.248),.51*fres);
    roughnessFactor=mix(.21,.096,fres);
    `);
  };
}
// Each emissive glass sample contributes only to nearby masonry. Bake this
// short-range bounce into vertex tints once instead of adding dozens of lights.
function warmReveals(model){
  model.updateMatrixWorld(true);
  const masonry=[],lights=new Map(),sample=V(0,0,0);
  const bucket=(i,j,k)=>(i+96)*65536+(j+96)*256+(k+96);
  model.traverse(n=>{
    if(!n.isMesh||!n.material||Array.isArray(n.material))return;
    const mat=n.material,geo=n.geometry;
    if(/Windows?_Amber|Lantern_Glass|WindowLight/i.test(mat.name)){
      mat.color.setRGB(.58,.122,.015); mat.emissive.setRGB(1,.315,.055);mat.emissiveIntensity=1.85;
      const p=geo.attributes.position;
      for(let i=0;i<p.count;i+=2){
        sample.fromBufferAttribute(p,i).applyMatrix4(n.matrixWorld);
        const index=bucket(Math.floor(sample.x/1.9),Math.floor(sample.y/1.9),Math.floor(sample.z/1.9));
        if(!lights.has(index))lights.set(index,[]);
        const group=lights.get(index);
        if(!group.some(v=>sample.distanceToSquared(v)<.076))group.push(sample.clone());
      }
    }
    else if(/^FS_/.test(mat.name)&&!geo.attributes.color&&mat.isMeshStandardMaterial)masonry.push(n);
  });
  if(!lights.size)return;
  for(const n of masonry){
    const p=n.geometry.attributes.position,c=new Float32Array(p.count*3);
    for(let i=0;i<p.count;i++){
      sample.fromBufferAttribute(p,i).applyMatrix4(n.matrixWorld);
      let d2=3.61;
      const x=Math.floor(sample.x/1.9),y=Math.floor(sample.y/1.9),z=Math.floor(sample.z/1.9);
      for(let a=x-1;a<=x+1;a++)for(let b=y-1;b<=y+1;b++)for(let j=z-1;j<=z+1;j++){
        const group=lights.get(bucket(a,b,j));
        if(group)for(const v of group)d2=Math.min(d2,sample.distanceToSquared(v));
      }
      const heat=Math.max(0,1/(1+d2*4.8)-.055);
      c[3*i]=1+heat*.7;c[3*i+1]=1+heat*.075;c[3*i+2]=1-heat*.18;
    }
    n.geometry.setAttribute('color',new T.BufferAttribute(c,3));n.material.vertexColors=true;
  }
}


// Non-directional mineral deposits are sampled in world space. This multiplies
// (rather than overwrites) the altitude tint and Blender's own packed normals.
function mineralVeil(){
  const size=256, pixels=new Uint8Array(size*size*4);
  let state=22901;
  const seeds = Float32Array.from({length:size*size},()=>{state=Math.imul(state,16807)>>>0;return state/4294967296;});
  for(let y=0;y<size;y++)for(let x=0;x<size;x++){
    let f=0,w=.30;
    for(let i=4;i<=256;i*=2){
      const px=x*i/size,py=y*i/size,a=px|0,b=py|0,t=px-a,h=py-b;
      const ix=(a+1)&(i-1),iy=((b+1)&(i-1))*size;
      f+=w*((seeds[b*size+a]*(1-t)+seeds[b*size+ix]*t)*(1-h)+(seeds[iy+a]*(1-t)+seeds[iy+ix]*t)*h);
      w*=.735;
    }
    const j=(y*size+x)*4;
    pixels[j]=pixels[j+1]=pixels[j+2]=clamp(Math.round((f-.25)*480),0,255);pixels[j+3]=255;
  }
  const surface=new T.DataTexture(pixels,size,size);surface.generateMipmaps=true;
  surface.wrapS=surface.wrapT=T.RepeatWrapping;surface.minFilter=T.LinearMipmapLinearFilter;surface.magFilter=T.LinearFilter;surface.needsUpdate=true;
  return mat=>{
    mat.customProgramCacheKey=()=> 'rock-dust-v3';
    mat.onBeforeCompile=shader=>{
      shader.uniforms.depositMap={value:surface};
      shader.vertexShader='varying vec3 mineralPosition;\n'+shader.vertexShader.replace('#include <project_vertex>',
        '#include <project_vertex>\n mineralPosition=(modelMatrix*vec4(transformed,1.)).xyz;');
      shader.fragmentShader='uniform sampler2D depositMap; varying vec3 mineralPosition;\n'+shader.fragmentShader.replace('#include <color_fragment>',`
      #include <color_fragment>
      vec3 p=mineralPosition;
      float sediment=texture2D(depositMap,vec2(p.x*.17+p.z*.09,p.y*.33+p.z*.035)).r;
      float vein=texture2D(depositMap,vec2(p.z*.24-p.x*.06,p.y*.11+p.x*.07)+sediment*.05).r;
      float deposits=clamp(.63*sediment+.37*vein,0.,1.);
      diffuseColor.rgb*=mix(vec3(.65,.69,.73),vec3(1.24,1.205,1.16),deposits);
      diffuseColor.rgb*=mix(.59,1.,smoothstep(-4.,-1.85,p.y));
      `);
    };
  };
}

function start(){
  const renderer=new T.WebGLRenderer({antialias:true,powerPreference:'high-performance',alpha:false});
  const canvas=renderer.domElement; canvas.id='fsk-canvas';canvas.setAttribute('aria-label','霜鳞堡，实时三维场景');document.body.append(canvas,hud);
  renderer.outputColorSpace=T.SRGBColorSpace;
  renderer.toneMapping=T.ACESFilmicToneMapping; renderer.toneMappingExposure=.94;
  renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFShadowMap;renderer.shadowMap.autoUpdate=false;
  const scene=new T.Scene(), camera=new T.PerspectiveCamera(41,1,.09,850);
  scene.background=scene.environment=skyMap();scene.backgroundIntensity=.86;scene.environmentIntensity=.96;
  scene.fog=new T.FogExp2(0x98a3ae,.0049);
  const key=new T.DirectionalLight(0xdcecff,2.76);
  key.position.set(-48,48,40);key.target.position.set(0,12,1);key.castShadow=true;
  Object.assign(key.shadow.camera,{near:.5,far:168,left:-39,right:39,bottom:-39,top:39});
  key.shadow.camera.updateProjectionMatrix();key.shadow.mapSize.set(2048,2048);key.shadow.bias=-.00018;key.shadow.normalBias=.027;key.shadow.radius=2.4;
  const rim=new T.DirectionalLight(0xffebd6,1.27);rim.position.set(24,24,-60);
  scene.add(key,key.target,rim,new T.HemisphereLight(0xe1e9f5,0xab9a90,.84));
  // Lanterns attached to the gate: two sconces and one below the vault.
  for(const [x,y,z,p,d] of [[-2.8,10.62,11.64,4.35,4.4],[2.8,10.62,11.64,4.35,4.4],[0,11.75,9.16,6.2,5.6]]){
    const lamp=new T.PointLight(0xffb365,p,d,2); lamp.position.set(x,y,z);scene.add(lamp);
  }
  // The small amount of drifting spindrift is independent of the authored tide.
  const flakes=new T.BufferGeometry(),particles=Float32Array.from({length:1400*3},(_,i)=>i%3===1?rng()*56-5:rng()*115-55);
  flakes.setAttribute('position',new T.BufferAttribute(particles,3));
  const flakeMat=new T.PointsMaterial({size:.045,color:0xe3f2ff,opacity:.32,transparent:true,depthWrite:false});
  const dust=new T.Points(flakes,flakeMat);dust.frustumCulled=false;scene.add(dust);
  const controls=new OrbitControls(camera,canvas);
  controls.enableDamping=false;controls.rotateSpeed=.67;controls.zoomSpeed=.9;
  controls.minDistance=.7;controls.maxDistance=212;controls.maxPolarAngle=Math.PI*.98;
  let mode='orbit', quality=innerWidth<820?'medium':'high',active=0,frames=0,time=0,paused=matchMedia('(prefers-reduced-motion: reduce)').matches;
  const keys=new Set(), pointers=new Map(), vector=V(0,0,0), step=V(0,0,0), up=V(0,1,0);
  const modeBtn=by('#fsk-mode'), qualityBtn=by('#fsk-quality'),helpBtn=by('#fsk-help'),help=by('aside');
  const presetButtons=Array.from(hud.querySelectorAll('[data-preset]'));
  function mark(i){active=i;root.dataset.view=String(i);presetButtons.forEach((b,j)=>b.setAttribute('aria-pressed',String(i===j)));}
  function flagMode(next){
    mode=next;controls.enabled=mode==='orbit';root.dataset.mode=mode;
    modeBtn.textContent=controls.enabled?'环绕':'飞行';
    modeBtn.setAttribute('aria-pressed',String(!controls.enabled));pointers.clear();
    by('#fsk-tip').textContent=controls.enabled?'拖动环绕　·　滚轮缩放　·　WASD 移动　·　H 隐藏界面':'拖动转头　·　WASD 飞行　·　Q / E 升降　·　Shift 加速';
  }
  function toggleMode(){
    if(controls.enabled){camera.getWorldDirection(vector);controls.target.copy(camera.position).addScaledVector(vector,12);flagMode('flight');}
    else {flagMode('orbit');controls.update();}
    mark(-1);
  }
  function resize(){
    const w=Math.max(1,innerWidth), h=Math.max(1,innerHeight);
    renderer.setPixelRatio(quality==='high'?Math.min(1.4,devicePixelRatio):Math.min(.83,devicePixelRatio));
    renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();
    qualityBtn.textContent=quality==='high'?'高清':'标准';root.dataset.quality=quality;
  }
  function preset(i=0){
    if(!views[i])return; keys.clear();flagMode('orbit');
    const v=views[i]; camera.position.fromArray(v.pos);controls.target.fromArray(v.at);
    camera.fov=v.fov;camera.updateProjectionMatrix();
    const distanceBias=i===1||i===4?1:clamp(1.32/camera.aspect,1,2.7);
    camera.position.sub(controls.target).multiplyScalar(distanceBias).add(controls.target);
    scene.fog.density=.0049/distanceBias;
    controls.update();mark(i);return v.name;
  }
  function showHelp(open){help.hidden=!open;helpBtn.setAttribute('aria-expanded',String(open))}
  function fullscreen(){(document.fullscreenElement?document.exitFullscreen():root.requestFullscreen?.())?.catch(()=>{});}
  if(!document.fullscreenEnabled)by('#fsk-full').hidden=true;
  window.addEventListener('resize',()=>{resize();if(active>=0)preset(active)});resize();preset(0);
  controls.addEventListener('start',()=>mark(-1));
  hud.addEventListener('click',e=>e.target.closest('button')?.blur());
  modeBtn.onclick=toggleMode;qualityBtn.onclick=()=>{quality=quality==='high'?'medium':'high';resize()};
  helpBtn.onclick=()=>showHelp(help.hidden);by('#fsk-full').onclick=fullscreen;
  presetButtons.forEach((b,i)=>b.onclick=()=>{showHelp(false);preset(i);b.blur()});
  addEventListener('keydown',e=>{
    if(e.altKey||e.ctrlKey||e.metaKey)return;
    if(['KeyW','KeyA','KeyS','KeyD','KeyQ','KeyE','ShiftLeft','ShiftRight'].includes(e.code)){keys.add(e.code);if(!e.repeat&&!e.code.startsWith('Shift'))translate(.033);e.preventDefault();return;}
    if(e.repeat)return;
    if(/^Digit[1-5]$/.test(e.code))preset(Number(e.code.at(-1))-1);
    if(e.code==='KeyR')preset(0);if(e.code==='KeyH')hud.hidden=!hud.hidden;
    if(e.code==='KeyX')toggleMode();if(e.code==='KeyF')fullscreen();
    if(e.key==='?'||e.code==='Slash'){hud.hidden=false;showHelp(help.hidden);}
    if(e.code==='Escape')showHelp(false);
    if(e.code==='Space'&&e.target.tagName!=='BUTTON'){paused=!paused;e.preventDefault();}
  });
  addEventListener('keyup',e=>keys.delete(e.code));addEventListener('blur',()=>{keys.clear();pointers.clear()});
  function move(offset){
    const old=camera.position.clone();camera.position.add(offset).clamp(V(-110,-2.4,-110),V(110,104,110));
    controls.target.add(camera.position.clone().sub(old));mark(-1);
  }
  function advance(speed){move(camera.getWorldDirection(vector).multiplyScalar(speed))}
  function distance(){const [a,b]=pointers.values();return Math.hypot(a.x-b.x,a.y-b.y);}
  canvas.addEventListener('pointerdown',e=>{
    showHelp(false);if(mode!=='flight')return;canvas.setPointerCapture(e.pointerId);pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});
  });
  for(const evt of ['pointerup','pointercancel','lostpointercapture'])canvas.addEventListener(evt,e=>pointers.delete(e.pointerId));
  canvas.addEventListener('pointermove',e=>{
    if(mode!=='flight'||!pointers.has(e.pointerId))return;
    const p=pointers.get(e.pointerId),a=pointers.size===2?distance():0;
    const dx=e.clientX-p.x,dy=e.clientY-p.y;p.x=e.clientX;p.y=e.clientY;
    if(a){advance((distance()-a)*.065);return;}
    const rotation=new T.Euler().setFromQuaternion(camera.quaternion,'YXZ');
    rotation.y-=dx*.004;rotation.x=clamp(rotation.x-dy*.004,-1.49,1.49);rotation.z=0;
    camera.quaternion.setFromEuler(rotation);
    controls.target.copy(camera.position).addScaledVector(camera.getWorldDirection(vector),12);mark(-1);
  });
  canvas.addEventListener('wheel',e=>{if(mode==='flight'){e.preventDefault();advance(clamp(-e.deltaY*.02,-9,9))}},{passive:false});
  canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();fail(new Error('WebGL 上下文丢失，请重新载入。'))});
  function translate(dt){
    if(!keys.size)return;
    const key=k=>Number(keys.has('Key'+k)),f=key('W')-key('S'),s=key('D')-key('A'),dy=key('E')-key('Q');
    if(!(f||s||dy))return;
    camera.getWorldDirection(vector);step.crossVectors(vector,up).normalize().multiplyScalar(s).addScaledVector(vector,f).addScaledVector(up,dy);
    move(step.normalize().multiplyScalar(dt*(keys.has('ShiftLeft')||keys.has('ShiftRight')?23:7.5)));
  }
  const water=[],loader=new GLTFLoader();
  const raw=atob(modelURL.slice(modelURL.indexOf(',')+1)),buf=new Uint8Array(raw.length);
  for(let i=0;i<raw.length;i++)buf[i]=raw.charCodeAt(i);
  loader.parse(buf.buffer,'',gltf=>{
    const model=gltf.scene, clips=gltf.animations, mixer=new T.AnimationMixer(model);
    clips.forEach(c=>mixer.clipAction(c).play());scene.add(model);warmReveals(model);
    const applyRock=mineralVeil();
    model.traverse(n=>{
      if(!n.isMesh)return;const mats=Array.isArray(n.material)?n.material:[n.material];
      for(const m of mats)if(m.isMeshStandardMaterial&&/silver|argent|quicksilver|platinum|filigree|steel|roof.scale|scale.clad/i.test(m.name)){
        // Preserve authored normals, roughness, albedo and metalness. Raise only
        // the real sky reflections on the metal eaves, crest ribs and scale tiles.
        m.envMapIntensity=1.36;
      }
      const isWater=/GlacierWater/i.test(n.name)||mats.some(m=>/GlacierWater/i.test(m.name));
      n.castShadow=!isWater&&!/distant|background|horizon|far_peak/i.test(n.name);n.receiveShadow=true;
      for(const m of mats)if(m.isMeshStandardMaterial&&/iron.seams|glacial.cirques|Massif|Gneiss \||Glacial.*Rock/i.test(m.name))applyRock(m);
      if(isWater){
        for(const m of mats)if(m.isMeshStandardMaterial)tidalGlass(m);
        const map=n.morphTargetDictionary||{},ids=Array.from({length:8},(_,k)=>map['Tide_0'+k]);
        if(ids.every(x=>x!==undefined))water.push([n.morphTargetInfluences,ids]);
      }
    });
    renderer.shadowMap.needsUpdate=true;
    const clock=performance.now();let last=clock;
    const state=()=>({position:camera.position.toArray(),target:controls.target.toArray(),mode,preset:active,quality,frames,time,paused,
      triangles:renderer.info.render.triangles, calls:renderer.info.render.calls, tideMeshes:water.length, clips:clips.length});
    window.frostscale={scene,camera,renderer,controls,model,views,preset,state,
      setPaused(value){paused=!!value;},setTime(sec){time=Math.max(0,+sec||0);mixer.setTime(time);}};
    function frame(ms) {
      const dt=Math.max(0,Math.min((ms-last)/1000,.095));last=ms;
      translate(dt);if(mode==='orbit')controls.update();
      if(!paused){time+=dt;mixer.update(dt);}
      for(const [weights,ids] of water){
        const p=(time%12)*8/12,k=Math.floor(p),blend=p-k;
        weights.fill(0);weights[ids[k]]=1-blend;weights[ids[(k+1)%8]]=blend;
      }
      for(let i=0;i<particles.length;i+=3){
        if(!paused){particles[i]+=dt*.29;particles[i+1]-=dt*(.47+(i%17)*.036);
          if(particles[i+1]<-5)particles[i+1]+=56;if(particles[i]>60)particles[i]-=115;}
      }
      flakes.attributes.position.needsUpdate=!paused;
      renderer.render(scene,camera);frames++;
      if(frames===1){root.dataset.ready='true';loading.remove();dispatchEvent(new Event('frostscale-ready'));}
      requestAnimationFrame(frame);
    }
    frame(clock);
  },fail);
}
function boot(){try{start();}catch(err){fail(err);}}
requestAnimationFrame(boot);



