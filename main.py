import sys
import cv2
from PySide6.QtWidgets import (
    QApplication, QWidget, QPushButton, QVBoxLayout, QHBoxLayout, QLabel,
    QFileDialog, QStackedWidget, QSlider, QFrame, QSizePolicy
)
from PySide6.QtGui import QPixmap, QImage
from PySide6.QtCore import Qt, QTimer, QSize
from fire_models import detect_fire, classify_fire, model_manager

class BackgroundWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.background = QLabel(self)
        self.background.setScaledContents(True)
        self.background.setAlignment(Qt.AlignCenter)
        self.background.lower()  # Ensure it stays behind other widgets
        
    def setBackgroundImage(self, image_path):
        pixmap = QPixmap(image_path)
        self.background.setPixmap(pixmap)
        
    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.background.setGeometry(0, 0, self.width(), self.height())

class WelcomeScreen(BackgroundWidget):
    def __init__(self, stacked_widget):
        super().__init__()
        self.stacked_widget = stacked_widget
        self.setBackgroundImage("white-png-base_23-2151645368.png")
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)  # Remove margins
        
        # Main container with semi-transparent background
        container = QFrame()
        container.setStyleSheet("background-color: rgba(0, 0, 0, 0);")
        container_layout = QVBoxLayout(container)
        
        welcome_label = QLabel("""
         <div style='text-align:center;'>
        <span style='font-size:54px; font-weight:900;'>Find</span><br>
        <span style='font-size:20px; font-weight:300;padding-left:6px;'>&nbsp;Fire  &  Smoke</span>
            </div>
        """)


        welcome_label.setAlignment(Qt.AlignCenter)
        welcome_label.setStyleSheet("""
            margin: 120px;
            color: black;
            padding: 20px;
            border-radius: 10px;
        """)

        btn_layout = QHBoxLayout()
        real_time_btn = QPushButton("Live")
        image_btn = QPushButton("Upload")

        # Red style for LIVE button
        live_btn_style = """
            QPushButton {
                background-color: rgba(200, 0, 0, 230);
                color: white;
                font-weight: normal;
                padding: 14px 18px;
                border: none;
                border-radius: 8px;
                font-size: 16px;
                min-width: 80px;
                margin: 40px;
            }
            QPushButton:hover {
                background-color: rgba(220, 20, 20, 240);
            }
            QPushButton:pressed {
                background-color: rgba(160, 0, 0, 240);
            }
        """

        # Grey style for IMAGE button
        image_btn_style =  """
            QPushButton {
                background-color: rgba(80, 80, 80, 220);
                color: black;
                font-weight: normal;
                padding: 14px 18px;
                border: none;
                border-radius: 8px;
                font-size: 16px;
                min-width: 80px;
                margin: 40px;
            }
            QPushButton:hover {
                background-color: rgba(100, 100, 100, 230);
            }
            QPushButton:pressed {
                background-color: rgba(60, 60, 60, 230);
            }
        """

        real_time_btn.setStyleSheet(live_btn_style)
        image_btn.setStyleSheet(image_btn_style)


        real_time_btn.clicked.connect(lambda: self.stacked_widget.setCurrentIndex(1))
        image_btn.clicked.connect(self.upload_and_switch)

        btn_layout.addWidget(real_time_btn)
        btn_layout.addWidget(image_btn)

        container_layout.addStretch(1)
        container_layout.addWidget(welcome_label, alignment=Qt.AlignCenter)
        container_layout.addSpacing(30)
        container_layout.addLayout(btn_layout)
        container_layout.addStretch(1)
        
        layout.addWidget(container)

    def upload_and_switch(self):
        file_name, _ = QFileDialog.getOpenFileName(self, "Open Image", "", "Images (*.png *.jpg *.jpeg *.bmp)")
        if file_name:
            image_test_screen = self.stacked_widget.widget(2)
            image_test_screen.image_path = file_name
            pixmap = QPixmap(file_name)
            image_test_screen.image_label.setPixmap(pixmap.scaled(
                image_test_screen.image_label.width(), 
                image_test_screen.image_label.height(),
                Qt.KeepAspectRatio, 
                Qt.SmoothTransformation
            ))
            self.stacked_widget.setCurrentIndex(2)

class RealTimeTestScreen(BackgroundWidget):
    def __init__(self, stacked_widget):
        super().__init__()
        self.stacked_widget = stacked_widget
        self.cap = None
        self.timer = QTimer()
        self.setBackgroundImage("white-png-base_23-2151645368.png")
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Main container
        container = QFrame()
        container.setStyleSheet("background-color: rgba(0, 0, 0, 0);")
        container_layout = QVBoxLayout(container)
        
        threshold_layout = QHBoxLayout()
        threshold_label = QLabel("Confidence Threshold:")
        threshold_label.setStyleSheet("""
            color: black;
            font-weight: bold;
            padding: 5px;
            border-radius: 5px;
        """)
        
        self.threshold_slider = QSlider(Qt.Horizontal)
        self.threshold_slider.setRange(1, 100)
        self.threshold_slider.setValue(25)
        self.threshold_slider.setTickInterval(10)
        self.threshold_slider.setTickPosition(QSlider.TicksBelow)
        self.threshold_slider.valueChanged.connect(self.update_threshold)
        self.threshold_slider.setStyleSheet("""
            QSlider::groove:horizontal {
                background: red;
                height: 8px;
                border-radius: 4px;
            }
            QSlider::handle:horizontal {
                background: black;
                width: 18px;
                margin: -5px 0;
                border-radius: 9px;
            }
        """)
        
        self.threshold_value_label = QLabel("0.25")
        self.threshold_value_label.setStyleSheet("""
            min-width: 40px;
            color: black;
            font-weight: bold;
            padding: 5px;
            border-radius: 5px;
        """)
        
        threshold_layout.addWidget(threshold_label)
        threshold_layout.addWidget(self.threshold_slider)
        threshold_layout.addWidget(self.threshold_value_label)
        
        self.video_label = QLabel("Camera feed")
        self.video_label.setAlignment(Qt.AlignCenter)
        self.video_label.setStyleSheet("""
            border: 2px solid rgba(255, 255, 255, 125);
            padding: 10px;
        """)

        self.result_label = QLabel("")
        self.result_label.setAlignment(Qt.AlignCenter)
        self.result_label.setStyleSheet("""
            color: black;
            font-weight: bold;
            font-size: 16px;
            padding: 10px;
            border-radius: 5px;
        """)

        quit_btn = QPushButton("Quit Camera")
        quit_btn.setStyleSheet("""
            QPushButton {
                background-color: rgba(200, 0, 0, 230);
                color: white;
                font-weight: normal;
                padding: 14px 18px;
                border: none;
                border-radius: 8px;
                font-size: 16px;
                min-width: 80px;
                margin: 40px;
            }
            QPushButton:hover {
                background-color: rgba(220, 20, 20, 240);
            }
            QPushButton:pressed {
                background-color: rgba(160, 0, 0, 240);
            }
        """)
        quit_btn.clicked.connect(self.stop_camera)

        container_layout.addLayout(threshold_layout)
        container_layout.addSpacing(20)
        container_layout.addWidget(self.video_label)
        container_layout.addSpacing(20)
        container_layout.addWidget(self.result_label)
        container_layout.addSpacing(20)
        container_layout.addWidget(quit_btn, alignment=Qt.AlignCenter)
        container_layout.addStretch(1)
        
        layout.addWidget(container)

    def update_threshold(self, value):
        threshold = value / 100.0
        model_manager.threshold = threshold
        self.threshold_value_label.setText(f"{threshold:.2f}")

    def start_camera(self):
        self.cap = cv2.VideoCapture(0)
        self.timer.timeout.connect(self.update_frame)
        self.timer.start(30)

    def stop_camera(self):
        self.timer.stop()
        if self.cap:
            self.cap.release()
        self.video_label.clear()
        self.result_label.clear()
        self.stacked_widget.setCurrentIndex(0)

    def update_frame(self):
        ret, frame = self.cap.read()
        if ret:
            cropped_img, image_with_boxes, fire_detected = detect_fire(frame)

            if fire_detected and cropped_img is not None:
                fire_type = classify_fire(cropped_img)
                self.result_label.setText(f"There is fire of {fire_type}")
            else:
                self.result_label.setText("No fire detected.")

            rgb_image = cv2.cvtColor(image_with_boxes, cv2.COLOR_BGR2RGB)
            h, w, ch = rgb_image.shape
            bytes_per_line = ch * w
            qt_img = QImage(rgb_image.data, w, h, bytes_per_line, QImage.Format_RGB888)
            self.video_label.setPixmap(QPixmap.fromImage(qt_img).scaled(500, 400, Qt.KeepAspectRatio))

class ImageTestScreen(BackgroundWidget):
    def __init__(self, stacked_widget):
        super().__init__()
        self.stacked_widget = stacked_widget
        self.image_path = None
        self.setBackgroundImage("white-png-base_23-2151645368.png")
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Main container
        container = QFrame()
        container.setStyleSheet("background-color: rgba(0, 0, 0, 0);")
        container_layout = QVBoxLayout(container)
        
        threshold_layout = QHBoxLayout()
        threshold_label = QLabel("Confidence Threshold:")
        threshold_label.setStyleSheet("""
            color: black;
            font-weight: bold;
            padding: 5px;
            border-radius: 5px;
        """)
        
        self.threshold_slider = QSlider(Qt.Horizontal)
        self.threshold_slider.setRange(1, 100)
        self.threshold_slider.setValue(25)
        self.threshold_slider.setTickInterval(10)
        self.threshold_slider.setTickPosition(QSlider.TicksBelow)
        self.threshold_slider.valueChanged.connect(self.update_threshold)
        self.threshold_slider.setStyleSheet("""
            QSlider::groove:horizontal {
                background: red;
                height: 8px;
                border-radius: 4px;
            }
            QSlider::handle:horizontal {
                background: black;
                width: 18px;
                margin: -5px 0;
                border-radius: 9px;
            }
        """)
        
        self.threshold_value_label = QLabel("0.25")
        self.threshold_value_label.setStyleSheet("""
            min-width: 40px;
            color: black;
            font-weight: bold;
            padding: 5px;
            border-radius: 5px;
        """)
        
        threshold_layout.addWidget(threshold_label)
        threshold_layout.addWidget(self.threshold_slider)
        threshold_layout.addWidget(self.threshold_value_label)
        
        self.image_label = QLabel("No image selected")
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setStyleSheet("""
            border: 2px solid rgba(255, 255, 255, 125);                          
            padding: 10px;
            
        """)

        self.result_label = QLabel("")
        self.result_label.setAlignment(Qt.AlignCenter)
        self.result_label.setStyleSheet("""
            color: black;
            font-weight: bold;
            font-size: 16px;
            padding: 5px;
            border-radius: 5px;
        """)

        btn_layout = QHBoxLayout()
        back_btn = QPushButton("Back")
        test_btn = QPushButton("Test")


        button_style =  """
            QPushButton {
                background-color: rgba(200, 0, 0, 230);
                color: white;
                font-weight: normal;
                padding: 14px 18px;
                border: none;
                border-radius: 8px;
                font-size: 16px;
                min-width: 80px;
                margin: 40px;
            }
            QPushButton:hover {
                background-color: rgba(220, 20, 20, 240);
            }
            QPushButton:pressed {
                background-color: rgba(160, 0, 0, 240);
            }
        """
        back_btn.setStyleSheet(button_style)
        test_btn.setStyleSheet(button_style)
        back_btn.clicked.connect(lambda: self.stacked_widget.setCurrentIndex(0))  # Fixed: Goes back to welcome screen
        test_btn.clicked.connect(self.test_image)  # Fixed: Tests the image

        btn_layout.addWidget(back_btn)
        btn_layout.addWidget(test_btn)

        container_layout.addLayout(threshold_layout)
        container_layout.addSpacing(20)
        container_layout.addWidget(self.image_label)
        container_layout.addSpacing(20)
        container_layout.addWidget(self.result_label)
        container_layout.addSpacing(20)
        container_layout.addLayout(btn_layout)
        container_layout.addStretch(1)
        
        layout.addWidget(container)

    def update_threshold(self, value):
        threshold = value / 100.0
        model_manager.threshold = threshold
        self.threshold_value_label.setText(f"{threshold:.2f}")

    def test_image(self):
        if self.image_path:
            cropped_img, image_with_boxes, fire_detected = detect_fire(self.image_path)
            if fire_detected and cropped_img is not None:
                fire_type = classify_fire(cropped_img)
                self.result_label.setText(f"There is fire of {fire_type}")

                image_rgb = cv2.cvtColor(image_with_boxes, cv2.COLOR_BGR2RGB)
                h, w, ch = image_rgb.shape
                bytes_per_line = ch * w
                qt_img = QImage(image_rgb.data, w, h, bytes_per_line, QImage.Format_RGB888)
                self.image_label.setPixmap(QPixmap.fromImage(qt_img).scaled(
                    self.image_label.width(),
                    self.image_label.height(),
                    Qt.KeepAspectRatio,
                    Qt.SmoothTransformation
                ))
            else:
                self.result_label.setText("No fire detected.")

class FireSmokeApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Fire & Smoke Detection App")
        self.resize(800, 600)
        self.init_ui()

    def init_ui(self):
        self.stacked_widget = QStackedWidget()

        self.welcome_screen = WelcomeScreen(self.stacked_widget)
        self.realtime_screen = RealTimeTestScreen(self.stacked_widget)
        self.image_test_screen = ImageTestScreen(self.stacked_widget)

        self.stacked_widget.addWidget(self.welcome_screen)
        self.stacked_widget.addWidget(self.realtime_screen)
        self.stacked_widget.addWidget(self.image_test_screen)

        self.stacked_widget.currentChanged.connect(self.on_screen_change)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(self.stacked_widget)

    def on_screen_change(self, index):
        if index == 1:
            self.realtime_screen.start_camera()
        elif index == 2:
            # Reset the image test screen when switching to it
            if not self.image_test_screen.image_path:
                self.image_test_screen.image_label.clear()
                self.image_test_screen.result_label.clear()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = FireSmokeApp()
    window.show()
    sys.exit(app.exec())