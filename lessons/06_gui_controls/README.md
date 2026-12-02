# L4.5：给 Qt ROS 2 界面加控制

> 代码逐段讲解见 [界面原理.md](界面原理.md)。

## 目标

在 L4 的 Qt 界面上增加：

- 暂停/继续；
- 截图；
- 全屏/退出全屏；
- 状态栏。

## 前置

- `/image_raw` 正在发布；
- L4 的 Qt 界面已经能显示图像；
- 两个终端都设置 `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST`。

## 运行

终端 A（相机）：

```bash
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
source /opt/ros/jazzy/setup.bash
ros2 run usb_cam usb_cam_node_exe --ros-args -p video_device:=/dev/video0 -p image_width:=1280 -p image_height:=720 -p pixel_format:=mjpeg2rgb -p framerate:=30.0
```

终端 B（Qt）：

```bash
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
source /opt/ros/jazzy/setup.bash
source "$HOME/robot-venv/bin/activate"
export PYTHONPATH="/usr/lib/python3/dist-packages:$PYTHONPATH"
cd /mnt/d/DSH/linux-gui
python lessons/06_gui_controls/main.py
```

逐行解释：

- `export ...LOCALHOST`：两个终端必须一致。
- `source ...ros...`：加载 ROS 2。
- `source ...activate`：激活 venv。
- `export PYTHONPATH=...`：让 venv 看到系统 ROS 依赖。
- `cd ...`：进入项目。
- `python ...`：运行带控制的界面。

## 按钮

| 控件 | 作用 |
|---|---|
| 暂停/继续 | 冻结/恢复画面；ROS 2 仍在后台接收 |
| 截图 | 保存当前帧到 `captures/` |
| 全屏 | 全屏显示 |
| 空格键 | 固定暂停/继续，不会触发最后点击的按钮 |
| Esc | 退出全屏 |

截图路径：

```text
/mnt/d/DSH/linux-gui/captures/capture_YYYYMMDD_HHMMSS.png
```

Windows 对应：

```text
D:\DSH\linux-gui\captures\
```

## 代码结构

- `ImageSubscriber`：订阅 `/image_raw`，保存最新 BGR 帧。
- `toggle_pause`：只冻结界面刷新，不停 ROS 订阅。
- `save_snapshot`：用 OpenCV 保存最新帧。
- `toggle_fullscreen`：Qt 全屏切换。
- `keyPressEvent`：空格暂停，Esc 退出全屏。

## 空格键为什么会触发按钮

Qt 的 `QPushButton` 获得键盘焦点后，按空格会“点击”这个按钮。
最后点过“全屏”，空格就会切全屏；最后点过“继续”，空格就会暂停/继续。

修复方式：

- 三个按钮都设置 `setFocusPolicy(Qt.FocusPolicy.NoFocus)`，不接收键盘焦点；
- 主窗口设置 `StrongFocus`，空格统一交给 `keyPressEvent`。

## 验收

- 点“暂停”，画面冻结；再点“继续”，画面恢复。
- 点“截图”，`captures/` 出现 PNG。
- 点“全屏”，窗口全屏；Esc 恢复。
- 状态栏显示分辨率和 FPS。

## 验收记录（2026-12-02）

- Qt 窗口能显示 `/image_raw` 实时画面。
- 暂停/继续可用。
- 截图/全屏按钮已实现，待后续单独确认。

## 出处

- Qt for Python：<https://doc.qt.io/qtforpython-6/>
- rclpy：<https://docs.ros.org/en/jazzy/Tutorials/Beginner-Client-Libraries/Writing-A-Simple-Py-Publisher-And-Subscriber.html>
- cv_bridge：<https://github.com/ros-perception/vision_opencv>
