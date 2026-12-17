// det boxes + the clip's gray frames -> app's bpDetTrack + bpDetScale + bpPreMetrics (same code as the app)
const fs=require('fs'), {execFileSync}=require('child_process');
const [detf,clip,out]=process.argv.slice(2); const D=JSON.parse(fs.readFileSync(detf)); const w=D.w,h=D.h;
const raw=execFileSync('ffmpeg',['-v','error','-i',clip,'-vf',`fps=30,scale=${w}:${h}`,'-f','rawvideo','-pix_fmt','gray','-'],{maxBuffer:2**31-1});
const nF=Math.floor(raw.length/(w*h));
global.window={}; global.esc=x=>x; global.bpPreState={}; var annS=null; const PLATE_M=0.45;
eval(fs.readFileSync(__dirname+'/app_full.js','utf8')+`
${fs.readFileSync(__dirname+'/dettrack_core.js','utf8')}
(async()=>{ let res=bpDetTrack(D.dets,w,h,D.fps);
 if(!res.error) res=await bpDetScale(res,t=>{ const i=Math.min(nF-1,Math.round(t*30)); return {gray:Float32Array.from(raw.subarray(i*w*h,(i+1)*w*h)),w,h}; });
 let mm=null; if(!res.error) mm=bpPreMetrics(res); res.dur=D.dur; res.W=w; res.H=h; res.metrics=mm&&mm.metrics;
 fs.writeFileSync(out,JSON.stringify(res)); const m=res.metrics||{};
 console.log(JSON.stringify({err:res.error,lock:res.lockRate&&+res.lockRate.toFixed(2),sc:res.scaleFrom,pv:m.peak_vel&&+m.peak_vel.toFixed(2),ph:m.peak_h_m&&+m.peak_h_m.toFixed(2),eye:m._needsEye,why:m._why,sum:m.repSummary})); })();`);
