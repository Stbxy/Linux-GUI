#!/usr/bin/env python3
"""Lesson 10: camera GUI with pause, snapshot, fullscreen and human scoring."""

from __future__ import annotations

import argparse
import csv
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

from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QCloseEvent, QIcon, QImage, QKeyEvent, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class ImageSubscriber(Node):
    def __init__(self, topic: str = "/image_raw") -> None:
        super().__init__("qt_image_viewer")
        self.bridge = CvBridge()
        self.lock = threading.Lock()
        self.latest_frame: Optional[np.ndarray] = None
        self.frame_count = 0

        self.subscription = self.create_subscription(
            Image,
            topic,
            self.on_image,
            qos_profile_sensor_data,
        )
        self.get_logger().info(f"subscribed to {topic}")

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
        self.setWindowTitle("Robot Vision GUI - Camera + Scoring")
        self.resize(1280, 800)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        self.paused = False
        self.last_frame_bgr: Optional[np.ndarray] = None
        self.selected_capture: Optional[Path] = None
        self.current_score = 0
        self.item_by_name: dict[str, QListWidgetItem] = {}

        self.capture_dir = Path(__file__).resolve().parents[2] / "captures"
        self.scores_csv = self.capture_dir / "scores.csv"
        self.scores: dict[str, int] = {}
        self.load_scores()

        central = QWidget(self)
        self.setCentralWidget(central)
        root = QHBoxLayout(central)

        left = QVBoxLayout()
        self.image_label = QLabel("waiting for /image_raw ...")
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setMinimumSize(720, 405)
        self.image_label.setStyleSheet("background:#101418; color:#d8dee9;")
        left.addWidget(self.image_label, 1)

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

        self.live_button = QPushButton("返回实时")
        self.live_button.clicked.connect(self.return_live)
        controls.addWidget(self.live_button)

        for button in (
            self.pause_button,
            self.capture_button,
            self.fullscreen_button,
            self.live_button,
        ):
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        controls.addStretch(1)
        left.addLayout(controls)

        self.status_label = QLabel("ROS 2: waiting for /image_raw")
        left.addWidget(self.status_label)
        root.addLayout(left, 3)

        right = QVBoxLayout()
        right.setContentsMargins(12, 0, 0, 0)
        right.addWidget(QLabel("截图库"))

        self.gallery = QListWidget()
        self.gallery.setIconSize(QSize(120, 68))
        self.gallery.setFixedWidth(300)
        self.gallery.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.gallery.itemClicked.connect(self.on_item_clicked)
        right.addWidget(self.gallery, 1)

        right.addWidget(QLabel("给选中的截图打分（1-5 星）"))
        stars = QHBoxLayout()
        self.star_buttons: list[QPushButton] = []
        for value in range(1, 6):
            button = QPushButton("★")
            button.setCheckable(True)
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            button.clicked.connect(lambda checked=False, v=value: self.set_score(v))
            button.setStyleSheet("font-size: 24px; color: #777;")
            stars.addWidget(button)
            self.star_buttons.append(button)
        right.addLayout(stars)

        self.save_score_button = QPushButton("保存评分")
        self.save_score_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.save_score_button.clicked.connect(self.save_score)
        right.addWidget(self.save_score_button)

        self.gallery_label = QLabel("已截图 0 张")
        right.addWidget(self.gallery_label)
        root.addLayout(right, 0)

        self.fps = 0.0
        self.last_time = time.perf_counter()
        self.last_count = 0

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_frame)
        self.timer.start(33)

        self.refresh_gallery()

    # ---------- score storage ----------

    def load_scores(self) -> None:
        if not self.scores_csv.exists():
            return
        try:
            with self.scores_csv.open("r", newline="", encoding="utf-8") as handle:
                reader = csv.DictReader(handle)
                for row in reader:
                    name = (row.get("filename") or "").strip()
                    score = int((row.get("score") or "0").strip())
                    if name and 1 <= score <= 5:
                        self.scores[name] = score
        except (OSError, ValueError) as exc:
            print(f"load scores failed: {exc}")

    def write_scores(self) -> None:
        self.capture_dir.mkdir(parents=True, exist_ok=True)
        with self.scores_csv.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["filename", "score", "timestamp"])
            now = datetime.now().isoformat(timespec="seconds")
            for name in sorted(self.scores):
                writer.writerow([name, self.scores[name], now])

    # ---------- gallery ----------

    def refresh_gallery(self, select_name: Optional[str] = None) -> None:
        self.gallery.clear()
        self.item_by_name.clear()

        files = sorted(
            self.capture_dir.glob("capture_*.png"),
            key=lambda path: path.stat().st_mtime,
            reverse=True,
        )
        for path in files:
            score = self.scores.get(path.name, 0)
            stars = (" " + "★" * score) if score else ""
            item = QListWidgetItem(f"{path.name}{stars}")
            pixmap = QPixmap(str(path))
            if not pixmap.isNull():
                item.setIcon(QIcon(pixmap.scaled(
                    QSize(120, 68),
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )))
            item.setData(Qt.ItemDataRole.UserRole, str(path))
            self.gallery.addItem(item)
            self.item_by_name[path.name] = item

        self.gallery_label.setText(f"已截图 {len(files)} 张")

        if select_name and select_name in self.item_by_name:
            item = self.item_by_name[select_name]
            self.gallery.setCurrentItem(item)
            self.show_capture(item)

    def on_item_clicked(self, item: QListWidgetItem) -> None:
        self.show_capture(item)

    def show_capture(self, item: QListWidgetItem) -> None:
        raw = item.data(Qt.ItemDataRole.UserRole)
        if not raw:
            return
        path = Path(str(raw))
        pixmap = QPixmap(str(path))
        if pixmap.isNull():
            self.status_label.setText(f"无法读取截图：{path}")
            return

        self.selected_capture = path
        self.display_pixmap(pixmap)
        self.current_score = self.scores.get(path.name, 0)
        self.update_stars()
        score_text = f"{self.current_score} 星" if self.current_score else "未评分"
        self.status_label.setText(f"截图：{path.name} | {score_text}")

    # ---------- live display ----------

    def update_frame(self) -> None:
        if self.paused or self.selected_capture is not None:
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
        self.display_pixmap(QPixmap.fromImage(image))
        self.status_label.setText(
            f"ROS 2: /image_raw | {width}x{height} | FPS {self.fps:.1f}"
        )

    def display_pixmap(self, pixmap: QPixmap) -> None:
        target = self.image_label.size()
        self.image_label.setPixmap(
            pixmap.scaled(
                target,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )

    # ---------- buttons ----------

    def toggle_pause(self) -> None:
        self.paused = not self.paused
        if self.paused:
            self.pause_button.setText("继续")
            self.status_label.setText("已暂停：画面冻结，ROS 2 仍在后台接收")
        else:
            self.pause_button.setText("暂停")
            self.selected_capture = None
            self.status_label.setText("已继续")

    def save_snapshot(self) -> None:
        if self.last_frame_bgr is None:
            self.status_label.setText("还没有收到图像，无法截图")
            return

        self.capture_dir.mkdir(parents=True, exist_ok=True)
        name = datetime.now().strftime("capture_%Y%m%d_%H%M%S.png")
        path = self.capture_dir / name
        if not cv2.imwrite(str(path), self.last_frame_bgr):
            self.status_label.setText("截图保存失败")
            return

        self.selected_capture = None
        self.refresh_gallery()
        self.current_score = 0
        self.update_stars()
        self.status_label.setText(f"已截图：{name}，右侧截图库可打分")

    def set_score(self, value: int) -> None:
        self.current_score = value
        self.update_stars()
        if self.selected_capture is None:
            self.status_label.setText("先选一张截图，再打分")

    def update_stars(self) -> None:
        for index, button in enumerate(self.star_buttons, start=1):
            color = "#f5c542" if index <= self.current_score else "#777"
            button.setStyleSheet(f"font-size: 24px; color: {color};")

    def save_score(self) -> None:
        if self.selected_capture is None:
            self.status_label.setText("先选一张截图")
            return
        if self.current_score <= 0:
            self.status_label.setText("先点星星打分")
            return

        name = self.selected_capture.name
        self.scores[name] = self.current_score
        self.write_scores()
        item = self.item_by_name.get(name)
        if item is not None:
            item.setText(f"{name} {'★' * self.current_score}")
        self.selected_capture = None
        self.status_label.setText(f"已保存评分：{name} = {self.current_score} 星，已返回实时")

    def return_live(self) -> None:
        self.selected_capture = None
        self.paused = False
        self.pause_button.setText("暂停")
        self.status_label.setText("已返回实时画面")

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

    def closeEvent(self, event: QCloseEvent) -> None:
        self.timer.stop()
        event.accept()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--topic", default="/image_raw")
    args, qt_args = parser.parse_known_args()

    rclpy.init(args=None)
    node = ImageSubscriber(args.topic)

    spin_thread = threading.Thread(
        target=rclpy.spin,
        args=(node,),
        daemon=True,
    )
    spin_thread.start()

    app = QApplication([sys.argv[0]] + qt_args)
    window = MainWindow(node)
    window.show()
    window.setFocus()
    exit_code = app.exec()

    node.destroy_node()
    rclpy.shutdown()
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
