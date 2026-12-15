# APEX VISUAL 1.0 — 「花开花谢 1.0」无人值守多轮返工编排协议

> **协议代号**：`BLOOM_LOOP_1.0`  
> **执行引擎**：`03_PIXEL_SALIENCY_BLOOM_AUDITOR.py`（Layer 1 静态五专家门禁 + Layer 2 真机无头 Chromium 像素 CV）  
> **裁决退出码**：`0` = `BLOOM 1.0 (ALL GATES PASSED)`（开花放行）｜`2` = `WILT (REJECTED — ROOT REWORK REQUIRED)`（花谢打回，强制根因返工）

---

## 1. 无人值守闭环架构（Unattended Bloom-Wilt Loop）

每一次前端/视觉交付物必须进入「构建 → 双层验收 → 裁决路由 → 根因返工 → 审美权重进化」的无人值守闭环，禁止跳过真机像素渲染直接交付。

```text
[Build / Rework Pass k]
        │
        ▼
[Layer 1: 静态 5 专家视觉门禁] ──(任意一票否决失败)──┐
        │ (9/9 全绿)                                │
        ▼                                           ▼
[Layer 2: Chromium 1440×900 & 390×844]      [WILT (Exit 2)]
[像素显著性 + DOM 碰撞 + 热力图 PNG]         ├─ 按 Gate ID 路由根因修复
        │                                   ├─ 禁止 !important 表面补丁
        ├─(像素/DOM 红线越界)───────────────┘  └─ 更新 Taste Memory 惩罚权重
        │ (全项达标)                                │
        ▼                                           └──► 回到 Pass k+1 (k <= 5)
[BLOOM 1.0 (Exit 0)]
        ├─ 归档 saliency_heatmap.png 与 JSON 裁决单
        └─ 更新 Taste Memory 正向审美权重并放行交付
```

### 编排硬性约束
1. **最大迭代轮次**：`MAX_BLOOM_ROUNDS = 5`。
2. **禁止表面打补丁（Zero Ad-hoc Patch Rule）**：当 `WILT` 触发时，必须修复布局网格、色彩 Token、字体层级或物理积分器根因；严禁通过 `overflow: hidden` 掩盖横向溢出、严禁通过隐藏卡片规避重叠、严禁通过注入无用注释欺骗静态门禁。
3. **连续同因熔断**：若连续 `2` 轮在同一 `gate_id` 或同一像素红线上失败，强制切换为**结构级重构模式（Structural Reset）**，由对应专家重写该模块并记录高权重的 `veto_history` 教训。
4. **交付物证据链**：只有当 `03_PIXEL_SALIENCY_BLOOM_AUDITOR.py` 返回退出码 `0` 且 `saliency_heatmap.png` 落盘可读，主控代理才允许对外宣告交付完成。

---

## 2. 五人刁钻专家团一票否决红线（Layer 1 Veto Matrix）

五位专家各自拥有独立的一票否决权（`severity: "veto"`），任意一条红线被击穿即立刻判定 `WILT (Exit 2)`。

| 专家席位 | 门禁 ID | 一票否决红线（Hard Veto Rule） | 验收判据与根因修复方向 |
| :--- | :--- | :--- | :--- |
| **1. 光学色彩与材质督察** | `L1_OKLCH` | 必须使用感知均匀的 `oklch(L C H)` 色彩系统 | 源码中至少存在 3 处规范 `oklch(...)` 表面/文字/强调色定义 |
| **1. 光学色彩与材质督察** | `L1_BIPOLAR_LIGHT_DARK` | 必须具备双极明暗物理切换 | 完整定义 `:root` 与 `@media (prefers-color-scheme)` 或 `[data-theme="light"/"dark"]` 双极 Token |
| **1. 光学色彩与材质督察** | `L1_TOP_LIT_EDGE` | 抬升卡片必须具备顶部受光边（Specular Top Edge） | 存在 `inset 0 1px 0` / `inset 0 0.5px 0` 或顶部高光 `border-top` 物理受光定义 |
| **1. 光学色彩与材质督察** | `L1_ZERO_AI_SLOP_GRADIENT` | **零容忍 AI 紫蓝渐变** | 严禁出现紫/靛蓝到蓝/青/粉的廉价 AI 模板渐变（如 `#6366f1 -> #3b82f6`、`from-indigo-* to-purple-*`） |
| **1. 光学色彩与材质督察** | `L1_ZERO_PURE_BLACK_GLOW` | **零容忍纯黑脏阴影/晕染** | 严禁在 `box-shadow` / `drop-shadow` 中使用 `#000`、`rgb(0,0,0)` 或 `alpha >= 0.35` 的纯黑晕染，须改用带色相的 OKLCH 环境光遮蔽阴影 |
| **2. 几何秩序与微构图督察** | `L1_CONCENTRIC_RADIUS` | 嵌套容器必须遵守同心圆角物理公式 | 满足 $R_{\text{inner}} = R_{\text{outer}} - P$，源码须体现 `calc(var(--radius-...) - var(--...))` 或成对 `--radius-outer`/`--radius-inner` |
| **3. 光学排版与韵律督察** | `L1_OPTICAL_TRACKING` | 大标题必须启用光学字距微调 | 存在负向字距（如 `letter-spacing: -0.02em` 至 `-0.05em`）或 `font-optical-sizing: auto` |
| **4. 物理动效与交互督察** | `L1_SPRING_INTEGRATOR` | 交互动效须内置真实二阶弹簧积分器 | JS 中具备 `stiffness`、`damping`、`velocity` 与 `requestAnimationFrame` 构成的真实二阶欠阻尼/临界阻尼积分循环 |
| **5. 系统纯净度督察** | `L1_ZERO_NATIVE_DIALOGS` | **零容忍原生浏览器弹窗** | 严禁调用 `alert()`、`confirm()`、`prompt()`，所有交互反馈必须使用画布内自绘 Toast/Modal |

---

## 3. 真机像素计算机视觉与 DOM 物理红线（Layer 2 Thresholds）

引擎自动探测 `/usr/bin/chromium`，在无头浏览器中完成字体加载与布局稳定后，对真实渲染帧执行 **Pillow + NumPy** 像素分析与 DOM 几何实测：

| 维度 | 指标键名 | 桌面端红线 (`1440×900`) | 移动端红线 (`390×844`) | 物理含义与计算方式 |
| :--- | :--- | :--- | :--- | :--- |
| **视觉构图** | `visualCenterOfMassOffsetPct` | `<= 18.0%` | `<= 22.0%` | 基于 Sobel 边缘梯度(45%) + 高斯中心环绕对比度(35%) + 背景色差(20%) 生成显著性场 $S(x,y)$，以 $S^{1.5}$ 加权求质心相对画面几何中心的归一化径向偏移 |
| **空间呼吸** | `whitespaceRatio` | `0.25 ~ 0.90` | `0.20 ~ 0.92` | 以画面四周 8px 边缘像素中位数估计主背景色，统计色差 `< 0.055` 且梯度 `< 0.045` 的安静呼吸像素占比；低于下限判定拥挤窒息，高于上限判定白屏/渲染失效 |
| **碰撞检测** | `overlaps` | `== 0` | `== 0` | 对所有可见非嵌套同级卡片执行 AABB 轴对齐包围盒两两求交（容差 `> 2px`） |
| **视口契约** | `overflowX` | `== 0 px` | `== 0 px` | `max(0, documentElement.scrollWidth - window.innerWidth)`，零横向滚动条溢出 |
| **底线秩序** | `baselineDriftPx` | `<= 4.0 px` | `<= 4.0 px` | 同行卡片（`top` 差 `<= 24px` 且非显式 `[data-bento-span]` 跨行块）底部 `bottom` 极差 |
| **运行纯净** | `pageErrors` | `== 0` | `== 0` | 无头真机渲染期间零未捕获 JS 运行时异常 |
| **视觉证据** | `saliency_heatmap.png` | 必须生成且可读 | — | Inferno 感知热力图叠底原稿 + 几何中心十字准星 + 视觉质心矢量锚点 + 底部实测 HUD |

---

## 4. WILT 根因返工路由表（Rework Dispatch Protocol）

当脚本返回退出码 `2` 时，编排器解析 JSON 中的 `layer1_static_gates.failed_gates` 与 `layer2_chromium_pixel_cv.violations`，按以下优先级一次性批处理修复：

1. **P0（视口与碰撞崩溃）**：`overflowX > 0`、`overlaps > 0`、`pageErrors > 0` → 检查 CSS Grid/Flex `minmax(0, 1fr)`、绝对定位脱离文档流元素、响应式断点与 JS 空引用。
2. **P1（构图重心与呼吸失衡）**：`visualCenterOfMassOffsetPct` 超标或 `whitespaceRatio` 越界 → 查看 `saliency_heatmap.png` 中高能热区偏移方向，重平衡首屏栅格配重、留白边距与卡片密度。
3. **P2（同行底线漂移）**：`baselineDriftPx > 4px` → 为同行卡片启用 `align-items: stretch` + 卡片内 `display: flex; flex-direction: column` + 底部元素 `margin-top: auto`。
4. **P3（静态五专家美学红线）**：按失败的 `L1_*` 项直接回填对应物理 Token 与二阶弹簧积分器，禁止任何降级妥协。

---

## 5. Taste Memory 审美进化权重格式（`taste_memory.json`）

每次「花开花谢」闭环结束后，系统将实测像素特征与专家否决记录沉淀到 `taste_memory.json`，通过指数移动平均（EMA, $\alpha = 0.25$）持续校准团队的审美先验权重：

```json
{
  "schema_version": "apex_taste_memory_1.0",
  "updated_at": "2026-12-15T00:54:00+08:00",
  "stats": {
    "total_audits": 12,
    "first_pass_bloom_rate": 0.75,
    "avg_rework_rounds": 1.4
  },
  "expert_weights": {
    "color_lighting_optics": {
      "weight": 1.25,
      "recent_vetoes": 2,
      "preferred_oklch_chroma_cap": 0.14,
      "top_lit_alpha_range": [0.10, 0.22]
    },
    "geometry_micro_composition": {
      "weight": 1.15,
      "recent_vetoes": 1,
      "target_com_offset_pct": 8.5,
      "target_whitespace_ratio": [0.42, 0.68]
    },
    "typography_optical_rhythm": {
      "weight": 1.05,
      "recent_vetoes": 0,
      "display_tracking_em": -0.032
    },
    "interaction_spring_physics": {
      "weight": 1.10,
      "recent_vetoes": 1,
      "preferred_spring": {
        "stiffness": 220,
        "damping": 24,
        "mass": 1.0
      }
    },
    "system_purity_contract": {
      "weight": 1.30,
      "recent_vetoes": 0
    }
  },
  "veto_memory": [
    {
      "gate_id": "L1_ZERO_PURE_BLACK_GLOW",
      "count": 2,
      "penalty_multiplier": 1.35,
      "learned_rule": "Always tint elevation shadows with surface hue in OKLCH (alpha <= 0.18), never rgba(0,0,0,0.4+)."
    }
  ]
}
```

### 权重进化公式
- **遭遇 WILT 打回**：触发否决的专家权重按 $w_{\text{new}} = \min(2.0,\; w_{\text{old}} + 0.10)$ 上调，下次构建时其 Prompt 约束优先级提高，同时把具体 `gate_id` 写入 `veto_memory` 防止重犯。
- **首次即 BLOOM 通过**：所有专家权重温和向基准值 `1.0` 回归（$w_{\text{new}} = 0.92 \cdot w_{\text{old}} + 0.08 \cdot 1.0$），并用本次实测的 `visualCenterOfMassOffsetPct` 与 `whitespaceRatio` 通过 EMA 更新 `target_com_offset_pct` 和 `target_whitespace_ratio`。
