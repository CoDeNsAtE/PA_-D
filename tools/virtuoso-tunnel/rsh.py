#!/usr/bin/env python
r"""
rsh.py — 基于 .env 与本地 ed25519 私钥的免密远程命令执行器（用于 Spectre/Ocean/ADS 批处理）
用法:
  .venv\Scripts\python.exe rsh.py "hostname && uptime"
  .venv\Scripts\python.exe rsh.py --host 172.16.108.251 "ls -la ~/workspace"
"""
import argparse
import os
import sys
import paramiko
from dotenv import load_dotenv

HERE = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(HERE, ".env"))

def main():
    ap = argparse.ArgumentParser(description="Run remote command on EDA server via ed25519 key")
    ap.add_argument("cmd", help="Shell command to run remotely")
    ap.add_argument("--host", default=os.environ.get("VB_REMOTE_HOST", "172.16.108.251"))
    ap.add_argument("--user", default=os.environ.get("VB_REMOTE_USER", "yjs26216899"))
    ap.add_argument("--key", default=os.path.join(HERE, "keys", "id_ed25519"))
    ap.add_argument("--timeout", type=int, default=60)
    args = ap.parse_args()

    pkey = paramiko.Ed25519Key.from_private_key_file(args.key)
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(
        hostname=args.host, port=22, username=args.user, pkey=pkey,
        timeout=20, banner_timeout=20, auth_timeout=20,
        allow_agent=False, look_for_keys=False,
    )
    try:
        _, stdout, stderr = client.exec_command(args.cmd, timeout=args.timeout)
        rc = stdout.channel.recv_exit_status()
        out = stdout.read().decode("utf-8", errors="replace")
        err = stderr.read().decode("utf-8", errors="replace")
        if out:
            sys.stdout.write(out)
        if err:
            sys.stderr.write(err)
        sys.exit(rc)
    finally:
        client.close()

if __name__ == "__main__":
    main()
