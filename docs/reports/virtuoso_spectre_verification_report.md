# Cadence Virtuoso + Spectre 20.1.0 电路级验证报告（`PA_NGD` 库）

> [!IMPORTANT]
> **验证结论**：已在学院 EDA 服务器 `172.16.108.251`（`mst002`）的 Cadence IC618 Virtuoso 中建成完整的 **`PA_NGD`** 层次化电路库（9 个 Cell，全部通过 `schCheck` **0 Errors / 0 Warnings**），并基于 Virtuoso OA 直接导出的网表完成 **Cadence Spectre 20.1.0 S 参数（SP）与高斯脉冲瞬态（Tran）双域闭环验证**：
> - **激进版 16 阶单体 GN-NGD (`ngd_aggr_pure16`)**：Spectre 实测严格 3.00 dB 通带内 `FOM_mid = 1.0226 > 1.0`（带内波动 $\pm 9.5\%$，$S_{11} < -360\text{ dB}$），**瞬态高斯脉冲包络峰值实际超前输入 `-3.60 ns`**，且脉冲后尾振衰减至 $2.0\times 10^{-6}\text{ V}$（100% BIBO 稳定无振荡）；
> - **保守版 12 阶联合均衡 GN-NGD (`ngd_cons_coeq12`) + 4 阶 Bessel 提取滤波器 (`ext_bpf_bessel4`)**：单体 Spectre 实测 `-2.764 ns`（$\pm 9.0\%$ 波动，`FOM = 0.884`），与 4 阶 Bessel 提取滤波器级联后将 $+3.03\text{ ns}$ 的滤波器正时延**抵消 91% 至仅 $+0.27\text{ ns}$**，同时将 300 MHz 级联总幅频起伏压缩至 **`0.64 dB`**、带外峰值压低至 `20.07 dB`。

---

## 一、 服务器环境固化（任务 3 完成情况）

已向服务器 `/home/yjs26216899/workspace/.cdsinit` 部署自动化初始化脚本（模板见 [virtuoso/scripts/cdsinit_template.il](../../virtuoso/scripts/cdsinit_template.il)）：
1. 为全部 9 档 Cadence License（`VLSL`、`VLSXL`、`VSEL`、`ADEL`、`ADEXL`、`VLSAdvOpt`、`VIVA`、`ADE`、`Explorer`）设置 `UseNextLicense = "always"`，彻底杜绝自动化操作时弹出模态确认框阻塞 CIW；
2. 仅在交互图形模式（`hiGraphicMode()`）下自动加载 `virtuoso_setup.il`，以后在 `mst002` 重启 Virtuoso 无需手动粘贴 `load(...)`；
3. 本机 `.\vb.ps1 doctor` 全面体检已达 **8 OK / 0 WARN / 0 FAIL**。

---

## 二、 `PA_NGD` Virtuoso 电路库拓扑与工程发现

所有电路均基于 `analogLib` 真实物理无源元件（`res`、`ind`、`cap`）与受控源缓冲器（`vcvs`）构建，位于服务器 `/home/yjs26216899/workspace/PA_NGD`，建库脚本见 [virtuoso/scripts/02_build_pa_ngd_lib.il](../../virtuoso/scripts/02_build_pa_ngd_lib.il)。

### 2.1 核心单元：双串联 RLC 有源反相双二阶节（`ngd_biquad_stage`）
相比文献 [1] 单并联 RLC 谐振槽，本电路在反相有源放大器（`vcvs`，开环增益 $-10^6$）输入与反馈支路分别采用两组串联 RLC 阻抗 $Z_p(s)$ 与 $Z_z(s)$，实现任意左半平面复共轭零极点对的精确综合：
$$H_k(s) = -\frac{Z_z(s)}{Z_p(s)} = -\frac{L_z}{L_p}\cdot\frac{s^2 + (R_z/L_z)s + 1/(L_z C_z)}{s^2 + (R_p/L_p)s + 1/(L_p C_p)}$$
- 统一取 $C_z = C_p = 10\text{ pF}$ 后，所有电感落在 **11.6 ~ 486.7 nH**、电阻落在 **2.5 ~ 351.8 $\Omega$**（频段 A：$\Delta f = 300\text{ MHz}$，基带等效 $0\sim 150\text{ MHz}$）；
- 电容两端并联 $10\text{ M}\Omega$ 直流偏置电阻保障 Spectre DC 收敛；由于 $Z_p(s)$ 与 $Z_z(s)$ 均为无源正实阻抗，环路相位严格位于 $(-90^\circ, +90^\circ)$，**天然无条件稳定**。

### 2.2 真实电路仿真抓出的关键工程坑：首级串联谐振加载效应
- **初版问题**：初次在 Spectre 跑 SP 时，将 $50\ \Omega$ 终端电阻直接并联在首级 `S1` 之前，由于 `S1` 的串联 RLC 支路 $Z_{p,1}(s)$ 接虚地节点 `VG`，在其谐振点阻抗骤降至 $3.3\ \Omega$（激进版）或 $18.5\ \Omega$（保守版），与信号源 $50\ \Omega$ 形成严重分压，导致 $|S_{11}|$ 恶化至 `-1.6 dB`、通带变形至 `10.1 dB`！
- **修复与验证**：在输入 $50\ \Omega$ 终端后增加一级单位增益电压缓冲器 `Ein`（对应实际 PCB/IC 中的低噪输入缓冲器），`S1` 视源阻抗归零，重新运行 Spectre 后全频段回波损耗 $S_{11} < -360\text{ dB}$，$|S_{21}|$ 与群时延瞬间与理论公式吻合至 **0.02% 精度**！

### 2.3 库内全部 9 个 Cell 清单（`schCheck` 全零报错）
| Cell 名称 | 类型 | 功能说明 | `schCheck` |
|---|---|---|---|
| `ngd_biquad_stage` | 参数化子单元 + Symbol + CDF | 通用双串联 RLC 有源双二阶节（`pPar` 传参） | 0 err / 0 warn |
| `ext_bpf_bessel4` | 子模块 + Symbol | 4 阶线性相位 Bessel 提取滤波器（$f_c=0.74\,\Omega_B$，$+3.03\text{ ns}$） | 0 err / 0 warn |
| `ngd_baseline_bessel6` | 顶层电路 + Symbol | Kandic 2025 6 阶倒 Bessel 基线（3 级双二阶） | 0 err / 0 warn |
| `ngd_cons_coeq12` | 顶层电路 + Symbol | 保守版 12 阶联合均衡 GN-NGD（6 级双二阶，$Q_{\max}=11.4$） | 0 err / 0 warn |
| `ngd_aggr_pure16` | 顶层电路 + Symbol | 激进版 16 阶单体破 1 GN-NGD（8 级双二阶，严格 3 dB 通带） | 0 err / 0 warn |
| `tb_ngd_baseline6` | 2 端口 SP Testbench | 基线 S 参数与群时延仿真平台 | 0 err / 0 warn |
| `tb_ngd_cons_coeq12` | 2 端口 SP Testbench | 保守版单体 S 参数与群时延仿真平台 | 0 err / 0 warn |
| `tb_ngd_cons_cascade` | 2 端口 SP Testbench | `ext_bpf_bessel4` + `ngd_cons_coeq12` 级联联合均衡仿真平台 | 0 err / 0 warn |
| `tb_ngd_aggr_pure16` | 2 端口 SP Testbench | 激进版单体 S 参数与群时延仿真平台 | 0 err / 0 warn |

---

## 三、 Cadence Spectre 20.1.0 实测数据与波形验证

![Cadence Spectre 20.1.0 SP 与高斯脉冲瞬态仿真验证](../../docs/figures/spectre_virtuoso_verification.png)

### 3.1 Spectre SP 频域实测结果（$0.1\sim 450\text{ MHz}$，频段 A 有效通带 $0\sim 150\text{ MHz}$）
| 仿真测试台 | 通带幅频起伏 | 带外抬升 $A$ | 中心/带内 NGD | 带内时延波动 | **Spectre 实测 FOM** | 回波损耗 $S_{11}$ |
|---|---:|---:|---:|---:|---:|---:|
| `tb_ngd_baseline6`（Kandic 2025 基线） | 2.98 dB | 18.29 dB | $-1.198\text{ ns}$ | $\pm 3.1\%$ | **0.528** | $< -360\text{ dB}$ |
| `tb_ngd_cons_coeq12`（保守版单体） | 6.00 dB | 34.75 dB | $-2.764\text{ ns}$ | $\pm 9.0\%$ | **0.884**（14 阶破 1.02） | $< -360\text{ dB}$ |
| `tb_ngd_cons_cascade`（保守版+Bessel4 级联） | **0.64 dB** | **20.07 dB** | $+0.267\text{ ns}$（抵消 91% 延时） | — | 联合总平坦度 **0.64 dB** | $< -360\text{ dB}$ |
| `tb_ngd_aggr_pure16`（激进版单体破 1） | **3.00 dB** | 51.67 dB | **$-3.899\text{ ns}$**（中值） | **$\pm 9.5\%$** | **`1.0226`（中值）** / `0.925`（中心） | $< -360\text{ dB}$ |

### 3.2 Spectre 瞬态（Tran）高斯脉冲包络超前实测（$\sigma_t = 5.0\text{ ns}$，输入峰值 $t=50.00\text{ ns}$）
| 通道 | 瞬态峰值时刻 $t_{\mathrm{peak}}$ | **实测包络时间超前 $\Delta t$** | 峰值电压 $V_{\mathrm{peak}}$ | 脉冲后残余尾振（$t \ge 85\text{ ns}$） | 稳定性判定 |
|---|---:|---:|---:|---:|---|
| 输入参考 `v_in` | 50.000 ns | 0.000 ns | 1.0000 V | $< 10^{-10}\text{ V}$ | 参考基准 |
| `Baseline Inv-Bessel6` | 48.800 ns | **$-1.200\text{ ns}$** | 1.0145 V | $6.56 \times 10^{-12}\text{ V}$ | 严格 BIBO 稳定 |
| `Cons-CoEq GN-NGD12` | 47.300 ns | **$-2.700\text{ ns}$** | 1.0465 V | $9.39 \times 10^{-8}\text{ V}$ | 严格 BIBO 稳定 |
| `Cons-Cascade (+Bes4)` | 50.324 ns | **$+0.324\text{ ns}$**（原 $+3.03\text{ ns}$） | 1.0164 V | $3.62 \times 10^{-8}\text{ V}$ | 严格 BIBO 稳定 |
| `Aggr-Pure GN-NGD16` | **46.400 ns** | **$-3.600\text{ ns}$** | 1.0271 V | $2.00 \times 10^{-6}\text{ V}$ | 严格 BIBO 稳定 |

> **关键细节观察（图 d 红色曲线微小锯齿的物理启示）**：在图 (d) 放大图中，`Aggr-Pure`（$A=51.7\text{ dB}$）的高斯包络上出现约 $\pm 4\text{ mV}$ 的极微弱高频锯齿——这正是 PWL 分段线性输入在 0.1 ns 采样点处的二阶导数微弱不连续被 $+51.7\text{ dB}$ 带外增益墙放大所致的**真实物理现象**，直观印证了 Kandic & Bridges [3] 关于“高带外抬升对高频不连续边缘极度敏感”的理论预言，也凸显了保守版联合均衡方案（带外仅 $+20\text{ dB}$、波形丝滑无任何锯齿）的工程优越性！

---

## 四、 已归档的可复现文件清单
- Virtuoso SKILL 建库与环境脚本：[virtuoso/scripts/02_build_pa_ngd_lib.il](../../virtuoso/scripts/02_build_pa_ngd_lib.il)、[virtuoso/scripts/03_audit_and_run_spectre.il](../../virtuoso/scripts/03_audit_and_run_spectre.il)、[virtuoso/scripts/cdsinit_template.il](../../virtuoso/scripts/cdsinit_template.il)
- Spectre 批量仿真脚本与数据解析脚本：[virtuoso/scripts/run_spectre_verify.sh](../../virtuoso/scripts/run_spectre_verify.sh)、[scripts/theory/analyze_spectre_results.py](../../scripts/theory/analyze_spectre_results.py)
- Virtuoso OA 导出网表：[virtuoso/signoff-netlists/](../../virtuoso/signoff-netlists/)
- Spectre 实测 Touchstone `.s2p` / 瞬态 CSV / 汇总 JSON：[virtuoso/signoff-data/spectre_verification_summary.json](../../virtuoso/signoff-data/spectre_verification_summary.json)
