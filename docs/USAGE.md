# Air Maestro 空手指挥家 1.0.0

Windows x64 · 离线运行 · 1920×1080 · 六声部

## 第一次演奏

1. 将 Windows 便携版完整解压到可写的短英文目录，例如 D:\Show。进入其中的 Air-Maestro 文件夹。不要直接在压缩软件里启动。
2. 双击 Air-Maestro.cmd 进入窗口模式。投影时双击 Projector.cmd。无需另装 Python、模型或音源。
3. 放松肩膀，手掌放在镜头中央。按 C 做三步校准，按 H 查看手势。校准可跳过。
4. 竖拇指或按空格键起拍。左右或上下往返一次算一拍，连续挥两拍，观察手势速度与乐团 BPM。握拳或再按空格键，两拍后渐弱停止。
5. 按 Tab 查看回顾，按 S 保存记录。按 Esc 返回或退出。回放和确认记录时不需要摄像头。

## 对外展示

- 在 Windows 显示设置中选中投影屏，选择 1920×1080。使用扩展桌面时，先把普通窗口移到投影屏，再按 F 全屏。其他比例保留黑边，不拉伸。
- 界面在 1920×1080 下逐像素输出。小屏自动使用可容纳的 16:9 窗口。全屏时 F 可切回窗口。
- 左侧在摄像头画面中央取 4:3 区域，检测与显示同步。显示分辨率与摄像头采集分辨率是两个指标。视频预览的细节取决于设备、对焦与光线。
- 现场先试音。Windows 可能在连接 HDMI 后更换默认输出设备，选好扬声器再启动。按 D 查看调试数据。切换输出后请重启程序。
- 双击 Demo.cmd 可全屏播放约 24.5 秒的模拟演奏，不会打开摄像头。回放结束后按 Tab 可看回顾。需要现场手势时重新打开 Projector.cmd。
- 若投影机或摄像头不可用，可以直接播放完整交接包中的 MP4。它由程序按模拟轨迹渲染，不作为真人识别证据。

## 手势与键盘

|操作|做法|
|---|---|
|控制速度|手腕小幅往返，范围 50–130 BPM。停手后保持速度|
|控制音量|抬高增强，放低减弱。最低演奏力度 52%，主动收束或关闭全部声部仍能静音|
|开关声部|竖起食指，用掌心选中中央六宫格，停留约 0.38 秒。松开后再选。也可点声部行或按数字键|
|只关闭|拇指向下，掌心选中声部|
|全部加入|单人模式下比剪刀手|
|双人|待机时按 M。左侧控制 1、3、5，右侧控制 2、4、6，右手槽优先控制节奏|
|声部编号|1 弦乐、2 木管、3 铜管、4 打击、5 钢琴、6 贝斯|
|恢复|R 重置。演奏时若全部关闭，打开任意声部即可恢复|
|记录|保存为 outputs/recordings/*.jsonl，仅含演奏控制数据，不录制视频或人声|

## 故障排查

- 摄像头黑屏时关闭占用它的会议软件，检查系统相机权限和镜头遮挡。启动时会短暂测帧率。低光、节能或驱动可能让实际输入帧率低于 25，优先改善正面照明或使用外接摄像头。
- 系统先尝试 Media Foundation，无法打开时改用 DirectShow。需要指定其他摄像头时，关闭程序后修改 config/timing.yaml 的 camera.index。
- 若声音异常，可按下方命令指定预渲染后端。预渲染每小节按 10 BPM 档位切换，精细跟拍优先使用 FluidSynth。
- 便携版需要 Windows x64、可用的声音输出和中文字体。目录出现 DLL、模型或路径错误时，先确认已完整解压到英文路径。调试日志在 outputs/run.log。
- 便携版可在目录空白处打开 PowerShell，执行下列任意命令。替换示例文件名时保留双引号。

~~~powershell
.\Air-Maestro.cmd --no-camera
.\Air-Maestro.cmd --fullscreen --duet
.\Air-Maestro.cmd --backend prebaked
.\Air-Maestro.cmd --replay "assets\demo\demo.jsonl"
.\Air-Maestro.cmd --video "D:\Show\hands.mp4"
.\Air-Maestro.cmd --help
~~~

## 继续开发

完整源码目录含模型、音源、预渲染分轨、配置、测试和工具。源码版不带运行时。最快的离线方式是把同版便携包里的 runtime 文件夹放在源码目录中，与 ma 同级。双击 Air-Maestro.cmd。也可以在纯英文目录用 Python 3.12 x64 重建独立环境。

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe tools\check_config.py
.\.venv\Scripts\python.exe tools\ui_check.py
.\.venv\Scripts\python.exe tools\package.py --verify
~~~

初次安装依赖需要可用的包源。只运行便携版无需联网，无需训练或安装 CUDA。tools/export_demo.py 是可选的视频导出工具，额外使用本机 FFmpeg。测试用的摄像头与声卡探测需在具备相应硬件的设备上运行。

源文件入口为 ma/__main__.py。ma/ui 负责绘制和操作，ma/vision 负责识别，ma/control 负责校准和跟拍，ma/audio 负责合成与调度，ma/engine.py 连接控制队列和音频回调。config 下三份 YAML 分别管理应用、时序和映射。当前操作以本说明为准，历史版本差异见 CHANGELOG.md。
