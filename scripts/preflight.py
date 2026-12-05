"""启动前只读检查，不下载、不训练、不覆盖历史环境报告。"""
import argparse,json,sys
from importlib.metadata import version
from meddeep.config import ROOT


def check(device:str) -> dict:
    import torch,streamlit
    if device=='cuda' and not torch.cuda.is_available(): raise RuntimeError('CUDA requested but unavailable; use CPU or the verified CUDA environment')
    resources={'baseline_weights':ROOT/'checkpoints/biomedclip/open_clip_pytorch_model.bin',
        'demo_data':ROOT/'data/rocov2/train/manifest.jsonl','demo_index':ROOT/'indexes/base/train/features.npz',
        'region_weights':ROOT/'checkpoints/phase3b/alignment/best.pt','region_data':ROOT/'data/phase3b/splits.json'}
    return {'device':device,'python':sys.version.split()[0],'torch':torch.__version__,'streamlit':version('streamlit'),
        'cuda_available':torch.cuda.is_available(),'gpu':torch.cuda.get_device_name(0) if device=='cuda' else None,
        'resources':{key:path.exists() for key,path in resources.items()},
        'note':'Missing optional resources are explained in the UI; homepage remains available. No training is launched.'}


def main():
    p=argparse.ArgumentParser(); p.add_argument('--device',choices=['cpu','cuda'],default='cpu'); args=p.parse_args()
    try: print(json.dumps(check(args.device),ensure_ascii=False,indent=2))
    except Exception as error: print(str(error),file=sys.stderr); sys.exit(1)


if __name__=='__main__': main()
