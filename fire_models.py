# fire_models.py
import torch
import torchvision.transforms as transforms
from PIL import Image
import cv2
import pathlib
import sys
import numpy as np
from PySide6.QtCore import Signal, QObject

# Fix for torch hub + pathlib on Windows
if sys.platform == "win32":
    pathlib.PosixPath = pathlib.WindowsPath

class ModelManager(QObject):
    threshold_changed = Signal(float)
    
    def __init__(self):
        super().__init__()
        self._threshold = 0.25
    
    @property
    def threshold(self):
        return self._threshold
    
    @threshold.setter
    def threshold(self, value):
        self._threshold = float(value)
        detection_model.conf = self._threshold
        self.threshold_changed.emit(self._threshold)

# Initialize the model manager
model_manager = ModelManager()

# Set device to GPU if available, else CPU
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"Using device: {device}")

# Load YOLOv5 detection model from local source, then move to device
# Update the model loading line to point to the correct path
detection_model = torch.hub.load('ultralytics/yolov5', 'custom', path='yolov5/best.pt', force_reload=True)  # Update with your model path
detection_model = detection_model.to(device)
detection_model.conf = model_manager.threshold  # Use model manager's threshold

# Load classification model, map it to device
classification_model = torch.load("efficientnetb0_finetuned.pth", map_location=device)
classification_model = classification_model.to(device)
classification_model.eval()

# Class mapping
class_map = {
    0: "combustible cooking K",
    1: "electricals C",
    2: "flammables B",
    3: "ordinary combustibles A",
}

# Define preprocessing transform
transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
])

def detect_fire(image_path_or_frame):
    if isinstance(image_path_or_frame, str):
        img = cv2.imread(image_path_or_frame)
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    else:
        img = image_path_or_frame.copy()
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    
    results = detection_model(img_rgb)
    fire_detected = False
    cropped_img = None
    image_with_boxes = img.copy()
    
    detections = results.pandas().xyxy[0]
    
    for _, det in detections.iterrows():
        if det['confidence'] > model_manager.threshold:  # Use the current threshold
            # Draw bounding box
            x1, y1, x2, y2 = int(det['xmin']), int(det['ymin']), int(det['xmax']), int(det['ymax'])
            label = f"{det['name']} {det['confidence']:.2f}"
            
            # Choose color based on detection
            if det['name'] == 'fire':
                color = (0, 0, 255)  # Red for fire
                fire_detected = True
                # Crop the detected fire region
                cropped_img = img[y1:y2, x1:x2]
            elif det['name'] == 'smoke':
                color = (255, 0, 0)  # Blue for smoke
            else:
                color = (0, 255, 0)  # Green for others
            
            cv2.rectangle(image_with_boxes, (x1, y1), (x2, y2), color, 2)
            cv2.putText(image_with_boxes, label, (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
    
    return cropped_img, image_with_boxes, fire_detected

def classify_fire(image):
    try:
        # Convert and preprocess image
        pil_img = Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
        input_tensor = transform(pil_img).unsqueeze(0).to(device)
        
        with torch.no_grad():
            output = classification_model(input_tensor)
        
        predicted_class = torch.argmax(output, dim=1).item()
        return class_map.get(predicted_class, "Unknown")
    except Exception as e:
        print(f"Classification error: {e}")
        return "Unknown"