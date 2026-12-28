# 射频与微波负群时延（NGD）技术演进脉络与前沿方向全景综述

> **文档定位**：面向 `PA_-D`（面向双工器减腔的超高 FOM 负群时延器）项目的研究生与研发团队，系统梳理负群时延（Negative Group Delay, NGD）领域从 1960 年代理论溯源至 2026 年最新前沿的完整发展脉络、主要学术派系、评价指标（FOM）口径差异、当前未解难题以及本项目在国际学术版图中的创新定位。

---

## 一、引言：为什么射频前端重新聚焦“负群时延”？

在经典波动物理与电路理论中，信号包络通过线性网络的时间延迟由**群时延（Group Delay）**定义：

$$\tau_g(\omega) = -\frac{\mathrm{d}\phi(\omega)}{\mathrm{d}\omega}$$

常规无源滤波器、传输线与放大器均具有正群时延（$\tau_g > 0$）。而在满足特定反常色散（Anomalous Dispersion）条件的因果网络中，可以在有限频带内实现 $\frac{\mathrm{d}\phi}{\mathrm{d}\omega} > 0$，即 **$\tau_g(\omega) < 0$（负群时延，NGD）**——表现为光滑带限脉冲的输出包络峰值超前于输入峰值到达，且**严格遵守爱因斯坦因果律**（突变的信号前沿与新信息仍以正时延传播）。

过去 30 年间，NGD 从量子光学与基础物理的“奇异现象”，逐步演化为射频/微波模拟信号处理的核心工具。进入 5G-A / 6G 与超宽带射频前端时代，无线基站与终端面临**降体积、降重量、降成本**的极致压力：
1. **FDD 双工器减腔与 PA RX 频段噪声对消**（本项目核心背景，见 [问题.jpg](../../问题.jpg)）：传统双工器依靠多级高 $Q$ 金属/介质谐振腔抑制 PA 输出的带外热噪声与互调泄露；若引入 PA 后前馈对消环路，辅助支路的“提取滤波器 + 辅助功放”必然引入数纳秒正时延，成为限制宽带（300 MHz ~ 1.3 GHz）对消深度的头号瓶颈；
2. **前馈功放线性化与效率提升**：替代传统前馈 PA 主路中笨重、高插损的同轴延迟线；
3. **带内全双工（IBFD）模拟自干扰对消（A-SIC）**：补偿泄漏路径与对消路径之间的宽带群时延失配；
4. **宽带相控阵无波束斜视（Squint-Free）与 Non-Foster 元件综合**：利用稳定 NGD 反向综合无条件稳定的负电抗网络。

然而，NGD 并非“免费午餐”——受制于因果律（Kramers-Kronig / Hilbert 关系），**大负时延、宽带宽、低带外抬升（或低带内插损）三者构成顽固的物理“不可能三角”**。整个 NGD 学科近二十年的核心主线，本质上就是不断逼近、重新审视并试图在物理和系统边界内突破这一制约关系的演进史。

---

## 二、研究方向完整演进脉络（1960–2026）

```mermaid
flowchart TD
    P1["阶段 I (1960s–2002): 物理澄清与早期电路奠基<br/>反常色散与因果律; Lucyszyn 1993; Mitchell-Chiao 1998<br/>Broomfield-Everard 2000; Nakanishi-Kitano 2002<br/>并行底座: Franks-Sandberg 1960 N-Path; Jeong 2002 前馈RX噪底对消"]
    P2["阶段 II (2003–2017): 微波拓扑爆发、极限奠基与功放应用<br/>Siddiqui-Mojahedi 2003 NRI超材料; Ravelo 2007 微波有源增益NGD<br/>Choi-Jeong 2010 前馈PA效率提升; Kandic-Bridges 2011/2013 因果极限奠基<br/>Chaudhary-Jeong 2014 耦合线; Wu-Itoh 2014 横向FIR; Mirzaei 2015 Non-Foster"]
    P3["阶段 III (2018–2023): 宽带平坦、可重构、标度律拓展与IC集成<br/>Wang-Shao-Fang 2018 信号干涉法; Gomez-Garcia 2021 自适应多频低反射<br/>Kandic-Bridges 2021 Sallen-Key二阶节 A^(3/4)标度律<br/>Wang-Meng 2022 / Gu-Ravelo 2023 / Zheng-Wu 2023 紧凑宽带平坦<br/>Zhu-Wu 2022 可重构Non-Foster; Ravelo 2022 130nm BiCMOS集成"]
    P4["阶段 IV (2024–2026 前沿): 高阶原型极限逼近、无电感CMOS与系统级协同<br/>Kandic-Bridges 2024–2025 倒Butterworth/双Chebyshev/倒Bessel系列<br/>Wang-Wan-Ravelo 2026 180nm CMOS无电感RC带通NGD<br/>本项目前沿突破: Hilbert-LP带边保护零点(GN-NGD) + 零中频I/Q高Q搬移<br/>+ 双并联RLC无条件稳定重构 + 提取滤波器联合均衡 + 带外FSL护盾"]

    P1 --> P2 --> P3 --> P4
```

### 阶段 I：物理因果澄清与早期电子电路验证（1960s–2002）
- **物理争议终结**：早期围绕光学反常色散区“超光速群速度”是否违反相对论存在激烈争议。**Mitchell & Chiao (1998)** 用简单的 LC 带通放大器电路完成了里程碑式论证，指出脉冲的突变前沿（Front）严格受因果律限制，而平滑包络的提前到达源于系统对解析低频分量的线性外推预测；**Nakanishi, Sugiyama & Kitano (2002)** 更用纯运放 RC 基带电路配 LED 让肉眼直接观测到脉冲超前。
- **微波工程萌芽**：**Lucyszyn, Robertson & Aghvami (1993)** 率先在 1 GHz 提出微波反射式有源“负群时延综合器”；**Broomfield & Everard (2000)** 系统提出宽带 NGD 网络用于微波振荡器与滤波器群时延补偿，正式将 NGD 推入微波工程视野。
- **两条关键平行基石**：同一时期，**Franks & Sandberg (1960)** 奠定了 N-Path 频率搬移理论（后由 **Ghaffari, Klumperink & Nauta, 2011 JSSC** 在现代射频集成电路中复兴）；**Y.-C. Jeong (2002)** 提出了面向双工器减负的**双环前馈 PA 同时对消 TX 互调与 RX 频段噪声**架构——这两条平行脉络最终在本项目中与 NGD 深度合流。

### 阶段 II：微波拓扑大爆发、物理极限确立与前馈功放落地（2003–2017）
这一时期奠定了 NGD 领域 80% 的核心理论框架与电路范式：
1. **左手超材料与传输线派**：**Siddiqui, Mojahedi & Eleftheriades (2003)** 在周期性负折射率（NRI/CRLH）传输线中实现了微波段负群速度与时域脉冲超前验证。
2. **有源增益补偿微波 NGD**：**Ravelo, Pérennec, Le Roy & Boucher (2007)** 首次在 1 GHz 用有源晶体管反馈网络同时实现负群时延与正信号增益，打破“无源 NGD 必然伴随巨额插损”的刻板印象。
3. **前馈 PA 里程碑应用**：**Choi, Jeong, Kim & Kenney (2010, IEEE TMTT)** 将分布参数 NGD 电路植入前馈功放，替代损耗大、体积长的同轴延迟线，显著提升功率附加效率（PAE）并保持 ACLR 线性度，并衍生国际专利 **WO2012050257A2**。
4. **因果物理极限理论奠基（最核心里程碑）**：
   - **Kandic & Bridges (2011, IEEE TCAS-I)** 推导了 $N$ 级有源谐振器级联的渐近极限，证明 3 dB 带宽与负时延乘积受带外抬升 $A_{\mathrm{dB}}$ 平方根制约：$\mathrm{FOM} \le 0.400$；
   - **Kandic & Bridges (2013, PIER)** 基于 Kramers-Kronig 关系求解混合边值问题，给出半椭圆理想色散解析解，将传统线性因果 NGD 优值极限确立在 **$\mathrm{FOM} \le 0.565$**——成为整个行业随后十余年公认的“天花板”（也是本项目书 [问题.jpg](../../问题.jpg) 的直接靶标）。
5. **宽带耦合线、横向 FIR 与 Non-Foster 互构**：**Chaudhary & Jeong (2014, IEEE TMTT)** 开创低信号衰减耦合线 NGD 拓扑；**Wu & Itoh (2014, IEEE TMTT)** 提出基于分布式放大器横向 FIR 滤波器的最大平坦 NGD；**Mirzaei & Eleftheriades (2015, IEEE TAP)** 与 **Zhang, Xu & Wu (2017, IEEE MWCL)** 开创“用无条件稳定 NGD 反向综合 Non-Foster 负电抗”的新范式，解决传统 NIC 易自激顽疾；**Qiu, Wu, Yin & Mao (2017, IEEE MWCL)** 提出吸波式无反射带阻 NGD。

### 阶段 III：宽带平坦化、自适应多频、标度律突破与芯片集成（2018–2023）
- **信号干涉法与超宽带平坦微带 NGD**：大连海事大学房少军/王忠宝/孟雨薇团队（**Wang, Shao, Fang et al., 2018 MWCL; Wang, Meng et al., 2022 TCAS-II; 孟雨薇 2022 硕士论文**）、南信大万发雨/Ravelo 团队（**Gu, Wan, Ravelo et al., 2023 TCAS-II**）以及北邮吴永乐团队（**Zheng, Wang & Wu, 2023 TCAS-II**）将无源/平面微带 NGD 的相对平坦带宽推至 30%~50%+，大幅缩小电尺寸并改善带内插损平坦度。
- **自适应与多频段可重构**：**Gómez-García, Muñoz-Ferreras & Psychogiou (2021, IEEE TCAS-I)** 提出低反射自适应多频段 NGD；**Zhu & Wu (2022, IEEE TMTT)** 实现可重构有源横向 NGD 与无波束斜视相控阵。
- **因果标度律的静默突破（关键查漏节点）**：**Kandic & Bridges (2021, PIER B Vol. 94)** 提出基于级联二阶节（Sallen-Key 拓扑）的 NGD 原型滤波器，证明相比一阶谐振器级联的 $A^{1/2}$ 标度律，级联二阶原型在 3 dB 带宽下的 NGD-带宽乘积渐近上限可提升至 **$A^{3/4}$**，并给出了时域脉冲失真量化准则。
- **硅基集成探索**：**Ravelo et al. (2022, IEEE Access)** 在 130 nm BiCMOS 中验证带通 NGD 恒定移相器；**Wan, Gu, Ravelo et al. (2022, IEEE Design & Test)** 验证三耦合器有源带通 NGD。

### 阶段 IV：高阶经典原型逼近、CMOS 无电感集成与系统协同（2024–2026 前沿）
- **经典滤波器比例原型体系化**：**Kandic & Bridges (2024–2025, PIER B Vols. 106/107/110)** 连续发表三篇重磅论文，系统构建了“带外增益封顶的倒 Butterworth、双 Chebyshev 比例、倒 Bessel 最大平坦”三大高阶有理 NGD 原型体系（专题站 `ngdfilters.com`）。但值得高度注意的是，在严格 3 dB 幅频口径下，即使做到 10 阶倒 Bessel，其 $\mathrm{NGD}\cdot\Delta\omega/\sqrt{A}$ 仍停留在 **0.52 ~ 0.53**（未突破 2013 年的 0.565 墙）。
- **无电感 CMOS 集成最新进展**：**Wang, Xu, Wan, Ravelo et al. (2026, IEEE TCAS-II Vol. 73)** 实现了 180 nm CMOS 纯 RC 无电感带通 NGD 芯片流片实测，标志着 NGD 向全集成低成本射频前端演进。
- **全双工与多物理场优化前沿**：将平坦群时延/NGD 用于 5G/6G 全双工自干扰对消（**Chaudhary & Jeong, TMTT**; **Ning et al., TMTT**）、高功率前端频率选择性限幅保护（**Gao et al., 2023 TMTT; Ramesh & Semnani, 2024 TMTT**），以及用智能优化/凸优化进行多零极点综合。

---

## 三、主要学术派系与核心技术路线横向对标

### 3.1 必须辨清的两套“FOM 口径”（学术界最大暗坑）

初读 NGD 文献时，极易被不同论文里的“FOM”概念绕晕。目前国际文献存在**两套截然不同的 FOM 体系**：

| 对比维度 | **体系 A：无源平面电路工程 FOM**（Chaudhary / Wu / Ravelo / 王忠宝等常用） | **体系 B：因果物理极限 FOM**（Kandic & Bridges / **本项目考核标准**） |
|---|---|---|
| **典型公式** | $\mathrm{FoM}_{\text{planar}} = \dfrac{\|\tau_g(f_0)\| \cdot \Delta f \cdot \|S_{21}(f_0)\|}{\text{归一化面积}\ \text{或}\ \|S_{21,\text{dB}}\|}$ | $\mathrm{FOM} = \dfrac{\|\mathrm{NGD}\| \cdot \Delta\omega_{\text{3dB}}}{\sqrt{A_{\text{dB}}}}$ |
| **物理核心约束** | 侧重电路**尺寸紧凑度、带内绝对插损、相对带宽 FBW** | 锁定**带内-带外幅度反差 $A$**（带外增益抬升）与**负时延-带宽乘积**的因果交换比 |
| **典型量级** | 数值依赖定义，无统一物理天花板 | 传统谐振器 `0.3~0.4`；Kandic 2013 半椭圆 `0.565`；本项目目标 **`> 1.0`** |
| **为何无源微带不能直接解决本项目？** | 无源微带往往靠 15~30 dB 带内衰减换取较宽 NGD 带宽，等价于极大带外抬升 $A$，换算回体系 B 后 FOM 普遍仅 **0.25 ~ 0.50**，且周期性回落进一步拉低 Hilbert 积分能量 | 必须通过**高阶有理零极点综合 + 精密幅相塑形 + 有源增益补偿**才能正面突破 `0.565` 并冲击 `> 1.0` |

### 3.2 代表性文献技术路线与性能特征对标

| 研究方向 / 代表团队 | 核心代表文献 | 电路拓扑 / 理论机制 | 优势 | 核心短板（对照本项目要求） |
|---|---|---|---|---|
| **因果极限与高阶有理原型**<br>（M. Kandic & G. E. Bridges，马尼托巴大学） | *IEEE TCAS-I* 2011; *PIER* 2013; *PIER B* 2021 / 2024 / 2025 | 多级 RLC、Sallen-Key 二阶节（$A^{3/4}$）、倒 Butterworth/Chebyshev/Bessel | 理论最严密；有理函数可综合；明确量化时域失真 | 传统 2013 半椭圆被过渡带平坦假设锁死在 `0.565`；2024–2025 经典倒滤波器仍卡在 `0.50~0.53` |
| **无源微带 / 耦合线 / 信号干涉**<br>（Y. Jeong & G. Chaudhary；房少军 & 王忠宝 & 孟雨薇；吴永乐） | *IEEE TMTT* 2014; *MWCL* 2018; *TCAS-II* 2022 / 2023 | 平行耦合线、电阻加载枝节、信号干涉网络 | 无源绝对稳定、易 PCB 加工、相对带宽宽 | 体系 B 口径 FOM 仅 `0.3~0.55`；无源插损大且带外周期回落；难以独立提供 -3 ns 级 300 MHz 宽带平坦延时 |
| **微波有源与 CMOS/BiCMOS 集成**<br>（B. Ravelo & 万发雨等） | *IEEE MWCL* 2007; *IEEE Access* 2022; *TCAS-II* 2023 / 2026 | FET 反馈有源 NGD、RC 无电感 CMOS/BiCMOS 集成 | 体积小、可补插损、支持片上集成 | 阶数较低（多为 1~2 阶），FOM 远低于 1；高阶带宽与线性度受限 |
| **分布式横向 FIR & Non-Foster**<br>（C.-T. M. Wu & T. Itoh；G. V. Eleftheriades） | *IEEE TMTT* 2014 / 2022; *IEEE TAP* 2015; *MWCL* 2017 | 分布式放大器横向抽头 FIR；NGD 合成稳定 Non-Foster | 单向传输绝对稳定、超宽带平坦、可解决天线波束斜视 | 横向 FIR 频响周期性导致带外增益回落，FOM 低于集总高阶网络；Non-Foster 不破因果 K-K 极限 |
| **自适应可重构多频 NGD**<br>（R. Gómez-García & D. Psychogiou） | *IEEE TCAS-I* 2021 | 变容管/开关调谐低反射吸波谐振网络 | 支持频率/时延独立电调、反射极低 | 瞬时全带宽 FOM 仍受传统极限束缚，但在 OBW > IBW 场景极具借鉴价值 |
| **PA 前馈与双工器 RX 噪声对消**<br>（Y.-C. Jeong; H. Choi; 射频全双工团队） | *Microwave J.* 2002; *IEEE TMTT* 2010; WO2012050257A2 | 双环前馈 PA 对消 IMD 与 RX 噪底；NGD 替代延迟线 | 直接验证了“NGD + 前馈”可放松双工器抑制、提升 PAE | 早期仅面向 WCDMA 等窄带（5~20 MHz），尚未解决 5G 300 MHz~1.3 GHz 超高 FOM 难题 |
| **频率搬移高 Q & 带外 FSL 护盾**<br>（Klumperink & Nauta; Phudpong & Hunter） | *BSTJ* 1960; *IEEE JSSC* 2011; *IEEE TMTT* 2009 / 2016 / 2024 | N-Path / 同源本振 I/Q 搬移；非线性带阻谐振 FSL | 低 Q 基带映射超高 Q 射频；选择性钳位带外强干扰 | 国际上尚未有人将其与高阶凸优化 GN-NGD 结合用于双工器减腔 |

---

## 四、当前前沿五大未解难题与本项目的学术定位

梳理完近 30 年文献后，可以清晰看到整个领域目前卡在 **5 大前沿瓶颈（Open Problems）**，而这正是 `PA_-D` 项目逐一攻克并形成高水平论文/工程壁垒的靶点：

1. **难题 1（理论天花板认知盲区）**：业界长期将 Kandic & Bridges (2013) 的 `0.565` 当作不可逾越的线性因果铁律。**本项目突破**：通过 Hilbert-LP 全局凸优化揭示“过渡带恒定群时延”是人为多余假设，提出**带边保护传输零点（Guard Notch）准椭圆 NGD（GN-NGD）**，将 3 dB 口径因果上确界推升至 `0.838~1.200`（并在 16 阶单体下实测 `FOM_mid = 1.0226`）。
2. **难题 2（高带外抬升 $A$ 的“噪声核弹”与 PA 邻道阻塞矛盾）**：想要纯 LTI 单体硬破 `FOM > 1`，必然要求 $A \ge 40\sim 50\text{ dB}$，在 PA 双工器场景下会把带外热噪声和邻道 PA 泄露放大上百倍，直接打饱和后级辅助功放。**本项目突破**：在保守版提出与 4 阶线性相位 Bessel 提取滤波器的**联合幅相均衡（Co-Equalized）**，把净带外抬升压回 `+11.3 dB`、总通带平坦度压至 `0.64~1.04 dB`；在激进版引入高阈值**带外频率选择性限幅护盾（FSL）**（参考 Phudpong & Hunter 2009），仅拦瞬态/带外阻塞而不引入带内 IMD3。
3. **难题 3（高 $Q$ 极零点在 GHz 商用 PCB 上的物理不可实现性）**：在 3.5 GHz、300 MHz 带宽下，低通等效 $Q = 11\sim 30$ 映射到射频带通需要 $Q_L = 266\sim 700$，远超贴片电感（$Q\approx 30\sim 60$）和微带线（$Q\approx 80\sim 120$）。**本项目突破**：借鉴 Franks-Sandberg (1960) 与 Ghaffari-Nauta (2011) 的频率搬移思想，提出**同源本振零中频正交 I/Q 搬移架构**（共享同一颗 LO 彻底抵消相噪与频偏），将 3.5 GHz 超高 $Q_L$ 问题降维为 DC~150 MHz 低 $Q$ 有源双二阶阵列，兼顾 PCB 量产与多频段复复用。
4. **难题 4（真实高速有源器件的高频自激、GBW 时延税与动态范围崩溃）**：绝大多数 NGD 论文停留在理想运放或小信号 S 参数阶段，忽略了真实高速运放（10 GHz GBW、$C_{\text{in}}=0.6\text{ pF}$）与电感寄生引发的 GHz 自激与大信号提前削波。**本项目突破**：暴露原双串联 RLC 拓扑 1.6 GHz 自激（`PM = -96.2°`），重构为**统一 220 nH 电感的双并联 RLC 导纳对偶拓扑**（`PM = 58.6°~65.5°` 无条件稳定、100% 吸收电感 $C_{\text{par}}$ 与有限 $Q_L$），并引入极零点重配对、2-opt 级联动态范围排布（内部峰值压低 22~23 dB）与非理想预畸变。
5. **难题 5（“VNA 单音刷分”与“真实宽带高 PAPR 调制信号对消”的脱节）**：文献中大量工作仅测 $S_{21}$ 或单个高斯脉冲，未在真实 5G NR 宽带高 PAPR（10 dB）OFDM 信号下检验闭环对消。**本项目突破**：构建 300 MHz 5G NR 64-QAM OFDM 闭环前馈对消验证与 Spectre 五维硬件 Sign-Off（SP/Noise/STB/Tran/HB/MC），同时划清了非线性限幅无法突破高斯过程维纳预测律的学术红线。

> [!TIP]
> **后续学术发表建议**：本项目已具备冲击 **IEEE TMTT** 或 **IEEE TCAS-I** 长文的完整素材。建议在撰写 Related Work 时，**务必补充与 Kandic & Bridges (2021, *PIER B* Vol. 94, $A^{3/4}$ 标度律) 的定量对比**，并将前期笔记中的个别文献引用统一更新为下方已核实的精准清单。

---

## 五、核心参考文献清单（已核实）

### A. 物理基础、因果极限与高阶有理原型
1. S. Lucyszyn, I. D. Robertson, and A. H. Aghvami, *"Negative group delay synthesiser,"* **Electronics Letters**, vol. 29, no. 9, pp. 798–800, Apr. 1993. (`DOI: 10.1049/el:19930533`)
2. M. W. Mitchell and R. Y. Chiao, *"Causality and negative group delays in a simple bandpass amplifier,"* **American Journal of Physics**, vol. 66, no. 1, pp. 14–19, Jan. 1998.
3. C. D. Broomfield and J. K. A. Everard, *"Broadband negative group delay networks for compensation of microwave oscillators and filters,"* **Electronics Letters**, vol. 36, no. 23, pp. 1931–1933, Nov. 2000.
4. T. Nakanishi, K. Sugiyama, and M. Kitano, *"Demonstration of negative group delays in a simple electronic circuit,"* **American Journal of Physics**, vol. 70, no. 11, pp. 1117–1121, Nov. 2002. (`arXiv:quant-ph/0201001`)
5. M. Kandic and G. E. Bridges, *"Asymptotic Limits of Negative Group Delay in Active Resonator-Based Distributed Circuits,"* **IEEE Trans. Circuits Syst. I, Reg. Papers**, vol. 58, no. 8, pp. 1727–1735, Aug. 2011.
6. M. Kandic and G. E. Bridges, *"Limits of Negative Group Delay Phenomenon in Linear Causal Media,"* **Progress In Electromagnetics Research (PIER)**, vol. 134, pp. 227–246, 2013.
7. M. Kandic and G. E. Bridges, *"Negative Group Delay Prototype Filter Based on Cascaded Second Order Stages Implemented with Sallen-Key Topology,"* **Progress In Electromagnetics Research B**, vol. 94, pp. 1–18, 2021.
8. M. Kandic and G. E. Bridges, *"Negative Group Delay Prototype Filter Based on the Reciprocal Transfer Function of a Low-Pass Butterworth Filter Capped at Finite Out-of-Band Gain,"* **Progress In Electromagnetics Research B**, vol. 106, pp. 17–38, May 2024.
9. M. Kandic and G. E. Bridges, *"Negative Group Delay Prototype Filter Based on the Ratio of Two Classical Chebyshev Filter Transfer Functions,"* **Progress In Electromagnetics Research B**, vol. 107, pp. 139–153, 2024.
10. M. Kandic and G. E. Bridges, *"Maximally Flat Negative Group Delay Prototype Filter Based on Capped Reciprocal Transfer Function of Classical Bessel Filter,"* **Progress In Electromagnetics Research B**, vol. 110, pp. 91–105, 2025.

### B. PA 前馈线性化、双工器 RX 噪底对消与全双工自干扰对消
11. Y.-C. Jeong, *"A Feedforward Power Amplifier with Loops to Reduce RX Band Noise and Intermodulation Distortion,"* **Microwave Journal**, vol. 45, no. 1, pp. 80–91, Jan. 2002.
12. H. Choi, Y. Jeong, C. D. Kim, and J. S. Kenney, *"Efficiency Enhancement of Feedforward Amplifiers by Employing a Negative Group-Delay Circuit,"* **IEEE Trans. Microw. Theory Techn.**, vol. 58, no. 5, pp. 1116–1125, May 2010.（关联专利：WO2012050257A2）
13. L.-F. Qiu, L.-S. Wu, W.-Y. Yin, and J.-F. Mao, *"Absorptive Bandstop Filter With Prescribed Negative Group Delay and Bandwidth,"* **IEEE Microw. Wireless Compon. Lett.**, vol. 27, no. 7, pp. 639–641, Jul. 2017.
14. G. Chaudhary, J. Jeong, and Y. Jeong, *"Arbitrary Prescribed Wideband Flat Group Delay Circuits Using Coupled Lines,"* **IEEE Trans. Microw. Theory Techn.**（关联全双工 RF 自干扰对消应用）.
15. Y. Ning, Y. Zhou, J. Hu, W. Wang, P.-L. Chi, and T. Yang, *"A 1.2–1.25-GHz Multifunctional Filtering Circulator With Flexible Frequency, Phase, and SIC Control and Its Application in Full-Duplex Beamforming,"* **IEEE Trans. Microw. Theory Techn.**

### C. 宽带平坦、有源微波、可重构与芯片集成 NGD
16. B. Ravelo, A. Pérennec, M. Le Roy, and Y. G. Boucher, *"Active Microwave Circuit With Negative Group Delay,"* **IEEE Microw. Wireless Compon. Lett.**, vol. 17, no. 12, pp. 861–863, Dec. 2007.
17. G. Chaudhary, Y. Jeong, and J. Lim, *"Microstrip Line Negative Group Delay Filters for Microwave Circuits,"* **IEEE Trans. Microw. Theory Techn.**, vol. 62, no. 2, pp. 234–243, Feb. 2014.
18. G. Chaudhary and Y. Jeong, *"Low Signal-Attenuation Negative Group-Delay Network Topologies Using Coupled Lines,"* **IEEE Trans. Microw. Theory Techn.**, vol. 62, no. 10, pp. 2316–2324, Oct. 2014.
19. C.-T. M. Wu and T. Itoh, *"Maximally Flat Negative Group-Delay Circuit: A Microwave Transversal Filter Approach,"* **IEEE Trans. Microw. Theory Techn.**, vol. 62, no. 6, pp. 1330–1342, Jun. 2014. (`DOI: 10.1109/TMTT.2014.2320220`)
20. Z. Wang, Y. Cao, T. Shao, S.-J. Fang, and Y. Liu, *"A Negative Group Delay Microwave Circuit Based on Signal Interference Techniques,"* **IEEE Microw. Wireless Compon. Lett.**, vol. 28, no. 4, pp. 290–292, Apr. 2018. (`DOI: 10.1109/LMWC.2018.2811254`)
21. R. Gómez-García, J. M. Muñoz-Ferreras, and D. Psychogiou, *"Adaptive Multi-Band Negative-Group-Delay RF Circuits With Low Reflection,"* **IEEE Trans. Circuits Syst. I, Reg. Papers**, vol. 68, no. 5, pp. 2196–2209, May 2021.
22. F. Wan, T. Gu, S. Lalléchère, et al., and B. Ravelo, *"Design and Test of Innovative Three-Couplers-Based Bandpass Negative Group Delay Active Circuit,"* **IEEE Design & Test**, vol. 39, no. 1, pp. 57–66, Feb. 2022.
23. Z. Wang, Y. Meng (孟雨薇), S. Fang, and H. Liu, *"Wideband Flat Negative Group Delay Circuit With Improved Signal Attenuation,"* **IEEE Trans. Circuits Syst. II, Exp. Briefs**, vol. 69, no. 8, pp. 3371–3375, Aug. 2022；及孟雨薇，《负群时延微波电路的多频/宽带化技术与应用》，大连海事大学硕士学位论文，2022。
24. B. Ravelo, M. Guerin, et al., *"Design Method of Constant Phase-Shifter Microwave Passive Integrated Circuit in 130-nm BiCMOS Technology With Bandpass-Type Negative Group Delay,"* **IEEE Access**, vol. 10, pp. 93084–93103, Sep. 2022.
25. T. Gu, F. Wan, J. Chen, B. Ravelo, and X. Zhao, *"Compact and Wideband Flat Negative Group Delay Circuit Investigation,"* **IEEE Trans. Circuits Syst. II, Exp. Briefs**, vol. 70, no. 6, pp. 1916–1920, Jun. 2023.
26. Y. Zheng, W. Wang, and Y. Wu, *"Planar Coupled-Line-Based Flat Negative Group Delay Circuit With Size Reduced and Bandwidth Enhanced,"* **IEEE Trans. Circuits Syst. II, Exp. Briefs**, vol. 70, no. 12, pp. 4339–4343, Dec. 2023.
27. L. Wang, J. Xu, F. Wan, ..., and B. Ravelo, *"Experimentation of Bandpass NGD Inductorless Integrated Circuit Designed With 180-nm CMOS Technology RC-Network,"* **IEEE Trans. Circuits Syst. II, Exp. Briefs**, vol. 73, no. 1, pp. 63–67, Jan. 2026.

### D. 支撑性交叉领域（N-Path 频率搬移、Non-Foster 与 FSL 限幅）
28. L. E. Franks and I. W. Sandberg, *"An Alternative Approach to the Realization of Network Transfer Functions: The N-Path Filter,"* **The Bell System Technical Journal**, vol. 39, pp. 1321–1350, Sep. 1960.
29. A. Ghaffari, E. A. M. Klumperink, M. C. M. Soer, and B. Nauta, *"Tunable High-Q N-Path Band-Pass Filters: Modeling and Verification,"* **IEEE J. Solid-State Circuits (JSSC)**, vol. 46, no. 5, pp. 998–1010, May 2011.
30. O. F. Siddiqui, M. Mojahedi, and G. V. Eleftheriades, NRI/Left-Handed Transmission-Line NGD Studies, **IEEE Trans. Antennas Propag. / IEEE Trans. Microw. Theory Techn.**, 2003.
31. H. Mirzaei and G. V. Eleftheriades, *"Arbitrary-Angle Squint-Free Beamforming in Series-Fed Antenna Arrays Using Non-Foster Elements Synthesized by Negative-Group-Delay Networks,"* **IEEE Trans. Antennas Propag.**, vol. 63, no. 5, pp. 1997–2010, May 2015.
32. T. Zhang, R. Xu, and C.-T. M. Wu, *"Unconditionally Stable Non-Foster Element Using Active Transversal-Filter-Based Negative Group Delay Circuit,"* **IEEE Microw. Wireless Compon. Lett.**, vol. 27, no. 6, pp. 581–583, Jun. 2017.
33. M. Zhu and C.-T. M. Wu, *"Reconfigurable Non-Foster Elements and Squint-Free Beamforming Networks Using Active Transversal Filter-Based Negative Group Delay Circuit,"* **IEEE Trans. Microw. Theory Techn.**, vol. 70, no. 1, Jan. 2022.
34. P. Phudpong and I. C. Hunter, *"Frequency-Selective Limiters Using Non-linear Bandstop Filters,"* **IEEE Trans. Microw. Theory Techn.**, vol. 57, no. 1, pp. 157–164, Jan. 2009.
35. E. J. Naglich and A. C. Guyette, *"Frequency-Selective Limiters Utilizing Contiguous-Channel Double Multiplexer Topology,"* **IEEE Trans. Microw. Theory Techn.**, vol. 64, no. 9, pp. 2871–2882, Sep. 2016.
36. Q. Gao, M. Fordham, H. Cui, and Y. Wang, *"A Compact Circuit Model for Frequency-Selective Limiters With Strong Field Nonuniformity,"* **IEEE Trans. Microw. Theory Techn.**, 2023；S. N. Ramesh and A. Semnani, *"Theory and Design of Frequency-Selective Absorptive Plasma Limiters,"* **IEEE Trans. Microw. Theory Techn.**, vol. 72, pp. 1225–1233, Feb. 2024.
