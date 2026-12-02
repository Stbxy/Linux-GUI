# Jetson Orin NX CLB 部署准备

## 已确认

- 机器人主控：**Jetson Orin NX**。
- 载板：**CLB**（具体厂商/型号待确认）。
- 当前开发环境仍是 Windows + WSL2；Jetson 是另一台 ARM64 Linux 机器。

“CLB”通常是载板型号/厂商缩写，不等于 Orin NX  module 本身。  
载板决定 USB、CSI、HDMI、网口、M.2、供电和散热，必须看载板手册。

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

CSI 相机通常要用：

- `nvarguscamerasrc`
- `argus_camera`
- 或支持 CSI 的 ROS 2 节点

不能直接套用现在笔记本 USB 相机的命令。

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
