"""汇总所有真实实验，保留退化方向和失败案例，绝不补造缺失结果。"""
import json
from meddeep.config import ROOT
from meddeep.storage import atomic_json

if __name__=="__main__":
    directory=ROOT / "outputs/phase2"
    comparison=[]
    for split in ["validation","test"]:
        for variant in ["frozen","infonce","hard"]:
            name="baseline_validation" if split=="validation" and variant=="frozen" else f"{variant}_{split}"
            path=directory / f"{name}.json"
            if not path.exists():
                raise FileNotFoundError(f"真实评价尚未完成：{path}")
            report=json.loads(path.read_text(encoding="utf-8"))
            for direction,metrics in report["metrics"].items():
                comparison.append({"variant":variant,"split":split,"direction":direction,
                    "count":report["count"],**{k:metrics[k] for k in ["recall@1","recall@5","recall@10","mrr","median_rank"]}})
    conclusions=[]
    for direction in ["text_to_image","image_to_text"]:
        base=next(r for r in comparison if r["split"]=="test" and r["variant"]=="frozen" and r["direction"]==direction)
        for variant in ["infonce","hard"]:
            candidate=next(r for r in comparison if r["split"]=="test" and r["variant"]==variant and r["direction"]==direction)
            conclusions.append({"variant":variant,"direction":direction,
                "delta_recall@1":candidate["recall@1"]-base["recall@1"],
                "delta_mrr":candidate["mrr"]-base["mrr"],
                "exceeds_frozen_on_both":candidate["recall@1"]>base["recall@1"] and candidate["mrr"]>base["mrr"]})
    atomic_json(directory / "comparison.json",{"results":comparison,"conclusions":conclusions})
    lines=["| Split | Model | Direction | N | R@1 | R@5 | R@10 | MRR | Median Rank |",
           "|---|---|---|---:|---:|---:|---:|---:|---:|"]
    for row in comparison:
        lines.append(f"| {row['split']} | {row['variant']} | {row['direction']} | {row['count']} | "
                     f"{row['recall@1']:.6f} | {row['recall@5']:.6f} | {row['recall@10']:.6f} | {row['mrr']:.6f} | {row['median_rank']:.1f} |")
    (directory / "comparison.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    print("\n".join(lines))
