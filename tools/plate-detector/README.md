# Plate detector (bar-path stage 2)

`models/plate.tflite` finds the barbell plate in a frame. The app runs it in the browser with
MediaPipe Tasks (`@mediapipe/tasks-vision`, Apache-2.0). The circle finder stays as the fallback.

- Model: MediaPipe Model Maker object detector, MOBILENET_MULTI_AVG, 1 class (`plate`), float16.
- v1 (Dec 2026): 2,100 train / 360 val frames from 82 clips, labelled automatically from circle-tracker
  tracks that passed every check. Clips from the 27-clip benchmark sessions were held out.
  Val AP50 0.987. Benchmark: 23 of 27 clips give usable numbers (was 15).
- The box runs ~10-20% larger than the plate, so the 45 cm scale is read off the rim with the circle
  fitter at the detected centre (`bpDetScale`), not off the box.

Retraining: `build_ds.py` (frames + COCO labels from tracks) -> `train.py out_dir epochs` -> `q16.py`
(float16 export) -> copy to `models/plate.tflite`. Coach taps/confirmations are saved in
`video_tracks.metrics._labels` ({t,x,y,r,how}) and are the next training labels.
`detclip.py` + `dettrack2.js` reproduce the app's detector tracking offline for benchmarking.
Python 3.10 env: mediapipe-model-maker 0.2.1.4, mediapipe 0.10.21, numpy<2.
