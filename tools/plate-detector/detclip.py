# Run the plate detector over a clip at 30 fps; write per-frame best box (normalized) as JSON.
import sys,json,subprocess,numpy as np,os
os.environ['TF_CPP_MIN_LOG_LEVEL']='3'
import mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
model,clip,out=sys.argv[1:4]
pr=json.loads(subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height:stream_side_data=rotation:format=duration','-of','json',clip],capture_output=True,text=True).stdout)
W0,H0=pr['streams'][0]['width'],pr['streams'][0]['height']; rot=((pr['streams'][0].get('side_data_list') or [{}])[0]).get('rotation',0)
if abs(rot)==90: W0,H0=H0,W0
sc=min(1,480/W0); w,h=round(W0*sc),round(H0*sc); w-=w%2; h-=h%2
raw=subprocess.run(['ffmpeg','-v','error','-i',clip,'-vf',f'fps=30,scale={w}:{h}','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
n=len(raw)//(w*h*3); fr=np.frombuffer(raw,np.uint8)[:n*w*h*3].reshape(n,h,w,3)
det=vision.ObjectDetector.create_from_options(vision.ObjectDetectorOptions(base_options=BaseOptions(model_asset_path=model),max_results=3,score_threshold=0.2))
res=[]
for i in range(n):
    r=det.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=np.ascontiguousarray(fr[i])))
    res.append([[d.bounding_box.origin_x/w,d.bounding_box.origin_y/h,d.bounding_box.width/w,d.bounding_box.height/h,round(d.categories[0].score,3)] for d in r.detections])
json.dump({'w':w,'h':h,'fps':30,'dur':n/30,'dets':res},open(out,'w'))
print(clip,n,sum(1 for r in res if r))
