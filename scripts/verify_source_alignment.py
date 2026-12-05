"""验证原始逐图源与 Phase 1 HF streaming 图像/图注的一致性。"""
from io import BytesIO
import numpy as np
from PIL import Image
from meddeep.config import load_config
from meddeep.data.benchmark import source_metadata,fetch
from meddeep.storage import read_manifest,atomic_json

if __name__=="__main__":
    cfg=load_config("configs/phase2.yaml")
    old_cfg=load_config()
    old=read_manifest(old_cfg["paths"]["data"] / "train/manifest.jsonl")[:8]
    source={r["id"]:r for r in source_metadata(cfg)["train"]}
    report=[]
    for row in old:
        reference=source[row["id"]]
        raw=fetch(reference["source_image_url"])
        with Image.open(BytesIO(raw)) as a, Image.open(old_cfg["paths"]["data"] / row["image_path"]) as b:
            first,second=np.asarray(a.convert("RGB")),np.asarray(b.convert("RGB"))
            equal=np.array_equal(first,second)
            shapes=[list(first.shape),list(second.shape)]
            error=float(np.abs(first.astype(float)-second.astype(float)).mean()) if first.shape==second.shape else None
        item={"id":row["id"],"pixels_equal":equal,"caption_equal":row["caption"]==reference["caption"],
              "cui_equal":row["concepts"]==reference["concepts"],"shapes":shapes,"mean_absolute_pixel_difference":error}
        if not equal:
            target=cfg["paths"]["outputs"] / "source_alignment" / f"{row['id']}.jpg"
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(raw)
        print(item,flush=True)
        report.append(item)
    atomic_json(cfg["paths"]["outputs"] / "source_alignment.json",report)
    print(f"Compared {len(report)} real pairs; actual differences recorded in source_alignment.json")
