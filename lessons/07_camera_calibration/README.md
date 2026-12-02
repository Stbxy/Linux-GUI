# L5：相机标定

## 目标

用棋盘格标定相机，得到：

- 相机内参矩阵 `K`；
- 畸变系数 `D`；
- 重投影误差；
- `camera_info` YAML。

标定不是“让画面更好看”，而是让像素坐标能对应真实世界坐标。  
只做显示可以先不标定；做测量、定位、抓取就必须标定。

## 重要吗？先看你要做什么

| 用途 | 不标定行不行 |
|---|---|
| 只在窗口里看画面 | 可以，不影响显示 |
| 截图、录视频 | 可以 |
| 2D 目标检测（只画框） | 通常可以 |
| 测量物体尺寸/距离 | 不行 |
| 像素坐标 → 机器人坐标 | 不行 |
| 抓取、对准、视觉伺服 | 不行 |
| 深度/RGB-D/双目 | 不行 |
| ArUco/AprilTag 位姿 | 不行 |

标定解决的是**几何**问题，不是颜色、清晰度或曝光。

不标定的直接后果：

- 画面仍然能显示，程序不会崩；
- ROS 2 的 `/camera_info` 可能是默认值或全 0；
- 广角画面边缘的直线会弯，无法正确去畸变；
- 用像素算距离、尺寸、3D 位置会不准；
- 抓取/导航/视觉伺服会不可靠。

当前项目只做视觉 GUI，不做机器人运动控制，所以**现在可以不做**。
一旦要用相机测量、定位或控制机器人，就必须做。

> 标定和相机、分辨率、对焦状态有关；换相机、换分辨率或重新对焦后，最好重新标定。


---

## 第 0 步：打印棋盘格

文件：

- [checkerboard_9x6_25mm.pdf](../assets/checkerboard_9x6_25mm.pdf)
- [checkerboard_9x6_25mm.png](../assets/checkerboard_9x6_25mm.png)

规格：

- 10×7 个方格；
- 每个方格 25 mm；
- 内角点 9×6；
- A4 横向。

打印要求：

1. 纸张选 A4；
2. 方向选横向；
3. 缩放选 **100% / 实际大小**；
4. 不要选“适合页面 / Fit to page”；
5. 打印后量一下底部的 **100 mm** 标尺。

如果 100 mm 标尺实际不是 100 mm，量 10 个方格的宽度，算出真实方格边长。  
命令里的 `--square` 要填**真实米数**，例如 24.5 mm 就填 `0.0245`。

> 没有打印机时，可以把 PDF 放在平板/显示器上显示，但会有反光、摩尔纹和屏幕畸变，精度不如打印纸。

---

## 第 1 步：安装 ROS 2 标定工具

```bash
sudo apt update
sudo apt install -y ros-jazzy-camera-calibration
```

逐行解释：

- `sudo apt update`：刷新软件源。
- `sudo apt install -y`：自动确认安装。
- `ros-jazzy-camera-calibration`：ROS 2 相机标定工具。

---

## 第 2 步：终端 A 启动相机

```bash
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
source /opt/ros/jazzy/setup.bash
ros2 run usb_cam usb_cam_node_exe --ros-args -p video_device:=/dev/video0 -p image_width:=1280 -p image_height:=720 -p pixel_format:=mjpeg2rgb -p framerate:=30.0
```

逐行解释：

- `export ...LOCALHOST`：限制本机发现，避免 WSL 多播问题。
- `source ...`：加载 ROS 2。
- `ros2 run usb_cam ...`：启动相机，发布 `/image_raw`。
- `pixel_format:=mjpeg2rgb`：MJPG 解码为 RGB。

确认：

```bash
ros2 topic hz /image_raw
```

应约 10–20 Hz。

---

## 第 3 步：终端 B 启动标定

```bash
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
source /opt/ros/jazzy/setup.bash
ros2 run camera_calibration cameracalibrator --size 9x6 --square 0.025 --no-service-check image:=/image_raw camera:=/usb_cam
```

逐行解释：

- `export ...LOCALHOST`：和终端 A 一致。
- `source ...`：加载 ROS 2。
- `ros2 run camera_calibration cameracalibrator`：启动标定程序。
- `--size 9x6`：内角点数量，9 列 × 6 行。
- `--square 0.025`：方格边长 25 mm = 0.025 m。
- `--no-service-check`：usb_cam 没有 set_camera_info 服务，跳过检查。
- `image:=/image_raw`：订阅相机图像。
- `camera:=/usb_cam`：标定结果使用的相机名。

> 如果打印后量出来不是 25 mm，把 `0.025` 换成真实值。

---

## 第 4 步：采集棋盘格

窗口里会看到相机画面和四个进度条：

| 进度条 | 怎么填 |
|---|---|
| X | 棋盘格左右移动 |
| Y | 棋盘格上下移动 |
| Size | 棋盘格靠近/远离相机 |
| Skew | 棋盘格倾斜、旋转 |

做法：

1. 把棋盘格放在画面中间，保持平整；
2. 左右移动、上下移动、靠近、远离、左右倾斜；
3. 每个位置停 1–2 秒，等画面稳定；
4. 采集 20–30 个不同位置；
5. 四个进度条尽量都变绿。

注意：

- 不要只在一个位置拍很多张；
- 不要运动模糊；
- 避免反光和过曝；
- 棋盘格要完整出现在画面里。

---

## 第 5 步：计算、保存

四个进度条足够后：

1. 点 **CALIBRATE**；
2. 等待计算；
3. 看输出的重投影误差，越小越好，尽量小于 1 像素；
4. 点 **SAVE**；
5. 点 **COMMIT**（如果报错，不影响 SAVE 的文件）。

查看生成的文件：

```bash
ls -lt "$HOME/.ros/camera_info/"
```

逐行解释：

- `ls -lt`：按时间倒序列出。
- `$HOME/.ros/camera_info/`：ROS 2 默认相机标定目录。

可能看到：

```text
usb_cam.yaml
```

文件名以实际为准。

---

## 第 6 步：让 usb_cam 使用标定文件

先停掉终端 A 的 usb_cam，重新启动并加上：

```bash
ros2 run usb_cam usb_cam_node_exe --ros-args -p video_device:=/dev/video0 -p image_width:=1280 -p image_height:=720 -p pixel_format:=mjpeg2rgb -p framerate:=30.0 -p camera_info_url:=file:///home/stbxy/.ros/camera_info/usb_cam.yaml
```

逐行解释：

- 前几个参数和之前一样。
- `camera_info_url:=file:///home/stbxy/.ros/camera_info/usb_cam.yaml`：加载标定文件。

如果文件名不是 `usb_cam.yaml`，换成实际文件名。

验证：

```bash
ros2 topic echo /camera_info --once
```

逐行解释：

- `ros2 topic echo`：打印一条消息。
- `/camera_info`：相机内参话题。
- `--once`：只打印一条。

重点看：

- `K`：3×3 内参矩阵；
- `D`：畸变系数；
- `width` / `height`：分辨率；
- 如果 `K` 全是 0，说明标定文件没加载成功。

---

## 验收

- 标定程序能检测到 9×6 内角点；
- 四个进度条能变绿；
- CALIBRATE 成功，重投影误差尽量 < 1 px；
- `~/.ros/camera_info/` 下有 YAML；
- `/camera_info` 里的 `K`、`D` 不是全 0。

## 排错

- 检测不到角点：检查 `--size 9x6` 和打印比例。
- 一直不绿：多换位置、角度、距离。
- CALIBRATE 灰色：样本不够或分布太集中。
- 保存失败：看终端 B 的报错。
- `/camera_info` 全 0：`camera_info_url` 路径不对。

## 出处

- ROS 2 camera_calibration：<https://github.com/ros-perception/image_pipeline>
- OpenCV 相机标定：<https://docs.opencv.org/4.x/dc/dbb/tutorial_py_calibration.html>
- Zhang 标定论文：<https://doi.org/10.1109/34.888718>
