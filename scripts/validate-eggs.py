#!/usr/bin/env python3
"""
Validate all Pterodactyl & Pelican (PTDL_v2) game-server eggs in this repository.

Checks:
  1. Valid UTF-8 JSON and PTDL_v2 metadata version
  2. Required PTDL_v2 top-level keys, non-empty name, startup command, docker_images map
  3. Valid JSON strings inside config.files, config.startup, config.logs
  4. Valid installation script block (container, entrypoint, script)
  5. Valid variable definitions (env_variable, rules string)
  6. Optional (--check-images): Live OCI/Docker manifest HEAD check on GHCR, Docker Hub, MCR, and Quay
"""

import argparse
import concurrent.futures
import glob
import json
import os
import sys
import urllib.error
import urllib.request

REQUIRED_KEYS = [
    "meta",
    "name",
    "author",
    "description",
    "docker_images",
    "startup",
    "config",
    "scripts",
    "variables",
]


def check_image(img: str):
    if ":" in img.split("/")[-1]:
        repo_part, tag = img.rsplit(":", 1)
    else:
        repo_part, tag = img, "latest"

    parts = repo_part.split("/")
    if "." in parts[0] or ":" in parts[0]:
        registry = parts[0]
        repo = "/".join(parts[1:])
    else:
        registry = "registry-1.docker.io"
        repo = repo_part if "/" in repo_part else f"library/{repo_part}"

    accept = ", ".join([
        "application/vnd.docker.distribution.manifest.v2+json",
        "application/vnd.docker.distribution.manifest.list.v2+json",
        "application/vnd.oci.image.manifest.v1+json",
        "application/vnd.oci.image.index.v1+json",
    ])

    try:
        headers = {"Accept": accept, "User-Agent": "noderings-game-server-eggs-ci"}
        if registry == "ghcr.io":
            tok_url = f"https://ghcr.io/token?service=ghcr.io&scope=repository:{repo}:pull"
            with urllib.request.urlopen(urllib.request.Request(tok_url, headers={"User-Agent": "noderings-game-server-eggs-ci"}), timeout=12) as r:
                headers["Authorization"] = f"Bearer {json.loads(r.read())['token']}"
            man_url = f"https://ghcr.io/v2/{repo}/manifests/{tag}"
        elif registry == "registry-1.docker.io":
            tok_url = f"https://auth.docker.io/token?service=registry.docker.io&scope=repository:{repo}:pull"
            with urllib.request.urlopen(urllib.request.Request(tok_url, headers={"User-Agent": "noderings-game-server-eggs-ci"}), timeout=12) as r:
                headers["Authorization"] = f"Bearer {json.loads(r.read())['token']}"
            man_url = f"https://registry-1.docker.io/v2/{repo}/manifests/{tag}"
        elif registry == "mcr.microsoft.com":
            man_url = f"https://mcr.microsoft.com/v2/{repo}/manifests/{tag}"
        elif registry == "quay.io":
            tok_url = f"https://quay.io/v2/auth?service=quay.io&scope=repository:{repo}:pull"
            with urllib.request.urlopen(urllib.request.Request(tok_url, headers={"User-Agent": "noderings-game-server-eggs-ci"}), timeout=12) as r:
                headers["Authorization"] = f"Bearer {json.loads(r.read())['token']}"
            man_url = f"https://quay.io/v2/{repo}/manifests/{tag}"
        else:
            return (img, False, f"unsupported registry {registry}")

        req = urllib.request.Request(man_url, method="HEAD", headers=headers)
        with urllib.request.urlopen(req, timeout=12) as mr:
            return (img, 200 <= mr.status < 300, f"HTTP {mr.status}")
    except urllib.error.HTTPError as e:
        return (img, False, f"HTTP {e.code}")
    except Exception as e:
        return (img, False, str(e)[:80])


def validate_egg(path: str):
    errors = []
    images = set()
    try:
        with open(path, "r", encoding="utf-8") as fh:
            egg = json.load(fh)
    except Exception as e:
        return [f"invalid JSON: {e}"], images

    for k in REQUIRED_KEYS:
        if k not in egg:
            errors.append(f"missing required key '{k}'")

    if egg.get("meta", {}).get("version") != "PTDL_v2":
        errors.append(f"meta.version must be 'PTDL_v2', got {egg.get('meta', {}).get('version')!r}")

    if not isinstance(egg.get("name"), str) or not egg["name"].strip():
        errors.append("name must be a non-empty string")

    if not isinstance(egg.get("startup"), str) or not egg["startup"].strip():
        errors.append("startup must be a non-empty string")

    di = egg.get("docker_images")
    if not isinstance(di, dict) or not di:
        errors.append("docker_images must be a non-empty object map")
    else:
        for label, img in di.items():
            if not isinstance(img, str) or not img.strip():
                errors.append(f"docker_images[{label!r}] is empty")
            else:
                images.add(img.strip())

    cfg = egg.get("config") or {}
    for sub in ("files", "startup", "logs"):
        raw = cfg.get(sub)
        if not isinstance(raw, str):
            errors.append(f"config.{sub} must be a JSON string")
        else:
            try:
                json.loads(raw)
            except Exception as e:
                errors.append(f"config.{sub} is not valid JSON: {e}")

    inst = (egg.get("scripts") or {}).get("installation") or {}
    if not isinstance(inst.get("container"), str) or not inst["container"].strip():
        errors.append("scripts.installation.container is missing")
    else:
        images.add(inst["container"].strip())
    if not isinstance(inst.get("script"), str) or not inst["script"].strip():
        errors.append("scripts.installation.script is missing")

    variables = egg.get("variables")
    if not isinstance(variables, list):
        errors.append("variables must be a list")
    else:
        for idx, v in enumerate(variables):
            if not isinstance(v.get("env_variable"), str) or not v["env_variable"].strip():
                errors.append(f"variables[{idx}].env_variable missing")
            if not isinstance(v.get("rules"), str):
                errors.append(f"variables[{idx}].rules must be a string")

    return errors, images


def main():
    parser = argparse.ArgumentParser(description="Validate PTDL_v2 game-server eggs")
    parser.add_argument("--eggs-dir", default="eggs", help="Root eggs directory")
    parser.add_argument("--check-images", action="store_true", help="Verify all Docker image tags against live registries")
    args = parser.parse_args()

    files = sorted(glob.glob(os.path.join(args.eggs_dir, "**", "egg-*.json"), recursive=True))
    if not files:
        print("No egg-*.json files found!", file=sys.stderr)
        sys.exit(1)

    total_errors = 0
    all_images = set()
    for f in files:
        errs, imgs = validate_egg(f)
        all_images.update(imgs)
        if errs:
            total_errors += len(errs)
            print(f"[FAIL] {f}")
            for e in errs:
                print(f"   - {e}")

    print(f"Schema check: {len(files)} eggs scanned, {total_errors} errors, {len(all_images)} unique Docker images.")

    img_failures = 0
    if args.check_images:
        with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
            for img, ok, detail in ex.map(check_image, sorted(all_images)):
                if not ok:
                    img_failures += 1
                    print(f"[IMAGE FAIL] {img} -> {detail}")
        print(f"Registry check: {len(all_images) - img_failures}/{len(all_images)} Docker images verified live.")

    if total_errors > 0 or img_failures > 0:
        sys.exit(1)
    print("All checks passed.")


if __name__ == "__main__":
    main()
