# RealSense 相机接入 Jetson

## 本项目：D455

| 项目 | D455 |
|---|---|
| 类型 | 双目立体深度 + RGB |
| 深度范围 | 约 0.4–6 m |
| 深度分辨率 | 最高 1280×720 |
| RGB 分辨率 | 最高 1280×800 |
| IMU | 有 |
| 接口 | USB-C，USB 3.1 |

D455 比 D435 深度范围更远，适合机器人导航、避障、抓取。

注意：

- 必须用 **USB 3 数据线**，很多 USB-C 线只有 USB 2；
- D455 功耗不低，Jetson USB 口供电不足时会有掉流/重启；
- 深度最近约 0.4 m，太近会没有有效深度。

---

## 其他常见型号

| 型号 | 特点 |
|---|---|
| D435 / D435i | 双目深度 + RGB；D435i 带 IMU |
| D405 | 近距离，适合机械臂/手眼 |
| D415 | 深度 + RGB，视野较窄 |

---

## 重要：RealSense 不是普通 USB 摄像头

它是深度相机，不是 UVC 摄像头。

| 项目 | 普通 USB 相机 | RealSense |
|---|---|---|
| 驱动 | UVC / usb_cam | librealsense / realsense2_camera |
| 话题 | `/image_raw` | `/camera/color/image_raw` 等 |
| 数据 | 彩色图 | 彩色 + 深度 + IR（部分带 IMU） |
| 标定 | 棋盘格 | 出厂标定 + 可选重标 |

所以现在的 `usb_cam` + `/image_raw` 不能直接套用。

## 需要安装“官方工具”吗

先区分两个“官方”：

| 官方 | 工具 | 对 D455 是否必需 |
|---|---|---|
| Intel RealSense | `librealsense` SDK | **必需**（ROS 2 驱动依赖它） |
| Intel RealSense | `realsense-viewer` | 非必需，但推荐用来验证画面/深度/固件 |
| Intel RealSense | `rs-fw-update` | 非必需，只有升级固件才用 |
| NVIDIA Jetson | JetPack / L4T / CUDA | 系统基础，必需 |
| NVIDIA Jetson | `nvarguscamerasrc` / Argus | **CSI 相机才需要**，D455 不需要 |

结论：

- 只让 ROS 2 出图：需要 `librealsense` + `realsense2_camera`；
- 想先确认相机好坏：装 `realsense-viewer` 很方便，但不是运行必需；
- D455 是 USB 相机，不走 NVIDIA Argus，不需要 `nvarguscamerasrc`；
- 固件升级有风险，没问题就不要乱刷。

如果 `realsense2_camera` 的 apt 包已经带了 `librealsense`，就不必单独装 SDK；
如果没有 ARM64 包，才从源码编译 `librealsense`。

---
## 第 1 步：确认 USB 3

RealSense 深度流需要 USB 3。

~~~bash
lsusb | grep -i Intel
lsusb -t
~~~

逐行解释：

- `lsusb | grep -i Intel`：应看到 Intel RealSense 设备。
- `lsusb -t`：看 USB 速率。

关键：

- `5000M` 才是 USB 3；
- `480M` 是 USB 2，深度流会不正常或直接失败。

如果只有 480M：

- 换蓝色 USB 3 口；
- 换 USB 3 数据线；
- 不要接在 USB 2 hub 上；
- 不要用劣质延长线。

---

## 第 2 步：安装驱动

先看 Jetson 的 Ubuntu/ROS 2 版本：

~~~bash
lsb_release -a
~~~

### 优先尝试 ROS 2 包

~~~bash
sudo apt update
sudo apt install -y ros-$ROS_DISTRO-realsense2-camera
~~~

逐行解释：

- `$ROS_DISTRO`：当前 ROS 2 发行版，如 `humble`、`jazzy`。
- `ros-$ROS_DISTRO-realsense2-camera`：Intel RealSense 的 ROS 2 驱动。

如果 apt 没有 ARM64 包，或版本不匹配，就需要从源码编译 librealsense + realsense2_camera。

### Jetson 源码编译注意

Jetson 上常见做法：

- 用 `librealsense` 的 RSUSB 后端；
- 编译时加 `-DFORCE_RSUSB_BACKEND=ON`；
- 安装 udev 规则；
- 再编译 ROS 2 wrapper。

具体命令等确认 JetPack/Ubuntu 版本后再给，避免版本不匹配。

---

## 第 3 步：启动

~~~bash
source /opt/ros/$ROS_DISTRO/setup.bash
ros2 launch realsense2_camera rs_launch.py
~~~

逐行解释：

- `source ...`：加载 ROS 2。
- `ros2 launch`：启动 launch 文件。
- `realsense2_camera`：RealSense ROS 2 包。
- `rs_launch.py`：默认启动文件。

D455 常用参数：

~~~bash
ros2 launch realsense2_camera rs_launch.py enable_color:=true enable_depth:=true enable_imu:=true align_depth.enable:=true
~~~

逐行解释：

- `enable_color:=true`：开彩色流。
- `enable_depth:=true`：开深度流。
- `enable_imu:=true`：开 D455 的 IMU。
- `align_depth.enable:=true`：把深度对齐到彩色坐标系。

如果 `enable_imu` 报参数不存在，先去掉它，用默认 launch，后面再查 IMU 参数。

---

## 第 4 步：确认话题

~~~bash
ros2 topic list | grep camera
~~~

逐行解释：

- `ros2 topic list`：列出话题。
- `grep camera`：只看相机相关。

常见话题：

~~~text
/camera/color/image_raw
/camera/color/camera_info
/camera/depth/image_rect_raw
/camera/depth/camera_info
/camera/depth/color/points
/camera/aligned_depth_to_color/image_raw
/camera/imu
~~~

> 实际 launch 可能把命名空间和相机名都叫 `camera`，于是话题变成 `/camera/camera/color/image_raw`。
> 不要硬编码，先 `ros2 topic list | grep camera`，以实际输出为准。

查看彩色图频率：

~~~bash
ros2 topic hz /camera/color/image_raw
~~~

---

## 第 5 步：用 rqt 看

~~~bash
ros2 run rqt_image_view rqt_image_view
~~~

选择：

- `/camera/color/image_raw`：彩色；
- `/camera/depth/image_rect_raw`：深度伪彩色。

---

## 第 6 步：让 Qt GUI 显示 RealSense

当前 Qt 代码订阅的是 `/image_raw`。
RealSense 彩色话题是 `/camera/color/image_raw`。

把代码里的：

~~~python
"/image_raw"
~~~

改成实际话题，例如：

~~~python
"/camera/color/image_raw"
~~~

如果 `ros2 topic list` 显示的是 `/camera/camera/color/image_raw`，就填两层的那个。

或者把话题做成命令行参数，后面再讲。

---

## 标定

RealSense 出厂自带内参和深度对齐参数，`camera_info` 通常可用。

- 只显示彩色/深度：先用出厂标定；
- 做精确测量、抓取、手眼标定：再考虑重标；
- 棋盘格标定主要针对 RGB 相机，不能代替深度相机的出厂标定。

---

## 在 WSL 里测试（不推荐作为长期方案）

WSL 默认看不到 USB，需要 usbipd 透传。
D455 是高带宽、多接口设备，USB/IP 可能不稳定；这里只适合“先验证”，长期请用 Jetson 原生或原生 Ubuntu。

### 1. Windows 管理员 PowerShell

~~~powershell
usbipd list
~~~

找到 D455 的 BUSID，然后：

~~~powershell
usbipd bind --busid <BUSID>
usbipd attach --wsl --busid <BUSID>
~~~

逐行解释：

- `usbipd list`：找 D455 的 BUSID 和状态。
- `usbipd bind`：第一次共享需要，管理员权限。
- `usbipd attach --wsl`：把设备接到 WSL。

### 2. WSL 里加载模块并确认

~~~bash
sudo modprobe usbip_core
sudo modprobe vhci_hcd
lsusb
lsusb -t
~~~

逐行解释：

- `sudo modprobe usbip_core`：加载 USB/IP 核心。
- `sudo modprobe vhci_hcd`：加载虚拟 USB 控制器。
- `lsusb`：应出现 Intel RealSense。
- `lsusb -t`：D455 应为 `5000M`，不是 `480M`。

### 3. 安装 librealsense

~~~bash
sudo apt update
sudo apt install -y librealsense2-utils librealsense2-dev librealsense2-udev-rules
~~~

逐行解释：

- `librealsense2-utils`：`rs-enumerate-devices`、`realsense-viewer` 等工具。
- `librealsense2-dev`：开发头文件。
- `librealsense2-udev-rules`：普通用户访问相机的 udev 规则。

如果包名不存在，先：

~~~bash
apt-cache search librealsense
~~~

### 4. 测试

~~~bash
rs-enumerate-devices
~~~

能列出 D455 和流配置，说明 SDK 认到了。

图形化：

~~~bash
realsense-viewer
~~~

WSLg 会尝试打开窗口；如果 OpenGL/USB 报错，不一定是相机坏了，是 WSL 透传限制。

### 5. 如果失败

- `lsusb` 有 Intel，但 `rs-enumerate-devices` 找不到：USB/IP 兼容性问题；
- 只有 `480M`：先换 USB 3 口/线；
- 深度流掉帧/花屏：WSL 透传带宽不足；
- Viewer 打不开：用 Windows 原生 RealSense Viewer 验证硬件。

---
## WSL 下提高分辨率和帧率

分辨率和帧率由 profile 决定：

~~~text
rgb_camera.color_profile:=宽x高x帧率
~~~

不要一次跳到最高，按阶梯测试：

| 顺序 | profile | 说明 |
|---|---|---|
| 1 | `640x480x15` | 已验证稳定 |
| 2 | `848x480x30` | 带宽适中 |
| 3 | `1280x720x15` | 高分辨率低帧率 |
| 4 | `1280x720x30` | 最高常用组合 |

每次只改一个 profile，观察：

- 终端 A 是否出现 `Frame Corrupted`；
- `ros2 topic hz` 是否接近目标帧率；
- rqt/Qt 画面是否花屏、撕裂。

示例：

~~~bash
ros2 launch realsense2_camera rs_launch.py enable_depth:=false enable_infra1:=false enable_infra2:=false rgb_camera.color_profile:=1280x720x30
~~~

如果能稳定 30fps，再用最高档；一旦出现 Corrupted，退回上一档。

> 低光照下自动曝光可能主动降帧；测试时保证照明。

---
## 排错

- `lsusb` 没有 Intel：线/口/供电问题。
- 只有 480M：不是 USB 3。
- `realsense2_camera` 找不到：没装或没 source。
- 有话题但没图：看 launch 终端报错。
- 深度图全黑：距离超出范围或 USB 带宽不足。
