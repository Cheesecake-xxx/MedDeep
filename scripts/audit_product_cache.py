"""只读审计历史train特征与当前CPU编码结果；不修改或迁移历史缓存。"""
import json,platform,time
from pathlib import Path
from importlib.metadata import version
import numpy as np
from PIL import Image
from meddeep.config import ROOT,configure_runtime,load_config
configure_runtime()
from meddeep.storage import read_manifest,digest,file_sha256
from meddeep.features import validate_features
from meddeep.models.biomedclip import BiomedCLIPEncoder,model_signature


def main():
 c=load_config('configs/phase2.yaml');c['model']['device']='cpu'; records=read_manifest(c['paths']['data']/'train/manifest.jsonl')
 cache=c['paths']['features']/'train/features.npz';start=time.perf_counter()
 with np.load(cache,allow_pickle=False) as b:
  ids=b['ids'].tolist();images=b['image'].copy();texts=b['text'].copy();sig=str(b['model_signature']);manifest=str(b['manifest_digest'])
 assert ids==[r['id'] for r in records] and manifest==digest(records) and len(ids)==len(set(ids))==5000
 validate_features(images,5000);validate_features(texts,5000)
 assert all(r['split']=='train' and r['dataset_revision']==c['dataset']['revision'] and r['source_commit']==c['dataset']['source_commit'] for r in records)
 rng=np.random.default_rng(20261206); positions=sorted(rng.choice(len(records),size=32,replace=False).tolist())
 for i in positions: assert file_sha256(c['paths']['data']/records[i]['image_path'])==records[i]['image_sha256']
 encoder=BiomedCLIPEncoder(c);imgs=[]
 for i in positions:
  with Image.open(c['paths']['data']/records[i]['image_path']) as im:imgs.append(im.convert('RGB'))
 im=encoder.encode_images(imgs);tx=encoder.encode_text([records[i]['caption'] for i in positions]);stats={}
 for name,a,b in [('image',im,images[positions]),('text',tx,texts[positions])]:
  stats[name]={'cosine_min':float(np.min(np.sum(a*b,axis=1))),'cosine_mean':float(np.mean(np.sum(a*b,axis=1))),'max_abs_diff':float(np.max(np.abs(a-b)))}
 result={'count':len(ids),'order_matches':True,'manifest_digest':manifest,'cache_sha256':file_sha256(cache),'manifest_sha256':file_sha256(c['paths']['data']/'train/manifest.jsonl'),
 'historical_signature':sig,'current_signature':model_signature(c,False),'signature_match':sig==model_signature(c,False),'model_revision':c['model']['revision'],'tokenizer_revision':c['model']['tokenizer_revision'],'dataset_revision':c['dataset']['revision'],
 'source_commit':c['dataset']['source_commit'],'model_provenance_sha256':file_sha256(c['paths']['model']/'provenance.json'),'open_clip_config_sha256':file_sha256(c['paths']['model']/'open_clip_config.json'),
 'dtype_image':str(images.dtype),'dtype_text':str(texts.dtype),'shape_image':list(images.shape),'shape_text':list(texts.shape),'normalization':'L2, atol=1e-4','python':platform.python_version(),
 'dependencies':{n:version(n) for n in ['torch','torchvision','open_clip_torch','transformers','Pillow']},'sample_seed':20261206,'sample_ids':[ids[i] for i in positions],'sample_image_sha256_verified':True,'comparison':stats,'seconds':time.perf_counter()-start}
 out=ROOT/'outputs/product_library';out.mkdir(parents=True,exist_ok=True);(out/'cpu_cache_audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__':main()
