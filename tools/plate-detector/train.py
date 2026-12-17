import sys,os
os.environ['TF_CPP_MIN_LOG_LEVEL']='2'
from mediapipe_model_maker import object_detector
D='/home/user/ml/data'; OUT=sys.argv[1]; EP=int(sys.argv[2]); ARCH=sys.argv[3] if len(sys.argv)>3 else 'MOBILENET_MULTI_AVG'
tr=object_detector.Dataset.from_coco_folder(f'{D}/train',cache_dir=f'/home/user/ml/cache/{os.path.basename(OUT)}_tr')
va=object_detector.Dataset.from_coco_folder(f'{D}/val',cache_dir=f'/home/user/ml/cache/{os.path.basename(OUT)}_va')
print('train',tr.size,'val',va.size)
spec=getattr(object_detector.SupportedModels,ARCH)
hp=object_detector.HParams(export_dir=OUT,epochs=EP,batch_size=8,learning_rate=0.3)
m=object_detector.ObjectDetector.create(train_data=tr,validation_data=va,options=object_detector.ObjectDetectorOptions(supported_model=spec,hparams=hp))
loss,coco=m.evaluate(va,batch_size=4); print('VAL',loss,{k:round(float(v),3) for k,v in coco.items() if k in('AP','AP50','AP75','ARmax1')})
m.export_model('plate.tflite'); print('exported')
