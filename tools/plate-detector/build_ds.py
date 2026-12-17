# Build a COCO detection dataset ("plate") from auto-tracks that passed every check.
import json,glob,os,subprocess,random,sys
random.seed(1)
bench={m['path'] for m in json.load(open('/home/user/vid/manifest.json'))}
sess=lambda p:p.split('/')[2][:36]; bsess={sess(p) for p in bench}
man=json.load(open('/home/user/ds/manifest.json'))
OUT='/home/user/ml/data'; PER=int(sys.argv[1]) if len(sys.argv)>1 else 30
for split in ('train','val'): os.makedirs(f'{OUT}/{split}/images',exist_ok=True)
coco={s:{'images':[],'annotations':[],'categories':[{'id':0,'name':'background'},{'id':1,'name':'plate'}]} for s in ('train','val')}
used=skipped=0; aid=1
ids=[m for m in man if m['ok'] and sess(m['path']) not in bsess]
random.shuffle(ids)
for k,m in enumerate(ids):
    f=f"/home/user/ds/tr/{m['id']}.json"
    if not os.path.exists(f): continue
    r=json.load(open(f)); met=r.get('metrics') or {}
    if r.get('error') or met.get('_needsEye') or not r.get('points'): skipped+=1; continue
    pv,ph=met.get('peak_vel') or 0,met.get('peak_h_m') or 0
    if not(0.4<pv<3.3 and 0.25<ph<1.95): skipped+=1; continue
    split='val' if k%8==0 else 'train'
    pts=[p for p in r['points'] if p]; random.shuffle(pts); pts=sorted(pts[:PER],key=lambda p:p['t'])
    W,H=r['W'],r['H']; R=r['seedR']*W
    for p in pts:
        name=f"{m['id']}_{int(p['t']*1000):06d}.jpg"; dst=f'{OUT}/{split}/images/{name}'
        if not os.path.exists(dst):
            subprocess.run(['ffmpeg','-v','error','-ss',f"{p['t']:.3f}",'-i','/home/user/ds/'+m['file'],'-frames:v','1','-vf',f'scale={W}:{H}','-q:v','3',dst])
        if not os.path.exists(dst): continue
        cx,cy=p['x']*W,p['y']*H; x0,y0=max(0,cx-R),max(0,cy-R); x1,y1=min(W,cx+R),min(H,cy+R)
        iid=len(coco[split]['images'])+1
        coco[split]['images'].append({'id':iid,'file_name':name,'width':W,'height':H})
        coco[split]['annotations'].append({'id':aid,'image_id':iid,'category_id':1,'bbox':[x0,y0,x1-x0,y1-y0],'area':(x1-x0)*(y1-y0),'iscrowd':0}); aid+=1
    used+=1
for s in coco: json.dump(coco[s],open(f'{OUT}/{s}/labels.json','w'))
print('clips used',used,'skipped',skipped,'train imgs',len(coco['train']['images']),'val imgs',len(coco['val']['images']))
