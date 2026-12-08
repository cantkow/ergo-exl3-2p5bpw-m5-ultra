"""CLI entry point for the single-Mac 512 GB M5 Ultra Amazon Ergo 2.5 bpw EXL3 recipe."""
from __future__ import annotations

import argparse
import json
import os
import shlex
import signal
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from .config import Config


def _wired_limit_mb() -> int:
    r = subprocess.run(["sysctl", "-n", "iogpu.wired_limit_mb"], text=True, capture_output=True)
    out = r.stdout.strip()
    return int(out) if out.isdigit() else 0


def _resolve_binary(cfg: Config) -> str:
    b = cfg.raw["engine"]["binary"]
    if b:
        return str(Path(b).expanduser())
    src = Path(cfg.raw["engine"]["tensorfold_src"]).expanduser()
    return str(src / "zig-out/native/bin/tensorfold-native")


def _parse_extra_env(raw: str) -> dict[str, str]:
    env: dict[str, str] = {}
    for tok in shlex.split(raw or ""):
        if "=" in tok:
            k, v = tok.split("=", 1)
            env[k] = v
    return env


def _serve_cmd(cfg: Config, binary: str) -> list[str]:
    s = cfg.raw["serve"]
    m = cfg.raw["model"]
    loc = cfg.raw["local"]
    model_dir = str(Path(m["model_dir"]).expanduser())
    cmd = [
        binary,
        "serve",
        model_dir,
        "--name",
        m["served_name"],
        "--host",
        loc["host"],
        "--port",
        str(loc["port"]),
        "--context",
        str(s["context"]),
        "--parallel",
        str(s["parallel"]),
        "--temperature",
        str(s["temperature"]),
        "--max-tokens",
        str(s["max_tokens"]),
        "--keep-warm",
        str(s["keep_warm"]),
    ]
    if int(s["prompt_cache_gib"]) > 0:
        cmd += ["--prompt-cache-gib", str(s["prompt_cache_gib"])]
    if s["dashboard"]:
        cmd.append("--dashboard")
    if s["api_key"]:
        cmd += ["--api-key", s["api_key"]]
    if not s["thinking"]:
        cmd.append("--no-thinking")
    if s["profile"] == "reference" or not s["drafts"]:
        cmd.append("--no-drafts")
    else:
        dd = m.get("drafter_dir", "")
        if dd:
            cmd += ["--drafter", str(Path(dd).expanduser())]
    if s["extra_args"]:
        cmd += shlex.split(s["extra_args"])
    return cmd


def _client_url(cfg: Config) -> str:
    host = cfg.raw["local"]["host"]
    if host in ("0.0.0.0", "::"):
        host = "127.0.0.1"
    return f"http://{host}:{cfg.raw['local']['port']}"


def cmd_validate(cfg: Config) -> int:
    errs = cfg.validate()
    if errs:
        for e in errs:
            print(f"ERROR: {e}", file=sys.stderr)
        return 1
    binary = _resolve_binary(cfg)
    env_str = cfg.raw["serve"].get("extra_env", "").strip()
    print("OK: recipe configuration valid")
    if env_str:
        print("Env:", env_str)
    print("Serve:", " ".join(shlex.quote(x) for x in _serve_cmd(cfg, binary)))
    return 0


def cmd_build(cfg: Config) -> int:
    src = Path(cfg.raw["engine"]["tensorfold_src"]).expanduser()
    zig = str(Path(cfg.raw["engine"]["zig"]).expanduser())
    build_cmd = [zig, "build", "native", "-Doptimize=ReleaseFast"]
    zig_cpu = cfg.raw["engine"].get("zig_cpu", "")
    if zig_cpu:
        build_cmd.append(f"-Dcpu={zig_cpu}")
    print(f"Building tensorfold-native in {src} ...")
    subprocess.run(build_cmd, cwd=src, check=True)
    print(f"Built {_resolve_binary(cfg)}")
    return 0


def cmd_up(cfg: Config) -> int:
    if cmd_validate(cfg) != 0:
        return 1
    min_wired = int(cfg.raw["serve"]["wired_limit_mb"])
    if min_wired > 0:
        w = _wired_limit_mb()
        if w < min_wired:
            print(f"ERROR: iogpu.wired_limit_mb={w} < required {min_wired}", file=sys.stderr)
            print(f"Run: sudo sysctl iogpu.wired_limit_mb={min_wired}", file=sys.stderr)
            return 1
    binary = _resolve_binary(cfg)
    if not Path(binary).is_file():
        print(f"ERROR: binary not found: {binary} (run `python3 -m mac build`)", file=sys.stderr)
        return 1
    cache = cfg.tf_cache()
    cache.mkdir(parents=True, exist_ok=True)
    pid_file = cache / "server.pid"
    log_file = cache / "server.log"
    if pid_file.is_file():
        try:
            old_pid = int(pid_file.read_text().strip())
            os.kill(old_pid, 0)
            print(f"Server already running (PID {old_pid}). Run `python3 -m mac down` first.", file=sys.stderr)
            return 1
        except (ValueError, ProcessLookupError, PermissionError):
            pid_file.unlink(missing_ok=True)
    env = os.environ.copy()
    env.update(_parse_extra_env(cfg.raw["serve"].get("extra_env", "")))
    cmd = ["caffeinate", "-d", "-i", "-u"] + _serve_cmd(cfg, binary)
    with open(log_file, "wb") as lf:
        proc = subprocess.Popen(cmd, stdout=lf, stderr=subprocess.STDOUT, env=env, start_new_session=True)
    pid_file.write_text(f"{proc.pid}\n")
    print(f"Started Ergo 2.5 bpw server (PID {proc.pid}), log: {log_file}")
    url = f"{_client_url(cfg)}/v1/models"
    print(f"Waiting for {url} (loading ~340 GiB takes ~90s) ...")
    deadline = time.time() + 240.0
    while time.time() < deadline:
        if proc.poll() is not None:
            print(f"ERROR: server exited early (code {proc.returncode}); check {log_file}", file=sys.stderr)
            return 1
        try:
            with urllib.request.urlopen(url, timeout=2.0) as resp:
                if resp.status == 200:
                    print(f"Ready at {_client_url(cfg)}/v1")
                    return 0
        except Exception:
            pass
        time.sleep(2.0)
    print(f"Timed out waiting for readiness; check {log_file}", file=sys.stderr)
    return 1


def cmd_status(cfg: Config) -> int:
    url = f"{_client_url(cfg)}/v1/models"
    try:
        with urllib.request.urlopen(url, timeout=3.0) as resp:
            data = json.loads(resp.read().decode())
        ids = [m["id"] for m in data.get("data", [])]
        print(f"UP: {_client_url(cfg)}/v1 models={ids}")
        return 0
    except Exception as exc:
        print(f"DOWN: {url} ({exc})")
        return 1


def cmd_down(cfg: Config) -> int:
    pid_file = cfg.tf_cache() / "server.pid"
    if not pid_file.is_file():
        print("No server.pid found.")
        return 0
    try:
        pid = int(pid_file.read_text().strip())
        os.killpg(pid, signal.SIGTERM)
        print(f"Sent SIGTERM to process group {pid}")
    except (ValueError, ProcessLookupError):
        print("Stale server.pid removed.")
    finally:
        pid_file.unlink(missing_ok=True)
    return 0


def cmd_chat(cfg: Config, prompt: str, max_tokens: int, thinking: bool) -> int:
    url = f"{_client_url(cfg)}/v1/chat/completions"
    body = {
        "model": cfg.raw["model"]["served_name"],
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": 0,
        "chat_template_kwargs": {"enable_thinking": thinking},
    }
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = json.loads(resp.read().decode())
    dt = time.perf_counter() - t0
    msg = data["choices"][0]["message"]
    if msg.get("reasoning_content"):
        print(f"[thinking]\n{msg['reasoning_content']}\n[/thinking]\n")
    print(msg.get("content", ""))
    u = data.get("usage", {})
    print(f"\n({u.get('prompt_tokens', 0)} prompt, {u.get('completion_tokens', 0)} completion tokens in {dt:.2f}s)")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python3 -m mac", description="Single-Mac M5 Ultra Amazon Ergo 2.5 bpw recipe")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("validate")
    sub.add_parser("build")
    sub.add_parser("up")
    sub.add_parser("status")
    sub.add_parser("down")
    c = sub.add_parser("chat")
    c.add_argument("prompt")
    c.add_argument("--max-tokens", type=int, default=512)
    c.add_argument("--no-thinking", action="store_true")
    args = p.parse_args(argv)
    cfg = Config.load()
    if args.cmd == "validate":
        return cmd_validate(cfg)
    if args.cmd == "build":
        return cmd_build(cfg)
    if args.cmd == "up":
        return cmd_up(cfg)
    if args.cmd == "status":
        return cmd_status(cfg)
    if args.cmd == "down":
        return cmd_down(cfg)
    if args.cmd == "chat":
        return cmd_chat(cfg, args.prompt, args.max_tokens, not args.no_thinking)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
