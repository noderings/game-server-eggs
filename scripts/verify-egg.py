#!/usr/bin/env python3
"""
Automated live Docker verification harness for Pelican & Pterodactyl (PTDL_v2) eggs.

Designed to run on a dedicated Linux VPS with Docker Engine installed.
For each egg:
  1. Creates an isolated temporary server directory (/mnt/server).
  2. Runs scripts.installation.container with scripts.installation.script and default egg variables.
  3. Fixes permissions (mirrors Wings' container-user chown) and launches the egg's primary runtime container.
  4. Streams container logs until config.startup.done is observed (or startup timeout expires).
  5. Cleans up containers and temporary volumes, and writes verification-results.json.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone

PRIORITY_SLUGS = [
    "egg-paper.json",
    "egg-purpur.json",
    "egg-vanilla-minecraft.json",
    "egg-fabric.json",
    "egg-vanilla-bedrock.json",
    "egg-velocity.json",
    "egg-five-m.json",
    "egg-counter--strike2.json",
    "egg-rust.json",
    "egg-valheim.json",
    "egg-palworld.json",
    "egg-terraria-vanilla.json",
    "egg-factorio.json",
    "egg-project-zomboid.json",
    "egg-7-days-to-die.json",
    "egg-garry-s-mod--reworked.json",
    "egg-team-fortress2.json",
    "egg-left4-dead2.json",
    "egg-open-m-p.json",
    "egg-unturned.json",
    "egg-core-keeper.json",
    "egg-satisfactory.json",
    "egg-enshrouded.json",
    "egg-v-rising.json",
]


def expand_startup(startup: str, env: dict) -> str:
    def repl(match):
        key = match.group(1).strip()
        return str(env.get(key, ""))
    return re.sub(r"\{\{\s*([A-Za-z0-9_]+)\s*\}\}", repl, startup)


def parse_done_markers(egg: dict) -> list:
    raw = (egg.get("config") or {}).get("startup", "{}")
    try:
        parsed = json.loads(raw) if isinstance(raw, str) else raw
    except Exception:
        return []
    done = parsed.get("done")
    if isinstance(done, str) and done.strip():
        return [done]
    if isinstance(done, list):
        return [str(x) for x in done if str(x).strip()]
    return []


def select_runtime_image(runtime_images: dict) -> str:
    if not runtime_images:
        return ""
    first_val = next(iter(runtime_images.values()))
    # Many Pelican Java eggs list Java 8 first (ascending order) while modern latest
    # server builds require Java 21+. Prefer Java 21 if Java 8 is the first entry.
    if "java_8" in first_val and len(runtime_images) > 1:
        for pref in ("Java 25", "Java 21", "Java 17"):
            if pref in runtime_images:
                return runtime_images[pref]
        for v in runtime_images.values():
            if "java_21" in v:
                return v
    return first_val


def verify_single_egg(egg_path: str, install_timeout: int, boot_timeout: int, server_memory: int, server_port: int):
    with open(egg_path, "r", encoding="utf-8") as fh:
        egg = json.load(fh)

    name = egg.get("name", os.path.basename(egg_path))
    inst = (egg.get("scripts") or {}).get("installation") or {}
    inst_container = inst.get("container")
    inst_entrypoint = inst.get("entrypoint") or "bash"
    inst_script = inst.get("script") or ""
    runtime_images = egg.get("docker_images") or {}
    runtime_container = select_runtime_image(runtime_images)

    env = {
        "SERVER_MEMORY": str(server_memory),
        "SERVER_IP": "0.0.0.0",
        "SERVER_PORT": str(server_port),
        "P_SERVER_LOCATION": "noderings-verify",
        "P_SERVER_UUID": "00000000-0000-0000-0000-000000000000",
        "TZ": "UTC",
    }
    for v in egg.get("variables") or []:
        k = v.get("env_variable")
        if k:
            val = str(v.get("default_value") or "")
            rules = str(v.get("rules") or "")
            if not val and "required" in rules and "PASSWORD" in k.upper():
                val = "VerifyPass123"
            env[k] = val

    workdir = tempfile.mkdtemp(prefix="nr-egg-")
    os.chmod(workdir, 0o755)
    script_file = os.path.join(workdir, ".install.sh")
    server_dir = os.path.join(workdir, "server")
    os.makedirs(server_dir, exist_ok=True)
    # Normalize CRLF in upstream scripts
    with open(script_file, "w", encoding="utf-8", newline="\n") as sf:
        sf.write(inst_script.replace("\r\n", "\n"))
    os.chmod(script_file, 0o755)

    result = {
        "egg": egg_path,
        "name": name,
        "install_image": inst_container,
        "runtime_image": runtime_container,
        "install_ok": False,
        "boot_ok": False,
        "matched_done": None,
        "error": None,
        "install_sec": 0,
        "boot_sec": 0,
        "duration_sec": 0,
    }
    t0 = time.time()
    cname = f"nr-verify-{int(t0)}-{os.getpid()}"

    try:
        # Step 1: Installation container
        cmd = [
            "docker", "run", "--rm", "--name", f"{cname}-install",
            "-v", f"{server_dir}:/mnt/server",
            "-v", f"{script_file}:/tmp/install.sh:ro",
        ]
        for k, v in env.items():
            cmd.extend(["-e", f"{k}={v}"])
        cmd.extend(["--entrypoint", inst_entrypoint, inst_container, "/tmp/install.sh"])

        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=install_timeout)
        result["install_sec"] = round(time.time() - t0, 1)
        if proc.returncode != 0:
            result["error"] = f"install exited {proc.returncode}: {(proc.stderr or proc.stdout)[-600:]}"
            return result
        result["install_ok"] = True

        # Accept Minecraft EULA automatically for headless verification when applicable
        eula_path = os.path.join(server_dir, "eula.txt")
        if "minecraft" in egg_path.lower() and not os.path.exists(eula_path):
            with open(eula_path, "w", encoding="utf-8") as ef:
                ef.write("eula=true\n")

        # Mirror Wings' post-install permission handoff so non-root runtime containers can write
        subprocess.run(["chmod", "-R", "a+rwX", server_dir], check=False)

        # Step 2: Runtime container
        t_boot = time.time()
        expanded = expand_startup(egg.get("startup", ""), env)
        done_markers = parse_done_markers(egg)
        rcmd = [
            "docker", "run", "-d", "-i", "-t", "--name", cname,
            "-v", f"{server_dir}:/home/container",
            "-w", "/home/container",
            "-e", f"STARTUP={expanded}",
        ]
        for k, v in env.items():
            rcmd.extend(["-e", f"{k}={v}"])
        rcmd.append(runtime_container)

        rproc = subprocess.run(rcmd, capture_output=True, text=True, timeout=60)
        if rproc.returncode != 0:
            result["boot_sec"] = round(time.time() - t_boot, 1)
            result["error"] = f"runtime start failed: {rproc.stderr[-400:]}"
            return result

        deadline = time.time() + boot_timeout
        combined = ""
        while time.time() < deadline:
            time.sleep(3)
            logs = subprocess.run(["docker", "logs", cname], capture_output=True, text=True)
            combined = (logs.stdout or "") + "\n" + (logs.stderr or "")
            for m in done_markers:
                if m in combined:
                    result["boot_ok"] = True
                    result["matched_done"] = m
                    result["boot_sec"] = round(time.time() - t_boot, 1)
                    return result

            insp = subprocess.run(
                ["docker", "inspect", "-f", "{{.State.Running}} {{.State.ExitCode}}", cname],
                capture_output=True, text=True,
            )
            state = (insp.stdout or "").strip()
            if state.startswith("false"):
                result["boot_sec"] = round(time.time() - t_boot, 1)
                result["error"] = f"container exited early ({state}): {combined[-800:]}"
                return result

        result["boot_sec"] = round(time.time() - t_boot, 1)
        if not done_markers:
            # If egg has no done marker and stayed running for boot_timeout, mark boot_ok
            result["boot_ok"] = True
            result["matched_done"] = "(container healthy; no done marker configured)"
        else:
            result["error"] = f"timed out waiting for {done_markers!r}; tail: {combined[-500:]}"
        return result
    except subprocess.TimeoutExpired:
        result["error"] = "timeout expired"
        return result
    finally:
        subprocess.run(["docker", "rm", "-f", cname, f"{cname}-install"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        shutil.rmtree(workdir, ignore_errors=True)
        result["duration_sec"] = round(time.time() - t0, 1)


def main():
    parser = argparse.ArgumentParser(description="Live-verify Pelican/Pterodactyl eggs in Docker")
    parser.add_argument("--egg", action="append", help="Verify one or more egg JSON paths")
    parser.add_argument("--category", help="Verify all eggs in a category (e.g. minecraft/java)")
    parser.add_argument("--priority", action="store_true", help="Verify the top 24 priority game eggs")
    parser.add_argument("--install-timeout", type=int, default=600, help="Seconds for install step (default 600)")
    parser.add_argument("--boot-timeout", type=int, default=120, help="Seconds for server boot ready log (default 120)")
    parser.add_argument("--memory", type=int, default=2048, help="SERVER_MEMORY in MB (default 2048)")
    parser.add_argument("--port", type=int, default=25565, help="SERVER_PORT (default 25565)")
    parser.add_argument("--output", default="verification-results.json", help="Output JSON report path")
    args = parser.parse_args()

    targets = []
    if args.egg:
        targets = args.egg
    else:
        with open("catalog.json", "r", encoding="utf-8") as cf:
            cat = json.load(cf)
        for entry in cat["eggs"]:
            if args.category and entry["category"] != args.category:
                continue
            if args.priority and os.path.basename(entry["path"]) not in PRIORITY_SLUGS:
                continue
            targets.append(entry["path"])

    if not targets:
        print("No matching eggs selected. Use --egg, --category, or --priority.", file=sys.stderr)
        sys.exit(1)

    results = []
    for idx, path in enumerate(targets, 1):
        print(f"[{idx}/{len(targets)}] Testing {path} ...", flush=True)
        res = verify_single_egg(path, args.install_timeout, args.boot_timeout, args.memory, args.port)
        status = "PASS" if (res["install_ok"] and res["boot_ok"]) else "FAIL"
        print(
            f"   -> {status} (install={res['install_sec']}s, boot={res['boot_sec']}s, total={res['duration_sec']}s) "
            f"{res.get('matched_done') or res.get('error') or ''}",
            flush=True,
        )
        results.append(res)

    report = {
        "verified_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "passed": sum(1 for r in results if r["install_ok"] and r["boot_ok"]),
        "failed": sum(1 for r in results if not (r["install_ok"] and r["boot_ok"])),
        "results": results,
    }
    with open(args.output, "w", encoding="utf-8") as out:
        json.dump(report, out, indent=2)
        out.write("\n")
    print(f"Done: {report['passed']} passed, {report['failed']} failed. Report written to {args.output}")


if __name__ == "__main__":
    main()
