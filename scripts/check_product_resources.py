"""单次已有模型推理资源检查，不训练、不重测正式检索/定位指标。"""
import argparse,time
import psutil,torch
from meddeep.config import ROOT,configure_runtime
from meddeep.workspace import Workspace
from meddeep.grounding_service import GroundingService
from meddeep.storage import atomic_json


def main():
    configure_runtime(); p=argparse.ArgumentParser(); p.add_argument('--device',choices=['cpu','cuda'],default='cpu'); args=p.parse_args()
    if args.device=='cuda': torch.cuda.reset_peak_memory_stats()
    tick=time.perf_counter(); workspace=Workspace(args.device)
    workspace.search('frozen','text_to_image','Head CT demonstrating left parotiditis.',k=3)
    region=GroundingService(args.device,workspace.base.encoder)
    row=region.records['00000398_003']; path=region.store.image_path(row); mtime=path.stat().st_mtime_ns if path.exists() else None
    first=region.inspect(row['image_id'],'Cardiomegaly'); second=region.inspect(row['image_id'],'Cardiomegaly')
    assert first is second and region.store.encoder is workspace.base.encoder
    assert mtime is None or mtime==path.stat().st_mtime_ns
    atomic_json(ROOT/'outputs/phase4'/f'resources_{args.device}.json',{'device':args.device,'query_count':1,'region_pair_count':1,
        'scope':'one global query + one NIH concept response, including model load; not a benchmark or re-evaluation',
        'seconds_including_load':time.perf_counter()-tick,'current_process_rss_mib':psutil.Process().memory_info().rss/2**20,
        'cuda_peak_allocated_mib':torch.cuda.max_memory_allocated()/2**20 if args.device=='cuda' else None,
        'cuda_peak_reserved_mib':torch.cuda.max_memory_reserved()/2**20 if args.device=='cuda' else None,
        'shared_frozen_encoder':True,'response_memory_reused':True,'existing_image_cache_not_rewritten':mtime is not None,
        'gpu':torch.cuda.get_device_name(0) if args.device=='cuda' else None})
    print(args.device,'resource/cache check passed')


if __name__=='__main__': main()
