import argparse,json,time
from meddeep.config import ROOT,configure_runtime
from meddeep.grounding_features import GroundingStore
from meddeep.storage import atomic_json


def main():
    configure_runtime(); p=argparse.ArgumentParser(); p.add_argument('--device',default='cuda'); args=p.parse_args()
    records=json.loads((ROOT/'data/phase3b/splits.json').read_text(encoding='utf-8'))['records']
    start=time.perf_counter(); store=GroundingStore(args.device); store.get_images(records); t=store.texts()
    atomic_json(ROOT/'outputs/phase3b'/f'feature_cache_{args.device}.json',{'device':args.device,'images':len(records),'text_prompts':len(t['concepts']),
        'root':str(store.root),'model_signature':store.signature,'base_identity':store.base_identity,'disk_dtype':'float16 image cache; float32 training',
        'image_shape':[196,768],'pretrained_patch_shape':[196,512],'seconds':time.perf_counter()-start})


if __name__=='__main__': main()
