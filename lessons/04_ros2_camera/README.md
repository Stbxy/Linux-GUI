# L3.1：把相机发布成 ROS 2 图像话题

## 目标

把 `/dev/video0` 通过 `v4l2_camera` 发布成 ROS 2 话题 `/image_raw`，再用 `rqt_image_view` 查看。

```text
/dev/video0
  → v4l2_camera 节点
  → /image_raw（sensor_msgs/msg/Image）
  → rqt_image_view
```

## 第 0 步：确认相机还在

WSL 重启后，USB/IP 模块和 attach 会掉。先执行：

```bash
ls -l /dev/video0
```

逐行解释：

- `ls -l`：列出文件详情。
- `/dev/video0`：彩色摄像头节点。

如果没有这个文件：

```bash
sudo modprobe usbip_core
sudo modprobe vhci_hcd
```

逐行解释：

- `sudo modprobe usbip_core`：加载 USB/IP 核心。
- `sudo modprobe vhci_hcd`：加载虚拟 USB 主机控制器。

然后在 Windows 管理员 PowerShell：

```powershell
usbipd attach --wsl --busid 2-4
```

逐行解释：

- `usbipd attach`：把设备接到 WSL。
- `--wsl`：目标是 WSL。
- `--busid 2-4`：相机的 BUSID。

## 第 1 步：安装 ROS 2 相机包

```bash
sudo apt update
sudo apt install -y ros-jazzy-v4l2-camera ros-jazzy-rqt-image-view
```

逐行解释：

- `sudo apt update`：刷新软件源。
- `sudo apt install -y`：自动确认安装。
- `ros-jazzy-v4l2-camera`：V4L2 相机 ROS 2 驱动。
- `ros-jazzy-rqt-image-view`：ROS 2 图像查看工具。

## 第 2 步：启动相机节点

终端 A：

```bash
deactivate
source /opt/ros/jazzy/setup.bash
ros2 run v4l2_camera v4l2_camera_node
```

逐行解释：

- `deactivate`：如果还在 venv，先退出。
- `source /opt/ros/jazzy/setup.bash`：加载 ROS 2。
- `ros2 run`：运行节点。
- `v4l2_camera`：包名。
- `v4l2_camera_node`：节点名。

默认会打开 `/dev/video0`，发布 `/image_raw` 和 `/camera_info`。

## 第 3 步：确认话题

终端 B：

```bash
deactivate
source /opt/ros/jazzy/setup.bash
ros2 topic list
ros2 topic hz /image_raw
```

逐行解释：

- `ros2 topic list`：应看到 `/image_raw`。
- `ros2 topic hz /image_raw`：查看图像发布频率。

## 第 4 步：查看图像

终端 B：

```bash
ros2 run rqt_image_view rqt_image_view
```

逐行解释：

- `ros2 run`：运行节点。
- `rqt_image_view`：包名和节点名相同。
- 在窗口左上角选择 `/image_raw`。

## 如果画面绿色

用 MJPG 重新启动相机节点：

```bash
ros2 run v4l2_camera v4l2_camera_node --ros-args -p video_device:=/dev/video0 -p image_size:="[1280,720]" -p pixel_format:=MJPG
```

逐行解释：

- `--ros-args`：后面是 ROS 2 参数。
- `-p video_device:=/dev/video0`：指定相机节点。
- `-p image_size:="[1280,720]"`：指定分辨率数组。
- `-p pixel_format:=MJPG`：指定 MJPG 像素格式。

## 排错

- 没有 `/image_raw`：看终端 A 的报错。
- `/image_raw` 有但 rqt 没图：在 rqt 里手动选择话题。
- 画面绿色：加 MJPG 参数。
- `/dev/video0` 不存在：回到第 0 步恢复 USB/IP。

## rqt_image_view 报 No module named 'yaml'

这通常不是 ROS 2 没装好，而是当前终端用了 **venv 的 Python**。

先确认：

~~~bash
echo "$VIRTUAL_ENV"
which python3
python3 -c "import sys; print(sys.executable)"
~~~

逐行解释：

- `echo "$VIRTUAL_ENV"`：如果输出 `/home/stbxy/robot-venv`，说明 venv 还激活着。
- `which python3`：看当前用的是哪个 Python。
- `python3 -c ...`：打印 Python 解释器的真实路径。

如果指向 `robot-venv`，退出：

~~~bash
deactivate
~~~

逐行解释：

- `deactivate`：退出 venv，回到系统 Python。

然后重新加载 ROS 2：

~~~bash
source /opt/ros/jazzy/setup.bash
ros2 run rqt_image_view rqt_image_view
~~~

逐行解释：

- `source ...`：加载 ROS 2 环境。
- `ros2 run ...`：启动图像查看器。

如果系统 Python 仍缺 yaml：

~~~bash
sudo apt install -y python3-yaml
~~~

逐行解释：

- `python3-yaml`：系统 Python 的 YAML 模块，rqt 需要它。

> 最稳妥的方法：新开一个 Ubuntu 终端，不要激活 venv，直接 `source /opt/ros/jazzy/setup.bash`，再运行 rqt。
## 出处

- v4l2_camera：<https://github.com/ros-drivers/v4l2_camera>
- rqt_image_view：<https://github.com/ros-visualization/rqt_image_view>
- ROS 2 Jazzy 教程：<https://docs.ros.org/en/jazzy/Tutorials.html>
