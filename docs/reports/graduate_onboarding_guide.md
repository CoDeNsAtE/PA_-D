# PA 负延迟（PA_-D）研究生零基础接手指南
## —— 从物理直觉、第一性原理推导到工程死胡同与破局路线

> **写给刚接手课题的你**：别被“负群时延”“Hilbert 变换”“Hilbert-LP 凸优化”“双并联 RLC 预畸变”这些名词吓到。这份指南假设你学过本科《信号与系统》《电路分析》《模拟电子技术》，**从零开始**，带你一步步把整个项目的物理本质、数学推导、踩过的真实大坑、解决方案，以及接手后怎么跑代码、连服务器、发论文/做打样彻底讲透。
>
> *配套图文手册*：建议同时配合阅读 15 页图文精排的 [PA_NGD_电路原理与研究思路入门手册.pdf](PA_NGD_电路原理与研究思路入门手册.pdf)。

---

## 第 0 章：5 分钟看懂全局——这个项目到底要干什么？

先看一眼项目最原始的需求图：[问题.jpg](../../问题.jpg)。整张图只说了一件事：

```mermaid
flowchart LR
    PA["主功放 PA<br/>(发强信号 + 附带垃圾噪声/失真)"] --> C1["定向耦合器 1"]
    C1 --> ISO["主路: 隔离器<br/>(几乎无延时)"]
    ISO --> C2["合路耦合器 2<br/>(反相相减 = 对消!)"]
    C2 --> DUP["减腔后的小型双工器"]
    DUP --> ANT["天线"]
    C1 --> EXT["辅助支路: 提取部分信号<br/>(带通滤波器, 正延时 +2~3ns)"]
    EXT --> NGD["核心攻关器件: -D<br/>(负群时延器, 抵消辅助路延时!)"]
    NGD --> AUX["辅助功放<br/>(反相放大, 正延时 +0.5~1ns)"]
    AUX --> C2
```

### 1. 什么是“双工器减腔”？
无线基站同时发射（TX）和接收（RX）。功放（PA）功率极大（动辄 50 W / +47 dBm），发射主信号的同时，不可避免地在相邻的接收频段（RX）或邻道产生**带外热噪声与交调失真**。如果这股垃圾信号窜进接收机，就会把微弱的手机上行信号彻底淹没。

传统办法是在 PA 后面放一个**高阶金属腔体双工器**（比如 8~10 个笨重昂贵的谐振腔），硬生生把带外垃圾压低 70~90 dB。但腔体越多，设备越重、越大、插损越高（浪费电）。

**系统级新思路（前馈对消减腔）**：在 PA 后面用耦合器抽一点信号出来，过滤出带外垃圾信号（`提取部分信号`），反相放大后重新注回主路，把主路里的垃圾信号**精准抵消掉 20~30 dB**！这样双工器就能少做 2~3 个谐振腔——这就是**“双工器减腔”**。

### 2. 为什么需要 `-D`（负群时延器）？算一笔“要命的时间账”！
对消必须在**整个 300 MHz（甚至 1.3 GHz）宽带**上同时满足**幅度相等、相位差严格等于 $180^\circ$**。
- **主路**：只经过一个宽带隔离器，延时非常小；
- **辅助支路**：必须经过高选择性的“提取滤波器”+“辅助功放”，天然慢了 **$\Delta\tau \approx 2.5 \sim 4.0\text{ ns}$**！

如果不管这个 3 ns 的延时差会怎样？
对于频率偏移中心 $\Delta f = 150\text{ MHz}$ 的带边信号，3 ns 延时差造成的额外相位误差为：

$$\Delta\phi = 2\pi \cdot \Delta f \cdot \Delta\tau = 2\pi \times 150\times 10^6 \times 3\times 10^{-9} = 2.83\text{ rad} \approx \mathbf{162^\circ}！$$

中心频点明明调成了反相 $180^\circ$（对消），到了通带边缘竟然变成了同相 $18^\circ$（**非但没对消，反而把噪声放大了一倍！**）。

- **传统笨办法**：在主路（50 W 大功率！）串一根长长的同轴延迟线，让主路“等一等”辅助路。缺点：大功率主路插损暴涨、效率崩塌、同轴线又大又重——完全违背了减体积、降成本的初衷！
- **本课题破局办法**：主路不加延迟线，而在小功率的辅助支路串入一个 **`-D`（负群时延器）**，让辅助路的信号“提前 3 ns 跑出来”，把辅助路的正延时吃掉！

### 3. 破除第一个心理障碍：负群时延违背相对论/因果律吗？
**绝对不违背！**
- 任何**突发的新信息**（比如开关突然合上的阶跃“前沿 Front”），通过任何真实电路都严格以正时间延迟传播，绝不可能在输入到来之前就有输出；
- 负群时延作用的是**带限平滑信号包络**（如高斯脉冲、带限 OFDM 波形）。平滑信号的未来走势高度相关，NGD 电路利用其特殊的幅相频响，实质上是在模拟域做**实时连续时间泰勒外推（解析预测）**：根据输入脉冲的**上升沿斜率**提前推演出峰值的位置，从而让输出包络的峰值早于输入峰值出现！
- **代价是什么？** 天下没有免费的预测——你想要“预测”得越远（$|\mathrm{NGD}|$ 越大）、适用的信号变化越快（带宽 $\Delta\omega$ 越宽），电路就必须对高频导数分量放大得越狠，也就是**带外增益抬升 $A$ 必须急剧增大**！

---

## 第 1 章：手把手物理与数学推导（从零推到突破极限）

下面 5 个推导步骤构成了整个课题全部的理论骨架。建议拿张纸跟着推一遍，推完你就能看懂全部文献与脚本。

### 推导 1：为什么群时延等于 $-\mathrm{d}\phi/\mathrm{d}\omega$？
设输入是一个中心频率为 $\omega_0$、慢变包络为 $a(t)$ 的窄带射频信号：$x(t) = a(t)\cos(\omega_0 t)$，其频谱集中在 $\omega_0 \pm \Omega$ 附近。
让它通过一个线性时不变（LTI）系统 $H(j\omega) = |H(\omega)| e^{j\phi(\omega)}$。在通带内，假设幅度近似常数 $|H(\omega)| \approx G_0$，对相位在 $\omega_0$ 处做一阶泰勒展开：

$$\phi(\omega_0 + \Omega) \approx \phi(\omega_0) + \left.\frac{\mathrm{d}\phi}{\mathrm{d}\omega}\right|_{\omega_0} \cdot \Omega = \phi_0 - \tau_g \Omega$$

其中定义**群时延**：

$$\tau_g(\omega) \triangleq -\frac{\mathrm{d}\phi(\omega)}{\mathrm{d}\omega}$$

由傅里叶变换的时移性质（频域乘以 $e^{-j\Omega\tau_g}$ 等价于时域平移 $t \to t - \tau_g$），输出信号为：

$$y(t) \approx G_0 \cdot a(t - \tau_g) \cdot \cos(\omega_0 t + \phi_0)$$

**核心结论**：
- 当 $\tau_g > 0$ 时，包络 $a(t - \tau_g)$ 向右延迟；
- 当 **$\tau_g < 0$**（即相频曲线斜率 **$\mathrm{d}\phi/\mathrm{d}\omega > 0$** 向上翘）时，包络变为 $a(t + |\tau_g|)$，**包络在时间上提前了 $|\tau_g|$**！

---

### 推导 2：为什么最优 NGD 必须是“最小相位系统”？
任意一个因果、有界输入有界输出（BIBO）稳定的 LTI 有理传递函数 $H(s)$（所有极点必须在复平面左半平面 $\mathrm{Re}(p_k) < 0$），如果它有右半平面（RHP）零点 $z_m$（$\mathrm{Re}(z_m) > 0$），我们总可以把它拆成两部分：

$$H(s) = H_{\min}(s) \cdot H_{\mathrm{AP}}(s)$$

- $H_{\min}(s)$：**最小相位部分**，所有零点和极点都在左半平面（LHP），且 $|H_{\min}(j\omega)| = |H(j\omega)|$；
- $H_{\mathrm{AP}}(s)$：**全通因子**，由一对镜像零极点组成：$H_{\mathrm{AP}}(s) = \prod_m \frac{s - z_m}{s + z_m^*}$，幅频恒为 1。

算一下单个实右半平面零点 $z_0 = \sigma_0 > 0$ 构成的全通因子 $H_{\mathrm{AP}}(j\omega) = \frac{j\omega - \sigma_0}{j\omega + \sigma_0}$ 的群时延：

$$\phi_{\mathrm{AP}}(\omega) = \pi - 2\arctan\!\left(\frac{\omega}{\sigma_0}\right) \implies \tau_{\mathrm{AP}}(\omega) = -\frac{\mathrm{d}\phi_{\mathrm{AP}}}{\mathrm{d}\omega} = \frac{2\sigma_0}{\sigma_0^2 + \omega^2} > 0$$

**核心结论**：任何右半平面零点都会在不改变幅频响应（不降低带外抬升 $A$）的前提下，白白增加**严格为正**的群时延！因此，**同等幅频约束下能获得最大负群时延的电路，必然是最小相位系统（全部零极点都在左半平面）**。

---

### 推导 3：因果铁律——Kramers-Kronig / Hilbert 变换推导
因为 $H_{\min}(s)$ 在整个右半平面既无极点也无零点，其复对数函数：

$$\ln H_{\min}(j\omega) = \alpha(\omega) + j\phi(\omega), \quad \text{其中}\ \alpha(\omega) = \ln|H(j\omega)|\ \text{(单位: Np)}$$

在右半平面处处解析！根据复变函数中的柯西积分定理（即物理上的 Kramers-Kronig 关系、电路上的 Bode 增益-相位关系），相位 $\phi(\omega)$ 由对数幅频 $\alpha(\omega)$ 唯一决定。对低通对称原型（$\alpha(-u)=\alpha(u)$，由中心频点 $\omega_0$ 平移得到 $\Omega = \omega - \omega_0$），相位积分式为：

$$\phi(\Omega) = \frac{2\Omega}{\pi}\,\mathrm{P.V.}\!\int_0^\infty \frac{\alpha(u) - \alpha(\Omega)}{u^2 - \Omega^2}\,\mathrm{d}u$$

两边对 $\Omega$ 求负导数（并利用分部积分），得到**本项目最核心的控制方程**：

$$-\tau_g(\Omega) = \frac{\mathrm{d}\phi}{\mathrm{d}\Omega} = \frac{2}{\pi}\,\mathrm{P.V.}\!\int_0^\infty \frac{u\,\alpha'(u)}{u^2 - \Omega^2}\,\mathrm{d}u$$

**请停下来死死盯住这个公式，它揭示了全部物理真相！**
1. 左边 $-\tau_g(\Omega) > 0$ 就是我们要的**负群时延量**（负号抵消后为正值）；
2. 右边积分核在 $u > \Omega$（通带外）时分母 $u^2 - \Omega^2 > 0$；
3. 所以要想让 $-\tau_g(\Omega)$ 尽可能大，**必须在通带外让对数幅频导数 $\alpha'(u) > 0$**（即幅频必须向上猛爬，产生**带外增益抬升 $A_{\mathrm{dB}}$**，换算关系 $\Delta\alpha = \frac{\ln 10}{20} A_{\mathrm{dB}} \approx 0.11513 A_{\mathrm{dB}}$）！
4. 而且分母是 $u^2 - \Omega^2$：越靠近通带边缘（$u$ 离 $\Omega$ 越近），同样高度的增益爬坡贡献的负群时延越大——但代价是通带边缘（$\Omega \to \Omega_B^-$）分母趋近于 0，负时延会剧烈向上发散（破坏 `< ±10%` 的平坦度要求）！

---

### 推导 4：为什么传统 FOM 死锁在 `0.400` 和 `0.565`？
项目书 [问题.jpg](../../问题.jpg) 定义的优值（Figure of Merit）为：

$$\mathrm{FOM} = \frac{|\mathrm{NGD}| \cdot \Delta\omega_{\mathrm{3dB}}}{\sqrt{A_{\mathrm{dB}}}}$$

为什么分母是 $\sqrt{A_{\mathrm{dB}}}$，而不是 $A_{\mathrm{dB}}$？这直接来自 Kandic & Bridges 的两篇奠基论文：

#### (1) 多级 RLC 谐振腔极限 `0.400`（Kandic & Bridges, *IEEE TCAS-I*, 2011）
一个基本的单级有源并联 RLC 谐振型 NGD（见 `问题.jpg` 中的左图），其低通等效传递函数有一个左半平面零点 $\omega_z$ 和一个更远的极点 $\omega_p$，在带内近似为 $H_1(s) \approx \frac{1 + s/\omega_z}{1 + s/\omega_p}$。
如果把 $N$ 级相同谐振器级联，总带外抬升为 $\Delta\alpha = N \ln(\omega_p/\omega_z)$。当 $N \to \infty$ 时，传递函数在带内趋近于高斯型幅频上升 $\alpha(\Omega) \approx \frac{\Omega^2}{2\sigma^2}$。
- 由 $+3\text{ dB}$ 带宽定义 $\alpha(\Omega_{\mathrm{3dB}}) = \frac{1}{2}\ln 2$，解得全 3 dB 带宽 $\Delta\omega_{\mathrm{3dB}} = 2\Omega_{\mathrm{3dB}} \propto \frac{1}{\sqrt{\Delta\alpha}}$；
- 而中心负群时延 $|\tau_g(0)| \propto \Delta\alpha$；
- 两者相乘，消去频标后恰好剩下 $\sqrt{\Delta\alpha}$：

$$|\tau_g(0)|\cdot\Delta\omega_{\mathrm{3dB}} \xrightarrow{A_{\mathrm{dB}}\gg 3} \sqrt{2\ln 2 \cdot \frac{\ln 10}{20}}\sqrt{A_{\mathrm{dB}}} \approx \mathbf{0.400}\sqrt{A_{\mathrm{dB}}}$$

#### (2) 半椭圆理想色散极限 `0.565`（Kandic & Bridges, *PIER*, 2013）
Kandic 2013 问了一个更深刻的问题：在所有因果 LTI 系统中，如果强行要求：
- 在归一化频带 $|\Omega| \le 1$ 内，群时延完美恒定：$\tau_g(\Omega) \equiv -\tau_0$；
- 在频带外 $|\Omega| > 1$，幅度封顶在常数平台：$\alpha(\Omega) \equiv \Delta\alpha$。

解这个复变函数混合边值问题，得到唯一闭式解析解：

$$\ln H_{\mathrm{KB}}(s) = \Delta\alpha \left[ 1 - \left(\sqrt{s^2 + 1} - s\right) \right]$$

代入 $s = j\Omega$（$|\Omega| \le 1$）：
- 实部（幅频）：$\alpha(\Omega) = \Delta\alpha\left(1 - \sqrt{1 - \Omega^2}\right)$（一条半椭圆曲线！）；
- 虚部（相频）：$\phi(\Omega) = \Delta\alpha \cdot \Omega \implies \tau_g(\Omega) \equiv -\Delta\alpha$（完美平坦！）。

现在求它的 $+3\text{ dB}$ 幅频带宽 $\Omega_{\mathrm{3dB}}$（令 $\alpha(\Omega_{\mathrm{3dB}}) = \frac{1}{2}\ln 2$）：

$$1 - \sqrt{1 - \Omega_{\mathrm{3dB}}^2} = \frac{\ln 2}{2\Delta\alpha} \implies \Omega_{\mathrm{3dB}} = \sqrt{\frac{\ln 2}{\Delta\alpha} - \frac{(\ln 2)^2}{4\Delta\alpha^2}}$$

于是全带宽 $\Delta\omega_{\mathrm{3dB}} = 2\Omega_{\mathrm{3dB}}$ 乘以 $|\tau_g(0)| = \Delta\alpha$：

$$|\tau_g(0)|\cdot\Delta\omega_{\mathrm{3dB}} = 2\sqrt{\ln 2\cdot\Delta\alpha - \frac{(\ln 2)^2}{4}} \xrightarrow{A_{\mathrm{dB}}\gg 3} 2\sqrt{\ln 2 \cdot \frac{\ln 10}{20}}\sqrt{A_{\mathrm{dB}}} \approx \mathbf{0.565}\sqrt{A_{\mathrm{dB}}}$$

**看到了吗！** 这就是为什么全行业主流结构（微带、耦合线、谐振腔、甚至 Kandic 2024–2025 最新倒 Bessel 滤波器）的 FOM 全都被死死摁在 `0.3 ~ 0.6`！

---

### 推导 5：本项目如何打破 `0.565`？—— Hilbert-LP 与“带边保护零点”机理

**关键洞察（穿破 2013 年极限的“皇帝新衣”）**：
回头看上面 Kandic 2013 的推导！当 $A_{\mathrm{dB}} = 30\text{ dB}$ 时，$\Delta\alpha = 3.45\text{ Np}$，而 $+3\text{ dB}$ 通带只占 $\Omega_{\mathrm{3dB}} \approx 0.44$！这意味着从 $\Omega = 0.44$ 到 $\Omega = 1.0$ 这片极其宽阔的过渡带（信号幅频早已超过 3 dB、根本不在我们的有效通带内），Kandic 2013 依然强行要求群时延完美平坦！**它把超过一半的因果相位斜率预算，白白浪费在了我们根本不用的过渡带上！**

**本项目的数学重构（对应脚本 [synthesize_ngd.py](../../scripts/theory/synthesize_ngd.py)）**：
将正半轴频率离散为分段网格 $0 = u_0 < u_1 < \dots < u_M$，把未知量设为每段上的对数幅频斜率 $s_k = \alpha'(u)$（常数），利用解析积分把 Hilbert 变换精确写成矩阵乘法：

$$-\tau_g(\Omega_i) = \sum_{k=0}^{M-1} T_{ik}\, s_k, \qquad T_{ik} = \frac{1}{\pi}\ln\left|\frac{u_{k+1}^2 - \Omega_i^2}{u_k^2 - \Omega_i^2}\right|$$

现在求解一个**线性规划（LP）凸优化问题**——这是全局最优，不存在局部极小值：
- **目标**：最大化通带标称负群时延 $\tau_0$；
- **约束 1（只管通带！）**：在有效通带 $|\Omega_i| \le 1$ 内，$(1 - 0.1)\tau_0 \le -\tau_g(\Omega_i) \le (1 + 0.1)\tau_0$（带内波动 $\le \pm 10\%$）；**通带外群时延完全放飞，不加任何约束！**
- **约束 2（幅频包络）**：通带内 $0 \le \alpha_{\mathrm{dB}} \le 3\text{ dB}$（或联合均衡放宽至 $6\text{ dB}$），通带外 $-30\text{ dB} \le \alpha_{\mathrm{dB}} \le A_{\mathrm{dB}}$。

**计算机吐出的全局最优解揭示了一个震撼的物理结构（GN-NGD）**：
1. 在刚刚离开通带边缘处（$\Omega_z \approx 1.025 \sim 1.12$），最优幅频**先猛地向下挖出一个深陷波（约 $-9\text{ dB}$ 的带边保护传输零点，Guard Notch）**；
2. 紧接着在 $\Omega_p \approx 1.08 \sim 1.25$ 处**几乎垂直跃升到 $+A\text{ dB}$ 增益墙**！

**为什么这一“先挖坑、再砌墙”的操作能打破 $\sqrt{A}$ 锁定？**
回到 Hilbert 积分公式 $-\tau_g(\Omega) \propto \int \frac{u\,\alpha'(u)}{u^2-\Omega^2}\mathrm{d}u$：
- 紧贴通带的高增益墙（$\alpha' \gg 0$）带来巨大的负群时延，但会让通带边缘（$\Omega \to 1^-$）的负时延翘上天；
- 挖在通带边缘的保护零点有一段陡峭的**下降沿（$\alpha' < 0$）**，它在 $\Omega \approx 1$ 附近注入了一股精准的**局部正群时延**，刚好把高增益墙造成的边缘上翘“一巴掌按平”！
- 于是高增益墙可以死死贴近通带边缘，极大提高 Hilbert 积分效率，把因果上确界直接从 `0.565` 推到 **`0.838` ($A=20\text{ dB}$) → `0.955` ($30\text{ dB}$) → `1.049` ($40\text{ dB}$) → `1.200` ($60\text{ dB}$)**！

---

## 第 2 章：项目一路踩过的 6 大真实困境（物理死胡同 + 硬件死亡陷阱）

理解一个成熟课题最快的办法，就是看清前人（以及红蓝队对抗）踩过哪些致命的坑。本项目共遇到 **6 大核心困境**：

### 困境 1：FOM > 1 的绝对数学铁律与“4 类高发学术伪路线”
Hilbert-LP 既是突破口，也是照妖镜——它给出了**所有线性因果系统的绝对数学上限**：
- 在**严格单体 2 端口 + 3 dB 通带 + $\pm 10\%$ 波动 + $A \le 20\text{ dB}$** 条件下，无穷阶因果上限被死锁在 **`0.838`（$< 1$）**！
- 很多新手会想走“黑科技”弯路，但本项目红蓝队（[red_blue_ngd_exploration.md](red_blue_ngd_exploration.md)）已逐一数学证伪了 **4 类常见陷阱**：
  1. **陷阱 A：Non-Foster（负电容/负电感 NIC）破极限** → **伪命题！** Bode-Fano 极限依赖“无源性”，所以 Non-Foster 能破；但 Kramers-Kronig NGD 极限只依赖**因果性 + 线性 + 稳定性**，根本不依赖无源性！稳定 Non-Foster 依然是因果 LTI，绝对越不过 0.838，还极易在 PCB 上自激。
  2. **陷阱 B：子带滤波器组并行（把 300 MHz 拆成 4 个 75 MHz）** → **伪命题！** 分路器与合路器本身带来的正群时延直接吃光增益；且整体仍是因果 LTI 黑盒，实际 FOM 甚至劣于单通道。
  3. **陷阱 C：纯 LPTV / N-Path 时变网络破同频极限** → **半伪命题！** 对任意因果 LPTV 系统，其同频传递函数（零次谐波 $H_0(s)$）对应时均冲激响应 $h_0(u)$，严格满足因果律，$H_0(s)$ 照样锁死在同一条 Hilbert-LP 曲线上！（但频率搬移有极高的**高 $Q$ 工程赋能价值**，见第 3 章。）
  4. **陷阱 D：带外非线性限幅器“VNA 刷分”** → **致命陷阱！** 用 VNA 单音扫频时，带外高增益单音触发二极管限幅，测出来的 $A$ 变小，账面 FOM 飙到 `2.0~3.0`。但 5G OFDM 信号近似平稳复高斯过程，**维纳预测定理证明：对平稳高斯过程，最优线性因果预测器已是全局 MMSE 最优，任何非线性都无法提升真实对消深度**，反而会因 10 dB PAPR 触发互调（IMD3/IMD5）彻底毁掉对消环路！

### 困境 2：高带外抬升 $A$ 的“噪声核弹”与远带外滚降背刺
- 单体严格 3 dB 通带硬冲 `FOM > 1`，需要 $A \approx 45\sim 50\text{ dB}$。仿真显示其带外热噪声功率会被放大 $+47.5\text{ dB}$，且 PA 邻道强信号泄露进来会直接打饱和后级辅助功放！
- 同时，任何真实放大器都不可能无限高频维持 $+40\text{ dB}$ 增益：若 $+40\text{ dB}$ 平台在 $5\,\Omega_B$ 处滚回 $0\text{ dB}$，理论 FOM 立刻从 `1.049` 暴跌至 `0.842`；在 $3\,\Omega_B$ 滚回则跌至 `0.698`。

### 困境 3：射频带通的“天价 $Q$ 值”魔咒（PCB 做不出来！）
低通原型里的带边保护零点需要 $Q = 11.4$（保守版）~ $29.9$（激进版）。如果傻傻地直接做低通→带通频率变换，搬到 $F_1 = 3.5\text{ GHz}$、带宽 300 MHz（单边 150 MHz）的射频段，所需谐振器负载品质因数会暴涨 $\frac{F_1}{\Delta f/2} = 23.3$ 倍：

$$Q_{L,\mathrm{RF}} \approx 11.4 \times \frac{3500}{150} = \mathbf{266}\ (\text{保守版}) \quad \sim \quad 29.9 \times \frac{3500}{150} = \mathbf{698}\ (\text{激进版})！$$

商用 PCB 贴片电感 $Q$ 只有 30~60，微带线谐振器 $Q$ 只有 80~120——**纯射频无源/贴片电路在 PCB 上物理不可实现！**

### 困境 4：首级串联谐振加载塌陷（Virtuoso 仿真抓出的第一个工程坑）
早期搭建理想电路时，把 $50\,\Omega$ 终端电阻直接并接在第一级反相串联 RLC 支路之前。在串联谐振频率处，该支路阻抗骤降至 $3.3\,\Omega$，与 $50\,\Omega$ 信号源形成严重分压，导致 $|S_{11}|$ 恶化至 `-1.6 dB`、通带剧烈畸变至 `10.1 dB`（[virtuoso_spectre_verification_report.md](virtuoso_spectre_verification_report.md)）。

### 困境 5：真实 10 GHz 高速运放 + 串联 RLC = 1.6 GHz 必然自激！（最致命硬件坑）
从理想 `vcvs` 换成真实商用高速运放宏模型（对标 **ADI LTC6409 / TI LMH5401**：$\mathrm{GBW} = 10\text{ GHz}$、输入寄生电容 $C_{\mathrm{in}} = 0.6\text{ pF}$、$R_{\mathrm{out}} = 3\,\Omega$）后，原双串联 RLC 拓扑瞬间爆炸：
- 反馈支路的串联电感 $L_z$ 在 ~1.6 GHz 呈现极高感抗 $j\omega L_z$，与运放反相输入端寄生电容 $C_{\mathrm{in}} = 0.6\text{ pF}$ 形成二阶 LC 滞后（$-180^\circ$ 相移）；
- 叠加运放主极点（$-90^\circ$）与次极点后，环路总相移达 **$-276^\circ$**，相位裕度 **`PM = -96.2°`**，板子焊出来 100% 在 1.6 GHz 自激啸叫！
- 如果按传统模电习惯在反馈支路并联补偿电容，又会把高频增益墙压垮，由 Kramers-Kronig 关系直接损失近一半负群时延！

### 困境 6：多级级联动态范围崩溃、GBW 时延税与 Froissart 偶极子敏感度
1. **Froissart 偶极子（Doublets）**：直接用普通矢量拟合（Vector Fitting）拟合 Hilbert-LP 目标时，算法很容易在通带内部生成紧挨着的“假零极点对”，理想状态下互相抵消看不出来，一加 0.5% 元件公差瞬间爆炸。
2. **内部节点提前削波**：多级高增益双二阶如果随便排顺序，中间某一级的带内或带边电压摆幅高达 **`+29.9 dB`**，大信号还没到输出端，中间运放就先削波饱和了。
3. **运放有限 GBW 时延税**：换上真实 10 GHz 运放后，8~10 颗级联运放固有的闭环正相移总计会“偷走”约 **+0.35 ~ 0.40 ns** 负时延，使 8 级激进版实测 FOM 从理想 `1.0226` 掉到 `0.9147`；同时高频贴片电感存在有限 $Q_L=60$ 损耗与并联寄生电容 $C_{\mathrm{par}}=0.05\text{ pF}$。

---

## 第 3 章：破局之道——本项目的四层协同解决方案

面对上述 6 大困境，本项目没有盲目堆砌器件，而是建立了**“理论层 → 系统层 → 射频架构层 → 硬件电路层”四层严密协同的完整解法**：

```mermaid
flowchart TD
    L1["1. 理论层: GN-NGD 凸优化 + 无Froissart偶极子综合<br/>释放带外时延 -> 植入带边保护零点 -> 强制极点在带外 -> 打破0.565"]
    L2["2. 系统层: 双版本路线应对口径与噪声矛盾<br/>方案A(保守): 12~14阶 + 4阶Bessel提取BPF联合均衡 (总平坦0.86dB, 净OOB+11.3dB, OFDM对消24.2dB)<br/>方案B(激进): 16~18阶严格3dB单体硬破1.0 + 带外FSL瞬态护盾 + 可选IBW追踪"]
    L3["3. 射频架构层: 同源本振零中频正交 I/Q 搬移<br/>3.5GHz射频 -> 共享LO下变频 -> DC~150MHz低Q基带处理 -> 同源LO上变频<br/>(彻底抵消LO相噪/频偏, Q值需求从266~700降回11~30, 一板覆盖多频段!)"]
    L4["4. 硬件电路层: 双并联RLC稳态重构 + 五维工程化<br/>导纳对偶H=-Yin/Yfb -> 高频电容反馈PM=58~65°无条件稳定<br/>统一220nH电感100%吸收Cpar/QL -> 极零点重配对 + 2-opt排布 + 非理想预畸变"]

    L1 --> L2 --> L3 --> L4
```

### 3.1 理论层：无 Froissart 偶极子（Froissart-Free）GN-NGD 综合
对应脚本：[synthesize_ngd.py](../../scripts/theory/synthesize_ngd.py)、[finalize_plots.py](../../scripts/theory/finalize_plots.py)。
- 先用 Hilbert-LP 求解理想复目标 $H_{\mathrm{target}}(j\omega)$；
- 用 Gustavsen-Semlyen 矢量拟合（Vector Fitting）获取高阶有理初值；
- 再进入极零点 Minimax 精修（`polish_pz`），**强制约束所有极点虚部位于通带之外（$\mathrm{Im}(p_k) > 1.05\,\Omega_B$）**，彻底杜绝通带内 Froissart 偶极子，同时锁定全左半平面最小相位结构。

### 3.2 系统层：双版本并行战略（[dual_version_ngd_proposals.md](dual_version_ngd_proposals.md)）
| 维度 | **方案 A：保守稳健版（推荐商用量产）** | **方案 B：激进突破版（零口径妥协、冲刺极限）** |
|---|---|---|
| **核心思路** | **联合幅相均衡**：让 4 阶线性相位 Bessel 提取滤波器的带边 `-5.5 dB` 滚降与 GN-NGD 的 `+6 dB` 预加重镜像互补 | **单体硬破 1.0**：不依赖任何外部均衡，单体 2 端口 VNA 严格 `3.00 dB` 通带内硬破 `FOM > 1.0` |
| **阶数与 $Q_{\max}$** | 12 阶（6 级双二阶，$Q_{\max}=11.4$），14 阶稳破 1.02 | 16 阶（8 级双二阶，$Q_{\max}=29.9$），18 阶中心稳破 1.03 |
| **带外噪声与阻塞** | 级联后净带外抬升压低至 **`+11.3 dB`**；220 MHz 阻塞 P1dB = **`-13.2 dBm`** | 带外抬升 `~50 dB`；在峰值节点并接**谐振肖特基二极管 FSL 瞬态护盾**（正常 OFDM 完全截止、零 IMD3） |
| **300 MHz 5G OFDM 对消** | **平均 24.2 dB / 最差子载波 21.0 dB**（-2.87 ns 满载） | **平均 18.1 dB / 最差 14.4 dB**（覆盖 3.5~3.6 ns 重度失配） |
| **真实器件免调良率** | **1% RC / 2% L 免调直通 100.0% 良率！** | 需 0.5% 校准（DTC/DAC 微调）后达 **100.0% 良率** |

### 3.3 射频架构层：同源本振零中频 I/Q 搬移（降维打击高 $Q_L$）
为什么方案 A 和 B 在 PCB 落地时都采用 **“正交下变频（LTC5594/ADL5380）→ 双路对称基带双二阶阵列 → 正交上变频（ADRF6720/ADL5375）”**？
1. **数学等价性**：设输入射频信号 $x_{\mathrm{RF}}(t) = \mathrm{Re}\{x_{\mathrm{BB}}(t) e^{j(\omega_{\mathrm{LO}} t + \theta_{\mathrm{LO}}(t))}\}$。下变频乘以 $e^{-j(\omega_{\mathrm{LO}} t + \theta_{\mathrm{LO}}(t))}$ 得到复基带 $x_{\mathrm{BB}}(t) = I(t) + jQ(t)$；I/Q 两路各自通过完全对称的实基带传递函数 $H_{\mathrm{BB}}(s)$；上变频再乘以**同一颗本振**产生的 $e^{+j(\omega_{\mathrm{LO}} t + \theta_{\mathrm{LO}}(t))}$！
2. **相噪与频偏天然相消**：由于上下变频共享同一路 LO，本振的相位噪声 $\theta_{\mathrm{LO}}(t)$ 在时间短延迟近似下相互抵消，对外严格等效为一个中心频率精确锁定在 $\omega_{\mathrm{LO}}$ 的**射频线性时不变带通 NGD**：$H_{\mathrm{RF}}(\omega) = H_{\mathrm{BB}}(\omega - \omega_{\mathrm{LO}})$！
3. **工程红利**：$F_1 \pm 150\text{ MHz}$ 直接变成 **DC ~ 150 MHz 基带**，$Q$ 值从 `266~698` 暴跌回 `11.4~29.9`；换一颗 PLL 本振频率，同一块 PCB 无缝覆盖 1.8 / 2.6 / 3.5 / 4.9 GHz 全频段；频段 B（1.3 GHz，单边 650 MHz）也可由 1 GHz 带宽的 LTC5594 + ADRF6720 + 10 GHz GBW 运放覆盖！

### 3.4 硬件电路层：双并联 RLC 稳态重构 + 寄生吸收 + 动态范围优化
对应脚本与报告：[nonideal_predistortion.py](../../scripts/theory/nonideal_predistortion.py)、[nonideal_hardware_verification_report.md](nonideal_hardware_verification_report.md)。

1. **双并联 RLC 导纳对偶重构（零代价根治 1.6 GHz 自激）**：
   把输入支路与反馈支路全部改成**并联 RLC 导纳** $Y_{\mathrm{in}}(s)$ 与 $Y_{\mathrm{fb}}(s)$，反相放大器传递函数为：
   $$H(s) = -\frac{Y_{\mathrm{in}}(s)}{Y_{\mathrm{fb}}(s)} = -\frac{C_z}{C_p}\cdot\frac{s^2 + \frac{1}{R_z C_z}s + \frac{1}{L_0 C_z}}{s^2 + \frac{1}{R_p C_p}s + \frac{1}{L_0 C_p}}$$
   - **高频绝对稳定**：在 GHz 频段，电容导纳 $sC$ 远大于电感导纳 $1/(sL)$，高频反馈系数趋于纯实数 $\beta_\infty = \frac{C_p}{C_p + C_z + C_{\mathrm{in}}}$，零附加滞后相移！最差级相位裕度直接从 `-96.2°` 跃升至 **`+65.5°`（保守）/ `+58.6°`（激进）**！
   - **高频增益墙零损失**：高频渐近增益 $-C_z/C_p = -\omega_p^2/\omega_z^2$ 完美保留 $+A\text{ dB}$ 增益墙，负群时延一纳秒都不丢！
   - **全电路统一 220 nH 标准电感 + 寄生 100% 吸收**：每级仅需同一种 Coilcraft `220 nH` ($Q_L=60$) 贴片电感；电感并联自谐振寄生电容 $C_{\mathrm{par}}=0.05\text{ pF}$ 直接从外接 $C_z, C_p$ 中扣除；电感有限 $Q_L$ 的串联损耗折算为并联等效电阻 $R_{L,\mathrm{eq}} = (\omega L_0)^2/\mathrm{ESR}$，直接从外接 $R_z, R_p$ 中预扣除！
2. **输入缓冲器解决 $S_{11}$ 塌陷**：在 $50\,\Omega$ 终端后插入单位增益宽带缓冲器，实测 $S_{11} = -37\text{ dB}$。
3. **极零点就近配对 + 2-opt 级联顺序优化**：
   - 将相邻频率的零点与极点重新配对，彻底消灭激进版单级 42 dB 尖峰；
   - 对 6~8 级排列顺序做全排列/2-opt 搜索（总 $S_{21}$ 完全不变），把内部节点带内最大摆幅从 `+29.9 dB` 压到 **`+6.5 dB`**（保守）/ `+3.3 dB`（激进），实测带内 **IIP3 = +26.3 dBm、P1dB = +9.6 dBm**！

---

## 第 4 章：研究生前 4 周接手实操路线图与后续发论文/打样切入点

### 4.1 仓库文件地图（按阅读与上手顺序）
1. **概念入门**：[README.md](../../README.md) → [PA_NGD_电路原理与研究思路入门手册.pdf](PA_NGD_电路原理与研究思路入门手册.pdf) → 本文档 → [ngd_frontier_literature_review.md](ngd_frontier_literature_review.md)
2. **理论与系统仿真**：[red_blue_ngd_exploration.md](red_blue_ngd_exploration.md) → [dual_version_ngd_proposals.md](dual_version_ngd_proposals.md) → `scripts/theory/` 下全部 Python 脚本
3. **电路与 Spectre Sign-Off**：[virtuoso_spectre_verification_report.md](virtuoso_spectre_verification_report.md) → [nonideal_hardware_verification_report.md](nonideal_hardware_verification_report.md) → `virtuoso/scripts/` 与 `virtuoso/signoff-data/real/`
4. **服务器 EDA 工具**：[AGENTS.md](../../AGENTS.md) 与 `tools/virtuoso-tunnel/README.md`

### 4.2 前 4 周循序渐进实操清单
- **第 1 周（理论代码全复现）**：
  - 在本地 Python 环境逐行读懂并运行 [synthesize_ngd.py](../../scripts/theory/synthesize_ngd.py)（理解 Hilbert-LP 矩阵 $T$、Vector Fitting 与极零点精修）、[finalize_plots.py](../../scripts/theory/finalize_plots.py) 和 [polish_final_figs.py](../../scripts/theory/polish_final_figs.py)（理解 300 MHz 5G OFDM 闭环对消计算）。
  - 动手小实验：尝试改 `pb_max_dB`（3 dB vs 6 dB）、`A_dB`（20/30/40/50 dB）和远带外滚降点 `w_ro`，亲手画出 FOM 随参数的变化规律。
- **第 2 周（非理想硬件建模 + 服务器 Virtuoso 上手）**：
  - 精读并运行 [nonideal_predistortion.py](../../scripts/theory/nonideal_predistortion.py)，搞懂串联→并联 RLC 参数换算、`opamp_A(s)` 两极点宏模型、STB 环路增益与 2-opt 级联排布算法。
  - 按 `tools/virtuoso-tunnel/` 说明启动端口 `65458` 隧道连上学院服务器 `172.16.108.251`（`mst002`），在 Virtuoso 中打开 `PA_NGD` 库，对照 [06_build_pa_ngd_real.il](../../virtuoso/scripts/06_build_pa_ngd_real.il) 和 [run_spectre_real_verify.sh](../../virtuoso/scripts/run_spectre_real_verify.sh) 亲手复现一次 SP/Noise/STB/Tran/HB/MC 仿真。
- **第 3~4 周（切入你的专属创新点与阶段二打样！）**：
  目前项目阶段一已非常扎实，但距离**阶段二 PCB 实测达标**和 **IEEE TMTT / TCAS-I 高水平论文发表**，还有 **5 个现成的、高含金量的研究子课题** 可以立即接棒推进：
  1. **真实器件下硬破 `FOM > 1.02`**：目前 8 级激进版在 10 GHz 运放 + $Q_L=60$ 贴片电感下实测 `FOM = 0.915`（因运放 GBW 时延税吃掉 0.35 ns）。你可以推进两条路径：① 换用 Coilcraft `1812SMS` 高 Q 空心贴片电感（$Q_L = 110\sim 130$）并把激进版扩至 9 级（18 阶）；② 把保守联合均衡版从 6 级扩至 7 级（14 阶），在保持 100% 良率与高抗阻塞的同时，真实器件直接破 `1.0`！
  2. **补全“射频 I/Q 混频器 + 基带双并联 RLC”完整射频链路精仿**：目前 Spectre 实测在基带（DC~150 MHz）完成。下一步在 ADS 2022（服务器 `/opt/ADS2022`）或 Spectre 中导入 **ADI LTC5594 / ADRF6720 / LTC6409** 真实器件 SPICE/S 参数与非线性模型，跑完整的 3.5 GHz（频段 A）及 1.3 GHz（频段 B）**射频包络（Envelope）/ 谐波平衡（HB）** 5G NR OFDM 闭环对消，定量评估本振泄露、I/Q 幅相失配（镜像抑制）对对消深度的影响。
  3. **带外 FSL 瞬态护盾的电路级协同验证**：参考 Phudpong & Hunter (2009) 谐振带阻 FSL 结构，在激进版或高带外增益级并联谐振肖特基软钳位支路，用 Spectre HB/Tran 量化验证“正常 5G OFDM 零 IMD3 恶化 + 强带外阻塞/阶跃瞬态精准钳位”的临界阈值设计法。
  4. **理论补强（冲顶刊必做）**：将本项目 Hilbert-LP GN-NGD 与新查出的 **Kandic & Bridges (2021, *PIER B* Vol. 94, Sallen-Key $A^{3/4}$ 标度律)** 进行严格解析与数值对标，并推导带边保护零点在有限阶数下的渐近标度律。
  5. **阶段二 6 层混压 PCB（RO4350B + FR4）EM 联合仿真与自动校准设计**：提取真实焊盘/走线寄生参数加入预畸变重优化，设计 I/Q 镜面对称走线与 DTC/DAC 校准接口，走向打样实测闭环！
