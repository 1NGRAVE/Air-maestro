# v1.0.0 测量说明

所有数据来自同一台 Windows x64 电脑。不同摄像头、机器负载和扬声器缓冲设置会影响结果。

| 文件 | 方法 | 结果 |
|---|---|---|
| [portable-live.json](portable-live.json) | 便携版的真实相机输入，离屏渲染，发送到声卡前静音 | 1920×1080 渲染 60.0 FPS，摄像头有效输入 9.9 FPS，采集至预测 P95 为 11.91 ms，音频欠载 0 次 |
| [measurements.json](measurements.json) | 60 条合成挥拍轨迹，另做音频输出和六声部最低力度测试 | 60、80、100 BPM 的最大估计误差分别为 2.607、3.840、4.722 BPM |
| [latency_fixture.json](latency_fixture.json) | 用样图执行模型推理，模拟竖拇指标签，重复 30 次 | 首帧至程序派发 P95 为 103.58 ms，未包括完整相机曝光与实际扬声器发声 |

摄像头输入未达到 25 FPS 的预期。模拟轨迹能复现控制逻辑，真人识别率和手到声音的物理延迟需在目标设备上另行测量。

## 复现

在项目根目录完成资源恢复和依赖安装后执行以下命令。第一项将临时打开摄像头，后两项使用本地样例。结果写入本地 outputs 目录，该目录不参与 Git 同步。

~~~powershell
.\.venv\Scripts\python.exe tools\live_check.py
.\.venv\Scripts\python.exe tools\performance_check.py
.\.venv\Scripts\python.exe tools\bench_latency.py
~~~
