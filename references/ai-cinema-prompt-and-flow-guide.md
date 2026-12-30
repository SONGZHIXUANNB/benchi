# AI 商业大片定妆图与 Google Flow Veo / Kling 提示词防踩坑指南

---

## 一、Gate 1：2K 定妆图（Nano Banana / `image-generator`）规范

1. **画幅与构图留白**
   - 统一输出 16:9 高清图（推荐 2K `2720×1530`）。
   - **宏观四圆槽位（`bowl_0..3`，目标半径 `r_target ≈ 0.142·H`）**：主体圆半径应落在原图高度 `0.10–0.13·H` 左右，且左右上下留足高质量真实环境延展，确保平移对齐后 `0.85× ≤ scale ≤ 1.35×` 且 **100% 全出血满铺**。
   - **居中大外圆槽位（`outer_60`，目标半径 `r_target ≈ 0.292·H`）**：主体圆置于画面正中，半径约 `0.23–0.33·H`；宇宙地球允许纯黑底，其他实景须满铺环境纹理。
2. **硬性禁用约束（写入 Prompt 负面指令）**
   - 机械/钟表微距：**严禁出现任何阿拉伯数字、罗马数字或英文品牌字样**（防止 AI 生成反字/乱码）。
   - 生物主体（如水母）：显式要求 **正立朝向（upright / bell facing up or dead-on frontal symmetry）**，严禁倒置；圆润伞盖边缘清晰，避免杂乱触须贯穿核心圆弧。
   - 背景纯净度：拒绝廉价赛博网格、HUD 线条、多余光斑、水印与边框。
3. **经典高质感九镜参考搭配（`bodor` V3 实测过审）**
   - `01` 暮蓝满天流云日环食（`bowl_0`）
   - `02` BBC《蓝色星球》风深海发光正圆水母（`bowl_1`）
   - `03` 暗夜薄云冷银高清满月（`bowl_2`）
   - `04` 瑞士高定钛金属镂空陀飞轮，**白弧精准锁黄金色摆轮外圈**（`bowl_3`）
   - `05` 蓝调时刻无人机垂直俯拍城市圆形立交环岛（`bowl_2`）
   - `06` 暗调黑毛琥珀金圆瞳黑豹眼微距（`bowl_1`）
   - `07` 国家地理航拍伯利兹大蓝洞（`bowl_0`）
   - `08` 纯暗空正圆空心金白环形烟花（中心深暗高对比衬纯白 `bodor`，`outer_60`）
   - `09` 深空 4K 蓝色地球日出晨昏线（`outer_60`, `space_black=True`）

---

## 二、Gate 2：纯净 1080p 视频首帧导出规则

送入图生视频模型（Google Flow Veo / Kling）的起始帧 **必须 100% 干净**：
- 按 `lock_config.json` 精准 warp 到 `1920×1080` 目标圆位；
- **严禁** 叠加任何白色描线、青色 QA 圈、中英文字幕、底部压暗 scrim 或调试标签（标签只允许画在独立汇总拼图上）。

---

## 三、Google Flow Veo / Kling 提示词实战防踩坑表

| 镜头类型 | 踩坑现象（实测复盘） | 根因 | 正确解法 / Prompt 写法 |
| :--- | :--- | :--- | :--- |
| **精密机械 / 陀飞轮** | 12Hz 往复抽搐发抖（`d2/d1 = 0.71–0.81`, `step_std = 0.84–1.07px`），或摆轮异常膨胀（`1.075R`） | 在 Veo 3.1 Lite 中写 `"escapement"` / `"120fps"` 会诱发高频锯齿齿轮抖动 | 1) 禁用 `escapement` 和 `120fps`；改写为 *"absolutely locked-off static macro camera, rock-steady watch case and bridges, smooth slow continuous unidirectional clockwise rotation of the golden balance wheel and internal gears, subtle studio specular glint"*。<br>2) 下载后用 `calibrate_clip_drift.py --shake-scan` 挑最稳窗口（如 `t_start=4.50s`，实测 `step_std=0.058px, d2/d1=1.61`）。 |
| **高空航拍海域 / 蓝洞** | 看似有像素变化（实为珊瑚颗粒平移混叠），实际肉眼“完全不动” | 高空视角下写 `"gentle water ripples"` 几乎不可见 | 必须写 **宏观高空可见动体**：*"crashing white surf foam shifting along the reef rim, sweeping dark cloud shadows drifting across turquoise shallows, two tiny white yachts gliding slowly leaving crisp bright V-shaped wakes, locked-off overhead aerial camera"*。 |
| **环形烟花 / 发光圆环** | 12 点钟出现刺眼垂直割缝、左暗右亮 | 用半圆暗色楔形遮罩挡住了未画完的一半 | **彻底去掉暗楔遮罩**，让完整 360° 空心环形烟花自然渐显（`f 504..528`），保留纯净深暗圆心衬托纯白 `bodor`，并在画到一半时长余弦叠化切入地球。 |
| **满天云层 / 日全食** | 某一段厚云刚好挡死日食环或遮住月面 | 8s 视频中云层随机飘动 | **先扫描 8s 拼图再重生成！** 往往无需重新生成，直接切到无遮挡且云流更活跃的时间段（如 `shot_01.mp4` 切 `t_start=5.40s`，开头保留轻薄云丝随后彻底通透）。 |
| **动物眼睛（黑豹）** | 镜头中段闭眼眨眼破坏圆瞳卡位 | AI 自然生理动作 | 切 `t_start=2.00s` 跳过 `t=1.25s` 眨眼帧，保持全程圆瞳张开。 |
| **周期脉动生物（水母）** | 进镜收缩偏小，快出镜才开始放大 | `t_start=0.00s` 未对齐脉动相位 | 用 8s 拼图定位扩张段，微调 `t_start=0.35s`（零缩放方案）让伞盖由小放大并在 `f=82–96` 正好掠过白弧重合；或缩至 `~0.80×` 配深海无缝羽化补边让峰值严丝合缝卡圈。 |
| **高对称俯拍（环岛）** | 肉眼看着“总差一点没对上” | 180° 旋转对称易造成圆心误判 + 隐性推拉漂移 | 用 `calibrate_clip_drift.py` 测漂移 + `zoom_rate`，叠加十字/同心尺 `2×2` 候选图实看对中（例：环岛修正 `dx0=-28, dy0=-28, vx=1.33, s_fix=1.115, zoom_rate=0.01040` 后中心误差 `(+1, +0)px @ 720p`）。 |

### 统一 Flow 机位锁定尾缀（建议每镜都带）
> `Strictly locked-off tripod static camera, zero camera pan, zero tilt, zero zoom, zero shake, circular geometry stays completely fixed in exact screen position, seamless natural internal motion only, photorealistic cinema lighting, no text, no numbers, no logos, no borders, no fade.`

*注：部分 Google Flow 账号仅提供 `Omni 1.2 Flash` 与 `Veo 3.1 - Lite`；生成前先查看当前模型下拉列表，不要强行假设存在 `Quality/Fast`。*
