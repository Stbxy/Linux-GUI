# Jetson Orin NX CLB 部署准备

## 已确认

- 套件：**创乐博 MAKERobo Jetson Orin NX CLB 开发者套件**。
- 主控：**Jetson Orin NX**。
- 载板：创乐博 CLB 载板。
- 当前开发环境仍是 Windows + WSL2；Jetson 是另一台 ARM64 Linux 机器。

“CLB”是创乐博套件的载板/型号命名，不是 NVIDIA 官方模块名。

载板决定 USB、CSI、HDMI、网口、M.2、供电和散热，具体接口以套件手册为准。

## 第一原则：先用创乐博的镜像和文档

这套是**厂商套件**，不是裸 NVIDIA 开发板。

优先使用创乐博提供的 JetPack 镜像、烧录说明和示例环境，不要直接拿 NVIDIA 通用镜像覆盖。

原因：

- 载板的 USB/CSI/HDMI/网口驱动可能经过厂商适配；
- 套件相机可能是 CSI，需要 Argus/GStreamer；
- 厂商镜像里可能已经装好 ROS 2、CUDA、TensorRT、DeepStream 示例；
- 直接刷通用镜像，可能出现 CSI 相机不工作、网口不通、风扇不受控。

先翻套件开发指南，确认：

1. 推荐的 JetPack 版本；
2. 烧录到 NVMe 还是 SD/eMMC；
3. 默认用户名/密码；
4. 相机是 CSI 还是 USB；
5. 是否提供预装镜像下载链接。

## WSL 里的东西哪些能带走

| 能带走 | 不能直接带走 |
|---|---|
| Python 源码、Git 仓库 | x86 的 `robot-venv` |
| Qt/OpenCV/ROS 2 代码 | x86 的 `.so`、wheel |
| 文档、日志、棋盘格 PDF | WSLg、usbipd 透传 |
| 话题/节点/标定流程 | 笔记本相机和它的标定 |

正确做法：

- 代码用 Git 同步到 Jetson；
- 在 Jetson 上按 ARM64 重新建 venv；
- 厂商镜像优先，不要覆盖现成环境；
- 相机从 `usb_cam` 换成 `realsense2_camera`。

WSL 不是白做：它是试验台；Jetson 是机器人目标机。

## 先确认自己在哪台机器

很多问题是“命令跑错机器”。先在终端执行：

~~~bash
hostname
uname -m
cat /etc/nv_tegra_release
~~~

判断：

| 结果 | 机器 |
|---|---|
| `x86_64`，没有 `/etc/nv_tegra_release` | WSL/普通 PC |
| `aarch64`，有 `/etc/nv_tegra_release` | Jetson |

`lsusb` 只显示**当前这台机器**的 USB 设备。
D455 插在 Jetson 上，在 WSL 里执行 `lsusb` 当然看不到。

如果你现在提示符是 `stbxy@localhost`，且 `/etc/nv_tegra_release` 不存在，
那你在 WSL，不在 Jetson。

---
## 先确认 6 件事

在 Jetson 上执行：

```bash
uname -m
lsb_release -a
cat /etc/nv_tegra_release
jetson_release
```

逐行解释：

- `uname -m`：应为 `aarch64`，不是 `x86_64`。
- `lsb_release -a`：看 Ubuntu 版本。
- `cat /etc/nv_tegra_release`：看 L4T/JetPack 版本。
- `jetson_release`：看 Jetson 型号、JetPack、CUDA 等。

再看相机和显示：

```bash
ls /dev/video*
v4l2-ctl --list-devices
echo "$DISPLAY"
```

逐行解释：

- `ls /dev/video*`：看有没有 V4L2 相机节点。
- `v4l2-ctl --list-devices`：看设备名、接口、驱动。
- `echo "$DISPLAY"`：看有没有图形显示；没有就是无头/SSH 环境。

---

## 和 WSL 最大的区别

| 项目 | WSL | Jetson Orin NX |
|---|---|---|
| CPU | x86_64 | **aarch64/ARM64** |
| GPU | 无（用 Windows） | NVIDIA Ampere |
| 系统 | Ubuntu 24.04 | 由 JetPack 决定 |
| GUI | WSLg | HDMI/DP 或远程 |
| 相机 | USB/IP 透传 | USB 直连或 CSI |
| venv | 可复制 | **不能复制 x86 venv** |

### 不要做的事

- 不要把 WSL 的 `robot-venv` 整个复制到 Jetson；
- 不要复制 x86 的 `.so`、`opencv`、`PySide6` wheel；
- 不要假设 Jetson 的 `/dev/video0` 还是笔记本相机。

必须在 Jetson 上重新建 ARM64 环境。

---

## ROS 2 版本怎么选

先看 Ubuntu 版本：

```bash
lsb_release -a
```

对应关系：

| Ubuntu | ROS 2 |
|---|---|
| 22.04 | Humble |
| 24.04 | Jazzy |

JetPack 6.x 常见是 Ubuntu 22.04，对应 ROS 2 Humble；  
如果载板/镜像已经是 24.04，才用 Jazzy。  
以 Jetson 实际 `lsb_release` 为准，不要照搬 WSL 的 Jazzy。

---

## 相机：USB 还是 CSI

### USB 相机

直接插 Jetson USB 口，通常会出现 `/dev/video0`：

```bash
ls -l /dev/video0
v4l2-ctl --list-devices
```

逐行解释：

- `ls -l /dev/video0`：确认设备节点。
- `v4l2-ctl --list-devices`：确认驱动和型号。

USB 相机可以继续用 `usb_cam`。

### CSI 相机

CSI 相机通常不走普通 `/dev/video0` 的 UVC 路径，而走 NVIDIA Argus/GStreamer：

```bash
gst-inspect-1.0 nvarguscamerasrc
```

逐行解释：

- `gst-inspect-1.0`：查看 GStreamer 插件。
- `nvarguscamerasrc`：NVIDIA CSI 相机源。

先做一次不显示画面的采集测试：

```bash
gst-launch-1.0 nvarguscamerasrc sensor-id=0 num-buffers=60 ! fakesink
```

逐行解释：

- `gst-launch-1.0`：运行 GStreamer 管道。
- `nvarguscamerasrc`：NVIDIA CSI 相机源。
- `sensor-id=0`：第一个 CSI 相机。
- `num-buffers=60`：采 60 帧后退出。
- `fakesink`：不显示，只测试能不能采集。

如果能正常退出，说明 CSI 相机和驱动通了。

CSI 相机通常要用：

- `nvarguscamerasrc`
- `argus_camera`
- 或支持 CSI 的 ROS 2 节点

不能直接套用现在笔记本 USB 相机的命令。

> 插拔 CSI 排线前必须断电；排线方向和卡扣按套件手册，接反可能损坏相机或载板。

---

## GUI 怎么显示

Jetson 不是 WSL，没有 WSLg。

三种方式：

1. **HDMI/DP 接显示器**：最适合机器人现场调试。
2. **SSH + X11 转发**：临时看 Qt 窗口，性能一般。
3. **VNC/远程桌面**：适合无头部署。

先确认：

```bash
echo "$DISPLAY"
```

有输出（如 `:0`）才说明有图形会话。

---

## 部署顺序

1. 确认 JetPack/Ubuntu/架构（上面的命令）。
2. 在 Jetson 上建原生 venv：
   `python3 -m venv "$HOME/robot-venv"`
3. 安装 ARM64 依赖：NumPy、OpenCV、PySide6。
4. 安装与 Ubuntu 匹配的 ROS 2。
5. 接机器人相机，确认 `/dev/video*` 或 CSI。
6. 克隆仓库：
   `git clone https://github.com/Stbxy/Linux-GUI.git`
7. 在 Jetson 上跑 `usb_cam` / Qt GUI。
8. 最后做 systemd 自启、kiosk、看门狗。

---

## 标定

标定和相机、分辨率、对焦有关。  
换到机器人相机后，**要重新标定**，不能直接套用笔记本相机的 YAML。

标定可以在 Jetson 上做，也可以在同一相机、同一分辨率的机器上做后拷贝 YAML；但最稳妥是在目标机上做。

---

## 还需要确认

请提供：

1. Orin NX 是 8GB 还是 16GB？
2. CLB 载板的具体型号（例如 CLB-W09）和厂商？
3. JetPack / Ubuntu 版本？
4. 机器人相机是 USB 还是 CSI？型号？
5. 机器人有 HDMI/DP 屏幕，还是只能 SSH？
6. 机器人供电方式和散热方案？

有了这些，才能给出具体的 JetPack、ROS 2 和相机命令。
