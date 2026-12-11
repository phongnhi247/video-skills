"""Copy the newest cutcli test draft into CapCut's draft folder under a clear name."""
import json, os, shutil, sys, time
from pathlib import Path

here = Path(__file__).parent
src = max((here / "test-drafts").iterdir(), key=lambda p: p.stat().st_mtime)
content = json.loads((src / "draft_content.json").read_text(encoding="utf-8"))
meta = json.loads((src / "draft_meta_info.json").read_text(encoding="utf-8"))
print("app:", content.get("platform", {}).get("app_source"), content.get("platform", {}).get("app_version"))
print("media:", [v["path"] for v in content["materials"]["videos"]] + [a["path"] for a in content["materials"]["audios"]])
print("meta keys:", {k: v for k, v in meta.items() if k.startswith("draft") and isinstance(v, (str, int))})

if "--install" in sys.argv:
    root = Path(os.environ["LOCALAPPDATA"]) / "CapCut" / "User Data" / "Projects" / "com.lveditor.draft"
    name = "cutcli-thu-nghiem"
    dst = root / name
    if dst.exists():
        sys.exit(f"{dst} already exists; not overwriting")
    shutil.copytree(src, dst)
    meta["draft_name"] = name
    meta["draft_fold_path"] = str(dst).replace("\\", "/")
    meta["draft_root_path"] = str(root).replace("\\", "/")
    now = int(time.time() * 1_000_000)
    meta["tm_draft_modified"] = now
    (dst / "draft_meta_info.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    print("installed to", dst)
