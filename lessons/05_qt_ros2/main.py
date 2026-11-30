#!/usr/bin/env python3
"""Lesson 05: PySide6 GUI subscribing to ROS 2 /image_raw."""

from __future__ import annotations

import sys
import threading
import time
from typing import Optional

import cv2
import numpy as np
import rclpy
from cv_bridge import CvBridge
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QCloseEvent, QImage, QPixmap
from PySide6.QtWidgets import QApplication, QLabel, QMainWindow, QVBoxLayout, QWidget


class ImageSubscriber(Node):
    """ROS 2 subscriber that keeps the latest frame for the Qt timer."""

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
        except Exception as exc:  # noqa: BLE001 - show bridge errors in the log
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
        self.resize(1000, 680)

        central = QWidget(self)
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        self.image_label = QLabel("waiting for /image_raw ...")
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setMinimumSize(640, 360)
        self.image_label.setStyleSheet("background:#101418; color:#d8dee9;")
        layout.addWidget(self.image_label, 1)

        self.status_label = QLabel("ROS 2: waiting for /image_raw")
        layout.addWidget(self.status_label)

        self.fps = 0.0
        self.last_time = time.perf_counter()
        self.last_count = 0

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_frame)
        self.timer.start(33)  # ~30 FPS UI refresh

    def update_frame(self) -> None:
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
    exit_code = app.exec()

    node.destroy_node()
    rclpy.shutdown()
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
