# AGENTS.md — PA 负延迟（PA_-D）项目协作与 EDA 仿真规范

## 1. 安全红线（强制）
- **严禁将任何密码、SSH 私钥、`.env`、`ssh_config`、`known_hosts`、`vbhome/` 写入 Git 提交或公开文档**。
- 所有服务器连接配置仅保存在本地 `tools/virtuoso-tunnel/.env` 与 `tools/virtuoso-tunnel/keys/`（均已加入 `.gitignore`）。

## 2. 学院 EDA 服务器（Virtuoso / Spectre / ADS）接入约定
- **首选服务器**：`172.16.108.251`（OS 主机名 `mst002`，96 核 / 503 GB RAM，本地 `/home` 盘，支持 ed25519 免密 SSH）。
  - *注*：`172.16.108.252`（`mst003`）通过 NFS 挂载 `/home`，CentOS 7 SELinux 阻止免密公钥 SSH，不用于 `virtuoso-bridge` 自动化。
- **独立隧道端口**：`65458`（与同机 `EBD_PA` 项目的 `65456` / `65457` 隔离，互不干扰）。
- **常用入口**（在 `tools/virtuoso-tunnel/` 目录执行）：
  - 启动/复用持久化 SSH 隧道：`.\start_tunnel.ps1`
  - 体检与 Spectre 查验：`.\vb.ps1 status` / `.\vb.ps1 doctor` / `.\vb.ps1 license`
  - 操控已开启的 Virtuoso CIW：`.\vb.ps1 eval '<SKILL>'` / `.\vb.ps1 load <file.il>` / `.\vb.ps1 screenshot`
  - 无头批处理（Spectre / Ocean / ADS）：`.\.venv\Scripts\python.exe .\rsh.py "<cmd>"`
- **服务器 EDA 路径**：
  - Cadence IC618 & Spectre：`source /etc/env/icfb`（`/opt/cadence/IC618`, `/opt/cadence/SPECTRE201/bin/spectre`, `/opt/cadence/SPECTRE211/bin/spectre`）
  - Keysight ADS 2022：`source /etc/env/ads`（`/opt/ADS2022`）
  - 已有 PDK：`~/PDK_201811/PDK/tsmcN65`、`/opt/libs/TSMC-180nm/tsmc18rf`

## 3. 仓库同步规范
- 远程仓库：`https://github.com/CoDeNsAtE/PA_-D.git`
- 每次完成重要理论推导、仿真验证或脚本更新后，同步整理文档、精简曲线数据（JSON/CSV/PNG）和可复现脚本并推送到 `PA_-D`；切勿提交 `.raw/`、`.psf/` 等 GB 级原始仿真波形目录。
