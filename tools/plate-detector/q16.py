import os; os.environ['TF_CPP_MIN_LOG_LEVEL']='3'
from mediapipe_model_maker import object_detector, quantization
from mediapipe_model_maker.python.vision.object_detector import object_detector as odm
import inspect; print([m for m in dir(odm.ObjectDetector) if 'ckpt' in m or 'restore' in m])
D='/home/user/ml/data'
va=object_detector.Dataset.from_coco_folder(f'{D}/val',cache_dir='/home/user/ml/cache/m1_va')
hp=object_detector.HParams(export_dir='/home/user/ml/m1',epochs=1,batch_size=8)
opts=object_detector.ObjectDetectorOptions(supported_model=object_detector.SupportedModels.MOBILENET_MULTI_AVG,hparams=hp)
from mediapipe_model_maker.python.vision.object_detector import model_options as mo
spec=odm.ms.SupportedModels.get(opts.supported_model)
m=odm.ObjectDetector(model_spec=spec,label_names=va.label_names,hparams=hp,model_options=mo.ObjectDetectorModelOptions())
m._create_model(); m.restore_float_ckpt()
print('VAL',m.evaluate(va,batch_size=4)[1]['AP50'])
m.export_model('plate_f16.tflite',quantization_config=quantization.QuantizationConfig.for_float16()); print('ok')
