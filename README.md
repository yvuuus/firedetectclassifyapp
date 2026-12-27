# Fire Detect & Classify

A desktop app that finds fire and smoke in an image or live camera feed, then predicts which class of fire it is.

## How it works

1. A custom **YOLOv5** model finds fire and smoke and draws boxes around them.
2. The detected fire is cropped out of the image.
3. A fine-tuned **EfficientNet-B0** model predicts the fire class from the crop.

| Class | Type of fire |
| --- | --- |
| A | Ordinary combustibles |
| B | Flammables |
| C | Electrical |
| K | Cooking |

## Features

- **Live**: detection on the webcam feed
- **Upload**: detection on a PNG, JPG or BMP image
- Slider to change the confidence threshold (default 0.25)
- Uses the GPU when one is available, otherwise the CPU

## Run it

You need Python 3, and an internet connection because YOLOv5 is downloaded from PyTorch Hub at each start.

```bash
git clone https://github.com/yvuuus/firedetectclassifyapp.git
cd firedetectclassifyapp
pip install "torch<2.6" torchvision opencv-python pillow pandas numpy PySide6
pip install -r https://raw.githubusercontent.com/ultralytics/yolov5/master/requirements.txt
python main.py
```

> **Missing file:** the detection weights are not in this repository. Put your trained YOLOv5 weights at `yolov5/best.pt` before starting, or the app will not open.

PyTorch must be older than 2.6 because the classifier is saved as a full model, which newer versions refuse to load by default.

## Files

| File | Content |
| --- | --- |
| `main.py` | PySide6 interface: welcome, live and upload screens |
| `fire_models.py` | Model loading, detection and classification |
| `efficientnetb0_finetuned.pth` | Classifier used by the app |
| `squeezenet_finetuned2.pth` | Fine-tuned SqueezeNet, not used by the app |
| `gpt.py` | Separate text generation test, not part of the app |

## Limits

This is a student project. Do not use it as a real fire alarm or safety system.
