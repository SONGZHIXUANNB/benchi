# 五关视觉质检、漂移标定与 Windows 运维手册

---

## 一、五关强制视觉质检（`local-vision-qa`）

每次使用 `read_file` 读取本地图返回 `omitted: unavailable` 或需要验收静帧/视频时，**严禁靠代码或坐标盲猜**，必须调用全局脚本：
```powershell
python "C:\Users\017421\.gemini\config\skills\local-vision-qa\scripts\vision_inspect.py" "<file_path>" --max-dim 1400 --prompt "<具体核验维度>"
```
**传输稳定性铁律**：每次仅传 **1 张图** 且加 `--max-dim 1400`，避免代理环境下多图大包导致 `WriteTimeout / ReadTimeout`。

| 关卡 | 质检对象 | 必查维度 |
| :---: | :--- | :--- |
| **QA-1** | Gate 1 `3×3` 定妆总览 + 单镜 | 方向端正（绝不倒置）、无反字/数字乱码、无杂乱网格、无黑边/模糊填充、白弧与青圈精准贴合主体圆缘 |
| **QA-2** | Gate 2 纯净 `1920×1080` 首帧拼图 | 零描线、零青圈、零字幕、零暗角/水印、构图居中无裁切 |
| **QA-3** | Gate 3 8s 原片 `4×4` 网格 + 局部特写 | 选出无云遮/无眨眼/动感强/脉动相位佳的 `t_start`；机械镜核验 `step_std`、`d2/d1` 确认真旋转不发抖 |
| **QA-4** | Gate 4 720p 预览片（`p1→p2 3×3` + 关键镜 + 12 帧扫查） | 单星芒顺时针 C¹ 无断连、无 12 点暗罩割缝、满铺无黑边、中英文字幕清晰无遮挡 |
| **QA-5** | Gate 5 **4K 母版终审**（`audit_4k_master.py`） | 必看 **`qa_4k_finale_crop.png` 原生中心特写**（专抓 720p 容易漏掉的星芒方形裁切框、锯齿与雾气接缝）、`qa_4k_p1_to_p2_3x3.png`、`qa_4k_keyshots_2x3.png` 与 `ffprobe` 编码参数 |

---

## 二、亚像素漂移与抖动标定（`scripts/calibrate_clip_drift.py`）

### 常用命令
```powershell
# 1) 标定漂移/缩放 + 输出 8s 4x4 青圈选段图 + 滑窗抖动扫描
python "C:\Users\017421\.gemini\config\skills\benz-deconstruct\scripts\calibrate_clip_drift.py" `
  --video "assets/v3_videos/shot_04.mp4" `
  --ref "assets/v3_keyframes/flow_inputs_v2/flow_v2_shot_04.png" `
  --cx 1419.4 --cy 540.0 --r 153.1 --t-start 0.0 --dur 3.45 `
  --scan-grid "scratch/shot04_8s.png" --shake-scan

# 2) 指定 t_start 复测推荐 FLOW_CLIP_PROFILES 与满铺最小放大倍率
python "C:\Users\017421\.gemini\config\skills\benz-deconstruct\scripts\calibrate_clip_drift.py" `
  --video "assets/v3_videos/shot_01.mp4" `
  --ref "assets/v3_keyframes/flow_inputs_v2/flow_v2_shot_01.png" `
  --cx 500.6 --cy 540.0 --r 153.1 --t-start 5.40 --dur 2.20
```

### 核心判定指标
- **`step_std`（逐帧位移标准差）**：`< 0.15px` 为极稳机位；`> 0.50px` 视为肉眼可见发抖。
- **`d2/d1`（2 帧差 / 1 帧差比值）**：连续顺滑运动应 `> 1.30`（理想 `1.4–1.9`）；若 `< 0.90` 说明视频在做高频往复 ping-pong 震颤！
- **`MAD`（运动能量）**：`> 1.5` 通常说明有明显内部运动，但仍需视觉复核（防止高空镜头颗粒平移混叠造成“假高分”）。
- **`s_fix_min_fb`**：自动计算抵消 `(dx0, vx, dy0, vy, zoom_rate)` 后保证全程 `0px` 黑边的最小缩放倍率（再手动加 `0.002–0.005` 安全余量）。

---

## 三、4K 母版终审与星芒阶跃核验（`scripts/audit_4k_master.py`）

```powershell
python "C:\Users\017421\.gemini\config\skills\benz-deconstruct\scripts\audit_4k_master.py" `
  --mp4 "output/bodor_v3_master_4k.mp4" `
  --out-dir "output/_qa_4k" `
  --finale-frame 765 `
  --handoff-frames "665,670,674,680,688,696,706,725,765" `
  --keyshot-frames "S01:45,S02:96,S04:215,S05:305,S07:435,S08:545"
```
**合格线**：
- 视频流：`3840×2160`，`yuv420p`，`30/1 fps`，`H.264 High`（`CRF 16`, `+faststart`）
- 音频流：`AAC LC`，`44100 Hz` 或 `48000 Hz`，立体声，`~192 kbps`
- 星芒边界阶跃（如传入 `--flare-x --flare-y --flare-frame`）：旧 `r=132` 与新 `r=301` 处（非笔画遮挡侧）跳变应 **`< 1.0 RGB`**（无压缩时为精确 `0.0000 RGB`）。

---

## 四、Windows PowerShell 5.1 与渲染运维避坑

1. **中文路径安全**：`cv2.imread` 在含中文路径（如 `奔驰拆解`）下会静默返回 `None`；读取图片一律用 `PIL.Image.open(...).convert("RGB")`。`cv2.VideoCapture` 可正常读 MP4。
2. **多帧读取性能**：在 H.264 视频上高频调用 `cap.set(CAP_PROP_POS_FRAMES, i)` 会极慢；扫描整段视频时用顺序 `cap.read()`。
3. **PowerShell 5.1 语法**：无 `&&`/`||` 链式符（改用 `;`）；内联 Python 用单引号 here-string `@' ... '@ | python -`，避免引号转义报错。
4. **4K CPU 渲染监控**：`3840×2160` 814 帧在 CPU 上约 `0.4–0.6 fps`（约 `25–35 分钟`）。调用 `run_command` 时务必设 `NotificationTimeoutSeconds: 600`；超时提醒到达时用 `manage_task(status)` 查看帧号是否在稳步前进——**绝不杀掉正在健康推进的 4K 渲染进程**，直接静候系统完成通知即可。
5. **保持原资产只读**：新建项目或回溯对比时，切勿覆写原始矢量、BGM、`02_render_video.py` 或 `_raw_orig/` 备份。
