# L4：PySide6 GUI 订阅 ROS 2 `/image_raw`

## 目标

把 L1 的 Qt 界面和 L3 的 ROS 2 图像话题接起来：

```text
usb_cam → /image_raw → rclpy 订阅 → PySide6 窗口
```

不再用 rqt，而是显示在你自己的机器人界面里。

## 前置

- ROS 2 Jazzy 已安装；
- `/dev/video0` 存在；
- `usb_cam` 正在发布 `/image_raw`；
- Python venv：`~/robot-venv`；
- 已安装 PySide6、OpenCV、NumPy。

## 第 1 步：环境测试（关键）

Ubuntu 终端：

```bash
source /opt/ros/jazzy/setup.bash
source "$HOME/robot-venv/bin/activate"
export PYTHONPATH="/usr/lib/python3/dist-packages:$PYTHONPATH"
python -c "import rclpy, cv2, PySide6, yaml; print('imports OK')"
python -c "from cv_bridge import CvBridge; print('cv_bridge OK')"
```

逐行解释：

- `source /opt/ros/jazzy/setup.bash`：加载 ROS 2。
- `source ...activate`：激活 Python venv。
- `export PYTHONPATH=...`：让 venv 也能看到系统 Python 的 ROS 依赖（如 yaml）。
- 第一条 `python -c`：确认 rclpy、cv2、PySide6、yaml 都能导入。
- 第二条 `python -c`：确认 `cv_bridge` 可用。

预期输出：

```text
imports OK
cv_bridge OK
```

如果失败，先不要运行 GUI，把完整报错发我。

## 第 2 步：启动相机话题

终端 A：

```bash
source /opt/ros/jazzy/setup.bash
ros2 run usb_cam usb_cam_node_exe --ros-args -p video_device:=/dev/video0 -p image_width:=1280 -p image_height:=720 -p pixel_format:=mjpeg2rgb -p framerate:=30.0
```

逐行解释：

- `source ...`：加载 ROS 2。
- `ros2 run`：运行节点。
- `usb_cam`：包名。
- `usb_cam_node_exe`：节点名。
- `--ros-args`：ROS 2 参数。
- `video_device:=/dev/video0`：相机。
- `image_width:=1280` / `image_height:=720`：分辨率。
- `pixel_format:=mjpeg2rgb`：MJPG 解码为 RGB。
- `framerate:=30.0`：请求 30fps。

确认：

```bash
ros2 topic hz /image_raw
```

## 第 3 步：运行 Qt GUI

终端 B：

```bash
source /opt/ros/jazzy/setup.bash
source "$HOME/robot-venv/bin/activate"
export PYTHONPATH="/usr/lib/python3/dist-packages:$PYTHONPATH"
cd /mnt/d/DSH/linux-gui
python lessons/05_qt_ros2/main.py
```

逐行解释：

- `source ...ros...`：加载 ROS 2。
- `source ...activate`：激活 venv。
- `export PYTHONPATH=...`：让 venv 看到系统 ROS Python 依赖。
- `cd ...`：进入项目。
- `python ...`：运行 Qt + ROS 2 界面。

## 预期

- 弹出窗口：`Robot Vision GUI - ROS 2 /image_raw`。
- 状态栏显示 `ROS 2: /image_raw | 1280x720 | FPS ...`。
- 画面是实时相机图像。
- 关闭窗口后进程退出。

## 常见问题

### `ModuleNotFoundError: No module named 'rclpy'`

没有加载 ROS 2：

```bash
source /opt/ros/jazzy/setup.bash
```

### `ModuleNotFoundError: No module named 'yaml'`

venv 看不到系统依赖，确认：

```bash
export PYTHONPATH="/usr/lib/python3/dist-packages:$PYTHONPATH"
```

### `ModuleNotFoundError: No module named 'PySide6'`

venv 没激活：

```bash
source "$HOME/robot-venv/bin/activate"
```

### 窗口一直 waiting

终端 A 的 `usb_cam` 没运行，或话题不是 `/image_raw`：

```bash
ros2 topic list
ros2 topic hz /image_raw
```

## 出处

- rclpy：<https://docs.ros.org/en/jazzy/Tutorials/Beginner-Client-Libraries/Writing-A-Simple-Py-Publisher-And-Subscriber.html>
- cv_bridge：<https://github.com/ros-perception/vision_opencv>
- Qt for Python：<https://doc.qt.io/qtforpython-6/>
- usb_cam：<https://github.com/ros-drivers/usb_cam>
