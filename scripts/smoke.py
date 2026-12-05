import argparse
import json
from meddeep.config import configure_runtime, load_config
configure_runtime()
from meddeep.evaluation.metrics import paired_metrics
from meddeep.retrieval.service import RetrievalService
from meddeep.storage import atomic_json, digest


def main():
    parser = argparse.ArgumentParser(description="真实模型与索引端到端 smoke，不生成替代特征")
    parser.add_argument("--config", default="configs/smoke.yaml")
    args = parser.parse_args()
    cfg = load_config(args.config)
    service = RetrievalService(cfg)
    first = service.records[0]
    results = [service.search("text_to_image", text="Head CT demonstrating left parotiditis.", k=5),
               service.search("image_to_text", image_id=first["id"], k=5),
               service.search("image_to_image", image_id=first["id"], k=5)]
    for result in results:
        assert len(result["results"]) == min(5, len(service.records) - (result["mode"] == "image_to_image"))
        assert all(row["id"] in service.id_to_position for row in result["results"])
        assert all(-1.00001 <= row["score"] <= 1.00001 for row in result["results"])
    assert first["id"] not in [row["id"] for row in results[2]["results"]]
    report = {"protocol": f"paired retrieval on first N official {cfg['dataset']['split']} rows; engineering smoke only",
              "split": cfg["dataset"]["split"], "count": len(service.records),
              "manifest_digest": digest(service.records),
              "model_signature": service.signature, "trained": False,
              "text_to_image": paired_metrics(service.text_features, service.image_features),
              "image_to_text": paired_metrics(service.image_features, service.text_features),
              "limitations": ["not an independent test", "paired metrics are not clinical relevance",
                              "PMC pretraining overlap cannot be excluded"],
              "cases": results}
    atomic_json(cfg["paths"]["outputs"] / "smoke_results.json", report)
    print(json.dumps({key: value for key, value in report.items() if key != "cases"}, indent=2))
    for result in results:
        print(result["mode"], "top1=", result["results"][0]["id"],
              "score=", round(result["results"][0]["score"], 4), "seconds=", round(result["seconds"], 3))


if __name__ == "__main__":
    main()
