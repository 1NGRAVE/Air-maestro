# Air Maestro 工程交付记录

## 1.0.0 · 1080p 课堂发布版

- 保持演奏布局，界面按 1920×1080 绘制。字体与控件按物理像素渲染，校验了全高清屏幕与画布逐像素一致。F 切换全屏，小屏和其他比例居中显示。
- 加入 Projector.cmd 全屏入口与 Demo.cmd 离线示例。示例取自合成手腕轨迹，回放时显示节拍和力度曲线。没有保存现场摄像头画面。
- 摄像头优先采集高清画面，检查重复帧。高清模式低于目标时尝试标清。手部检测与显示共用中央 4:3 构图，模型输入宽度限制为 640，预览保留原始细节。
- 为满足课堂快速起拍的目标，给竖拇指单独设置了 60 毫秒最短保持，仍需连续三帧确认、松手后才能再次触发。原先 300 毫秒的通用门槛仍适用于握拳。声部和节奏逻辑不变。
- 源码与便携版附 README.md、第三方许可、曲谱、54 条预渲染分轨、模型和测试。便携版使用 tools/package.py --verify 构建并解压验证。
- 早期资料中关于四声部、屏幕边缘选区、绘画主题和旧版截图的说明仅对应当时版本。正式版操作以 README.md 为准。

## 0.3.0 · 演奏界面（历史记录）

沿用原来的启动方式和乐曲。待机和演奏共用一个工作区，左侧显示手势，右侧是节拍与六个声部。去掉了旧版油画、唱片和多色卡片。布局参考 [Pilot 的声部监视器](https://github.com/hundredrabbits/Pilot) 和 [Lofi 的简洁操作设计](https://github.com/dvx/lofi)。界面由 Pygame 在本地绘制。

- 现在可以在起拍前点击声部行或按 1–6 选好声部。待机时用这些控件会保留最后一个声部。演奏时仍可全部关闭。
- 右侧谱面按实际音高、起拍位置和时值绘制。黑色代表启用，灰色代表关闭，竖线指示当前播放位置。手势、声音合成和曲谱未改动。
- 结束后点击底部的演奏回顾或按 Tab。回顾的力度曲线包含结束时的渐弱，演奏力度统计单独计算。按 H 查看手势与快捷键，按 D 查看调试信息和音频后端。
- 用 tools/ui_check.py 检查待机、校准、演奏、回顾、手势指南、六声部开关和不同宽高比的鼠标操作。docs 中的画面来自自带的离线样图和脚本驱动的演奏状态。

## 0.2.0 · 暮色睡莲（历史记录）

启动方式保持不变，双击 Air-Maestro.cmd。便携包需完整解压到英文路径。按 H 查看手势指南，Esc 关闭指南。以下变更取代 0.1.0 中的四声部操作和校准范围。

- 用手腕在画面高度 45% 到 74% 之间调节音量。手放到更低时，演奏力度最低保留 52%，主增益下限为满值的 27.04%。收束与主动关闭所有声部仍能静音。
- 按 C 校准。第一步放松肩膀，让手腕自然停在身前，以此确定个人控制区，宽度为画面高度的 24%。保留旧版个人档案文件，取消旧档案对 BPM 的硬性限幅。
- 上下或左右往返算一拍。检测到两次同向转折后估速，按最近稳定周期跟拍，画面同时显示手势速度和乐团速度。持续挥动时按一个周期的平均高度调音量，停手后维持速度。
- 起拍默认弦乐与钢琴。1 弦乐、2 木管、3 铜管、4 打击、5 钢琴、6 贝斯。直接点击声部或按数字切换。部件仍按原顺序编号，旧录制的四位掩码可回放。
- 竖食指显示中央两列三排选区，移动掌心停留约 0.38 秒切换一个声部。松开后可再选。拇指向下只执行关闭。双人模式中左侧控制 1、3、5，右侧控制 2、4、6。单人剪刀手全部加入。
- 六声部均有每小节独立谱面。生成 MIDI、JSON 及 54 条 WAV 分轨。预渲染后端仍在小节边界按 10 BPM 档位变速。默认 FluidSynth 按拍实时调度。
- 新增原创睡莲池油画、选区进度与声部反馈、手势指南和六声部回顾。界面灵感来自 [YesPlayMusic](https://github.com/qier222/YesPlayMusic)、[Nuclear](https://github.com/nukeop/nuclear) 与 [Catppuccin](https://github.com/catppuccin/palette)。本地素材在 assets/art，运行中不发起网络请求。
- 执行 tools/performance_check.py 可复现实时时序的合成轨迹测试、六声部音量下限和试听渲染，结果保存在 outputs/v2-measurements.json 与 outputs/evening-pond-v2.wav。测试不替代真人舒适度评价。画面截图使用项目自带的样例图片和脚本驱动的界面状态。

## 2026-12-18 · 0.1.0（历史记录）

在本机用 Air-Maestro.cmd 启动。便携版将整个 ZIP 解压到英文目录后，双击其中的同名文件。运行时不联网。键盘模式用 run.ps1 --no-camera，视频输入用 run.ps1 --video 文件名，也可把视频拖入窗口。

| 阶段 | 已实现 | 工程检查 |
|---|---|---|
| T1 | CLI、配置读取、日志、§4 冻结接口 | python -m ma --help |
| T2 | Windows 摄像头、视频、重连、本地 MediaPipe、21 点骨架 | docs/idle.png、test_camera、test_vision |
| T3 | 左右手槽、手腕运动、短时丢手外推、轨迹 | test_features、test_pipeline |
| T4 | 8 类手势到意图的映射、连续帧确认、保持与单次触发 | test_mapping、test_pipeline |
| T5 | 低通滤波、抗尖刺、峰间距中位数、连续力度 | tools/beat_check.py、test_tempo |
| T6 | 音频样本时钟、提前排程、相位校正、速率限制和紧急静音 | test_scheduler、test_integration |
| T7 | FluidSynth、九档四声部 WAV 缓存、正弦后端、自动降级 | python -m ma.audio.backends.probe、test_backends |
| T8 | 六种指挥意图、声部分区、两拍收束、快速下压与合手 | test_pipeline、test_integration |
| T9 | 三栏指挥界面、音频相位驱动的节拍环、力度与声部状态 | docs/conduct.png |
| T10 | 待机、校准、演奏报告、键盘操作、双人分区与 JSONL 回放 | docs/calibrate.png、docs/report.png、tools/ui_check.py |
| T11 | 处理延迟分段统计、首帧优化、过载时降低渲染频率 | tools/live_check.py、tools/bench_latency.py |
| T12 | 检测稳定性回归与两种触发方式对比工具 | tools/compare_triggers.py，真实样本验收待团队完成 |
| T13 | 开发侧测试、硬件冒烟、故障模拟与修复 | python -m pytest -q，正式 16 项验收另计 |
| T14 | 启动器、便携包、解压后独立运行检查 | tools/package.py --verify |

### 操作

- 竖拇指或快速下压起拍，抬手增强力度，挥动调速，握拳或双手收拢后两拍收束。
- 食指向上，在画面横向四个分区保持可切换相应声部。拇指向下关闭该声部。剪刀手开启全奏。
- Space 起拍或收束，1–4 切换声部，R 重置，C 校准，M 在待机时切换双人分区，D 调试，F 全屏，Esc 返回或退出。
- 收束完成后按 Tab 查看演奏回顾，S 保存到 outputs/recordings。用 run.ps1 --replay 文件名回放。保存内容为控制参数，不含摄像头图像。
- 双人模式按画面左右区各选一只手，各管两个声部。右区优先提供全局速度和力度。硬件缺失时可以使用键盘。

### 技术说明

- timing.yaml 仅追加 runtime 运行参数，保留原配置键和最短保持时间。识别类别随同一帧的 HandFrame 单独传递，未改变冻结字段。
- 采用相机向下为正的 y 轴，击拍对应极大值。调度器通过声卡输出回调中的已渲染样本计时。预渲染模式仅在小节边界切换速度。
- bench_latency.py 默认用样例图做真实推理，注入起拍标签以单独评估防抖与调度。--live 用真人测试。设备缓冲、声学传播不计入程序派发时间。原配置 300 ms 保持与起拍全过程 200 ms 目标有冲突。
- live_check.py 使用真实摄像头、离屏渲染与真实音频输出流，发送声卡前静音。ui_check.py 截图来自自带图片与脚本输入。stress_audio.py 在合成与峰值统计后静音，不能代替听感验收。
- 参考 [MediaPipe GestureRecognizer](https://github.com/google-ai-edge/mediapipe-samples/blob/main/examples/gesture_recognizer/raspberry_pi/recognize.py) 和 [关键点与轨迹示例](https://github.com/kinivi/hand-gesture-recognition-mediapipe)。本项目使用本地 Tasks VIDEO 推理与自有指挥映射。
