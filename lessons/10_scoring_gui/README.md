# L4.6：相机画面 + 人工打分界面

## 功能

- 实时相机画面；
- 暂停/继续；
- 截图；
- 全屏；
- 截图库；
- 人给截图打 1–5 星；
- 评分保存到 CSV。

## 运行

终端 A（相机）：

```bash
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
source /opt/ros/jazzy/setup.bash
ros2 run usb_cam usb_cam_node_exe --ros-args -p video_device:=/dev/video0 -p image_width:=1280 -p image_height:=720 -p pixel_format:=mjpeg2rgb -p framerate:=30.0
```

终端 B（界面）：

```bash
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
source /opt/ros/jazzy/setup.bash
source "$HOME/robot-venv/bin/activate"
export PYTHONPATH="/usr/lib/python3/dist-packages:$PYTHONPATH"
cd /mnt/d/DSH/linux-gui
python lessons/10_scoring_gui/main.py
```

如果相机是 RealSense D455，先确认实际话题：

```bash
ros2 topic list | grep camera
```

然后：

```bash
python lessons/10_scoring_gui/main.py --topic /camera/camera/color/image_raw
```

逐行解释：

- `export ...LOCALHOST`：两个终端一致。
- `source ...ros...`：加载 ROS 2。
- `source ...activate`：激活 venv。
- `export PYTHONPATH=...`：让 venv 看到系统 ROS 依赖。
- `cd ...`：进入项目。
- `python ...`：启动画面 + 打分界面。
- `--topic ...`：指定 ROS 2 图像话题；D455 常用 `/camera/camera/color/image_raw`，以 `ros2 topic list` 为准。

> 两个终端的 `ROS_AUTOMATIC_DISCOVERY_RANGE` 要一致；相机 launch 没设置时，GUI 也不要单独设置。

## 使用流程

1. 点“截图”，右侧截图库出现新图，画面自动回到实时；
2. 要评分时，点截图库里的图片，左侧显示该截图；
3. 点 1–5 颗星；
4. 点“保存评分”，画面自动回到实时；
5. 评分写入 `captures/scores.csv`。

按钮：

| 控件 | 作用 |
|---|---|
| 暂停/继续 | 冻结/恢复实时画面 |
| 截图 | 保存当前帧，并加入截图库 |
| 全屏 | 全屏显示 |
| 返回实时 | 从截图预览回到相机画面 |
| 1–5 星 | 给选中的截图打分 |
| 保存评分 | 写入 CSV |

快捷键：

- 空格：暂停/继续；
- Esc：退出全屏。

## 文件位置

截图：

```text
/mnt/d/DSH/linux-gui/captures/capture_YYYYMMDD_HHMMSS.png
```

评分：

```text
/mnt/d/DSH/linux-gui/captures/scores.csv
```

CSV 格式：

```text
filename,score,timestamp
capture_20261202_180000.png,5,2026-12-02T18:00:30
```

## 代码结构

- `ImageSubscriber`：订阅 `/image_raw`，保存最新 BGR 帧。
- `refresh_gallery`：扫描 `captures/`，生成缩略图列表。
- `show_capture`：选中截图后显示，并读取已有评分。
- `set_score`：设置 1–5 星。
- `save_score`：写 CSV，并更新列表文字。
- `update_frame`：实时画面刷新；选中截图时暂停刷新。
- `return_live`：回到实时画面。

## 注意

- `captures/` 已在 `.gitignore` 中，不会把截图和评分提交到 Git。
- 评分是 1–5 星；如果要 0–100 分，把星星换成滑块或输入框即可。
- 当前话题是 `/image_raw`；换 RealSense 后要改成 `/camera/color/image_raw`。

## 出处

- Qt for Python：<https://doc.qt.io/qtforpython-6/>
- rclpy：<https://docs.ros.org/en/jazzy/Tutorials/Beginner-Client-Libraries/Writing-A-Simple-Py-Publisher-And-Subscriber.html>
- cv_bridge：<https://github.com/ros-perception/vision_opencv>
