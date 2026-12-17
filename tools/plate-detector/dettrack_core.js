// dets[i] = [[x,y,w,h,score],...] normalized boxes for frame i (fps frames/s).
function bpDetTrack(dets,w,h,fps){
  const MINS=0.3, n=dets.length;
  // plate size = the box height most frames agree on (vertical extent stays a full diameter when the plate is seen at an angle)
  const hs=[]; dets.forEach(f=>{ const b=f.filter(d=>d[4]>=MINS).sort((a,b)=>b[4]-a[4])[0]; if(b && b[1]>0.005 && b[1]+b[3]<0.995) hs.push(b[3]*h); });
  if(hs.length<6) return {error:'too-short'};
  hs.sort((a,b)=>a-b); const S=hs[Math.floor(hs.length/2)];
  const seedAgree=hs.filter(v=>Math.abs(v-S)<=0.12*S).length/hs.length;
  const pos=new Array(n).fill(null); let prev=null, prevI=-99, locked=0;
  for(let i=0;i<n;i++){
    const c=dets[i].filter(d=>d[4]>=MINS).map(d=>{
      let x0=d[0]*w,y0=d[1]*h,x1=(d[0]+d[2])*w,y1=(d[1]+d[3])*h; const bw=x1-x0,bh=y1-y0;
      // a plate cut off by the frame edge: rebuild its centre from the edge it still shows
      let cx=(x0+x1)/2, cy=(y0+y1)/2;
      if(y1>=h-2&&bh<0.95*S) cy=y0+S/2; else if(y0<=1&&bh<0.95*S) cy=y1-S/2;
      if(x1>=w-2&&bw<0.95*S) cx=x0+S/2; else if(x0<=1&&bw<0.95*S) cx=x1-S/2;
      const sz=Math.max(bh,bw); return {cx,cy,sz,s:d[4]};
    }).filter(d=>Math.abs(d.sz-S)<=0.22*S);
    if(!c.length) continue;
    let best;
    // near and far plates are both in view on angled clips: stay on the one we're following
    // (closest to the last position, and the same size)
    if(prev && i-prevI<=fps*0.5){ best=c.map(d=>({d,dist:Math.hypot(d.cx-prev.cx,d.cy-prev.cy),cost:Math.hypot(d.cx-prev.cx,d.cy-prev.cy)/S+2.5*Math.abs(d.sz-prev.sz)/S})).sort((a,b)=>a.cost-b.cost)[0];
      if(best.dist>S*(0.6+0.5*(i-prevI))) continue; best=best.d; }
    else best=c.sort((a,b)=>b.s-a.s)[0];
    pos[i]={t:i/fps,x:best.cx/w,y:best.cy/h}; prev=best; prevI=i; locked++;
  }
  const pts=pos.filter(Boolean); if(pts.length<6) return {error:'too-short'};
  const seedR=S/2/w, mpp=PLATE_M/S;
  const ys=pts.map(p=>p.y*h), xs=pts.map(p=>p.x*w);
  const travel=(Math.max(...ys)-Math.min(...ys))*mpp, drift=(Math.max(...xs)-Math.min(...xs))*mpp;
  return { points:bpSmoothPath5(pts), lockRate:locked/n, w, h, seedR, fps, seedAgree, rejectedR:null,
           travel:+travel.toFixed(2), drift:+drift.toFixed(2), plausible: travel>=0.35&&travel<=2.6&&drift<=0.9 };
}
// The detector's box is a little loose (~10-20% bigger than the plate), fine for finding the plate
// but not for the 45 cm scale. Read the true rim size off the pixels: fit the circle at the detected
// centre on a dozen tracked frames and take the median radius. grab(t) -> gray frame or null.
async function bpDetScale(res,grab){
  const w=res.w, S=res.seedR*2*w; const cand=res.points.filter((p,i)=>i%3===0 && p.x*w>S/2 && p.x*w<w-S/2 && p.y*res.h>S/2 && p.y*res.h<res.h-S/2);
  const K=Math.min(12,cand.length), rs=[];
  for(let k=0;k<K;k++){ const p=cand[Math.floor((k+0.5)*cand.length/K)];
    const fr=await grab(p.t); if(!fr||fr.error) continue;
    let c=bpRefineCircle(fr,p.x*w,p.y*res.h,S/2*0.86,Math.round(S*0.15)+4);
    if(c && c.score>=BP_CIRC_MIN){ c=bpRimUp(fr,c); if(c.r>=S/2*0.65 && c.r<=S/2*1.08) rs.push(c.r); } }
  if(rs.length>=3){ rs.sort((a,b)=>a-b); res.seedR=rs[Math.floor(rs.length/2)]/w; res.scaleFrom='rim'; }
  else { res.seedR=res.seedR/1.14; res.scaleFrom='box'; }   // no clean rim: typical box-to-rim ratio
  const mpp=PLATE_M/(2*res.seedR*w), ys=res.points.map(p=>p.y*res.h), xs=res.points.map(p=>p.x*w);
  res.travel=+((Math.max(...ys)-Math.min(...ys))*mpp).toFixed(2); res.drift=+((Math.max(...xs)-Math.min(...xs))*mpp).toFixed(2);
  res.plausible=res.travel>=0.35&&res.travel<=2.6&&res.drift<=0.9;
  return res;
}
