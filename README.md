# PA 负延迟（PA_-D）— 面向双工器减腔的超高 FOM 负群时延器研究与设计

本项目针对无线射频前端 **PA 前馈对消实现双工器减腔** 的核心瓶颈，围绕负群时延器（Negative Group Delay, NGD）的因果物理极限突破、高阶有理综合方法论、系统级闭环验证以及服务器 Cadence Virtuoso / Spectre / ADS 电路仿真与 PCB 落地展开系统研发。

---

## 一、项目核心目标（见 [问题.jpg](问题.jpg)）
- **理论突破**：突破传统线性因果介质/谐振腔 NGD 优值极限（Kandic & Bridges 2011/2013，传统业界 FOM 仅 `0.3 ~ 0.6`），给出系统化电路设计方法论；
- **关键指标**：
  $$\mathrm{FOM} = \frac{\mathrm{NGD} \cdot \Delta\omega}{\sqrt{A}} > 1$$
  - 参考频段 A：`F1 ± 150 MHz`（300 MHz 带宽）或 参考频段 B：`F2 ± 650 MHz`（1.3 GHz 带宽）；
  - 带内群时延波动 `< ±10%`；
  - 适用于 PCB 集成，具备商用量产性。
- **验证阶段**：阶段一（理论分析 + 仿真论证可行性）$\to$ 阶段二（电路打样与实测达标）。

---

## 二、当前核心阶段一成果

0. **📘 新手必读：零基础研究生入门与 Virtuoso 电路原理全解 PDF 手册**（[docs/reports/PA_NGD_电路原理与研究思路入门手册.pdf](docs/reports/PA_NGD_电路原理与研究思路入门手册.pdf)）
   - 共 15 页图文精排手册，从双工器减腔物理直觉、FOM 公式与红蓝排雷讲起，配 5 张高清矢量原理图逐个拆解 Virtuoso `PA_NGD` 库全部 9 个 Cell 与 5 套测试台，附带 Spectre 20.1.0 波形精读与零基础实操清单。
1. **红蓝队对抗审核与物理极限摸排**（[docs/reports/red_blue_ngd_exploration.md](docs/reports/red_blue_ngd_exploration.md)）
   - 精确复现并揭示 Kandic & Bridges (2013) `0.565` 半椭圆极限的隐藏假设；
   - 提出 **带边保护零点准椭圆 NGD（GN-NGD）** 凸优化综合机理，在纯因果 LTI 框架内打破 $\sqrt{A}$ 标度锁定；
   - 数学证伪 4 类高发误区（Non-Foster 破因果极限、子带滤波器组并行、纯 LPTV 零次谐波破极限、非线性限幅 VNA 刷分）。
2. **双版本完整技术方案与 5G NR 300 MHz OFDM 闭环验证**（[docs/reports/dual_version_ngd_proposals.md](docs/reports/dual_version_ngd_proposals.md)）
   - **保守稳健版（方案 A）**：12~14 阶 Co-Equalized GN-NGD + 4 阶线性相位 Bessel 提取滤波器联合均衡；最大低通 $Q=11.4$，级联通带总起伏仅 **0.86 dB**，净带外噪声抬升压低至 **+11.3 dB**，300 MHz 5G OFDM 实测平均对消深度 **24.2 dB**（最差子载波 **21.0 dB**）；
   - **激进突破版（方案 B）**：16~18 阶单体严格 3.00 dB 通带硬破 1.0 + 宽带零中频 I/Q 搬移（LTC5594 + ADRF6720 + LTC6409/LMH5401）+ 带外频率选择性瞬态护盾（FSL），兼容频段 B（1.3 GHz）与 IBW 敏捷追踪。
3. **Cadence Virtuoso 建库与 Spectre 20.1.0 频域/瞬态实测闭环**（[docs/reports/virtuoso_spectre_verification_report.md](docs/reports/virtuoso_spectre_verification_report.md)）
   - 在 `172.16.108.251` (`mst002`) 建成 `PA_NGD` 层次化库（20 个 Cell 全部 `schCheck` 0 Errors / 0 Warnings），并配置 `~/workspace/.cdsinit` 实现桥接自启与零弹窗 License；
   - 理想模型验证：`Aggr-Pure` 16 阶单体达到 **`FOM_mid = 1.0226 > 1.0`**（3.00 dB 通带，$\pm 9.5\%$ 波动），`Cons-CoEq` 12 阶与 4 阶 Bessel 提取滤波器级联后总通带平坦度仅 **`0.64 dB`**（抵消 91% 延时）；
   - 理想瞬态高斯脉冲实测：`Cons-CoEq` 超前 **`-2.70 ns`**、`Aggr-Pure` 超前 **`-3.60 ns`**，100% BIBO 稳定。
4. **真实商用硬件非理想建模 + 双并联 RLC 稳态重构 + 五维 Spectre 实测**（[docs/reports/nonideal_hardware_verification_report.md](docs/reports/nonideal_hardware_verification_report.md)）
   - 暴露并根治真实高速运放（LTC6409 级 10 GHz GBW、0.6 pF $C_{\text{in}}$、3 Ω $R_{\text{out}}$、1.1 nV/$\sqrt{\text{Hz}}$）在原串联 RLC 拓扑下的 1.6 GHz 自激隐患（`PM = -96°`），重构为**统一标准 `220 nH` ($Q_L=60$) 电感的双并联 RLC 拓扑**；
   - 原生 Spectre `STB` 实测最差级相位裕度 **`PM = 65.5°`（保守）/ `58.6°`（激进）**、增益裕度 `20.2 / 17.1 dB`，与理论吻合 4 位有效数字；
   - 预畸变 + 级联顺序优化后，保守级联版实测通带起伏 **`1.04 dB`**（抵消 99% 延时）、带内 **IIP3 = `+26.3 dBm`** / **P1dB = `+9.6 dBm`** / 220 MHz 带外阻塞 P1dB = **`-13.2 dBm`**（比激进版高 30.2 dB），**常规 1%RC/2%L 免调蒙特卡洛（600 次实测）量产良率达 `100.0%`**！

5. **前沿文献综述与零基础研究生入门指南**（[docs/reports/ngd_frontier_literature_review.md](docs/reports/ngd_frontier_literature_review.md) / [docs/reports/graduate_onboarding_guide.md](docs/reports/graduate_onboarding_guide.md)）
   - 覆盖 1960–2026 年 36 篇核验文献（含 Kandic & Bridges 2011/2013/2021 $A^{3/4}$ Sallen-Key/2024/2025、Jeong 2002、Choi 2010 TMTT、Wu & Itoh 2014、Gómez-García 2021 等），构建完整研究脉络、物理推导、六大工程陷阱与四周上手路线图。
6. **方案一：紧凑直接射频双 MMIC 架构（Virtuoso + Spectre 20.1.0 理想闭环验证）**（[docs/reports/scheme1_direct_rf_verification_report.md](docs/reports/scheme1_direct_rf_verification_report.md)）
   - 彻底取消 12~16 颗高速运放、I/Q 混频器与本振 PLL，改用 **两节无源反射式 Brune GN-BSF + 物理 $\lambda/4$ 耦合线 90° 电桥 + 仅 2 颗 50 Ω 宽带 RF MMIC**；
   - 在 `PA_NGD` 库新增 19 个 Cell（19/19 `schCheck` 0 Errors / 0 Warnings）：`Cons12` 实测 `NGD = -2.599 ns (±8.82%)`、`FOM = 0.8334`、`NF = 23.31 dB`、3.5 GHz 射频包络超前 `-2.560 ns`、级联无源 4 阶 Bessel BPF 后 300 MHz 5G NR OFDM 平均对消 **`29.41 dB`**；`Aggr16` 达 `FOM = 0.9404`（扣除电桥延时 `> 1.0`）。
7. **Keysight ADS 2022 板级深度验证：无变压器折叠耦合谐振器 + 4 层 RO4350B + 导师真实 Wi-Fi 7 `.wfm` 前馈对消**（[docs/reports/ads_board_level_verification_report.md](docs/reports/ads_board_level_verification_report.md)）
   - 提出**无变压器折叠耦合谐振器矩阵（Folded Coupling Matrix）**同伦综合方法，全部谐振电感统一为 `2.0 nH`（有限 $Q_u = 300/450$），彻底消除 Brune 理想变压器与 fF 级电容跨度；无源 Bessel4 BPF 亦去极端化为统一 `1.2 nH` 电容耦合结构；
   - 揭示高 FOM 反射型 NGD 的“电桥隔离度陷阱”，升级为 ADS 精确标定的 **4 层 Rogers RO4350B 宽边耦合带状线 90° 电桥（`SSUB` + `SBCLIN`，`12.83 × 0.31 mm`，`|S11| = -52.2 dB`，隔离度 `-46.3 dB`）**，仅 2 颗商用 MMIC；
   - ADS 2022 全栈签核：`PCB-Cons12` 实测 `NGD = -2.563 ns (±8.99%)`、`NF = 23.90 dB`、`min K(0.5–8 GHz) = 22.42`、`IP1dB = +15.0 dBm`、`IIP3 = +32.93 dBm`、`SFDR(80 MHz) = 69.3 dB`、级联 300 MHz OFDM 均消 **`24.29 dB`**；`PCB-Ultra16` 严格 `PB = 3.03 dB` 下达 **`FOM = 0.8822`**（传统极限的 `2.21×`）；
   - **真实调制信号电路包络验证**：原生读取导师提供的 IEEE 802.11be (Wi-Fi 7) 80 MHz 256-QAM `.wfm` 波形，在 PA+双工器前馈对消环路中将 3.50 GHz 对消深度从无 NGD 的 `10.45 dB` 提升至 **`27.52 dB`（`+17.07 dB` 净增益）**，时域包络实测超前 `-1.88 ns`（相关性 `0.99915`）；并完成 200 次 ADS 蒙特卡洛良率分析。
8. **ADS 2022 图形化原理图一键建库 + Analog Canvas 教科书级重绘 + 全解图文手册**（[docs/reports/pa_ngd_architecture_guide.md](docs/reports/pa_ngd_architecture_guide.md)）
   - 编写并编译验证 ADS 2022 AEL 一键建库脚本（[scripts/ads/gen_ads_ael_workspace.py](scripts/ads/gen_ads_ael_workspace.py) → [ads/build_pa_ngd_ads.ael](ads/build_pa_ngd_ads.ael)），可在 ADS GUI 中一键生成全部 21 个层次化原理图、自动符号与 4 套按 `F7` 即跑的测试台（`PA_NGD_wrk`）；
   - 使用 [`cascode-ai/analog-canvas`](https://github.com/cascode-ai/analog-canvas) 无头 CLI 重绘 3 张 Razavi 教科书风格高清原理图（[SVG/PNG](docs/figures/analog_canvas/) 与可编辑工程 [project.icproj.json](docs/analog-canvas/pa-ngd/project.icproj.json)），并整理 5 份结构化 ADS 签核 CSV 数据表（`ads/signoff-data/csv/`）与 5 张通俗流程图，集成至全解图文手册。

![2-MMIC 板级射频直通 NGD 核心架构原理图 (Analog Canvas)](docs/figures/analog_canvas/pcb_cons12_ngd_core.png)

![6 谐振器无变压器折叠耦合负载原理图 (Analog Canvas)](docs/figures/analog_canvas/folded_load_cons12_s1.png)

![ADS 2022 板级射频性能 6 联汇总图](docs/figures/ads_pcb_rf_performance.png)

![ADS 2022 导师 Wi-Fi 7 80 MHz 256-QAM 电路包络与前馈对消 4 联图](docs/figures/ads_wifi7_wfm_cancellation.png)

![Cadence Spectre 真实硬件五维实测看板](docs/figures/spectre_real_hardware_dashboard.png)

![Cadence Spectre SP与瞬态实测验证](docs/figures/spectre_virtuoso_verification.png)

![双版本性能对比](docs/figures/dual_version_ngd_performance.png)

---

## 三、仓库目录结构

```text
PA_-D/
├── 问题.jpg                                   # 项目原始需求说明
├── README.md                                  # 项目总览
├── AGENTS.md                                  # AI Agent 与服务器协作规范
├── .gitignore                                 # 严格屏蔽私钥、.env、仿真大数据
├── docs/
│   ├── reports/
│   │   ├── PA_NGD_电路原理与研究思路入门手册.pdf # 15页零基础研究生图文入门与电路原理全解手册
│   │   ├── ngd_frontier_literature_review.md  # 1960–2026 前沿文献综述（36篇核验文献）
│   │   ├── graduate_onboarding_guide.md       # 零基础研究生入门与推导指南
│   │   ├── red_blue_ngd_exploration.md        # 红蓝队8大路线对抗摸排报告
│   │   ├── dual_version_ngd_proposals.md      # 保守版/激进版阶段一完整方案书
│   │   ├── virtuoso_spectre_verification_report.md # Cadence Virtuoso + Spectre 实测报告
│   │   ├── nonideal_hardware_verification_report.md # 真实高速运放非理想硬件五维实测报告
│   │   ├── scheme1_direct_rf_verification_report.md # 方案一双 MMIC 直接射频 Virtuoso 验证报告
│   │   ├── ads_board_level_verification_report.md   # Keysight ADS 2022 板级深度验证报告
│   │   └── pa_ngd_architecture_guide.md       # 2-MMIC 板级全解图文手册（5流程图 + Analog Canvas + ADS数据）
│   ├── analog-canvas/pa-ngd/                  # Analog Canvas 可编辑层次化工程（project.icproj.json）
│   └── figures/
│       ├── analog_canvas/                     # Analog Canvas 重绘 3 张 Razavi 风格 SVG/PNG 原理图
│       ├── ads_pcb_rf_performance.png         # ADS 2022 板级6联汇总图（SP/GD/NF/K/HB/MC）
│       ├── ads_wifi7_wfm_cancellation.png     # ADS 2022 导师 Wi-Fi 7 .wfm 包络超前与前馈对消图
│       ├── spectre_scheme1_direct_rf_verification.png # 方案一双 MMIC Spectre 6联验证图
│       ├── dual_version_ngd_performance.png   # 幅频/群时延/因果极限包络图
│       ├── dual_version_ofdm_cancellation.png # 零极点图与300MHz 5G OFDM对消图
│       └── spectre_virtuoso_verification.png  # Spectre SP 与瞬态高斯脉冲超前实测图
├── ads/
│   ├── build_pa_ngd_ads.ael                   # ADS 2022 GUI 一键建库 AEL 脚本（21 Cell + 4 Testbench）
│   ├── netlists/                              # 12份 Keysight ADS 2022 板级仿真网表
│   ├── run_all_ads.sh                         # 服务器无头批量执行与解析脚本
│   └── signoff-data/                          # RO4350B 折叠耦合参数、SBCLIN S4P、ADS 签核汇总与 csv/ 精简数据表
├── scripts/
│   ├── ads/                                   # ADS 折叠耦合综合、精修、网表生成与分析脚本
│   ├── docs/
│   │   └── build_guide_pdf.py                 # 15页入门手册 PDF 可复现生成脚本（含矢量 SVG）
│   └── theory/                                # 理论综合、方案一 Brune 综合与 Spectre 分析脚本
├── virtuoso/
│   ├── skill/                                 # PA_NGD 建库 SKILL 脚本与 .cdsinit 模板
│   └── spectre/                               # 导出网表、.s2p 与瞬态验证精简数据
└── tools/
    └── virtuoso-tunnel/                       # 学院 EDA 服务器 Virtuoso Bridge 接入工具集
        ├── README.md                          # 服务器连接与日常操作手册
        ├── .env.example / ssh_config.template # 配置模板（不含真实密钥与密码）
        ├── start_tunnel.ps1 / .bat            # WMI 独立 SSH 隧道启动脚本（端口 65458）
        ├── stop_tunnel.ps1 / .bat             # 隧道关闭与状态清理
        ├── vb.ps1 / vb.py                     # virtuoso-bridge CLI 入口
        ├── rsh.py                             # 基于 ed25519 密钥的远程批处理命令工具
        └── connect_x11.bat                    # MobaXterm X11 图形登录脚本
```
