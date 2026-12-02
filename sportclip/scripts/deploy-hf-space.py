from __future__ import annotations

import argparse
import os
import shutil
import tempfile
from pathlib import Path

from huggingface_hub import HfApi, create_repo, whoami


ROOT = Path(__file__).resolve().parents[1]
API = ROOT / "apps" / "api"
SPACE = ROOT / "space"


def stage(dest: Path) -> None:
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    shutil.copy2(SPACE / "Dockerfile", dest / "Dockerfile")
    shutil.copy2(SPACE / "README.md", dest / "README.md")
    shutil.copy2(SPACE / "start.sh", dest / "start.sh")
    shutil.copy2(SPACE / "mediamtx.yml", dest / "mediamtx.yml")
    shutil.copy2(API / "requirements.txt", dest / "requirements.txt")
    shutil.copytree(API / "app", dest / "app")
    assets = API / "assets"
    if assets.is_dir():
        shutil.copytree(assets, dest / "assets")
    else:
        (dest / "assets").mkdir()
        (dest / "assets" / ".gitkeep").write_text("", encoding="utf-8")


def load_dotenv(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if not path.is_file():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        out[key.strip()] = value.strip().strip('"').strip("'")
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", default="sportclip")
    parser.add_argument("--private", action="store_true")
    parser.add_argument("--stage-only", action="store_true")
    parser.add_argument("--out", default="")
    args = parser.parse_args()
    if args.stage_only:
        dest = Path(args.out) if args.out else ROOT / "space-dist"
        stage(dest)
        print(f"staged {dest}")
        return
    token = os.getenv("HF_TOKEN") or os.getenv("HUGGING_FACE_HUB_TOKEN")
    api = HfApi(token=token)
    me = whoami(token=token)
    user = me["name"]
    repo_id = f"{user}/{args.name}"
    print(f"Space {repo_id}")
    create_repo(
        repo_id,
        repo_type="space",
        space_sdk="docker",
        private=args.private,
        exist_ok=True,
        token=token,
    )
    staging = Path(tempfile.mkdtemp(prefix="sportclip-space-"))
    try:
        stage(staging)
        api.upload_folder(
            repo_id=repo_id,
            repo_type="space",
            folder_path=str(staging),
            commit_message="Deploy SportClip Docker Space",
        )
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    env = load_dotenv(ROOT / ".env")
    secrets = {
        "ADMIN_PASSWORD": os.getenv("ADMIN_PASSWORD") or env.get("ADMIN_PASSWORD") or "sportclip",
        "SETUP_TOKEN": os.getenv("SETUP_TOKEN") or env.get("SETUP_TOKEN") or "dev-setup-token",
        "TELEGRAM_BOT_TOKEN": os.getenv("TELEGRAM_BOT_TOKEN") or env.get("TELEGRAM_BOT_TOKEN") or "",
        "TELEGRAM_CHAT_ID": os.getenv("TELEGRAM_CHAT_ID") or env.get("TELEGRAM_CHAT_ID") or "",
        "VENUE_NAME": os.getenv("VENUE_NAME") or env.get("VENUE_NAME") or "Bamito Club",
    }
    for key, value in secrets.items():
        if not value:
            continue
        api.add_space_secret(repo_id, key, value)
        print(f"secret {key} set")
    host = f"{user}-{args.name}".replace("_", "-").lower()
    url = f"https://{host}.hf.space"
    print(f"URL {url}")
    print(f"Hub https://huggingface.co/spaces/{repo_id}")


if __name__ == "__main__":
    main()
