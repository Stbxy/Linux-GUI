#!/usr/bin/env python3
"""Lesson 06: Qt ROS 2 GUI with pause, snapshot and fullscreen."""

from __future__ import annotations

import sys
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

import cv2
import numpy as np
import rclpy
from cv_bridge import CvBridge
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QCloseEvent, QImage, QKeyEvent, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class ImageSubscriber(Node):
    def __init__(self) -> None:
        super().__init__("qt_image_viewer")
        self.bridge = CvBridge()
        self.lock = threading.Lock()
        self.latest_frame: Optional[np.ndarray] = None
        self.frame_count = 0

        self.subscription = self.create_subscription(
            Image,
            "/image_raw",
            self.on_image,
            qos_profile_sensor_data,
        )
        self.get_logger().info("subscribed to /image_raw")

    def on_image(self, msg: Image) -> None:
        try:
            frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding="bgr8")
        except Exception as exc:  # noqa: BLE001
            self.get_logger().error(f"cv_bridge failed: {exc}")
            return

        with self.lock:
            self.latest_frame = frame
            self.frame_count += 1

    def get_frame(self) -> Optional[np.ndarray]:
        with self.lock:
            if self.latest_frame is None:
                return None
            return self.latest_frame.copy()


class MainWindow(QMainWindow):
    def __init__(self, node: ImageSubscriber) -> None:
        super().__init__()
        self.node = node
        self.setWindowTitle("Robot Vision GUI - ROS 2 /image_raw")
        self.resize(1000, 720)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        self.paused = False
        self.last_frame_bgr: Optional[np.ndarray] = None
        self.capture_dir = Path(__file__).resolve().parents[2] / "captures"

        central = QWidget(self)
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        self.image_label = QLabel("waiting for /image_raw ...")
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setMinimumSize(640, 360)
        self.image_label.setStyleSheet("background:#101418; color:#d8dee9;")
        layout.addWidget(self.image_label, 1)

        controls = QHBoxLayout()
        self.pause_button = QPushButton("暂停")
        self.pause_button.clicked.connect(self.toggle_pause)
        controls.addWidget(self.pause_button)

        self.capture_button = QPushButton("截图")
        self.capture_button.clicked.connect(self.save_snapshot)
        controls.addWidget(self.capture_button)

        self.fullscreen_button = QPushButton("全屏")
        self.fullscreen_button.clicked.connect(self.toggle_fullscreen)
        controls.addWidget(self.fullscreen_button)

        for button in (self.pause_button, self.capture_button, self.fullscreen_button):
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        controls.addStretch(1)
        layout.addLayout(controls)

        self.status_label = QLabel("ROS 2: waiting for /image_raw")
        layout.addWidget(self.status_label)

        self.fps = 0.0
        self.last_time = time.perf_counter()
        self.last_count = 0

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_frame)
        self.timer.start(33)

    def toggle_pause(self) -> None:
        self.paused = not self.paused
        if self.paused:
            self.pause_button.setText("继续")
            self.status_label.setText("已暂停：画面冻结，ROS 2 仍在后台接收")
        else:
            self.pause_button.setText("暂停")
            self.status_label.setText("已继续")

    def save_snapshot(self) -> None:
        if self.last_frame_bgr is None:
            self.status_label.setText("还没有收到图像，无法截图")
            return

        self.capture_dir.mkdir(parents=True, exist_ok=True)
        name = datetime.now().strftime("capture_%Y%m%d_%H%M%S.png")
        path = self.capture_dir / name
        ok = cv2.imwrite(str(path), self.last_frame_bgr)
        if ok:
            self.status_label.setText(f"截图已保存：{path}")
        else:
            self.status_label.setText("截图保存失败")

    def toggle_fullscreen(self) -> None:
        if self.isFullScreen():
            self.showNormal()
            self.fullscreen_button.setText("全屏")
        else:
            self.showFullScreen()
            self.fullscreen_button.setText("退出全屏")

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Escape and self.isFullScreen():
            self.showNormal()
            self.fullscreen_button.setText("全屏")
            return
        if event.key() == Qt.Key.Key_Space:
            self.toggle_pause()
            return
        super().keyPressEvent(event)

    def update_frame(self) -> None:
        if self.paused:
            return

        now = time.perf_counter()
        dt = now - self.last_time
        if dt >= 1.0:
            count = self.node.frame_count
            self.fps = (count - self.last_count) / dt
            self.last_count = count
            self.last_time = now

        frame = self.node.get_frame()
        if frame is None:
            self.status_label.setText(
                f"ROS 2: waiting for /image_raw | FPS {self.fps:.1f}"
            )
            return

        self.last_frame_bgr = frame.copy()
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        height, width, _ = rgb.shape
        image = QImage(
            rgb.data,
            width,
            height,
            rgb.strides[0],
            QImage.Format.Format_RGB888,
        ).copy()
        pixmap = QPixmap.fromImage(image)

        target = self.image_label.size()
        self.image_label.setPixmap(
            pixmap.scaled(
                target,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )
        self.status_label.setText(
            f"ROS 2: /image_raw | {width}x{height} | FPS {self.fps:.1f}"
        )

    def closeEvent(self, event: QCloseEvent) -> None:
        self.timer.stop()
        event.accept()


def main() -> int:
    rclpy.init(args=None)
    node = ImageSubscriber()

    spin_thread = threading.Thread(
        target=rclpy.spin,
        args=(node,),
        daemon=True,
    )
    spin_thread.start()

    app = QApplication(sys.argv)
    window = MainWindow(node)
    window.show()
    window.setFocus()
    exit_code = app.exec()

    node.destroy_node()
    rclpy.shutdown()
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
