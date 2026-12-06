"""审计通过后只写独立产品缓存；保留历史签名与迁移证据。"""
import json
from pathlib import Path
import numpy as np
from meddeep.config import ROOT,configure_runtime,load_config
configure_runtime()
from meddeep.storage import read_manifest,digest,file_sha256,atomic_json,atomic_npz
from meddeep.features import validate_features
from meddeep.models.biomedclip import model_signature


def build():
 cfg=load_config('configs/phase2.yaml'); audit_path=ROOT/'outputs/product_library/cpu_cache_audit.json'
 source=cfg['paths']['features']/'train/features.npz';manifest=cfg['paths']['data']/'train/manifest.jsonl';records=read_manifest(manifest)
 target_signature=model_signature(cfg,verify=True)
 with np.load(source,allow_pickle=False) as original: original_signature=str(original['model_signature'])
 if original_signature==target_signature:
  audit={'historical_signature':original_signature,'cache_sha256':file_sha256(source),'method':'verified-identical-runtime-signature'}
 else:
  if not audit_path.exists(): raise FileNotFoundError('请先在当前环境执行 CPU 缓存审计')
  audit=json.loads(audit_path.read_text(encoding='utf-8'))
  if audit['cache_sha256']!=file_sha256(source) or audit['manifest_sha256']!=file_sha256(manifest):raise ValueError('审计后源缓存发生变化')
  if target_signature!=audit['current_signature'] or audit['model_provenance_sha256']!=file_sha256(cfg['paths']['model']/'provenance.json'):raise ValueError('当前运行环境或模型身份不再匹配审计')
  if any(audit['comparison'][k]['cosine_min']<.99999 or audit['comparison'][k]['max_abs_diff']>1e-4 for k in ['image','text']):raise ValueError('数值一致性未通过')
 with np.load(source,allow_pickle=False) as b:
  ids=b['ids'];image=b['image'];text=b['text']
  if ids.tolist()!=[r['id'] for r in records] or str(b['manifest_digest'])!=digest(records) or str(b['model_signature'])!=audit['historical_signature']:raise ValueError('原始ID、签名或manifest不匹配')
  validate_features(image,len(records));validate_features(text,len(records))
  dest=ROOT/'indexes/product_library'/target_signature/'train';dest.mkdir(parents=True,exist_ok=True)
  if (dest/'features.npz').exists():raise FileExistsError('产品缓存已存在；不覆盖')
  atomic_npz(dest/'features.npz',ids=ids,image=image,text=text,manifest_digest=np.array(digest(records)),model_signature=np.array(target_signature))
 subset=np.random.default_rng(42).choice(len(records),1000,replace=False);subset.sort()
 atomic_json(dest/'migration_provenance.json',{'source_cache_sha256':audit['cache_sha256'],'original_signature':audit['historical_signature'],'target_signature':target_signature,'audit_path':'outputs/product_library/cpu_cache_audit.json','sample_count':32,'method':audit.get('method','audited migration'),'subset_seed':42,'standard_ids':[records[i]['id'] for i in subset],'source_split':'train'})
 print('Created independent product cache:',dest)

if __name__=='__main__':build()
