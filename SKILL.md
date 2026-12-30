---
name: 奔驰拆解
description: >-
  奔驰/奥迪范式「品牌几何一笔描线 × 全 AI 商业大片 × 3D 拉丝金属定版」4K 品牌宣传片全流程独立自包含工作流。
  覆盖参数化矢量 Logo 重建、双几何路线（Route 1 单圆 360° 锁圆 / Route 2 相切多圆 C¹ 闭合欧拉 S 波拉远归位）、
  严格恒速无顿挫描线、2K 定制商业定妆图（Nano Banana）→ 1080p 锁机位真动态视频（Google Flow Veo / Kling）、
  亚像素漂移与脉动选段校准、零停顿 C¹ 单星芒闭合转 3D 金属片尾、窗口化 0.000 RGB 无裁切星芒及 5 关强制视觉质检。
  当用户提到“奔驰拆解”、“奔驰风格”、“奥迪风格”、“品牌几何大片”、“一笔描线宣传片”、“自然与工业圆弧卡位”、“Logo 拆解大片”或需要为任意品牌 Logo 制作 25–30 秒 4K 商业概念宣传片时使用。
---

# 奔驰拆解（品牌几何一笔描线 × 全 AI 商业大片 · 4K 工作流）

本 Skill 沉淀自奔驰 / 奥迪 / 邦德激光（`bodor`）实战标杆项目（27.13s / `3840×2160` 30fps 母版），是一套 **100% 独立自包含、零外部框架依赖** 的品牌概念大片生产流水线。核心视觉母语：**用自然奇观与高定工业的真实圆形主体，承接恒速一笔发光描线，最终在闭合瞬间无缝蜕变为 3D 倒角拉丝金属品牌徽标。**

---

## 一、双几何路线选择（开工第一步先锁定）

| 维度 | Route 1：单圆 360° 锁圆 | Route 2：相切多圆 C¹ 闭合欧拉 S 波（默认推荐） |
| :--- | :--- | :--- |
| **适用 Logo** | 单圆徽标 / 三叉星 / 居中圆标（奔驰范式） | 多圆横排字标 / 奥运五环 / 奥迪四环 / `bodor` 等 |
| **宏观几何** | 正中单圆直径锁死 `0.35 × H`，一笔 360° 顺时针连续推进 | 4 个等径相切圆（外径 `0.34 × H`，`dx = 2·r_mid`），总弧长 `1440°` **零折角、零横桥、零空圈** |
| **拉远归位** | 直接过渡至激光切圆/实景与金属定版 | `ease_in_out_sine` 丝滑拉远 `1.92693×H → 0.60×H`，过渡到真实字偶间距并生长竖笔/弧肩，再恒速绘制 `0.60×H` 外圆 `0°→360°` |
| **收官定版** | 闪回/光环脉冲 → 3D 金属徽标定版 | `f=OUTER_DONE_F` 零停顿接管同一颗单星芒顺时针 C¹ 滑过 12 点，地球淡出、`0.60×H → 0.42×H` 蜕变 3D 金属徽标 |

详细数学公式、弧表与恒速断言见：[references/geometry-and-kinematics.md](./references/geometry-and-kinematics.md)。

---

## 二、六关防返工标准流水线（Gate 0 → Gate 5）

### Gate 0：矢量 Logo 1:1 重建与时间轴/BGM 锁定
1. 严禁直接放大低清位图 Logo 或强抠蓝底。必须基于原图拟合参数化纯矢量 `SVG`（外圆 + 内部几何字标），经无头浏览器无损导出 `2048×2048` 透明底 PNG，并用红青误差图核验 IoU。
2. 锁定帧率 `30fps`、目标总时长（典型 `26–28s` / `784–814` 帧）、BGM 音轨与分镜主题词（每镜 2 字中文 + 极简大写英文）。
3. 可直接克隆 [examples/bodor_v3_blueprint.json](./examples/bodor_v3_blueprint.json) 作为新品牌项目蓝图起点。

### Gate 1：2K 商业定妆图生成 + 严格满铺锁圆 + 自动视觉质检
1. 用 `image-generator`（Nano Banana）生成全套 16:9 2K 商业摄影定妆图（`shot_01..09.png`），**严禁复用模糊低清图库素材**。
2. 编写 `lock_config.json` 记录每张图的圆心与半径 `(cx, cy, r)`；使用 `scripts/geometry_core.py` 的 `warp_circle_lock` 强制断言 **100% 全出血满铺（零黑边、零高斯模糊补边）**，仅深空地球等纯黑宇宙镜头启用 `space_black=True`。
3. 导出带真实白色发光描线 + 青色 QA 参考圈的 `3×3` 总览拼图，**必跑 `local-vision-qa` 看图脚本**逐格核验主体端正、无反字/数字乱码、无杂乱网格、弧线精准贴合圆缘；不通过先重生成，再展示给用户拍板。

### Gate 2：导出纯净 1080p 首帧 → AI 锁机位真动态视频
1. 导出 **无描线、无青圈、无字幕、无压暗渐变** 的纯净 `1920×1080` 首帧 PNG（`flow_inputs/`）。
2. 送入 Google Flow Veo / 可灵 Kling 生成 8s **绝对三脚架固定机位（locked-off static camera）** 的 1080p 真动态视频（`assets/v3_videos/shot_01..09.mp4`）。
3. 各类镜头防踩坑提示词铁律（机械表禁用 `escapement`/`120fps`、高空航拍必带宏观动体、环形烟花禁加暗楔遮罩等）详见：[references/ai-cinema-prompt-and-flow-guide.md](./references/ai-cinema-prompt-and-flow-guide.md)。

### Gate 3：8s 素材体检、最佳 `t_start` 选段与亚像素防漂移校准
运行内置校准工具扫描每段 8s 视频：
```powershell
python "C:\Users\017421\.gemini\config\skills\benz-deconstruct\scripts\calibrate_clip_drift.py" `
  --video "<shot_01.mp4>" --ref "<flow_input_01.png>" `
  --cx 500.6 --cy 540.0 --r 153.1 --t-start 5.40 --dur 2.20 `
  --scan-grid "<scratch>/s01_8s_grid.png" --shake-scan
```
- **避开遮挡与眨眼**：如日食前段厚云扫过 → 切后段 `t_start=5.40s`（留轻薄云丝后彻底通透）；黑豹闭眼眨眼 → 切 `t_start=2.00s`；
- **卡准呼吸脉动**：如水母伞盖由小放大 → 纯换时间段 `t_start=0.35s`（零缩放，展开瞬间恰与白弧重合）；
- **剔除高频发抖**：机械/齿轮镜头用 `--shake-scan` 选出 `step_std < 0.15px`、`d2/d1 > 1.3` 的丝滑旋转窗口（例：陀飞轮 `t_start=4.50s`）；
- **线性漂移与推拉抵消**：按输出标定 `(dx0, vx, dy0, vy, s_fix, zoom_rate)` 并保证全程 `FB=True` 四边满铺。

### Gate 4：恒速合成引擎 720p 预览小样 + 关键帧核验
- 基于 `scripts/geometry_core.py`（`LockedFlowVideoSource`、`ContinuousMetallicFinaleRenderer`、`verify_constant_speed_kinematics`）编写项目合成脚本，先跑 `--verify-only` 确认恒速与 C¹ 连续断言全过，再渲染 `1280×720` 30fps 预览片。
- 对 `p1 → p2` 结尾衔接（`3×3`）、关键镜（`2×3`）与修改镜做 `vision_inspect.py` 复核（**单次 1 图，`--max-dim 1400`**），交由用户审片拍板。

### Gate 5：4K 母版终渲 + 原生裁切终审质检
1. 先确认磁盘可用空间 ≥ `3 GB` 及 4K `--verify-only` 全过。
2. 以 `3840×2160`、`30fps`、`H.264 High`、`CRF 16`、`medium`、`AAC 192k`、`+faststart` 导出终版（CPU 渲染 814 帧约 `25–35 分钟`，`NotificationTimeoutSeconds: 600`，**健康推进中严禁 kill**）。
3. 跑强制 4K 审计脚本：
   ```powershell
   python "C:\Users\017421\.gemini\config\skills\benz-deconstruct\scripts\audit_4k_master.py" `
     --mp4 "<bodor_v3_master_4k.mp4>" --out-dir "<output/_qa_4k>" `
     --finale-frame 765 --handoff-frames "665,670,674,680,688,696,706,725,765" `
     --keyshot-frames "S01:45,S02:96,S04:215,S05:305,S07:435,S08:545"
   ```
4. 对生成的 `qa_4k_finale_crop.png`、`qa_4k_p1_to_p2_3x3.png`、`qa_4k_keyshots_2x3.png` 逐张调用 `vision_inspect.py` 终审，如实汇报发现并修复任何接缝/裁切缺陷后交付最终 `file:///` 链接。完整操作细则见 [references/qa-and-calibration-runbook.md](./references/qa-and-calibration-runbook.md)。

---

## 三、七条实战血泪铁律

1. **严格恒速零顿挫**：宏观 S 波与外圈一律按等角速度推进（实测 `CV < 0.005%`），严禁逐段 ease-in-out 刹停感；拉远归位边界跳变必须 `< 0.5px`（标杆 `0.0000px`）。
2. **零黑边、零高斯模糊补边**：所有实景/航拍镜头强制满铺断言 `FB=True`，仅宇宙纯黑镜头允许径向淡入 `#000000`。
3. **零半圆暗罩割缝**：环形烟花/发光圆环切换镜必须整圈 `360°` 柔和渐显，**绝不用暗色楔形遮罩挡住未画的一半**（会露出刺眼的 12 点钟垂直割缝）。
4. **C¹ 零停顿单星芒闭合转定版**：`FINALE_START_F = OUTER_DONE_F`（零黑停帧），闭合瞬间同一颗星芒以匹配外圈的角速度顺时针无缝滑过 12 点钟（零消失、零跳回、零双星芒），背景地球同步淡出，圆环立即缩小并 morph 为 3D 金属徽标。
5. **窗口化星芒防 4K 裁切框**：严禁用过小的 `rad_px = 9.5s / 10.5s` 截断长十字星芒和外晕（4K 下会产生 `+41~54 RGB` 方形硬框）。**必须使用 `rad_px = ceil(24*s)` + `win = 1 - smoothstep(0.58, 0.98, r/rad_px)`**（边界阶跃精确 `0.0000 RGB`），且在全画幅补丁上叠加星芒以免拖慢 SDF 循环。
6. **周期性无缝冷银细雾**：片尾烟雾严禁用普通双三次噪声 + `np.roll`，必须用 `map_coordinates(..., order=3, mode='grid-wrap')` 生成严格周期平铺的 fBm 纹理（左右/上下接缝 `< 0.08`）。
7. **像素实证红线**：`read_file` 返回 `omitted: unavailable` 时严禁盲猜画面；任何一关交付前必须经 `vision_inspect.py` 实看像素 + 4K 原生中心特写复核。

---

## 四、目录与配套资产

- **参考手册**
  - [references/geometry-and-kinematics.md](./references/geometry-and-kinematics.md) — 双几何路线数学、恒速断言、C¹ 衔接与无裁切星芒公式
  - [references/ai-cinema-prompt-and-flow-guide.md](./references/ai-cinema-prompt-and-flow-guide.md) — 2K 定妆图与 Google Flow Veo / Kling 提示词防踩坑指南
  - [references/qa-and-calibration-runbook.md](./references/qa-and-calibration-runbook.md) — 五关视觉质检、漂移/抖动标定、4K 终审与 Windows 环境避坑
- **可复用独立脚本**
  - [scripts/geometry_core.py](./scripts/geometry_core.py) — 零依赖核心引擎（SDF 描线、0.000 RGB 窗口化星芒、满铺锁圆、Flow 解码稳像、3 套金属色板 3D 定版渲染器、运动学自检）
  - [scripts/calibrate_clip_drift.py](./scripts/calibrate_clip_drift.py) — 8s 素材 ECC/相位漂移、震颤窗口扫描、HSV/Kasa 圆拟合与 `4×4` 青圈选段图
  - [scripts/audit_4k_master.py](./scripts/audit_4k_master.py) — `ffprobe` 参数校验、4K 原生特写/衔接/关键镜抽帧拼图与边缘阶跃检查
- **实战蓝图模板**
  - [examples/bodor_v3_blueprint.json](./examples/bodor_v3_blueprint.json) — 已验收通过的 `bodor` 27.13s 4K 终版全参数快照
