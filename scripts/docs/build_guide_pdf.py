import base64
import os
import subprocess
import sys
import tempfile

REPO_ROOT = r'c:\Users\23093\Desktop\PA负延迟'
OUT_HTML = os.path.join(tempfile.gettempdir(), 'PA_NGD_guide_render.html')
OUT_PDF  = os.path.join(REPO_ROOT, 'docs', 'reports', 'PA_NGD_电路原理与研究思路入门手册.pdf')

def img_data_uri(rel_path):
    full = os.path.join(REPO_ROOT, rel_path)
    ext = os.path.splitext(full)[1].lower().lstrip('.')
    mime = 'image/jpeg' if ext in ('jpg', 'jpeg') else 'image/png'
    with open(full, 'rb') as f:
        b64 = base64.b64encode(f.read()).decode('ascii')
    return f'data:{mime};base64,{b64}'

IMG_PROBLEM  = img_data_uri('问题.jpg')
IMG_DUAL     = img_data_uri(r'docs\figures\dual_version_ngd_performance.png')
IMG_OFDM     = img_data_uri(r'docs\figures\dual_version_ofdm_cancellation.png')
IMG_SPECTRE  = img_data_uri(r'docs\figures\spectre_virtuoso_verification.png')

# ==============================================================================
# Clean Hand-Crafted Vector SVG Circuit & Concept Diagrams
# ==============================================================================

SVG_SYSTEM_LOOP = r'''
<svg viewBox="0 0 860 275" width="100%" xmlns="http://www.w3.org/2000/svg" font-family="Microsoft YaHei, SimHei, sans-serif">
  <defs>
    <marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#1e3a5f"/>
    </marker>
    <marker id="arrR" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#b91c1c"/>
    </marker>
    <marker id="arrG" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#15803d"/>
    </marker>
  </defs>
  <rect x="2" y="2" width="856" height="271" rx="10" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5"/>
  <!-- Title -->
  <text x="430" y="26" text-anchor="middle" font-size="14" font-weight="bold" fill="#0f2a4a">图 1-1：PA 前馈对消实现双工器减腔架构 — 为什么辅助路必须放负时延器 (-D)？</text>

  <!-- Main Path Highlight -->
  <rect x="24" y="42" width="812" height="72" rx="8" fill="#eff6ff" stroke="#93c5fd" stroke-dasharray="5,3"/>
  <text x="36" y="58" font-size="11" font-weight="bold" fill="#1d4ed8">主路（高功率发射通路，短路径、快到达：例如正延时 τ_main ≈ 1.5 ns，绝不能加长电缆！）</text>

  <!-- PA Triangle -->
  <line x1="35" y1="86" x2="72" y2="86" stroke="#1e3a5f" stroke-width="2" marker-end="url(#arr)"/>
  <polygon points="75,64 75,108 125,86" fill="#dbeafe" stroke="#1e3a5f" stroke-width="2"/>
  <text x="93" y="90" text-anchor="middle" font-size="12" font-weight="bold" fill="#0f2a4a">PA</text>

  <!-- Coupler 1 -->
  <line x1="125" y1="86" x2="185" y2="86" stroke="#1e3a5f" stroke-width="2"/>
  <rect x="185" y="70" width="76" height="32" rx="4" fill="#fff" stroke="#1e3a5f" stroke-width="1.8"/>
  <text x="223" y="90" text-anchor="middle" font-size="11" font-weight="bold" fill="#0f2a4a">耦合器 1</text>

  <!-- Main path isolator/line -->
  <line x1="261" y1="86" x2="355" y2="86" stroke="#1e3a5f" stroke-width="2" marker-end="url(#arr)"/>
  <rect x="358" y="68" width="128" height="36" rx="5" fill="#fff" stroke="#1e3a5f" stroke-width="1.8"/>
  <text x="422" y="84" text-anchor="middle" font-size="11" font-weight="bold" fill="#0f2a4a">主路隔离器/短线</text>
  <text x="422" y="99" text-anchor="middle" font-size="10" fill="#1d4ed8">正延时 +1.5 ns</text>

  <!-- Coupler 2 -->
  <line x1="486" y1="86" x2="565" y2="86" stroke="#1e3a5f" stroke-width="2" marker-end="url(#arr)"/>
  <rect x="568" y="70" width="84" height="32" rx="4" fill="#fef3c7" stroke="#b45309" stroke-width="2"/>
  <text x="610" y="90" text-anchor="middle" font-size="11" font-weight="bold" fill="#92400e">耦合器 2(对消)</text>

  <!-- Duplexer BPF -->
  <line x1="652" y1="86" x2="690" y2="86" stroke="#1e3a5f" stroke-width="2" marker-end="url(#arr)"/>
  <rect x="693" y="66" width="84" height="40" rx="5" fill="#dcfce7" stroke="#15803d" stroke-width="1.8"/>
  <text x="735" y="83" text-anchor="middle" font-size="11" font-weight="bold" fill="#14532d">减腔双工器</text>
  <text x="735" y="99" text-anchor="middle" font-size="10" fill="#15803d">少 2~3 个腔!</text>

  <!-- Antenna -->
  <line x1="777" y1="86" x2="812" y2="86" stroke="#1e3a5f" stroke-width="2"/>
  <line x1="812" y1="86" x2="812" y2="62" stroke="#1e3a5f" stroke-width="2"/>
  <polygon points="802,62 822,62 812,76" fill="none" stroke="#1e3a5f" stroke-width="2"/>

  <!-- Aux Path Box -->
  <rect x="165" y="136" width="510" height="122" rx="8" fill="#fef2f2" stroke="#fca5a5" stroke-dasharray="5,3"/>
  <text x="178" y="154" font-size="11" font-weight="bold" fill="#991b1b">辅助对消支路（低功率，先慢后快：+4.5 ns 经过负时延 -3.0 ns → 净延时 +1.5 ns，完美对齐主路！）</text>

  <!-- Tap down from Coupler 1 -->
  <path d="M 223,102 L 223,195 L 250,195" fill="none" stroke="#b91c1c" stroke-width="2" marker-end="url(#arrR)"/>

  <!-- Extraction filter -->
  <rect x="253" y="170" width="114" height="48" rx="5" fill="#fff" stroke="#b91c1c" stroke-width="1.8"/>
  <text x="310" y="189" text-anchor="middle" font-size="11" font-weight="bold" fill="#0f2a4a">提取部分信号</text>
  <text x="310" y="204" text-anchor="middle" font-size="10" fill="#b91c1c">(Bessel 提取BPF)</text>
  <text x="310" y="215" text-anchor="middle" font-size="9.5" fill="#64748b">引入正延时 +3.0 ns</text>

  <!-- Arrow to -D -->
  <line x1="367" y1="194" x2="397" y2="194" stroke="#b91c1c" stroke-width="2" marker-end="url(#arrR)"/>

  <!-- -D Blue Box (Hero!) -->
  <rect x="400" y="166" width="112" height="56" rx="6" fill="#1d4ed8" stroke="#1e3a8a" stroke-width="2.2"/>
  <text x="456" y="188" text-anchor="middle" font-size="13" font-weight="bold" fill="#ffffff">负时延器 (-D)</text>
  <text x="456" y="204" text-anchor="middle" font-size="10.5" fill="#dbeafe">本项目核心器件!</text>
  <text x="456" y="217" text-anchor="middle" font-size="9.5" fill="#bfdbfe">超前补偿 -3.0 ns</text>

  <!-- Arrow to Aux Amp -->
  <line x1="512" y1="194" x2="542" y2="194" stroke="#15803d" stroke-width="2" marker-end="url(#arrG)"/>

  <!-- Aux Amp -->
  <polygon points="545,172 545,216 595,194" fill="#dcfce7" stroke="#15803d" stroke-width="2"/>
  <text x="564" y="198" text-anchor="middle" font-size="10" font-weight="bold" fill="#14532d">辅助PA</text>
  <text x="568" y="232" text-anchor="middle" font-size="9.5" fill="#64748b">反相180° +1.5ns</text>

  <!-- Return up to Coupler 2 -->
  <path d="M 595,194 L 610,194 L 610,104" fill="none" stroke="#15803d" stroke-width="2" marker-end="url(#arrG)"/>

  <!-- Summary formula badge -->
  <rect x="200" y="234" width="320" height="18" rx="4" fill="#ffffff" stroke="#e2e8f0"/>
  <text x="360" y="247" text-anchor="middle" font-size="10" font-weight="bold" fill="#0f2a4a">对消条件：τ_aux = (+3.0 + 1.5 - 3.0) ns = +1.5 ns = τ_main (宽带对齐!)</text>
</svg>
'''

SVG_CAUSALITY = r'''
<svg viewBox="0 0 860 210" width="100%" xmlns="http://www.w3.org/2000/svg" font-family="Microsoft YaHei, SimHei, sans-serif">
  <rect x="2" y="2" width="856" height="206" rx="10" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5"/>
  <text x="430" y="24" text-anchor="middle" font-size="13.5" font-weight="bold" fill="#0f2a4a">图 1-2：负群时延的直觉原理 — 它不是“预知未来”，而是“利用波形前沿斜率做模拟外推”</text>

  <!-- Left panel: Gaussian pulse reshaping -->
  <rect x="18" y="36" width="405" height="158" rx="6" fill="#ffffff" stroke="#e2e8f0"/>
  <text x="220" y="54" text-anchor="middle" font-size="11.5" font-weight="bold" fill="#1e3a5f">(a) 平滑带限包络：输出峰值早于输入峰值</text>
  <!-- Axes -->
  <line x1="45" y1="168" x2="395" y2="168" stroke="#64748b" stroke-width="1.2"/>
  <line x1="45" y1="168" x2="45" y2="66" stroke="#64748b" stroke-width="1.2"/>
  <text x="398" y="172" font-size="10" fill="#64748b">t</text>
  <!-- Input Gaussian (peak at x=255) -->
  <path d="M 65,168 C 140,168 185,155 215,112 C 232,88 244,74 255,74 C 266,74 278,88 295,112 C 325,155 355,168 385,168"
        fill="none" stroke="#1e293b" stroke-width="2.2"/>
  <!-- Output Advanced Gaussian (peak at x=210, starts at SAME front edge x=65!) -->
  <path d="M 65,168 C 118,165 152,140 175,105 C 190,82 200,72 210,72 C 222,72 238,90 258,122 C 285,158 318,168 375,168"
        fill="none" stroke="#dc2626" stroke-width="2.3"/>
  <line x1="255" y1="74" x2="255" y2="168" stroke="#1e293b" stroke-dasharray="3,3" stroke-width="1.2"/>
  <line x1="210" y1="72" x2="210" y2="168" stroke="#dc2626" stroke-dasharray="3,3" stroke-width="1.2"/>
  <!-- Advance arrow -->
  <line x1="253" y1="86" x2="213" y2="86" stroke="#dc2626" stroke-width="1.8"/>
  <polygon points="212,86 220,82 220,90" fill="#dc2626"/>
  <text x="233" y="68" text-anchor="middle" font-size="10.5" font-weight="bold" fill="#dc2626">超前 Δt &lt; 0</text>
  <text x="315" y="96" font-size="10" fill="#1e293b">— 输入波包</text>
  <text x="315" y="112" font-size="10" fill="#dc2626">— 输出波包</text>
  <text x="115" y="185" text-anchor="middle" font-size="9.5" fill="#15803d">波前起点完全相同（不违背因果律!）</text>

  <!-- Right panel: Frequency domain phase & magnitude -->
  <rect x="438" y="36" width="405" height="158" rx="6" fill="#ffffff" stroke="#e2e8f0"/>
  <text x="640" y="54" text-anchor="middle" font-size="11.5" font-weight="bold" fill="#1e3a5f">(b) 频域真相：中心“衰减凹坑”+带外“增益抬升 A”</text>
  <!-- Axes -->
  <line x1="468" y1="168" x2="818" y2="168" stroke="#64748b" stroke-width="1.2"/>
  <line x1="640" y1="168" x2="640" y2="66" stroke="#94a3b8" stroke-dasharray="3,3" stroke-width="1.1"/>
  <text x="640" y="182" text-anchor="middle" font-size="10" fill="#475569">中心频率 f0</text>
  <rect x="580" y="66" width="120" height="102" fill="#eff6ff" opacity="0.65"/>
  <text x="640" y="79" text-anchor="middle" font-size="9.5" font-weight="bold" fill="#1d4ed8">3dB 通带 Δω</text>
  <!-- Magnitude notch curve -->
  <path d="M 475,85 L 550,85 C 575,85 595,148 640,148 C 685,148 705,85 730,85 L 810,85"
        fill="none" stroke="#1d4ed8" stroke-width="2.4"/>
  <!-- Phase positive slope inside band -->
  <path d="M 555,126 C 585,144 615,135 640,118 C 665,101 695,92 725,110"
        fill="none" stroke="#dc2626" stroke-width="2.0" stroke-dasharray="5,3"/>
  <!-- A (dB) annotation -->
  <line x1="762" y1="85" x2="762" y2="148" stroke="#0f766e" stroke-width="1.6"/>
  <line x1="756" y1="85" x2="768" y2="85" stroke="#0f766e" stroke-width="1.5"/>
  <line x1="756" y1="148" x2="768" y2="148" stroke="#0f766e" stroke-width="1.5"/>
  <text x="792" y="120" text-anchor="middle" font-size="10.5" font-weight="bold" fill="#0f766e">带外抬升</text>
  <text x="792" y="134" text-anchor="middle" font-size="10.5" font-weight="bold" fill="#0f766e">A (dB)</text>
  <text x="515" y="110" font-size="9.5" fill="#1d4ed8">— 幅频 |S21|</text>
  <text x="515" y="125" font-size="9.5" fill="#dc2626">-- 相位 φ(正斜率!)</text>
</svg>
'''

SVG_BIQUAD = r'''
<svg viewBox="0 0 860 342" width="100%" xmlns="http://www.w3.org/2000/svg" font-family="Microsoft YaHei, SimHei, sans-serif">
  <rect x="2" y="2" width="856" height="338" rx="10" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5"/>
  <text x="430" y="24" text-anchor="middle" font-size="14" font-weight="bold" fill="#0f2a4a">图 4-1：核心积木 ngd_biquad_stage 完整内部原理图（双串联 RLC 有源反相双二阶节）</text>

  <!-- Feedback Zz box highlight -->
  <rect x="405" y="42" width="355" height="106" rx="8" fill="#fef2f2" stroke="#fca5a5" stroke-dasharray="5,3"/>
  <text x="582" y="58" text-anchor="middle" font-size="11" font-weight="bold" fill="#b91c1c">反馈串联支路 Z_z(s) —— 专门负责在传递函数分子上造出“左半平面零点”！</text>

  <!-- Input Zp box highlight -->
  <rect x="52" y="160" width="340" height="118" rx="8" fill="#eff6ff" stroke="#93c5fd" stroke-dasharray="5,3"/>
  <text x="222" y="270" text-anchor="middle" font-size="11" font-weight="bold" fill="#1d4ed8">输入串联支路 Z_p(s) —— 专门负责在传递函数分母上造出“左半平面极点”！</text>

  <!-- Main horizontal wire y=198 -->
  <!-- IN Pin -->
  <circle cx="38" cy="198" r="5" fill="#1e3a5f"/>
  <text x="20" y="202" font-size="12" font-weight="bold" fill="#0f2a4a">IN</text>
  <line x1="43" y1="198" x2="78" y2="198" stroke="#1e293b" stroke-width="2"/>

  <!-- Rp -->
  <rect x="78" y="188" width="52" height="20" rx="2" fill="#fff" stroke="#1d4ed8" stroke-width="2"/>
  <text x="104" y="202" text-anchor="middle" font-size="11" font-weight="bold" fill="#1d4ed8">R_p</text>
  <line x1="130" y1="198" x2="165" y2="198" stroke="#1e293b" stroke-width="2"/>

  <!-- Lp (inductor arcs) -->
  <path d="M 165,198 Q 173,182 181,198 Q 189,182 197,198 Q 205,182 213,198 Q 221,182 229,198" fill="none" stroke="#1d4ed8" stroke-width="2.2"/>
  <text x="197" y="180" text-anchor="middle" font-size="11" font-weight="bold" fill="#1d4ed8">L_p</text>
  <line x1="229" y1="198" x2="275" y2="198" stroke="#1e293b" stroke-width="2"/>

  <!-- Cp -->
  <line x1="275" y1="184" x2="275" y2="212" stroke="#1d4ed8" stroke-width="2.5"/>
  <line x1="286" y1="184" x2="286" y2="212" stroke="#1d4ed8" stroke-width="2.5"/>
  <text x="280" y="178" text-anchor="middle" font-size="11" font-weight="bold" fill="#1d4ed8">C_p=10p</text>
  <line x1="286" y1="198" x2="425" y2="198" stroke="#1e293b" stroke-width="2"/>

  <!-- Rdcp parallel below Cp -->
  <line x1="252" y1="198" x2="252" y2="238" stroke="#64748b" stroke-width="1.5"/>
  <line x1="312" y1="198" x2="312" y2="238" stroke="#64748b" stroke-width="1.5"/>
  <line x1="252" y1="238" x2="262" y2="238" stroke="#64748b" stroke-width="1.5"/>
  <rect x="262" y="229" width="40" height="18" rx="2" fill="#fff" stroke="#64748b" stroke-width="1.5"/>
  <text x="282" y="242" text-anchor="middle" font-size="9.5" fill="#475569">10MΩ</text>
  <line x1="302" y1="238" x2="312" y2="238" stroke="#64748b" stroke-width="1.5"/>
  <text x="352" y="242" font-size="9.5" fill="#64748b">Rdcp(防直流悬空)</text>

  <!-- VG Node -->
  <circle cx="425" cy="198" r="4.5" fill="#dc2626"/>
  <text x="412" y="188" text-anchor="end" font-size="11.5" font-weight="bold" fill="#dc2626">虚地 VG</text>

  <!-- Feedback branch going up from VG (425,198) to y=108 -->
  <path d="M 425,198 L 425,108 L 460,108" fill="none" stroke="#1e293b" stroke-width="2"/>
  <!-- Rz -->
  <rect x="460" y="98" width="52" height="20" rx="2" fill="#fff" stroke="#b91c1c" stroke-width="2"/>
  <text x="486" y="112" text-anchor="middle" font-size="11" font-weight="bold" fill="#b91c1c">R_z</text>
  <line x1="512" y1="108" x2="546" y2="108" stroke="#1e293b" stroke-width="2"/>
  <!-- Lz -->
  <path d="M 546,108 Q 554,92 562,108 Q 570,92 578,108 Q 586,92 594,108 Q 602,92 610,108" fill="none" stroke="#b91c1c" stroke-width="2.2"/>
  <text x="578" y="90" text-anchor="middle" font-size="11" font-weight="bold" fill="#b91c1c">L_z</text>
  <line x1="610" y1="108" x2="660" y2="108" stroke="#1e293b" stroke-width="2"/>
  <!-- Cz -->
  <line x1="660" y1="94" x2="660" y2="122" stroke="#b91c1c" stroke-width="2.5"/>
  <line x1="671" y1="94" x2="671" y2="122" stroke="#b91c1c" stroke-width="2.5"/>
  <text x="666" y="138" text-anchor="middle" font-size="11" font-weight="bold" fill="#b91c1c">C_z=10p</text>
  <!-- Rdcz parallel above Cz -->
  <line x1="638" y1="108" x2="638" y2="76" stroke="#64748b" stroke-width="1.5"/>
  <line x1="695" y1="108" x2="695" y2="76" stroke="#64748b" stroke-width="1.5"/>
  <line x1="638" y1="76" x2="646" y2="76" stroke="#64748b" stroke-width="1.5"/>
  <rect x="646" y="67" width="42" height="17" rx="2" fill="#fff" stroke="#64748b" stroke-width="1.5"/>
  <text x="667" y="79" text-anchor="middle" font-size="9.5" fill="#475569">10MΩ</text>
  <line x1="688" y1="76" x2="695" y2="76" stroke="#64748b" stroke-width="1.5"/>
  <text x="728" y="80" font-size="9.5" fill="#64748b">Rdcz</text>

  <!-- Return down to OUT -->
  <path d="M 671,108 L 780,108 L 780,214" fill="none" stroke="#1e293b" stroke-width="2"/>

  <!-- Op-Amp (vcvs Eamp, egain=-1e6) -->
  <line x1="425" y1="198" x2="540" y2="198" stroke="#1e293b" stroke-width="2"/>
  <polygon points="540,174 540,254 635,214" fill="#dcfce7" stroke="#15803d" stroke-width="2.2"/>
  <text x="551" y="203" font-size="14" font-weight="bold" fill="#dc2626">−</text>
  <text x="551" y="236" font-size="13" font-weight="bold" fill="#15803d">+</text>
  <text x="582" y="212" text-anchor="middle" font-size="10.5" font-weight="bold" fill="#14532d">Eamp</text>
  <text x="582" y="226" text-anchor="middle" font-size="9.5" fill="#15803d">A = -10⁶</text>
  <!-- + input grounded -->
  <path d="M 540,232 L 505,232 L 505,258" fill="none" stroke="#1e293b" stroke-width="1.8"/>
  <line x1="493" y1="258" x2="517" y2="258" stroke="#1e293b" stroke-width="2"/>
  <line x1="497" y1="263" x2="513" y2="263" stroke="#1e293b" stroke-width="1.6"/>
  <line x1="501" y1="268" x2="509" y2="268" stroke="#1e293b" stroke-width="1.2"/>

  <!-- OUT line -->
  <line x1="635" y1="214" x2="818" y2="214" stroke="#1e293b" stroke-width="2"/>
  <circle cx="780" cy="214" r="4" fill="#1e293b"/>
  <circle cx="818" cy="214" r="5" fill="#1e3a5f"/>
  <text x="842" y="218" text-anchor="middle" font-size="12" font-weight="bold" fill="#0f2a4a">OUT</text>

  <!-- Formula bar at bottom (2 crisp centered lines, zero clipping) -->
  <rect x="20" y="284" width="820" height="46" rx="6" fill="#0f2a4a"/>
  <text x="430" y="303" text-anchor="middle" font-size="11" font-weight="bold" fill="#ffffff">核心公式：V_out / V_in = −Z_z(s) / Z_p(s) = −(L_z / L_p) · [s² + (R_z/L_z)s + 1/(L_z C_z)] / [s² + (R_p/L_p)s + 1/(L_p C_p)]</text>
  <text x="430" y="321" text-anchor="middle" font-size="10.2" fill="#93c5fd">统一取 C_z = C_p = 10 pF → 直流增益 −C_p / C_z = −1（恒为 0 dB）；反馈支路造零点，输入支路造极点！</text>
</svg>
'''

SVG_BESSEL4 = r'''
<svg viewBox="0 0 860 225" width="100%" xmlns="http://www.w3.org/2000/svg" font-family="Microsoft YaHei, SimHei, sans-serif">
  <rect x="2" y="2" width="856" height="221" rx="10" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5"/>
  <text x="430" y="24" text-anchor="middle" font-size="13.5" font-weight="bold" fill="#0f2a4a">图 4-2：前级 4 阶线性相位提取滤波器 ext_bpf_bessel4（两级缓冲 RLC 低通双二阶 + 50Ω 匹配 I/O）</text>

  <!-- IN + Rin50 + Ein -->
  <circle cx="32" cy="95" r="4.5" fill="#1e3a5f"/>
  <text x="16" y="99" font-size="11" font-weight="bold" fill="#0f2a4a">IN</text>
  <line x1="36" y1="95" x2="108" y2="95" stroke="#1e293b" stroke-width="2"/>
  <line x1="68" y1="95" x2="68" y2="115" stroke="#1e293b" stroke-width="1.8"/>
  <rect x="56" y="115" width="24" height="36" rx="2" fill="#fff" stroke="#0f766e" stroke-width="1.8"/>
  <text x="68" y="137" text-anchor="middle" font-size="9.5" font-weight="bold" fill="#0f766e">50Ω</text>
  <line x1="68" y1="151" x2="68" y2="168" stroke="#1e293b" stroke-width="1.8"/>
  <line x1="58" y1="168" x2="78" y2="168" stroke="#1e293b" stroke-width="2"/>
  <polygon points="108,76 108,114 146,95" fill="#e0f2fe" stroke="#0369a1" stroke-width="1.8"/>
  <text x="122" y="99" text-anchor="middle" font-size="9.5" font-weight="bold" fill="#0369a1">×1</text>
  <text x="125" y="128" text-anchor="middle" font-size="9.5" fill="#0369a1">Ein 缓冲</text>

  <!-- Stage B1 box -->
  <rect x="162" y="45" width="215" height="135" rx="7" fill="#ecfdf5" stroke="#6ee7b7" stroke-dasharray="4,3"/>
  <text x="270" y="61" text-anchor="middle" font-size="10.5" font-weight="bold" fill="#047857">第 1 节 Bessel 二阶 (Q1=0.52)</text>
  <line x1="146" y1="95" x2="176" y2="95" stroke="#1e293b" stroke-width="2"/>
  <rect x="176" y="85" width="46" height="20" rx="2" fill="#fff" stroke="#047857" stroke-width="1.8"/>
  <text x="199" y="99" text-anchor="middle" font-size="9.5" font-weight="bold" fill="#047857">192.1Ω</text>
  <line x1="222" y1="95" x2="242" y2="95" stroke="#1e293b" stroke-width="2"/>
  <path d="M 242,95 Q 248,80 254,95 Q 260,80 266,95 Q 272,80 278,95 Q 284,80 290,95" fill="none" stroke="#047857" stroke-width="2"/>
  <text x="266" y="79" text-anchor="middle" font-size="9.5" font-weight="bold" fill="#047857">100.5nH</text>
  <line x1="290" y1="95" x2="342" y2="95" stroke="#1e293b" stroke-width="2"/>
  <!-- Shunt C1 -->
  <line x1="316" y1="95" x2="316" y2="122" stroke="#1e293b" stroke-width="1.8"/>
  <line x1="304" y1="122" x2="328" y2="122" stroke="#047857" stroke-width="2.4"/>
  <line x1="304" y1="131" x2="328" y2="131" stroke="#047857" stroke-width="2.4"/>
  <line x1="316" y1="131" x2="316" y2="160" stroke="#1e293b" stroke-width="1.8"/>
  <line x1="306" y1="160" x2="326" y2="160" stroke="#1e293b" stroke-width="2"/>
  <text x="348" y="132" font-size="9.5" fill="#047857">10pF</text>

  <!-- E1 buffer -->
  <polygon points="392,76 392,114 430,95" fill="#e0f2fe" stroke="#0369a1" stroke-width="1.8"/>
  <text x="406" y="99" text-anchor="middle" font-size="9.5" font-weight="bold" fill="#0369a1">×1</text>
  <line x1="342" y1="95" x2="392" y2="95" stroke="#1e293b" stroke-width="2"/>
  <text x="411" y="128" text-anchor="middle" font-size="9.5" fill="#0369a1">E1 级间隔离</text>

  <!-- Stage B2 box -->
  <rect x="446" y="45" width="215" height="135" rx="7" fill="#ecfdf5" stroke="#6ee7b7" stroke-dasharray="4,3"/>
  <text x="554" y="61" text-anchor="middle" font-size="10.5" font-weight="bold" fill="#047857">第 2 节 Bessel 二阶 (Q2=0.81)</text>
  <line x1="430" y1="95" x2="460" y2="95" stroke="#1e293b" stroke-width="2"/>
  <rect x="460" y="85" width="46" height="20" rx="2" fill="#fff" stroke="#047857" stroke-width="1.8"/>
  <text x="483" y="99" text-anchor="middle" font-size="9.5" font-weight="bold" fill="#047857">111.0Ω</text>
  <line x1="506" y1="95" x2="526" y2="95" stroke="#1e293b" stroke-width="2"/>
  <path d="M 526,95 Q 532,80 538,95 Q 544,80 550,95 Q 556,80 562,95 Q 568,80 574,95" fill="none" stroke="#047857" stroke-width="2"/>
  <text x="550" y="79" text-anchor="middle" font-size="9.5" font-weight="bold" fill="#047857">80.0nH</text>
  <line x1="574" y1="95" x2="626" y2="95" stroke="#1e293b" stroke-width="2"/>
  <!-- Shunt C2 -->
  <line x1="600" y1="95" x2="600" y2="122" stroke="#1e293b" stroke-width="1.8"/>
  <line x1="588" y1="122" x2="612" y2="122" stroke="#047857" stroke-width="2.4"/>
  <line x1="588" y1="131" x2="612" y2="131" stroke="#047857" stroke-width="2.4"/>
  <line x1="600" y1="131" x2="600" y2="160" stroke="#1e293b" stroke-width="1.8"/>
  <line x1="590" y1="160" x2="610" y2="160" stroke="#1e293b" stroke-width="2"/>
  <text x="632" y="132" font-size="9.5" fill="#047857">10pF</text>

  <!-- E2 (x2) + Rout50 + OUT -->
  <line x1="626" y1="95" x2="676" y2="95" stroke="#1e293b" stroke-width="2"/>
  <polygon points="676,76 676,114 714,95" fill="#fef3c7" stroke="#b45309" stroke-width="1.8"/>
  <text x="690" y="99" text-anchor="middle" font-size="9.5" font-weight="bold" fill="#92400e">×2</text>
  <text x="695" y="128" text-anchor="middle" font-size="9.5" fill="#92400e">E2 补偿分压</text>
  <line x1="714" y1="95" x2="742" y2="95" stroke="#1e293b" stroke-width="2"/>
  <rect x="742" y="85" width="44" height="20" rx="2" fill="#fff" stroke="#b45309" stroke-width="1.8"/>
  <text x="764" y="99" text-anchor="middle" font-size="9.5" font-weight="bold" fill="#92400e">50Ω</text>
  <line x1="786" y1="95" x2="818" y2="95" stroke="#1e293b" stroke-width="2"/>
  <circle cx="818" cy="95" r="4.5" fill="#1e3a5f"/>
  <text x="840" y="99" text-anchor="middle" font-size="11" font-weight="bold" fill="#0f2a4a">OUT</text>

  <!-- Bottom note -->
  <rect x="40" y="190" width="780" height="24" rx="5" fill="#065f46"/>
  <text x="430" y="206" text-anchor="middle" font-size="11" font-weight="bold" fill="#ffffff">作用：在 0~150 MHz 内提供极其平坦的正延时 (+3.03 ns) 与平滑 -5.5 dB 边沿滚降，同时强力滤除带外噪声！</text>
</svg>
'''

SVG_BUFFER_BUG = r'''
<svg viewBox="0 0 860 235" width="100%" xmlns="http://www.w3.org/2000/svg" font-family="Microsoft YaHei, SimHei, sans-serif">
  <rect x="2" y="2" width="856" height="231" rx="10" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5"/>
  <text x="430" y="24" text-anchor="middle" font-size="13.5" font-weight="bold" fill="#0f2a4a">图 4-3：真实 Spectre 仿真抓出的“首级串联谐振加载效应”及缓冲匹配修复方案</text>

  <!-- Left: Buggy Version -->
  <rect x="16" y="38" width="405" height="182" rx="7" fill="#fef2f2" stroke="#f87171" stroke-width="1.6"/>
  <text x="218" y="57" text-anchor="middle" font-size="11.5" font-weight="bold" fill="#991b1b">✗ 初版（无输入缓冲）：S11 崩至 -1.6 dB、通带畸变至 10 dB</text>
  <!-- Port 50 -->
  <rect x="30" y="88" width="60" height="32" rx="4" fill="#fff" stroke="#475569" stroke-width="1.6"/>
  <text x="60" y="108" text-anchor="middle" font-size="10" font-weight="bold" fill="#0f2a4a">PORT1 50Ω</text>
  <line x1="90" y1="104" x2="178" y2="104" stroke="#1e293b" stroke-width="2"/>
  <line x1="130" y1="104" x2="130" y2="152" stroke="#1e293b" stroke-width="1.8"/>
  <rect x="115" y="120" width="30" height="24" rx="2" fill="#fff" stroke="#475569" stroke-width="1.5"/>
  <text x="130" y="136" text-anchor="middle" font-size="9" fill="#0f2a4a">50Ω</text>
  <line x1="120" y1="152" x2="140" y2="152" stroke="#1e293b" stroke-width="2"/>
  <!-- Stage 1 direct -->
  <rect x="178" y="82" width="120" height="44" rx="5" fill="#fee2e2" stroke="#dc2626" stroke-width="2"/>
  <text x="238" y="100" text-anchor="middle" font-size="10.5" font-weight="bold" fill="#991b1b">Stage 1 (S1)</text>
  <text x="238" y="116" text-anchor="middle" font-size="9.5" fill="#b91c1c">谐振时 Z_in 跌至 3.3Ω!</text>
  <line x1="298" y1="104" x2="340" y2="104" stroke="#1e293b" stroke-width="2"/>
  <rect x="340" y="88" width="66" height="32" rx="4" fill="#fff" stroke="#475569" stroke-width="1.5"/>
  <text x="373" y="108" text-anchor="middle" font-size="10" fill="#475569">S2 ... S8</text>
  <text x="218" y="178" text-anchor="middle" font-size="10" font-weight="bold" fill="#991b1b">原因：S1 串联支路直接接虚地 VG，谐振时把输入节点</text>
  <text x="218" y="194" text-anchor="middle" font-size="10" font-weight="bold" fill="#991b1b">近乎短路到地，与 50Ω 信号源严重分压！</text>

  <!-- Right: Fixed Version -->
  <rect x="438" y="38" width="406" height="182" rx="7" fill="#f0fdf4" stroke="#4ade80" stroke-width="1.6"/>
  <text x="641" y="57" text-anchor="middle" font-size="11.5" font-weight="bold" fill="#14532d">✓ 修复版（加 Ein 缓冲 + Eout 匹配）：S11 &lt; -360 dB、误差 &lt; 0.02%</text>
  <!-- Port 50 -->
  <rect x="450" y="88" width="52" height="32" rx="4" fill="#fff" stroke="#15803d" stroke-width="1.6"/>
  <text x="476" y="108" text-anchor="middle" font-size="9.5" font-weight="bold" fill="#0f2a4a">P1 50Ω</text>
  <line x1="502" y1="104" x2="546" y2="104" stroke="#1e293b" stroke-width="2"/>
  <line x1="524" y1="104" x2="524" y2="152" stroke="#1e293b" stroke-width="1.8"/>
  <rect x="510" y="120" width="28" height="22" rx="2" fill="#fff" stroke="#15803d" stroke-width="1.5"/>
  <text x="524" y="135" text-anchor="middle" font-size="9" fill="#15803d">50Ω</text>
  <line x1="514" y1="152" x2="534" y2="152" stroke="#1e293b" stroke-width="2"/>
  <!-- Ein buffer -->
  <polygon points="546,85 546,123 582,104" fill="#bbf7d0" stroke="#15803d" stroke-width="2"/>
  <text x="559" y="108" text-anchor="middle" font-size="9.5" font-weight="bold" fill="#14532d">×1</text>
  <text x="564" y="136" text-anchor="middle" font-size="9" font-weight="bold" fill="#15803d">Ein隔离</text>
  <line x1="582" y1="104" x2="600" y2="104" stroke="#1e293b" stroke-width="2"/>
  <!-- S1..Sn -->
  <rect x="600" y="84" width="96" height="40" rx="5" fill="#fff" stroke="#1e3a5f" stroke-width="1.8"/>
  <text x="648" y="101" text-anchor="middle" font-size="10" font-weight="bold" fill="#0f2a4a">S1 → S2 → ... → Sn</text>
  <text x="648" y="116" text-anchor="middle" font-size="9" fill="#475569">0Ω 理想驱动</text>
  <line x1="696" y1="104" x2="714" y2="104" stroke="#1e293b" stroke-width="2"/>
  <!-- Eout +-2 + Rout50 -->
  <polygon points="714,85 714,123 750,104" fill="#fef3c7" stroke="#b45309" stroke-width="1.8"/>
  <text x="727" y="108" text-anchor="middle" font-size="9.5" font-weight="bold" fill="#92400e">±2</text>
  <text x="732" y="136" text-anchor="middle" font-size="9" font-weight="bold" fill="#92400e">Eout</text>
  <line x1="750" y1="104" x2="764" y2="104" stroke="#1e293b" stroke-width="2"/>
  <rect x="764" y="94" width="32" height="20" rx="2" fill="#fff" stroke="#b45309" stroke-width="1.6"/>
  <text x="780" y="108" text-anchor="middle" font-size="8.5" font-weight="bold" fill="#92400e">50Ω</text>
  <line x1="796" y1="104" x2="810" y2="104" stroke="#1e293b" stroke-width="2"/>
  <rect x="810" y="88" width="26" height="32" rx="3" fill="#fff" stroke="#15803d" stroke-width="1.6"/>
  <text x="823" y="108" text-anchor="middle" font-size="9" font-weight="bold" fill="#0f2a4a">P2</text>
  <text x="641" y="178" text-anchor="middle" font-size="10" font-weight="bold" fill="#14532d">原理：Ein 让 P1 永远只看到纯 50Ω；输出端 Eout=±2 乘以</text>
  <text x="641" y="194" text-anchor="middle" font-size="10" font-weight="bold" fill="#14532d">Rout50/(Rout50+P2)=1/2 刚好抵消，令 S21(s) ≡ H(s) 零插损！</text>
</svg>
'''

SVG_COEQ = r'''
<svg viewBox="0 0 860 175" width="100%" xmlns="http://www.w3.org/2000/svg" font-family="Microsoft YaHei, SimHei, sans-serif">
  <rect x="2" y="2" width="856" height="171" rx="10" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5"/>
  <text x="430" y="23" text-anchor="middle" font-size="13.5" font-weight="bold" fill="#0f2a4a">图 5-1：保守版 tb_ngd_cons_cascade 联合均衡（Co-Equalization）如何“化腐朽为神奇”？</text>

  <!-- Box 1: Bessel4 -->
  <rect x="24" y="40" width="215" height="118" rx="7" fill="#ecfdf5" stroke="#10b981" stroke-width="1.6"/>
  <text x="131" y="58" text-anchor="middle" font-size="11" font-weight="bold" fill="#047857">前级：ext_bpf_bessel4</text>
  <line x1="48" y1="115" x2="215" y2="115" stroke="#94a3b8" stroke-width="1"/>
  <path d="M 55,75 C 100,75 135,80 165,108 L 210,140" fill="none" stroke="#047857" stroke-width="2.5"/>
  <text x="131" y="136" text-anchor="middle" font-size="9.5" fill="#065f46">带边滚降 -5.5 dB，带外强衰减</text>
  <text x="131" y="150" text-anchor="middle" font-size="9.5" font-weight="bold" fill="#047857">正群时延：+3.03 ns（平坦）</text>

  <!-- Plus sign -->
  <text x="266" y="106" text-anchor="middle" font-size="26" font-weight="bold" fill="#1e3a5f">×</text>

  <!-- Box 2: GN-NGD12 -->
  <rect x="292" y="40" width="235" height="118" rx="7" fill="#eff6ff" stroke="#3b82f6" stroke-width="1.6"/>
  <text x="410" y="58" text-anchor="middle" font-size="11" font-weight="bold" fill="#1d4ed8">后级：ngd_cons_coeq12 (N=12)</text>
  <line x1="316" y1="115" x2="505" y2="115" stroke="#94a3b8" stroke-width="1"/>
  <path d="M 322,115 C 365,115 395,105 425,84 L 442,96 L 468,66 L 502,68" fill="none" stroke="#1d4ed8" stroke-width="2.5"/>
  <text x="410" y="136" text-anchor="middle" font-size="9.5" fill="#1e40af">带边预加重 +6.0 dB，带外 +34.8 dB</text>
  <text x="410" y="150" text-anchor="middle" font-size="9.5" font-weight="bold" fill="#1d4ed8">负群时延：-2.76 ns（波动 ±9.0%）</text>

  <!-- Equals sign -->
  <text x="554" y="106" text-anchor="middle" font-size="26" font-weight="bold" fill="#1e3a5f">=</text>

  <!-- Box 3: Cascade Result -->
  <rect x="580" y="40" width="256" height="118" rx="7" fill="#fefce8" stroke="#eab308" stroke-width="2"/>
  <text x="708" y="58" text-anchor="middle" font-size="11" font-weight="bold" fill="#854d0e">级联总效果：tb_ngd_cons_cascade</text>
  <line x1="600" y1="95" x2="815" y2="95" stroke="#94a3b8" stroke-width="1"/>
  <path d="M 605,94 L 705,92 L 725,103 L 755,74 L 812,112" fill="none" stroke="#b45309" stroke-width="2.6"/>
  <text x="708" y="122" text-anchor="middle" font-size="10" font-weight="bold" fill="#15803d">通带总起伏仅 0.64 dB（丝滑平直！）</text>
  <text x="708" y="137" text-anchor="middle" font-size="9.5" fill="#854d0e">带外峰值压回 20 dB，3.03ns 延时抵消 91%</text>
  <text x="708" y="151" text-anchor="middle" font-size="9.5" font-weight="bold" fill="#b45309">300 MHz 5G OFDM 对消深达 24.2 dB！</text>
</svg>
'''

# ==============================================================================
# Full HTML Document (Print-Optimized A4 CSS)
# ==============================================================================
HTML = fr'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8"/>
<title>PA 负延迟（PA_-D）项目研究思路与 Virtuoso 电路原理零基础入门手册</title>
<style>
  @page {{
    size: A4;
    margin: 14.5mm 14mm 16mm 14mm;
    @top-left {{
      content: "PA 负延迟（PA_-D）项目入门与电路原理详解";
      font-family: "Microsoft YaHei", sans-serif;
      font-size: 8.5pt;
      color: #64748b;
    }}
    @top-right {{
      content: "Cadence Virtuoso / Spectre 20.1 验证版";
      font-family: "Microsoft YaHei", sans-serif;
      font-size: 8.5pt;
      color: #64748b;
    }}
    @bottom-center {{
      content: "第 " counter(page) " 页 / 共 " counter(pages) " 页";
      font-family: "Microsoft YaHei", sans-serif;
      font-size: 8.5pt;
      color: #64748b;
    }}
  }}
  @page :first {{
    @top-left {{ content: none; }}
    @top-right {{ content: none; }}
    @bottom-center {{ content: none; }}
  }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: "Microsoft YaHei", "PingFang SC", "SimHei", sans-serif;
    font-size: 9.8pt;
    line-height: 1.58;
    color: #1e293b;
    margin: 0;
    padding: 0;
    background: #ffffff;
  }}
  /* Cover Page */
  .cover {{
    min-height: 256mm;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    padding: 12mm 6mm 6mm 6mm;
    page-break-after: always;
  }}
  .cover-badge {{
    display: inline-block;
    background: #0f2a4a;
    color: #ffffff;
    font-size: 9.5pt;
    font-weight: bold;
    padding: 4px 14px;
    border-radius: 4px;
    letter-spacing: 1px;
  }}
  .cover-title {{
    font-size: 25pt;
    font-weight: bold;
    color: #0f2a4a;
    line-height: 1.3;
    margin: 18px 0 10px 0;
  }}
  .cover-sub {{
    font-size: 13pt;
    color: #334155;
    margin: 0 0 20px 0;
    border-left: 4px solid #1d4ed8;
    padding-left: 12px;
  }}
  .kpi-grid {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 10px;
    margin: 16px 0;
  }}
  .kpi-card {{
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-top: 3.5px solid #1d4ed8;
    border-radius: 6px;
    padding: 10px 10px;
    text-align: center;
  }}
  .kpi-card.green {{ border-top-color: #15803d; }}
  .kpi-card.red   {{ border-top-color: #b91c1c; }}
  .kpi-card.amber {{ border-top-color: #b45309; }}
  .kpi-num {{
    font-size: 15pt;
    font-weight: bold;
    color: #0f2a4a;
    margin-bottom: 3px;
  }}
  .kpi-label {{
    font-size: 8.5pt;
    color: #475569;
    line-height: 1.35;
  }}
  .toc-box {{
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    padding: 14px 18px;
    margin-top: 14px;
  }}
  .toc-title {{
    font-size: 11.5pt;
    font-weight: bold;
    color: #0f2a4a;
    margin-bottom: 8px;
    border-bottom: 1.5px solid #cbd5e1;
    padding-bottom: 4px;
  }}
  .toc-item {{
    display: flex;
    align-items: baseline;
    font-size: 9.3pt;
    padding: 4px 0;
    border-bottom: 1px dotted #e2e8f0;
  }}
  .toc-item strong {{
    color: #0f2a4a;
    flex: 0 0 248px;
    padding-right: 12px;
    white-space: nowrap;
  }}
  .toc-item span {{
    color: #475569;
    font-size: 8.8pt;
    flex: 1;
  }}
  .cover-footer {{
    border-top: 1.5px solid #cbd5e1;
    padding-top: 10px;
    font-size: 9pt;
    color: #475569;
    display: flex;
    justify-content: space-between;
  }}

  /* Headings */
  h1 {{
    font-size: 16pt;
    color: #0f2a4a;
    border-bottom: 2.5px solid #0f2a4a;
    padding-bottom: 5px;
    margin: 22px 0 12px 0;
    page-break-after: avoid;
  }}
  .chapter-break {{ page-break-before: always; }}
  h2 {{
    font-size: 12.2pt;
    color: #1d4ed8;
    margin: 16px 0 7px 0;
    page-break-after: avoid;
  }}
  h3 {{
    font-size: 10.6pt;
    color: #0f2a4a;
    margin: 12px 0 5px 0;
    page-break-after: avoid;
  }}
  p {{ margin: 6px 0 8px 0; text-align: justify; }}
  ul, ol {{ margin: 5px 0 9px 0; padding-left: 20px; }}
  li {{ margin-bottom: 4px; }}

  /* Callouts */
  .callout {{
    background: #eff6ff;
    border-left: 4px solid #1d4ed8;
    border-radius: 0 6px 6px 0;
    padding: 9px 13px;
    margin: 10px 0 12px 0;
    break-inside: avoid;
  }}
  .callout.green {{ background: #f0fdf4; border-left-color: #15803d; }}
  .callout.amber {{ background: #fffbeb; border-left-color: #d97706; }}
  .callout.red   {{ background: #fef2f2; border-left-color: #b91c1c; }}
  .callout-title {{
    font-weight: bold;
    color: #0f2a4a;
    margin-bottom: 3px;
    font-size: 9.8pt;
  }}

  /* Formulas */
  .formula {{
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 6px;
    padding: 8px 14px;
    margin: 8px 0 10px 0;
    text-align: center;
    font-family: "Cambria Math", "Times New Roman", serif;
    font-size: 11.2pt;
    color: #0f172a;
    break-inside: avoid;
  }}

  /* Tables */
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 8px 0 12px 0;
    font-size: 8.8pt;
    break-inside: avoid;
  }}
  th {{
    background: #0f2a4a;
    color: #ffffff;
    font-weight: bold;
    padding: 6px 7px;
    text-align: left;
    border: 1px solid #0f2a4a;
  }}
  td {{
    padding: 5px 7px;
    border: 1px solid #cbd5e1;
    vertical-align: top;
  }}
  tr:nth-child(even) td {{ background: #f8fafc; }}
  .num {{ text-align: right; font-variant-numeric: tabular-nums; }}
  .hl-green {{ color: #15803d; font-weight: bold; }}
  .hl-red   {{ color: #b91c1c; font-weight: bold; }}
  .hl-blue  {{ color: #1d4ed8; font-weight: bold; }}

  /* Figures */
  .fig-wrap {{
    margin: 10px 0 12px 0;
    text-align: center;
    break-inside: avoid;
  }}
  .fig-wrap img {{
    max-width: 100%;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
  }}
  .fig-cap {{
    font-size: 8.6pt;
    color: #475569;
    margin-top: 4px;
  }}
  code {{
    font-family: Consolas, "Courier New", monospace;
    font-size: 8.8pt;
    background: #f1f5f9;
    color: #0f2a4a;
    padding: 1px 4px;
    border-radius: 3px;
  }}
  pre {{
    background: #0f172a;
    color: #e2e8f0;
    font-family: Consolas, "Courier New", monospace;
    font-size: 8.0pt;
    line-height: 1.42;
    padding: 7px 10px;
    border-radius: 6px;
    white-space: pre-wrap;
    word-break: break-word;
    overflow: visible;
    margin: 5px 0 8px 0;
    break-inside: avoid;
  }}
  table.compact td, table.compact th {{
    padding: 4px 6px;
    font-size: 8.4pt;
    line-height: 1.45;
  }}
  .two-col {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
    margin: 8px 0;
    break-inside: avoid;
  }}
  .mini-card {{
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 9px 11px;
  }}
  .mini-card h4 {{
    margin: 0 0 5px 0;
    font-size: 10pt;
    color: #0f2a4a;
  }}
</style>
</head>
<body>

<!-- ============================ COVER PAGE ============================ -->
<div class="cover">
  <div>
    <div class="cover-badge">PA_-D 项目零基础研究生入门与技术档案手册</div>
    <div class="cover-title">面向双工器减腔的超高 FOM 负群时延器<br/>研究思路与 Virtuoso 电路原理全解</div>
    <div class="cover-sub">从物理直觉、因果极限突破、红蓝对抗排雷，到 Cadence Virtuoso <code>PA_NGD</code> 库全部 9 个电路模块与 Spectre 20.1.0 频域/瞬态实测的逐行白话拆解</div>

    <div class="kpi-grid">
      <div class="kpi-card">
        <div class="kpi-num">0.565 → 1.02+</div>
        <div class="kpi-label">突破 Kandic (2013)<br/>半椭圆理论极限</div>
      </div>
      <div class="kpi-card green">
        <div class="kpi-num">0.64 dB / 24.2 dB</div>
        <div class="kpi-label">保守版级联总平坦度<br/>与 300MHz 5G 对消深度</div>
      </div>
      <div class="kpi-card red">
        <div class="kpi-num">-3.60 ns 超前</div>
        <div class="kpi-label">激进版 Spectre 瞬态<br/>高斯脉冲峰值实测超前</div>
      </div>
      <div class="kpi-card amber">
        <div class="kpi-num">9 Cells / 0 Err</div>
        <div class="kpi-label">Virtuoso <code>PA_NGD</code> 建库<br/>S11 &lt; -360 dB 全闭环</div>
      </div>
    </div>

    <div class="callout">
      <div class="callout-title">写给刚接手本课题的你（阅读说明）</div>
      这份报告专门为<strong>“之前没接触过负群时延、滤波器综合或射频前馈对消”</strong>的研究生编写。你不需要任何前置基础：每一节都会先讲<strong>大白话物理直觉</strong>，再讲<strong>为什么这么设计</strong>，最后把我们在服务器 Virtuoso 里搭好的<strong>每一个电路、每一个电阻/电感/电容/受控源的作用</strong>全部画出来、讲明白。读完这份 PDF，你就能独立打开 Virtuoso 给导师讲清楚整套工作！
    </div>

    <div class="toc-box">
      <div class="toc-title">全书阅读导航（共 7 章）</div>
      <div class="toc-item"><strong>第 1 章：项目到底在干什么？</strong><span>双工器减腔背景、前馈对消框图、负群时延直觉与 FOM 公式全解</span></div>
      <div class="toc-item"><strong>第 2 章：我的完整研究思路复盘</strong><span>为什么传统路走不通？红蓝对抗排除 4 大坑、发现带边保护零点、双版本策略</span></div>
      <div class="toc-item"><strong>第 3 章：Virtuoso PA_NGD 库架构总览</strong><span>如何把抽象数学公式翻译成“双串联 RLC 乐高积木”与全库 9 个 Cell 清单</span></div>
      <div class="toc-item"><strong>第 4 章：逐个拆解 5 个核心电路原理</strong><span>ngd_biquad_stage、ext_bpf_bessel4、基线/保守/激进三套电路 + 输入缓冲排障实录</span></div>
      <div class="toc-item"><strong>第 5 章：逐个拆解 5 套仿真测试台</strong><span>4 个 50Ω S 参数测试台 + 联合均衡原理 + 高斯脉冲瞬态验证平台</span></div>
      <div class="toc-item"><strong>第 6 章：Cadence Spectre 实测波形精读</strong><span>SP 幅频/群时延、瞬态超前 -3.60ns、微小锯齿的物理微课、5G OFDM 对消效果</span></div>
      <div class="toc-item"><strong>第 7 章：零基础实操上手清单与演进路线</strong><span>如何在服务器打开电路/跑仿真，以及迈向真实芯片与 PCB 样机的 4 步路线</span></div>
    </div>
  </div>

  <div class="cover-footer">
    <div>项目代码与仿真数据同步仓库：<strong>github.com/CoDeNsAtE/PA_-D</strong></div>
    <div>EDA 实测平台：mst002 (Cadence IC618 / Spectre 20.1.0) · 2026 年 12 月</div>
  </div>
</div>

<!-- ============================ CHAPTER 1 ============================ -->
<h1>第 1 章：这个项目到底在干什么？（零基础物理直觉）</h1>

<h2>1.1 故事的起点：为什么基站双工器又大又贵？什么是“减腔”？</h2>
<p>在 4G/5G 通信基站里，发射机（TX）和接收机（RX）通常共用一根天线。发射端的<strong>功率放大器（PA）</strong>输出功率很大（几十瓦），但它并不是完美纯净的——它在发射主信号的同时，会在隔壁的接收频段泄露大量噪声和失真信号。而接收机极其灵敏（能听清比发射信号弱 1000 亿倍的手机信号），如果自家 PA 泄露过来的噪声不拦住，接收机就会瞬间被“震聋”。</p>
<p>传统解决办法是在天线前放一个巨大的金属<strong>腔体双工器</strong>（内部由 7~10 个精密金属谐振腔组成），硬生生把 PA 泄露滤掉。但这套金属腔<strong>体积大、重量沉、成本高</strong>。本项目（原需求见图 1-3）提出的新思路叫<strong>“双工器减腔”</strong>：在 PA 后面、双工器前面加一条电子<strong>前馈对消支路</strong>，提前把一部分讨厌的干扰信号“反相抵消掉 20~30 dB”，这样后面的双工器就能少做 2~3 个金属腔，实现降体积、降重量、降成本！</p>

<div class="fig-wrap">
  {SVG_SYSTEM_LOOP}
</div>

<h2>1.2 关键提问：为什么辅助支路里必须放一个“负时延器 (-D)”？</h2>
<p>要把主路和辅助路的两股宽带干扰信号精准相减抵消（<i>A</i> − <i>B</i> = 0），它们到达耦合器 2 时必须同时满足三个条件：<strong>① 幅度相等；② 相位相反（差 180°）；③ 到达时间（群时延）完全一致！</strong></p>
<ul>
  <li><strong>为什么“时间差”在宽带下是致命的？</strong>如果只有一个单频正弦波，用普通移相器调到 180° 就抵消了；但本项目是 <strong>300 MHz（频段 A）甚至 1.3 GHz（频段 B）超宽带</strong>！只要两条路到达时间差了 Δ<i>τ</i>，不同频率的相位差就会随频率漂移：<code>Δφ = 2π · Δf · Δτ</code>。算笔账：在 300 MHz 带宽边缘（Δ<i>f</i> = 150 MHz），哪怕延时只差 <strong>1 ns</strong>，相位就偏了 <strong>54°</strong>，对消直接失效！</li>
  <li><strong>痛点在哪？</strong>看图 1-1：主路直接穿过隔离器，路径极短（比如延时 1.5 ns）；而辅助路必须先经过<code>提取部分信号</code>（滤波器，延时 ~3.0 ns）再经过<code>辅助 PA</code>（延时 ~1.5 ns），总共慢了 4.5 ns！</li>
  <li><strong>为什么不能在主路加长电缆来“等”辅助路？</strong>主路走的是几十瓦大功率信号，加长电缆会产生 1~2 dB 功率损耗，整机效率和散热直接报废。所以只能不动主路，而在低功率辅助路里放一个<strong>负时延器（-D）</strong>，让辅助路信号的包络“提前 3.0 ns”，追上主路！</li>
</ul>

<h2>1.3 什么是“负群时延（NGD）”？它违反相对论/因果律吗？</h2>
<p>群时延的数学定义是相频响应对角频率的负导数：<span style="white-space:nowrap;"><b><i>τ</i><sub>g</sub>(<i>ω</i>) = −d<i>φ</i>(<i>ω</i>)/d<i>ω</i></b></span>。普通电路频率越高、相位滞后越多（斜率为负 → 正时延）；而负群时延电路在工作频带内构造出<strong>向上倾斜的相位曲线（d<i>φ</i>/d<i>ω</i> &gt; 0）</strong>，于是算出来 <span style="white-space:nowrap;"><b><i>τ</i><sub>g</sub> &lt; 0</b></span>。</p>
<p><strong>它绝不违反因果律，也不能超光速传信息！</strong>看图 1-2(a)：对于平滑的带限信号波包（例如高斯脉冲或调制信号包络），电路根据此时此刻已经到达的<strong>波包前沿高度和上升斜率</strong>做模拟外推（类似泰勒展开 <i>x</i>(<i>t</i>+<i>τ</i>) ≈ <i>x</i>(<i>t</i>) + <i>τ</i>·<i>x</i>'(<i>t</i>)），把波包前半段适当拉高、后半段压低，于是<strong>输出波包的峰值比输入波包的峰值更早出现</strong>！但波前真正的起点绝不会提前，如果遇到突然开关的直角阶跃，电路只会在输出端激发出高频振铃。</p>

<div class="fig-wrap">
  {SVG_CAUSALITY}
</div>

<h2>1.4 吃透项目核心指标公式：为什么叫“不可能三角”？</h2>
<div class="formula">
  <b>FOM = ( NGD · Δω ) / √A &gt; 1</b> &nbsp;&nbsp;&nbsp;&nbsp;（同时要求：带内时延波动 &lt; ±10%，适用 PCB 商用量产）
</div>
<table>
  <tr>
    <th style="width:18%;">参数符号</th>
    <th style="width:24%;">物理含义与单位</th>
    <th>通俗解读与为什么互相打架</th>
  </tr>
  <tr>
    <td><strong>NGD</strong></td>
    <td>中心频率处负时延量（秒，常为 ns 级）</td>
    <td>你能帮辅助支路“追回”的时间越多越好（如 2.5~3.9 ns）。</td>
  </tr>
  <tr>
    <td><strong>Δω</strong></td>
    <td>3 dB 有效角频率带宽（<code>Δω = 2π·Δf</code>，rad/s）</td>
    <td>频段 A 为 <code>F1 ± 150 MHz</code>（Δ<i>f</i> = 300 MHz，Δ<i>ω</i> = 1.885 Grad/s）；频段 B 为 <code>F2 ± 650 MHz</code>（Δ<i>f</i> = 1.3 GHz，Δ<i>ω</i> = 8.168 Grad/s）。带内幅度起伏若超 3 dB，对消幅度匹配就会失效。</td>
  </tr>
  <tr>
    <td><strong>A</strong></td>
    <td>带外抬升值（单位：dB）</td>
    <td>看图 1-2(b)：为了在通带造出负时延，通带外的增益必然高出中心 <strong>+A dB</strong>。<i>A</i> 越大，带外热噪声和邻道强干扰就被放大得越惨，极易打饱和后级放大器或引起自激振荡！</td>
  </tr>
  <tr>
    <td><strong>带内波动 &lt; ±10%</strong></td>
    <td>整个工作频带内 <code>τ_g(f)</code> 的平坦度</td>
    <td>不能只在中心频点有大负时延、一偏离中心就掉下来，必须全频带近乎平直。</td>
  </tr>
</table>

<h2>1.5 需求原图（<code>问题.jpg</code>）逐项白话解码与验收口径</h2>
<div style="display:grid; grid-template-columns: 1.05fr 0.95fr; gap: 14px; align-items: start; margin-top: 8px; break-inside: avoid;">
  <div class="fig-wrap" style="margin:0;">
    <img src="{IMG_PROBLEM}" style="max-height: 158mm; width: 100%; object-fit: contain;" alt="项目原始需求图"/>
    <div class="fig-cap">图 1-3：项目原始需求文档（工作区 <code>问题.jpg</code>），传统主流结构 FOM 仅 0.3~0.6。</div>
  </div>
  <div>
    <div class="callout" style="margin-top:0;">
      <div class="callout-title">原图 4 条硬性技术指标逐条拆解</div>
      <ol style="margin:4px 0 0 0; padding-left:16px; font-size:9pt;">
        <li><strong>参考频段（二选一或同架构缩放）</strong>：
          <br/>• 频段 A：<code>F1 ± 150 MHz</code>（总宽 300 MHz，Δ<i>ω</i> = 1.885 Grad/s）
          <br/>• 频段 B：<code>F2 ± 650 MHz</code>（总宽 1.3 GHz，Δ<i>ω</i> = 8.168 Grad/s）
          <br/>注：归一化原型完全通用，只需把 <i>L</i>、<i>C</i> 按带宽反比缩放 4.33 倍即可从频段 A 一键迁至频段 B！</li>
        <li><strong>核心优值 FOM &gt; 1</strong>：传统谐振腔、微带耦合线、左手材料仅做到 0.3~0.6，本项目必须从理论到电路实现 <strong>&gt; 1.0</strong> 的质变突破。</li>
        <li><strong>带内时延波动 &lt; ±10%</strong>：全工作带宽内 <i>τ</i><sub>g</sub>(<i>f</i>) 保持近乎平直，保证 300 MHz 宽带边沿相位不漂移。</li>
        <li><strong>适用 PCB 集成与商用量产</strong>：不能靠昂贵低温超导或苛刻 <i>Q</i>=500 腔体，必须能用常规高速运放 + 贴片 RLC + 商业混频器在 PCB 上量产。</li>
      </ol>
    </div>
    <div class="callout green">
      <div class="callout-title">两阶段验收步骤（我们现在走到哪一步了？）</div>
      <p style="font-size:9pt; margin:3px 0;">• <strong>阶段一（方案设计与仿真可行性）</strong>：给出打破 FOM 限制的新理论、电路设计方法论并完成电路级仿真验证 —— <strong>✅ 已在 Virtuoso + Spectre 中完整闭环达标！</strong></p>
      <p style="font-size:9pt; margin:3px 0 0 0;">• <strong>阶段二（评审后硬件打样实测）</strong>：引入真实商用运放/混频器宏模型与 PCB 制板，VNA 实测 FOM 与整机对消 —— <strong>见第 7 章 4 步演进路线。</strong></p>
    </div>
  </div>
</div>

<!-- ============================ CHAPTER 2 ============================ -->
<h1 class="chapter-break">第 2 章：我的完整研究思路——我是怎么一步步破局的？</h1>
<p>接到这个课题后，我没有一上来就打开仿真软件盲目调电阻电感，而是按照科研攻关的<strong>“先算死物理极限 → 红蓝对抗排雷 → 寻找理论漏洞破冰 → 双版本工程落地 → 电路级实测修坑”</strong>五步法推进。</p>

<h2>2.1 第一步：摸清物理天花板——为什么业界全部卡在 0.3 ~ 0.6？</h2>
<p>在线性因果系统中，电路的<strong>幅频响应（大小）</strong>和<strong>相频响应（群时延）</strong>被一条叫 <strong>Kramers-Kronig（希尔伯特变换）</strong>的数学铁律死死锁在一起。通过第一性原理推导，我们精确复现了需求书参考文献 [1] 和 [3] 的两条极限：</p>
<ul>
  <li><strong>多级谐振腔极限（Kandic &amp; Bridges, 2011 [1]）</strong>：哪怕把单谐振腔电路无限级联，在 3 dB 带宽约束下，它的 FOM 渐近锁定在 <code>√(2·ln2·ln10/20) = 0.400</code>（小 <i>A</i> 时最高 0.57），计入不平坦度后就是 <strong>0.30 ~ 0.50</strong>。</li>
  <li><strong>半椭圆理想色散极限（Kandic &amp; Bridges, 2013 [3]）</strong>：作者求出一个解析闭式函数 <code>ln H(s) = Δα[1 − (√(s²+1) − s)]</code>，它在 3 dB 幅频带宽下的渐近极限严格等于 <code>2√(ln2·ln10/20) = 0.565</code>！甚至原作者 2024~2025 年最新发表的倒 Bessel / 双 Chebyshev 原型也只做到 <strong>0.50 ~ 0.53</strong>。</li>
</ul>
<p>这就完全解释了为什么需求书说业界 FOM 卡在 <strong>0.3 ~ 0.6</strong>——不是工程师调参数不努力，而是传统设计范式撞上了 <code>0.565</code> 这堵数学墙！</p>

<h2>2.2 第二步：红蓝队对抗排雷——提前避开 4 个“看似很美、实则死路”的学术大坑</h2>
<p>在寻找破局方向前，我专门组织了一轮“蓝队提脑洞、红队用数学证伪”的对抗审核，直接枪毙了 4 类最容易让研究生白费半年功夫的伪方案：</p>
<table>
  <tr>
    <th style="width:24%;">常见“直觉脑洞”方案</th>
    <th style="width:24%;">为什么容易让人心动？</th>
    <th>红队数学证伪结论（为什么死路一条）</th>
  </tr>
  <tr>
    <td><strong>① Non-Foster 负电容/负电感（NIC）与超材料</strong></td>
    <td>论文常说 Non-Foster 能打破无源天线的 Bode-Fano / Chu 极限。</td>
    <td>Bode-Fano 依赖“无源性”，但 <strong>Kramers-Kronig 根本不依赖无源性</strong>！任何稳定的 Non-Foster 仍是因果 LTI 系统，绝对越不过因果极限，且宽带 PCB 上极易自激振荡。</td>
  </tr>
  <tr>
    <td><strong>② 子带滤波器组并行（分而治之）</strong></td>
    <td>把 300 MHz 切成 4 个 75 MHz 子带分别做 NGD，负时延岂不是放大 4 倍？</td>
    <td>把宽带切成窄带的<strong>分路/合路多工滤波器自身就会引入巨大的正群时延</strong>（∝ <i>M</i>/Δ<i>ω</i>），把子带赚来的负时延吃干抹净，总 FOM 反而更差！</td>
  </tr>
  <tr>
    <td><strong>③ 纯 LPTV / N-Path 时变开关直接破极限</strong></td>
    <td>打破“时不变”假设，想借时空调制绕开 LTI 极限。</td>
    <td>数学可证明：因果稳定 LPTV 系统的同频传递函数（零次谐波 <i>H</i><sub>0</sub>）依然严格因果解析，<strong>同频极限与 LTI 完全相同</strong>！（但它极有工程价值：可做高 Q 频率搬移，见 2.4 节）</td>
  </tr>
  <tr>
    <td><strong>④ 宽带非线性限幅器“压平带外”刷分</strong></td>
    <td>先做个 <i>A</i>=50 dB 线性 NGD，后面接二极管把带外削平到 10 dB，VNA 扫频 FOM 飙到 2.5！</td>
    <td><strong>致命陷阱！</strong>根据高斯过程维纳预测定理，任何非线性因果电路在真实 5G 高峰均比（PAPR≈10 dB）OFDM 信号上都无法超越线性预测上限；限幅会产生严重互调失真，系统联调必败！</td>
  </tr>
</table>

<h2>2.3 第三步：理论破冰——找到 Kandic (2013) 的隐藏漏洞，提出“带边保护零点（GN-NGD）”</h2>
<div class="callout green">
  <div class="callout-title">本次研究的头号原创理论突破：释放带外时延约束 + 带边保护零点（Band-Edge Guard Notch）</div>
  我们仔细审查了 Kandic &amp; Bridges (2013) [3] 的推导，发现了一个<strong>隐藏的过度约束</strong>：他们在整个过渡带（幅频从 +3 dB 一直爬升到 +<i>A</i> dB 的宽阔区域）都强行要求负群时延恒定平坦，白白浪费了大量宝贵的因果相位斜率预算！<br/>
  <strong>破局方法</strong>：我们改用线性规划（Hilbert-LP），<strong>只要求在有效通带内满足 ±10% 平坦度</strong>，完全释放通带外的群时延约束。计算机求出的全局最优解揭示了一个全新物理结构：<strong>在通带边缘刚过处（约 1.05~1.12 倍带宽处）故意挖一个深陷波（带边保护零点），紧接着后面竖起一面垂直跃升至 +<i>A</i> dB 的陡峭增益墙！</strong><br/>
  <strong>物理奥秘</strong>：陡峭增益墙离通带极近，产生巨大负时延，但原本会让通带边缘的负时延剧烈上翘失控；而紧贴边缘的“保护零点”恰好在边缘注入一撮局部正群时延，把上翘精准压平！这一机理打破了 √<i>A</i> 锁定，使无穷阶理论上限在 <i>A</i>=40 dB 达 <strong>1.05</strong>、<i>A</i>=60 dB 达 <strong>1.20</strong>！
</div>

<h2>2.4 第四步：工程落地的双版本策略（保守稳健版 vs. 激进突破版）</h2>
<p>有了 GN-NGD 理论武器后，我们还发现一个必须面对的物理现实：如果在<strong>严格单体 3 dB 通带</strong>下硬冲 <code>FOM &gt; 1</code>，带外抬升 <i>A</i> 至少需要 45~52 dB（存在噪声放大与邻道阻塞隐患）。而如果回到图 1-1 的真实系统，<code>-D</code> 前面本来就串着一个<code>提取部分信号</code>滤波器，它通带边缘天然会往下掉 −5 dB！于是我们制定了<strong>两条腿走路的双版本方案</strong>：</p>
<div class="two-col">
  <div class="mini-card" style="border-top: 3px solid #15803d;">
    <h4>方案 A：保守稳健版（联合均衡，量产首选）</h4>
    <p style="font-size:9pt;margin:0;">让 12 阶 GN-NGD 单体带边上翘 <strong>+6.0 dB</strong>，恰好和前级 4 阶 Bessel 提取滤波器的 <strong>−5.5 dB</strong> 滚降镜像互补！级联后总通带起伏压缩到仅 <strong>0.64 dB</strong>，净带外峰值压回 <strong>20 dB</strong>，最大 <i>Q</i> 值仅 <strong>11.4</strong>，300 MHz 5G OFDM 对消深达 <strong>24.2 dB</strong>！（扩至 14 阶单体 FOM 稳破 1.02）。</p>
  </div>
  <div class="mini-card" style="border-top: 3px solid #b91c1c;">
    <h4>方案 B：激进突破版（零妥协单体硬破 1.0）</h4>
    <p style="font-size:9pt;margin:0;">不借用任何前级联合均衡，直接在严格 <strong>3.00 dB</strong> 单体通带下采用 <strong>16 阶</strong>加密带边保护零点群，Spectre 实测 <strong><code>FOM_mid = 1.0226 &gt; 1.0</code></strong>，提供高达 <strong>−3.90 ns</strong> 负时延（3.5 ns 重度延时失配下仍能对消 18.1 dB），外加带外瞬态限幅护盾（FSL）防阻塞。</p>
  </div>
</div>

<div class="callout amber">
  <div class="callout-title">新手必懂：为什么我们现在的电路都做在 0 ~ 150 MHz（低通等效基带），将来怎么搬到 3.5 GHz 射频？</div>
  在 3.5 GHz 射频直接做 300 MHz 带宽、等效低通 <i>Q</i>=11~30 的谐振器，要求射频电感负载 <i>Q<sub>L</sub></i> 高达 <strong>260 ~ 700</strong>，普通 PCB 贴片电感（<i>Q</i> 仅 30~50）根本做不出来！<br/>
  <strong>现代射频工程标准解法（同源本振零中频 I/Q 频率搬移）</strong>：用一个宽带正交解调芯片（如 ADI LTC5594）把 <code>F1 ± 150 MHz</code> 搬到基带 <strong>DC ~ 150 MHz</strong>，让 I、Q 两路分别通过完全相同的本设计低通电路（此时 <i>Q</i> 只需 11~30，高速运放 + 普通电容电阻轻松搞定！），再由共用同一颗本振的正交调制芯片（如 ADL5375 / ADRF6720）搬回 <code>F1</code>！由于解调和调制共享同一本振，本振相位噪声完全抵消，整条链路对外严格等效为一个射频 2 端口负群时延器！因此，<strong>先把基带等效 0~150 MHz 电路在 Virtuoso/Spectre 中验证透彻，就是整个项目最核心的基石。</strong>
</div>

<div class="fig-wrap">
  <img src="{IMG_DUAL}" alt="双版本理论综合性能对比"/>
  <div class="fig-cap">图 2-1：双版本理论综合性能对比（(a) 幅频与带边保护零点陷波；(b) 带内群时延 &lt; ±10% 平坦度；(c) 突破 Kandic 0.565 极限包络）。</div>
</div>

<h2>2.5 新手读图指南：一分钟看懂图 2-1 的三张核心曲线</h2>
<ul>
  <li><strong>先看图 2-1(a)（幅频响应）</strong>：横轴 <code>Ω/Ω_B = 1.0</code> 是 150 MHz 通带边缘。你会清晰看见，无论是绿线（保守版）还是红线（激进版），在刚跨过 <code>1.0</code>（约 <code>1.06~1.12</code>）时都会<strong>故意向下扎出一个尖锐的深坑</strong>——这就是我们发明的<strong>“带边保护零点”</strong>！深坑之后增益迅速拉高，而绿虚线（保守版串联 4 阶 Bessel 后）在 <code>0 ~ 1.0</code> 通带内变成了一条几乎笔直的 <strong>0 dB 水平线（起伏仅 0.64 dB）</strong>！</li>
  <li><strong>再看图 2-1(b)（带内群时延）</strong>：灰色虚线是 2025 年传统倒 Bessel 标杆，负时延只有可怜的 −1.20 ns；我们的保守版绿线直接翻倍到 <strong>−2.76 ns</strong>，激进版红线更是冲到 <strong>−3.90 ns</strong>，且两条线在 0~150 MHz 整个通带内的波动全部牢牢压在 <strong>±9%~±9.5%（&lt; ±10%）</strong> 指标线内！</li>
  <li><strong>最后看图 2-1(c)（FOM 破极限总览）</strong>：最下面的黑色虚线就是 Kandic (2013) <code>0.565</code> 数学死墙（灰色方块是 2025 标杆，趴在 0.50 处）。而我们的 Hilbert-LP 蓝/橙色上界曲线一举刺穿了红色 <code>FOM = 1.0</code> 达标线，激进版（红星）实实在在站上了 <strong>1.0+</strong>！</li>
</ul>

<table>
  <tr>
    <th style="width:18%;">对比维度</th>
    <th style="width:24%;">传统标杆（倒 Bessel 6 阶）</th>
    <th style="width:29%;">方案 A：保守稳健版（12 阶联合均衡）</th>
    <th style="width:29%;">方案 B：激进突破版（16 阶单体破 1）</th>
  </tr>
  <tr>
    <td><strong>定位与适用场景</strong></td>
    <td>学术界 2025 基线对照组</td>
    <td class="hl-green">商用 PCB 量产与阶段一评审主力推荐</td>
    <td class="hl-red">严苛单体 3 dB 指标零妥协突破证明</td>
  </tr>
  <tr>
    <td><strong>单体 FOM / 负时延</strong></td>
    <td>0.53 / −1.20 ns</td>
    <td>0.884（扩至 14 阶即 1.02+）/ −2.76 ns</td>
    <td><strong>1.0226 (&gt;1!)</strong> / <strong>−3.90 ns</strong></td>
  </tr>
  <tr>
    <td><strong>最大谐振 <i>Q</i> 值</strong></td>
    <td>~2.0（极易实现但性能差）</td>
    <td><strong>11.4</strong>（常规电容电阻轻松实现、温漂小）</td>
    <td>28~36（需低容差电容或预留微调校准）</td>
  </tr>
  <tr>
    <td><strong>带外抬升 <i>A</i> / 抗噪</strong></td>
    <td>18.3 dB（低噪）</td>
    <td><strong>级联净带外仅 20.1 dB</strong>（低噪高稳）</td>
    <td>51.7 dB（需配前级带通滤波或 FSL 防阻塞）</td>
  </tr>
</table>

<!-- ============================ CHAPTER 3 ============================ -->
<h1 class="chapter-break">第 3 章：Virtuoso <code>PA_NGD</code> 电路库架构总览</h1>

<h2>3.1 怎么把抽象的数学公式变成真实电路？——“乐高积木”模块化思想</h2>
<p>用 Python 优化出来的 12 阶或 16 阶传递函数，本质上是一串左半平面复共轭零点和极点的乘积：</p>
<div class="formula">
  H(s) = H<sub>1</sub>(s) · H<sub>2</sub>(s) · … · H<sub>K</sub>(s), &nbsp;&nbsp; 其中每一级 &nbsp; H<sub>k</sub>(s) = (ω<sub>p,k</sub>² / ω<sub>z,k</sub>²) · [s² + (ω<sub>z,k</sub>/Q<sub>z,k</sub>)s + ω<sub>z,k</sub>²] / [s² + (ω<sub>p,k</sub>/Q<sub>p,k</sub>)s + ω<sub>p,k</sub>²]
</div>
<p>如果直接搭一张 16 阶大杂烩无源梯形网络，元件之间互相牵扯、牵一发动全身，极难调试。我们采用模拟集成电路最经典的<strong>“级联有源双二阶节（Cascaded Active Biquads）”</strong>思想：</p>
<ol>
  <li>先搭<strong>一个</strong>极其通用、可传参数的二阶子电路 <code>ngd_biquad_stage</code>（好比一块万能乐高积木，只需给它填 6 个参数 <code>Rz, Lz, Cz, Rp, Lp, Cp</code>，就能精确实现任意一对零极点 <i>H<sub>k</sub></i>(<i>s</i>)）；</li>
  <li>因为每块积木内部自带高增益运放输出级（输出阻抗为 0 Ω），把 3 块、6 块或 8 块积木首尾串联起来时，<strong>前后级完全互不干扰（零级间加载效应）</strong>，总传递函数严格等于各级相乘！</li>
</ol>

<h2>3.2 服务器 <code>PA_NGD</code> 库全部 9 个 Cell 层次清单</h2>
<p>目前在服务器 <code>172.16.108.251</code>（工作目录 <code>~/workspace/PA_NGD</code>）中已经建好 9 个电路单元，且全部通过 Cadence <code>schCheck</code> 检查（<strong>0 Errors, 0 Warnings</strong>）：</p>
<table>
  <tr>
    <th style="width:6%;">层级</th>
    <th style="width:24%;">Virtuoso Cell 名称</th>
    <th style="width:16%;">类型 / 视图</th>
    <th>一句话定位与核心功能</th>
  </tr>
  <tr>
    <td rowspan="2"><strong>基础<br/>积木层</strong></td>
    <td><code>ngd_biquad_stage</code></td>
    <td>schematic + symbol + CDF 参数</td>
    <td><strong>全库核心积木</strong>：双串联 RLC 有源反相双二阶节，通过 <code>pPar(...)</code> 接收每级专属 RLC 参数。</td>
  </tr>
  <tr>
    <td><code>ext_bpf_bessel4</code></td>
    <td>schematic + symbol</td>
    <td><strong>前级提取滤波器</strong>：4 阶线性相位 Bessel 低通等效滤波器（正延时 +3.03 ns，带边滚降 −5.5 dB），用于保守版联合均衡。</td>
  </tr>
  <tr>
    <td rowspan="3"><strong>顶层<br/>功能层</strong></td>
    <td><code>ngd_baseline_bessel6</code></td>
    <td>schematic + symbol</td>
    <td><strong>传统标杆对照组</strong>：串联 3 级积木（6 阶 Kandic 2025 倒 Bessel，<i>A</i>≈20 dB，FOM≈0.53），用来证明我们大幅领先传统方法。</td>
  </tr>
  <tr>
    <td><code>ngd_cons_coeq12</code></td>
    <td>schematic + symbol</td>
    <td><strong>方案 A 保守版主体</strong>：串联 6 级积木（12 阶联合均衡 GN-NGD，<i>Q</i><sub>max</sub>=11.4，−2.76 ns），低 Q 易量产。</td>
  </tr>
  <tr>
    <td><code>ngd_aggr_pure16</code></td>
    <td>schematic + symbol</td>
    <td><strong>方案 B 激进版主体</strong>：串联 8 级积木（16 阶单体破 1 GN-NGD，严格 3 dB 通带，−3.90 ns，<code>FOM_mid = 1.0226</code>）。</td>
  </tr>
  <tr>
    <td rowspan="4"><strong>仿真<br/>测试台</strong></td>
    <td><code>tb_ngd_baseline6</code></td>
    <td>schematic (Testbench)</td>
    <td>接 50 Ω <code>PORT1</code> / <code>PORT2</code>，跑 Spectre SP 测传统标杆的 <i>S</i><sub>21</sub>、<i>S</i><sub>11</sub> 与群时延。</td>
  </tr>
  <tr>
    <td><code>tb_ngd_cons_coeq12</code></td>
    <td>schematic (Testbench)</td>
    <td>测保守版 12 阶单体性能。</td>
  </tr>
  <tr>
    <td><code>tb_ngd_cons_cascade</code></td>
    <td>schematic (Testbench)</td>
    <td>把 <code>ext_bpf_bessel4</code> 和 <code>ngd_cons_coeq12</code> 串在一起测联合均衡总平坦度（0.64 dB）与延时抵消效果。</td>
  </tr>
  <tr>
    <td><code>tb_ngd_aggr_pure16</code></td>
    <td>schematic (Testbench)</td>
    <td>测激进版 16 阶单体硬破 <code>FOM &gt; 1</code> 的实测指标。</td>
  </tr>
</table>

<!-- ============================ CHAPTER 4 ============================ -->
<h1 class="chapter-break">第 4 章：逐个拆解 5 个核心电路的基本原理与元件作用</h1>

<h2>4.1 积木 #1：<code>ngd_biquad_stage</code>（双串联 RLC 有源反相双二阶节）</h2>
<p>这是整座大厦最重要的一块砖。如果你看懂了下面这张图（图 4-1），你就看懂了整个项目 80% 的电路原理！</p>

<div class="fig-wrap">
  {SVG_BIQUAD}
</div>

<h3>一步步白话推导它的工作原理（零基础也能懂）：</h3>
<ol>
  <li><strong>反相放大器基本口诀</strong>：图里绿色三角形 <code>Eamp</code> 是一个开环增益高达 −10<sup>6</sup> 的理想运放（在 Virtuoso 里用 <code>analogLib/vcvs</code> 实现）。由于深度负反馈，它的负输入端节点 <code>VG</code> 电位被死死拉在 0 V（称为<strong>“虚地”</strong>），而且没有电流流进运放内部。因此输入电流等于反馈电流：<code>V_in / Z_p(s) = −V_out / Z_z(s)</code>，立即得出：
    <div class="formula">V<sub>out</sub>(s) / V<sub>in</sub>(s) = − Z<sub>z</sub>(s) / Z<sub>p</sub>(s)</div>
  </li>
  <li><strong>为什么输入和反馈都用“串联 RLC”？</strong>一段电阻 <i>R</i>、电感 <i>L</i>、电容 <i>C</i> 串联后的复阻抗是：
    <div class="formula">Z(s) = R + sL + 1/(sC) = (L / s) · [ s² + (R/L)s + 1/(LC) ]</div>
    把反馈支路 <i>Z<sub>z</sub></i>(<i>s</i>) 除以输入支路 <i>Z<sub>p</sub></i>(<i>s</i>) 时，前面讨厌的 <code>1/s</code> <strong>刚好上下约掉</strong>！分子二次多项式的根就是我们想要的<strong>复共轭零点</strong>，分母二次多项式的根就是我们想要的<strong>复共轭极点</strong>！</li>
  <li><strong>为什么要把所有电容统一取成 <code>C_z = C_p = 10 pF</code>？</strong>
    当频率趋近于直流（<i>s</i> → 0）时，电容阻抗 <code>1/(sC)</code> 占主导，所以直流增益就是 <code>−C_p / C_z = −1</code>（正好 <strong>0 dB</strong>，不衰减也不放大！）。选 10 pF 后，按频段 A（150 MHz）算出来的电感全部落在 <strong>11 ~ 487 nH</strong>、电阻落在 <strong>2.5 ~ 352 Ω</strong>，全是物理世界极其真实合理的器件值！</li>
  <li><strong>电容旁边为什么要各并联一个 <code>10 MΩ</code> 电阻（<code>Rdcp</code>、<code>Rdcz</code>）？</strong>
    这是非常重要的仿真/电路细节！在绝对直流（<i>f</i> = 0 Hz）时，电容相当于断路。如果不加 <code>10 MΩ</code>，节点 <code>VG</code> 在直流工作点分析（DC）时就悬空了，Spectre 会报矩阵奇异错误。并联 <code>10 MΩ</code> 后，它既给直流提供了反馈通路（直流增益仍是 −10M/10M = −1），又因为 10 MΩ 远大于 1 MHz 以上电容的阻抗（10 pF 在 1 MHz 仅 16 kΩ），对 1~450 MHz 射频信号影响小于 0.0001 dB！</li>
  <li><strong>为什么这个电路绝对不会自激振荡？</strong>
    运放的反馈系数 <code>β(s) = Z_p / (Z_p + Z_z)</code>。因为 <i>Z<sub>p</sub></i> 和 <i>Z<sub>z</sub></i> 都是纯无源 RLC 阻抗，其相位严格限制在 (−90°, +90°) 内，环路相移永远够不到 180°，因此<strong>在任何频率下都 100% 无条件稳定</strong>！</li>
</ol>

<h2>4.2 积木 #2：<code>ext_bpf_bessel4</code>（4 阶线性相位 Bessel 提取滤波器）</h2>
<p>在图 1-1 的前馈对消架构里，辅助路需要先用<code>提取部分信号</code>滤波器把目标干扰频段筛出来，滤掉隔壁大功率 PA 载波。图 4-2 展示了我们在库里搭好的 4 阶 Bessel 提取滤波器。</p>

<div class="fig-wrap">
  {SVG_BESSEL4}
</div>

<ul>
  <li><strong>每一节怎么工作？</strong>每节是经典的串联 <i>R</i>-<i>L</i> + 并联 <i>C</i> 接地低通网络，传递函数 <code>H(s) = ω₀² / (s² + (R/L)s + ω₀²)</code>。中间放了一级单位增益缓冲器 <code>E1 (×1)</code>，防止第二节电路把第一节的 <i>C</i><sub>1</sub> 拉偏。</li>
  <li><strong>为什么非选 Bessel，而不用更陡峭的 Butterworth 或 Chebyshev？</strong>
    因为这是一个<strong>群时延对消系统</strong>！Butterworth 和 Chebyshev 滤波器在通带边缘会产生剧烈的正群时延尖峰，一旦群时延自己弯弯曲曲的，后面的负时延器（平坦 −2.76 ns）就没法把它拉平！而 <strong>Bessel 滤波器是所有经典滤波器里通带群时延最平坦（线性相位）的</strong>，且它的幅频在通带边缘平滑滚降 −5.5 dB——刚好和我们保守版 GN-NGD 的 +6.0 dB 上翘严丝合缝地抵消成 0.64 dB 直线！</li>
</ul>

<h2>4.3 顶层电路统一架构与“真实 Spectre 排障实战”</h2>
<p>当我们把多级 <code>ngd_biquad_stage</code> 串联成三大顶层电路（<code>ngd_baseline_bessel6</code>、<code>ngd_cons_coeq12</code>、<code>ngd_aggr_pure16</code>）并第一次放进 Cadence Spectre 跑 50 Ω 端口仿真时，发生了一件极具教学意义的真实“翻车与修复”事件（图 4-3）：</p>

<div class="fig-wrap">
  {SVG_BUFFER_BUG}
</div>

<ul>
  <li><strong>为什么输出端 <code>Eout</code> 的增益要设成 <code>+2</code>（或 <code>−2</code>）配一个串联 <code>50 Ω</code> 电阻？</strong>
    这是射频二端口测试的标准技巧：外部测试端口 <code>PORT2</code> 负载是 50 Ω，我们在输出串联一个 <code>Rout50 = 50 Ω</code>，输出反射 <i>S</i><sub>22</sub> 立刻归零（完美匹配）；但两个 50 Ω 串联分压会让输出电压减半（−6 dB），所以前面把缓冲器 <code>Eout</code> 增益设成 <strong>2</strong>，刚好把减半的电压补回来，使 <code>S21(s) ≡ H(s)</code> 直流正好 0 dB！</li>
  <li><strong>为什么 <code>ngd_baseline_bessel6</code> 的 <code>Eout</code> 取 <code>−2</code>，而保守版和激进版取 <code>+2</code>？</strong>
    因为每一级 <code>ngd_biquad_stage</code> 是<strong>反相</strong>的（乘以 −1）：保守版 6 级 (−1)<sup>6</sup> = +1、激进版 8 级 (−1)<sup>8</sup> = +1，直流相位天然是 0°；而基线版只有 3 级 (−1)<sup>3</sup> = −1（反相 180°），把末级 <code>Eout</code> 设为 <strong>−2</strong> 就能把符号翻回正相 0°，方便瞬态高斯脉冲直接同向对比！</li>
</ul>

<h2 style="page-break-before: always; margin-top: 4px;">4.4 三大顶层电路逐级元件参数与分工全表（频段 A：<i>C</i><sub>0</sub> = 10 pF）</h2>

<h3>(1) 传统标杆对照组：<code>ngd_baseline_bessel6</code>（3 级 / 6 阶，Kandic 2025 倒 Bessel）</h3>
<p><strong>设计目的</strong>：把学术界最新（2025 年）传统方法按同样标准搭在 Virtuoso 里当“靶子”，用实测数据证明传统设计确实被困在 FOM ≈ 0.50 左右、负时延只有 −1.20 ns。</p>
<table>
  <tr><th>级数</th><th class="num">R<sub>z</sub> (Ω)</th><th class="num">L<sub>z</sub> (nH)</th><th class="num">R<sub>p</sub> (Ω)</th><th class="num">L<sub>p</sub> (nH)</th><th>角色说明</th></tr>
  <tr><td>Stage 1</td><td class="num">169.876</td><td class="num">75.153</td><td class="num">115.735</td><td class="num">34.883</td><td>低 Q 倒 Bessel 零极点对（平滑负时延主力）</td></tr>
  <tr><td>Stage 2</td><td class="num">134.680</td><td class="num">67.758</td><td class="num">91.756</td><td class="num">31.451</td><td>中 Q 倒 Bessel 零极点对（展宽平坦带）</td></tr>
  <tr><td>Stage 3</td><td class="num">71.337</td><td class="num">53.291</td><td class="num">48.602</td><td class="num">24.735</td><td>高 Q 倒 Bessel 零极点对（带外封顶 20 dB）</td></tr>
</table>

<h3>(2) 方案 A 保守稳健版：<code>ngd_cons_coeq12</code>（6 级 / 12 阶，联合均衡 GN-NGD）</h3>
<p><strong>设计目的</strong>：工程最易落地的稳健主力。所有级最大等效低通 <i>Q</i> 值严格控制在 <strong>11.4 以内</strong>，既能大幅提升负时延至 <strong>−2.76 ns</strong>（传统 2.3 倍），又能与 <code>ext_bpf_bessel4</code> 级联实现 0.64 dB 极致平坦度。</p>
<table>
  <tr><th>级数</th><th class="num">R<sub>z</sub> (Ω)</th><th class="num">L<sub>z</sub> (nH)</th><th class="num">R<sub>p</sub> (Ω)</th><th class="num">L<sub>p</sub> (nH)</th><th>物理分工（看懂每一级干什么）</th></tr>
  <tr><td>Stage 1</td><td class="num">297.488</td><td class="num">262.501</td><td class="num">18.463</td><td class="num">83.150</td><td>通带中心（0~80 MHz）核心负群时延主力</td></tr>
  <tr><td>Stage 2</td><td class="num">75.185</td><td class="num">132.330</td><td class="num">27.518</td><td class="num">81.836</td><td>通带中高频（80~140 MHz）负时延拉平</td></tr>
  <tr><td>Stage 3</td><td class="num">29.533</td><td class="num">90.765</td><td class="num">25.339</td><td class="num">72.861</td><td>通带边缘过渡斜率塑形</td></tr>
  <tr><td><strong>Stage 4</strong></td><td class="num"><strong>9.250</strong></td><td class="num"><strong>91.092</strong></td><td class="num">38.905</td><td class="num">47.331</td><td><strong>带边保护零点 #1（<i>Q</i>=10.3）</strong>：压平 150 MHz 边缘时延上翘</td></tr>
  <tr><td><strong>Stage 5</strong></td><td class="num"><strong>8.323</strong></td><td class="num"><strong>76.416</strong></td><td class="num">24.620</td><td class="num">47.786</td><td><strong>带边保护零点 #2（<i>Q</i>=10.5）</strong>：二次护航 + 推升带外增益墙</td></tr>
  <tr><td>Stage 6</td><td class="num">30.901</td><td class="num">31.252</td><td class="num">39.416</td><td class="num">11.619</td><td>高频带外平台封顶（控制 <i>A</i> ≈ 35 dB）</td></tr>
</table>

<h3>(3) 方案 B 激进突破版：<code>ngd_aggr_pure16</code>（8 级 / 16 阶，单体严格 3 dB 破 1）</h3>
<p><strong>设计目的</strong>：零口径妥协的极限证明——不依赖任何外部均衡，单体 2 端口在严格 <strong>3.00 dB</strong> 幅频内，用 5 对高选择性带边保护零点（Stage 3~7，<i>R<sub>z</sub></i> 小至 2.66 Ω，<i>Q</i> ≈ 28~36）硬生生把 <code>FOM_mid</code> 推到 <strong>1.0226 &gt; 1.0</strong>，负时延达 <strong>−3.90 ns</strong>！</p>
<table>
  <tr><th>级数</th><th class="num">R<sub>z</sub> (Ω)</th><th class="num">L<sub>z</sub> (nH)</th><th class="num">R<sub>p</sub> (Ω)</th><th class="num">L<sub>p</sub> (nH)</th><th>物理分工</th></tr>
  <tr><td>Stage 1</td><td class="num">351.784</td><td class="num">486.706</td><td class="num">3.293</td><td class="num">102.005</td><td>通带中心超大负时延底盘 + 首级紧邻增益极点</td></tr>
  <tr><td>Stage 2</td><td class="num">77.002</td><td class="num">147.459</td><td class="num">2.530</td><td class="num">84.728</td><td>中频段平坦度补偿 + 陡峭增益墙主力极点</td></tr>
  <tr><td><strong>Stage 3~7</strong></td><td class="num"><strong>2.66 ~ 8.39</strong></td><td class="num"><strong>89.8 ~ 96.8</strong></td><td class="num">2.58 ~ 39.57</td><td class="num">36.6 ~ 82.7</td><td><strong>5 对密集带边保护零点群（160~168 MHz）</strong>：挖出 −15 dB 深保护陷波，锁死 3.00 dB 通带与 ±9.5% 波动！</td></tr>
  <tr><td>Stage 8</td><td class="num">37.602</td><td class="num">76.803</td><td class="num">40.401</td><td class="num">11.811</td><td>远带外封顶至 <i>A</i> = 51.67 dB，防止高频无限发散</td></tr>
</table>

<!-- ============================ CHAPTER 5 ============================ -->
<h1 class="chapter-break">第 5 章：逐个拆解 5 套仿真测试台（怎么测、测什么）</h1>

<h2>5.1 四套 50 Ω 二端口 S 参数测试台（<code>tb_ngd_*</code>）</h2>
<p>在射频/微波工程中，大家用矢量网络分析仪（VNA）测一个两端口电路的四个指标（S 参数）：<code>S11</code>（输入反射，越小越匹配）、<code>S21</code>（正向传输幅度与相位，直接决定增益和群时延）、<code>S22</code>（输出反射）。我们在 Virtuoso 里搭了 4 个标准测试台，左右两端各接一颗 50 Ω 的 <code>analogLib/port</code>（<code>PORT1</code> 激励，<code>PORT2</code> 负载），用 Cadence Spectre 扫频 <code>0.1 MHz ~ 450 MHz</code>（步进 0.5 MHz，共 900 个频点）：</p>
<ul>
  <li><code>tb_ngd_baseline6</code> / <code>tb_ngd_cons_coeq12</code> / <code>tb_ngd_aggr_pure16</code>：单 DUT 直连 <code>PORT1 → I_DUT → PORT2</code>，直接输出 Touchstone 标准 <code>.s2p</code> 文件，精确算出每个方案的通带起伏、带外抬升 <i>A</i>、群时延 <code>τ_g = −dφ21 / dω</code>、波动百分比和 FOM。</li>
  <li><code>tb_ngd_cons_cascade</code>：采用两级串联 <code>PORT1 → ext_bpf_bessel4 → ngd_cons_coeq12 → PORT2</code>，专门用来验证保守版的<strong>联合幅相均衡奇迹</strong>（见图 5-1）。</li>
</ul>

<div class="fig-wrap">
  {SVG_COEQ}
</div>

<h2>5.2 瞬态高斯脉冲测试台（<code>tb_tran_gaussian.scs</code>）：眼见为实的“时间超前”</h2>
<p><strong>为什么测完频域 SP 还必须跑时域瞬态（Tran）？</strong>很多初学者只看频域 <i>S</i><sub>21</sub>，结果电路其实是不稳定的（比如有隐藏右半平面极点），一到时域就会发散烧毁！跑瞬态仿真有两大不可替代的价值：</p>
<ol>
  <li><strong>亲眼看见“波包超前”</strong>：我们构造了一个平滑的带限高斯脉冲（峰值在 <i>t</i> = 50.00 ns，脉宽 <i>σ<sub>t</sub></i> = 5.0 ns，其 99.99% 的频谱能量都落在 0~130 MHz 的有效通带内），同时送入参考直通支路和全部 4 个电路，在 Spectre <code>tran</code> 仿真（步长上限 50 ps，高精度 <code>conservative</code> 模式）中直接读取每个输出波形的峰值时刻！</li>
  <li><strong>硬核验证 BIBO 稳定性</strong>：观察脉冲结束后 <i>t</i> = 85~100 ns 的尾巴是否迅速归零到微伏（10<sup>−6</sup> V）甚至皮伏（10<sup>−12</sup> V）量级，彻底排除任何潜伏的自激振荡。</li>
</ol>

<!-- ============================ CHAPTER 6 ============================ -->
<h1 class="chapter-break">第 6 章：Cadence Spectre 20.1.0 实测结果深度解读</h1>

<div class="fig-wrap">
  <img src="{IMG_SPECTRE}" alt="Cadence Spectre 20.1.0 SP 与瞬态验证图"/>
  <div class="fig-cap">图 6-1：直接从 Virtuoso OA 网表导出的 Cadence Spectre 20.1.0 实测结果（(a) SP 幅频；(b) SP 群时延；(c)-(d) 高斯脉冲瞬态超前实测）。</div>
</div>

<h2>6.1 Spectre 频域 + 瞬态双域实测成绩单（与理论吻合度 &gt; 99.98%）</h2>
<table>
  <tr>
    <th>Virtuoso 测试台</th>
    <th class="num">通带起伏</th>
    <th class="num">带外抬升 A</th>
    <th class="num">SP 群时延 (波动)</th>
    <th class="num">Spectre FOM</th>
    <th class="num">瞬态峰值超前</th>
    <th class="num">85ns后残余尾振</th>
  </tr>
  <tr>
    <td><code>tb_ngd_baseline6</code>（传统基线）</td>
    <td class="num">2.98 dB</td>
    <td class="num">18.29 dB</td>
    <td class="num">−1.20 ns (±3.1%)</td>
    <td class="num">0.528</td>
    <td class="num"><strong>−1.20 ns</strong></td>
    <td class="num">6.6×10⁻¹² V</td>
  </tr>
  <tr>
    <td><code>tb_ngd_cons_coeq12</code>（保守单体）</td>
    <td class="num">6.00 dB</td>
    <td class="num">34.75 dB</td>
    <td class="num">−2.76 ns (±9.0%)</td>
    <td class="num hl-green">0.884</td>
    <td class="num hl-green"><strong>−2.70 ns</strong></td>
    <td class="num">9.4×10⁻⁸ V</td>
  </tr>
  <tr>
    <td><code>tb_ngd_cons_cascade</code>（保守级联）</td>
    <td class="num hl-green"><strong>0.64 dB</strong></td>
    <td class="num hl-green"><strong>20.07 dB</strong></td>
    <td class="num">+0.27 ns (抵消91%)</td>
    <td class="num hl-green">总平坦 0.64dB</td>
    <td class="num">+0.32 ns</td>
    <td class="num">3.6×10⁻⁸ V</td>
  </tr>
  <tr>
    <td><code>tb_ngd_aggr_pure16</code>（激进单体）</td>
    <td class="num hl-red"><strong>3.00 dB</strong></td>
    <td class="num">51.67 dB</td>
    <td class="num"><strong>−3.90 ns (±9.5%)</strong></td>
    <td class="num hl-red"><strong>1.0226 (&gt;1!)</strong></td>
    <td class="num hl-red"><strong>−3.60 ns</strong></td>
    <td class="num">2.0×10⁻⁶ V</td>
  </tr>
</table>

<div class="callout red">
  <div class="callout-title">一堂价值千金的物理微课：看懂图 6-1(d) 红色曲线上的“微小锯齿”！</div>
  如果你仔细放大图 6-1(d)，会发现激进版红色曲线上有一点点极其微弱的锯齿（幅度约 ±4 mV），而保守版绿色曲线却像丝绸一样光滑！是不是电路出 bug 了？<strong>完全不是！</strong><br/>
  这是因为我们的瞬态输入源用了 0.1 ns 间隔的分段线性（PWL）文件——每 0.1 ns 折线拐角处存在微不可察的二阶导数跳变（对应 10 GHz 极高频分量），激进版在带外有 <strong>+51.7 dB（近 400 倍！）</strong>的高频增益，把那微小的折线拐角放大了 400 倍就现出了原形！这恰好生动印证了 Kandic &amp; Bridges [3] 的核心警示：<strong>带外抬升 <i>A</i> 越大，对高频毛刺/阶跃越敏感</strong>；也完美解释了为什么工程量产首选<strong>保守版联合均衡方案</strong>（级联带外仅 20 dB，波形丝滑、噪声低、容差稳）！
</div>

<h2>6.2 真实 300 MHz 5G NR 64-QAM OFDM 前馈对消效果怎么看？</h2>
<p>图 6-2 用真实的 300 MHz 宽带 5G NR OFDM 信号（2049 个 64-QAM 子载波，峰均比 PAPR = 10 dB）检验了前馈环路到底能把干扰压低多少 dB：</p>
<ul>
  <li><strong>看图 6-2(b)（各自满载能力）</strong>：保守版联合均衡（绿色曲线）在整个 300 MHz 带宽内，残余误差全部压在 −21 dB 以下，<strong>全带平均对消深度高达 24.2 dB</strong>（比只用移相器的 0 dB 天差地别！），直接省掉 2~3 个双工器金属腔。</li>
  <li><strong>看图 6-2(c)（3.5 ns 重度延时失配同场 PK）</strong>：当辅助路比主路整整慢了 3.5 ns 时，传统 Kandic 2025 倒 Bessel（灰色虚线）直接崩溃到 0.5 dB（完全失效）；而激进版（红色曲线）凭借 −3.6~−3.9 ns 的超大负时延，依然死死咬住 <strong>18.1 dB</strong> 的全带对消深度！</li>
</ul>

<div class="fig-wrap">
  <img src="{IMG_OFDM}" alt="300 MHz 5G NR OFDM 对消深度对比"/>
  <div class="fig-cap">图 6-2：(a) 全左半平面最小相位零极点分布；(b)-(c) 300 MHz 5G NR 64-QAM OFDM 前馈对消深度对比。</div>
</div>

<!-- ============================ CHAPTER 7 ============================ -->
<h1 class="chapter-break">第 7 章：给刚接手研究生的实操上手清单与下一步演进路线</h1>

<h2>7.1 你现在就可以亲手在服务器 Virtuoso 里查看和体验</h2>
<p>你的学院服务器（<code>172.16.108.251</code> / <code>mst002</code>，账号 <code>yjs26216899</code>）已经全部配置妥当（包括 <code>~/workspace/.cdsinit</code> 自动加载 RAMIC 桥与零弹窗 License）。你可以按以下 3 步亲手摸一遍电路：</p>
<ol>
  <li><strong>打开电路图看懂结构</strong>：在 Virtuoso 的 <em>Library Manager</em> 中点开 <code>PA_NGD</code> 库，推荐按顺序双击打开：
    <code>ngd_biquad_stage (schematic)</code> → <code>ext_bpf_bessel4 (schematic)</code> → <code>ngd_cons_coeq12 (schematic)</code> → <code>tb_ngd_cons_cascade (schematic)</code>。选中 <code>ngd_cons_coeq12</code> 里的任意一个方块 <code>S1~S6</code>，按键盘 <strong><code>q</code></strong> 键就能看到每级填入的 <code>Rz, Lz, Cz, Rp, Lp, Cp</code> 参数！</li>
  <li><strong>用本机一键跑体检与远程控制</strong>：在 Windows 工作区 <code>tools\virtuoso-tunnel\</code> 下打开 PowerShell：
    <pre>.\start_tunnel.ps1          # 启动/复用 65458 免密隧道（已自动避开 EBD_PA 的 65456/65457）
.\vb.ps1 doctor             # 体检：应看到 8 OK, 0 WARN, 0 FAIL
.\vb.ps1 eval "(getWorkingDir)"   # 实时在 CIW 里执行 SKILL 指令</pre>
  </li>
  <li><strong>一键复现全部 Spectre 仿真与画图</strong>：
    <pre># 1) 远程重跑全部 4 个 SP + 瞬态高斯脉冲 Spectre 仿真（约 5 秒）
.\tools\virtuoso-tunnel\.venv\Scripts\python.exe .\tools\virtuoso-tunnel\rsh.py `
  "bash ~/workspace/sim_PA_NGD/run_spectre_verify.sh"
# 2) 本地解析 s2p / psfascii 数据并重新生成图 6-1
python .\scripts\theory\analyze_spectre_results.py</pre>
  </li>
</ol>

<h2 style="margin-top: 10px;">7.2 从理想受控源走向真实芯片 / 商用 PCB 样机的 4 步路线图</h2>
<p style="margin: 4px 0 6px 0;">我们目前已经完美走通了<strong>“理论破极限 → Python 综合 → Virtuoso 理想有源 RLC 建库 → Spectre 频域/瞬态闭环验证”</strong>的第一大关。接下来为了让方案真正通过阶段一评审并进入阶段二 PCB 打样实测，建议你按以下 4 步循序推进：</p>
<table class="compact" style="margin: 6px 0 8px 0;">
  <tr>
    <th style="width:12%;">阶段</th>
    <th style="width:26%;">核心任务</th>
    <th>具体做法与要回答的工程问题</th>
  </tr>
  <tr>
    <td><strong>第 1 步</strong><br/>（非理想运放）</td>
    <td>把理想 <code>vcvs</code> 换成真实高速运放宏模型</td>
    <td>引入商用高速全差分运放（如 <strong>ADI LTC6409</strong> 10 GHz GBW 或 <strong>TI LMH5401</strong> 8 GHz GBW）的有限增益带宽积、寄生电容、输入噪底（1.1 nV/√Hz）和 1 dB 压缩点，检验非理想相移对群时延的影响，并通过<strong>预畸变重优化</strong>吸收运放寄生极点。</td>
  </tr>
  <tr>
    <td><strong>第 2 步</strong><br/>（射频搬移）</td>
    <td>搭建 3.5 GHz（或 2.6 GHz）同源本振 I/Q 搬移全链路</td>
    <td>在 Virtuoso 中用 <code>rfLib</code> / 商用混频器模型（LTC5594 + ADL5375）把 I/Q 两路 <code>ngd_cons_coeq12</code> 夹在中间，跑 <strong>Spectre PSS + PSP / PAC</strong> 仿真，验证真实射频 <code>F1 ± 150 MHz</code> 端口的 <i>S</i><sub>21</sub>、群时延、本振泄露与镜像抑制。</td>
  </tr>
  <tr>
    <td><strong>第 3 步</strong><br/>（保守版扩阶）</td>
    <td>将保守版由 12 阶扩至 14 阶 + 完整噪声/失真验证</td>
    <td>增加 1 对带边保护零极点（7 级双二阶，<i>Q</i><sub>max</sub> ≈ 14），让保守版在保持低噪高良率的同时单体 FOM 也直接跨过 <strong>1.02</strong>；并用 Spectre <code>pnoise</code> 和双音 <code>hb</code> 验证 5G PA 邻道阻塞下的线性度（IIP3 / ACLR）。</td>
  </tr>
  <tr>
    <td><strong>第 4 步</strong><br/>（PCB 打样）</td>
    <td>6 层混压板（RO4350B + FR4）投板与 VNA / 整机实测</td>
    <td>在 <code>Stage 4~5</code> 高 Q 节点预留数字可调电容（DTC）/ 变容管校准接口，补偿 PCB 加工误差；先用 VNA 验收 FOM 与 ±10% 波动，再接入真实 PA + 耦合器 + 减腔双工器测试整机对消深度。</td>
  </tr>
</table>

<div class="callout green" style="padding: 7px 11px; margin: 6px 0 0 0; font-size: 8.8pt; line-height: 1.48;">
  <div class="callout-title" style="font-size: 9.2pt;">项目资产总索引（全部已同步至 GitHub <code>CoDeNsAtE/PA_-D</code>）</div>
  • 理论红蓝对抗报告：<code>docs/reports/red_blue_ngd_exploration.md</code><br/>
  • 保守版/激进版双版本方案书：<code>docs/reports/dual_version_ngd_proposals.md</code><br/>
  • Cadence Virtuoso/Spectre 实测报告：<code>docs/reports/virtuoso_spectre_verification_report.md</code><br/>
  • 全部 Python 综合脚本、Virtuoso SKILL 建库脚本与 Spectre 实测数据：<code>scripts/</code>、<code>virtuoso/</code>
</div>

</body>
</html>
'''

with open(OUT_HTML, 'w', encoding='utf-8') as f:
    f.write(HTML)
print(f"Wrote HTML ({len(HTML)} bytes): {OUT_HTML}")

# Render PDF via Headless Chrome (or Edge fallback)
browser = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
if not os.path.exists(browser):
    browser = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'

file_url = 'file:///' + OUT_HTML.replace('\\', '/')
cmd = [
    browser,
    '--headless=new',
    '--disable-gpu',
    '--no-sandbox',
    '--run-all-compositor-stages-before-draw',
    f'--print-to-pdf={OUT_PDF}',
    '--no-pdf-header-footer',
    file_url
]
res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
print("Browser rc:", res.returncode)
if res.stderr.strip():
    print("STDERR:", res.stderr.strip()[:400])
if os.path.exists(OUT_PDF):
    import fitz
    doc = fitz.open(OUT_PDF)
    print(f"PDF generated successfully: {OUT_PDF} ({os.path.getsize(OUT_PDF)/1024:.1f} KB, {len(doc)} pages)")
    doc.close()
else:
    print("ERROR: PDF was not generated!")
    sys.exit(1)
