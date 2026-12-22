# PA_-D Virtuoso Bridge 接入工具集（学院服务器 `172.16.108.251` / `mst002`）

本工具集参考 `CoDeNsAtE/EBD_PA` 的 `virtuoso-bridge` 架构，针对 **PA 负延迟（`PA_-D`）** 项目的新服务器账号做了完整适配与隔离。

> **安全边界**：本目录下的 `.env`、`ssh_config`、`known_hosts`、`keys/`（私钥）、`vbhome/`（隧道状态）、`.venv/` 与 `vb-repo/` 均已被根目录 `.gitignore` 严格忽略，**严禁将服务器密码或私钥提交到 Git 仓库**。

---

## 一、服务器探查结果与 `172.16.108.251` vs `.252` 选型结论

两台机器均为 **96 核 / 503 GB RAM** 的 CentOS 7 EDA 服务器，通过 NFS 共享同一套 `/home` 目录与完全相同的 EDA 软件栈（Cadence IC618、Spectre 20.1/21.1、EMX 6.0、Calibre、Keysight ADS 2022、Ansys EM、MATLAB）：

| 维度 | `172.16.108.251` (`mst002`) — **主用推荐** | `172.16.108.252` (`mst003`) — 交互备用 |
|---|---|---|
| `/home` 存储 | **本地盘**（`/dev/sda`，I/O 快，无 NFS 锁冲突） | NFS 挂载 `172.16.108.251:/home` |
| ed25519 免密 SSH | **原生支持**（`virtuoso-bridge` 必需） | CentOS 7 NFS+SELinux 限制公钥登录（仅密码交互） |
| 已有 PDK | `~/PDK_201811/PDK/tsmcN65`、`/opt/libs/TSMC-180nm/tsmc18rf` | 同左（NFS 共享） |
| 隔离端口 | **固定 `65458`**（与 `EBD_PA` 的 `65456`/`65457` 完全隔离，可双项目并行） | — |

---

## 二、日常操作（3 步连上服务器 Virtuoso）

### 模式 A：交互式 Virtuoso GUI + Agent 实时操控（`virtuoso-bridge`）
1. **服务器上启动 Virtuoso（X11 图形界面）**：
   - 双击 `connect_x11.bat`（或在 MobaXterm 中 SSH 登录 `172.16.108.251`），登录后执行：
     ```bash
     source /etc/env/icfb
     cd ~/workspace
     virtuoso &
     ```
2. **在 Virtuoso CIW 窗口粘贴下面一行并回车**（每次重启 Virtuoso 执行一次，也可写入服务器 `~/.cdsinit` 自动加载）：
   ```skill
   load("/home/yjs26216899/.virtuoso-bridge/virtuoso_bridge_yjs26216899/pa_ngd/virtuoso_bridge/virtuoso_setup.il")
   ```
   弹窗显示 `[OK] Running` 且绑定 `127.0.0.1:65458` 即就绪。
3. **本机启动隧道并验证**：
   - 双击 `start_tunnel.bat`（或 PowerShell 执行 `.\start_tunnel.ps1`），看到 `[ok] Tunnel ready`；
   - 验证链路：
     ```powershell
     .\vb.ps1 status     # 期望：[tunnel] running + [daemon] OK + [spectre] OK
     .\vb.ps1 eval "(getCurrentTime)"
     .\vb.ps1 load ..\..\virtuoso\scripts\xxx.il
     .\vb.ps1 screenshot
     ```
   - 收工时可双击 `stop_tunnel.bat` 关闭隧道。

### 模式 B：无头（Headless）批量仿真（无需开 GUI！）
对于纯 Spectre 网表仿真、Ocean 批处理或 Keysight ADS 命令行仿真，无需打开 Virtuoso 图形界面，直接通过 `rsh.py` 免密执行：
```powershell
.\.venv\Scripts\python.exe .\rsh.py "bash -lc 'source /etc/env/icfb && spectre -W'"
```

---

## 三、在新电脑上首次初始化步骤

1. 复制模板并填写路径：
   - `.env.example` $\to$ `.env`
   - `ssh_config.template` $\to$ `ssh_config`（将 `@KIT@` 替换为本目录绝对路径）
2. 准备 Python 虚拟环境与 `virtuoso-bridge` 客户端源码：
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install paramiko python-dotenv pydantic pyyaml markdownify
   git clone --depth 1 https://github.com/Arcadia-1/virtuoso-bridge-lite.git vb-repo
   ```
3. 生成本机专用密钥并将公钥追加到服务器 `~/.ssh/authorized_keys`：
   ```powershell
   mkdir keys
   ssh-keygen -t ed25519 -N "" -f keys\id_ed25519
   # 然后用 ssh 将 keys\id_ed25519.pub 追加到服务器 ~/.ssh/authorized_keys（权限 600）
   ```
4. 首次运行 `.\vb.ps1 start` 自动将 daemon SKILL 脚本部署到服务器 `~/.virtuoso-bridge/`，随后改用 `.\start_tunnel.ps1`（WMI 独立后台进程，不会被终端退出清理）。
