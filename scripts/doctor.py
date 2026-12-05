import json
import os
import platform
import shutil
import subprocess
import sys
from importlib.metadata import version, PackageNotFoundError
import psutil
import torch
from meddeep.config import ROOT
from meddeep.storage import atomic_json


def main():
    packages = {}
    for name in ["torch", "torchvision", "open_clip_torch", "transformers", "datasets", "streamlit", "numpy"]:
        try:
            packages[name] = version(name)
        except PackageNotFoundError:
            packages[name] = None
    gpu = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"],
                         capture_output=True, text=True).stdout.strip() if shutil.which("nvidia-smi") else "not found"
    info = {"platform": platform.platform(), "python": sys.version, "executable": sys.executable,
            "cpu": platform.processor(), "logical_cpus": os.cpu_count(),
            "ram_gib": round(psutil.virtual_memory().total / 2**30, 2),
            "disk_free_gib": round(shutil.disk_usage(ROOT).free / 2**30, 2),
            "gpu_driver": gpu, "torch_cuda_build": torch.version.cuda,
            "cuda_available": torch.cuda.is_available(), "packages": packages}
    atomic_json(ROOT / "outputs" / "environment.json", info)
    print(json.dumps(info, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
