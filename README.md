# Air Maestro · 空手指挥家

用普通摄像头指挥一支六声部乐团。左右或上下挥手改变速度，抬高手腕增强音量，竖起食指选择加入或退出的乐器。识别和声音合成都在本机完成。

**[下载 Windows 免安装版](https://github.com/1NGRAVE/Air-maestro/releases/download/v1.0.0/Air-Maestro-1.0.0-Windows-x64.zip)**　·　[1080p 演示视频](https://github.com/1NGRAVE/Air-maestro/releases/download/v1.0.0/Air-Maestro-1.0.0-Demo-1080p.mp4)　·　[完整源码与资源](https://github.com/1NGRAVE/Air-maestro/releases/download/v1.0.0/Air-Maestro-1.0.0-Source-with-assets.zip)　·　[版本记录](CHANGELOG.md)

![Air Maestro 运行界面，左侧为手部关键点，右侧为节拍和六声部谱轨](docs/conduct.png)

*界面使用 MediaPipe 示例图演示骨架叠加。视频展示模拟挥拍驱动的演奏。*

## 开始演奏

在 Windows x64 上，将免安装版完整解压到可写的英文短路径，例如 `D:\Show`，打开其中的 `Air-Maestro` 文件夹。便携版自带 Python、模型、音色和分轨。

| 双击 | 用途 |
|---|---|
| `Air-Maestro.cmd` | 窗口启动，使用摄像头指挥 |
| `Projector.cmd` | 全屏展示，原生 1920×1080 |
| `Demo.cmd` | 无需摄像头，回放约 24.5 秒的演奏示例 |

第一次使用建议先按 **C** 校准。想试合奏，可以先用弦乐和钢琴起拍，等速度稳定后比剪刀手，让木管、铜管、打击与贝斯一起加入。

| 动作 | 演奏效果 |
|---|---|
| 竖拇指 / 握拳 | 起拍 / 两拍渐弱结束，也可用空格键 |
| 手腕上下或左右往返 | 一次往返算一拍，连续挥两拍开始跟随，范围 50–130 BPM |
| 抬高或放低手腕 | 在校准的舒适区调节力度，放低后仍保留基础音量 |
| 竖食指，移动掌心 | 在中央六宫格内停留约 0.38 秒切换声部。也可以点击谱轨或按 1–6 |
| 拇指朝下 / 剪刀手 | 关闭选中声部 / 单人模式下全部加入 |

按 **H** 查看指南，**M** 切换单双人，**F** 切换全屏。演奏结束后按 **Tab** 查看回顾，按 **S** 保存控制数据。记录不包含摄像头画面或麦克风音频。

[声部选择](docs/selector.png) · [个人校准](docs/calibrate.png) · [手势指南](docs/guide.png) · [演奏回顾](docs/report.png) · [回放示例](docs/demo.png) · [完整操作说明](docs/USAGE.md)

## 从源码运行

使用 Windows x64 和 Python 3.12。想直接拿到完整目录，请下载 [Source-with-assets.zip](https://github.com/1NGRAVE/Air-maestro/releases/download/v1.0.0/Air-Maestro-1.0.0-Source-with-assets.zip)。它已经包含以下命令会恢复的资源，可以跳过克隆和恢复两步。

Git 仓库和 GitHub 自动生成的 Source code 压缩包包含代码、配置、曲谱和测试样例。大型音源、54 条 WAV 分轨、模型及原生库随 Release 发布。先下载同版的任意一个完整 ZIP，再在 PowerShell 中执行以下命令。请把文件路径换成本机的下载位置。

~~~powershell
git clone https://github.com/1NGRAVE/Air-maestro.git
cd Air-maestro
py -3.12 tools\restore_assets.py "D:\Downloads\Air-Maestro-1.0.0-Source-with-assets.zip"
~~~

恢复工具只读取本地压缩包，逐项核对 [61 个资源的 SHA-256](assets/manifest.json)。若本地已有资源与清单不一致，工具会停止，保留本地文件。再次运行 `py -3.12 tools\restore_assets.py` 可离线复核。

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe tools\check_config.py
.\Air-Maestro.cmd
~~~

首次安装依赖需要可用的 Python 包源。应用运行期间不需要联网。已有 Windows 免安装版时，也可将其中的 `runtime` 复制到源码根目录，与 `ma` 并列，直接运行。

## 目录与实现

| 目录 | 内容 |
|---|---|
| [ma/vision](ma/vision) 与 [ma/io](ma/io) | 摄像头与视频输入、MediaPipe 识别、21 点手部骨架、声部选择 |
| [ma/control](ma/control) | 个人校准、挥拍周期估计、音量与指挥状态 |
| [ma/audio](ma/audio) | 音符调度、FluidSynth 实时合成、预渲染和正弦波备用后端 |
| [ma/ui](ma/ui) | Pygame 界面、全屏显示、谱轨、校准和回顾 |
| [assets](assets) 与 [config](config) | MIDI 与 JSON 曲谱、演奏样例、资源清单、三份 YAML 配置 |
| [tests](tests)、[tools](tools) 与 [data/synthetic](data/synthetic) | 自动化测试、构建及评测工具、合成轨迹 |
| [docs](docs) 与 [licenses](licenses) | 使用说明、截图、测量结果及第三方许可 |

## 验证与限制

v1.0.0 的便携包解压验证通过 69 项自动化测试和 252 项配置检查。打包时可在已准备好的开发环境中运行 `.\.venv\Scripts\python.exe tools\package.py --verify`。

[实测记录](docs/benchmarks/README.md) 区分了界面帧率、摄像头有效帧率以及模拟起拍延迟。测试机的界面约为 60 FPS，但该次相机有效输入约 10 FPS，未达到 25 FPS 的目标。演出前请在实际设备上确认光照、跟拍和声音输出。

第三方组件和素材来源见 [资源说明](licenses/NOTICE.md) 与 [SoundFont 许可](assets/sf/LICENSE.txt)。
