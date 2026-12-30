# 奔驰拆解（`benz-deconstruct`）

原创 **100% 独立自包含** 的品牌几何一笔描线 × 全 AI 商业大片 × 3D 拉丝金属定版 **4K 品牌宣传片 Skill**（基于本机 Python `numpy + scipy + cv2 + PIL + ffmpeg`，零 Remotion 依赖，零外部付费引擎绑定）。

> **四支柱视频生产矩阵**：
> - `relation-edit-workflow`（**视频工作流**）：口播解说 / 深度宣传片（人声语义与逻辑关系轴）
> - `continuous-take`（**一镜到底**）：连续单世界发布片 / UI Reel（空间因果与跨镜承接轴）
> - `commercial-stomp`（**商业快闪**）：高能混剪 / 白桦林空间快剪（音乐卡点与节奏轴）
> - **`benz-deconstruct`（奔驰拆解）**：25–30s 品牌 Logo 几何同构 × 全 AI 商业大片 × 3D 拉丝金属定版（**品牌几何一笔描线轴**）

---

## 目录结构

```text
benz-deconstruct/
├── SKILL.md                                     # 主工作流协议（双几何路线 + Gate 0→5 + 7 条铁律）
├── README.md                                    # 项目概览与使用说明
├── .gitignore
├── references/
│   ├── geometry-and-kinematics.md               # Route 1/2 数学、1440° C¹ 欧拉 S 波、恒速断言与 0.0000 RGB 窗口化星芒
│   ├── ai-cinema-prompt-and-flow-guide.md       # 2K 定妆图规范与 Google Flow Veo / Kling 提示词防踩坑指南
│   └── qa-and-calibration-runbook.md            # 五关视觉质检、漂移/抖动标定、4K 终审与 Windows 运维避坑
├── scripts/
│   ├── geometry_core.py                         # 零依赖核心引擎（SDF 描线、无裁切星芒、满铺锁圆、Flow 稳像、3 套金属色板 3D 定版）
│   ├── calibrate_clip_drift.py                  # 8s 素材 4×4 青圈选段图、phaseCorrelate 抖动扫描与 ECC 漂移/缩放标定
│   └── audit_4k_master.py                       # ffprobe 参数校验、4K 原生片尾特写 / p1→p2 衔接 / 关键镜抽帧与星芒边界审计
└── examples/
    └── bodor_v3_blueprint.json                  # 已终审通过的 BODOR 27.13s 4K 母版全参数蓝图快照
```

---

## 常用命令行工具

```powershell
# 1) 核心引擎自检（校验 4K 0.0000 RGB 星芒边界、周期 fBm 无缝性、3D 金属片尾渲染）
python -B scripts/geometry_core.py --self-test

# 2) 扫描 8s AI 动态素材漂移、抖动窗口（step_std / d2/d1）与满铺 s_fix
python -B scripts/calibrate_clip_drift.py `
  --video shot_01.mp4 --ref flow_v2_shot_01.png `
  --cx 500.6 --cy 540.0 --r 153.1 --t-start 5.40 --dur 2.20 `
  --scan-grid s01_grid.png --shake-scan

# 3) 4K 母版终审（ffprobe + 原生中心特写 + p1→p2 衔接 3×3 + 关键镜 2×3 + 星芒边界审计）
python -B scripts/audit_4k_master.py `
  --mp4 bodor_v3_master_4k.mp4 --out-dir _qa_4k `
  --finale-frame 765 --handoff-frames "665,670,674,680,688,696,706,725,765" `
  --keyshot-frames "S01:45,S02:96,S04:215,S05:305,S07:435,S08:545"
```

---

## 实战验收基准（`bodor_v3_master_4k.mp4`）

| 验收项 | 实测指标 |
| :--- | :--- |
| **成片规格** | `3840×2160`（`yuv420p`）/ `30 fps` / `27.133s`（`813` 视频帧）/ `125.88 MB` |
| **视频 / 音频编码** | `H.264 High`（`38.76 Mbps`, `CRF 16`, `+faststart`）+ `AAC LC` `44.1kHz` 立体声 `191.9 kbps` |
| **恒速描线 (`CV`)** | 宏段 1440° S 波 **`0.0008%`** · 大外圆 360° **`0.0000%`** |
| **几何 / C¹ 连续性** | `f=462` 跳变 **`0.0000px`** · `f=670` 单星芒 `ang=0.00°`, `ω: 2.1687°/f → 2.1653°/f` |
| **4K 星芒边界阶跃** | 窗口化 `rad_px=24s` 理论边界 **`0.0000 RGB`**（实片复测 `0.00–0.29 RGB`，零方形裁切框） |
| **周期平铺细雾接缝** | `X = 0.0139`, `Y = 0.0210`（严格 `grid-wrap`，零滚动接缝） |
