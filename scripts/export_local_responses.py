"""导出真实 Validation 对的原图、固定颜色响应、矩阵与 Token 分析。"""
import json
from meddeep.config import configure_runtime,load_config,ROOT
configure_runtime()
import numpy as np
from PIL import Image
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from meddeep.storage import read_manifest,atomic_json
from meddeep.models.local_features import LocalFeatureStore
from meddeep.visualization.responses import overlay,resize_crop_geometry


def main():
    cfg=load_config('configs/phase2.yaml'); cfg['dataset']['split']='validation'
    rows=read_manifest(cfg['paths']['data']/'validation/manifest.jsonl')
    report=json.loads((ROOT/'outputs/phase3a/validation_results.json').read_text())
    method=report['best_nontrivial_fusion']; entry=report['methods']['text_to_image']
    before=np.asarray(entry['global']['ranks']); after=np.asarray(entry[method]['ranks'])
    chosen=[]
    for category,indices in [('improved',np.flatnonzero(after<before)),('worse',np.flatnonzero(after>before)),('failure',np.flatnonzero(after>1))]:
        if len(indices): chosen.append((category,int(indices[0])))
    store=LocalFeatureStore(cfg); details=[]
    for category,index in chosen:
        row=rows[index]; f=store.get_many([row])[0]
        matrix=f['text']@f['patch'].T
        target=ROOT/'outputs/phase3a/responses'/f"{category}_{row['id']}"; target.mkdir(parents=True,exist_ok=True)
        with Image.open(cfg['paths']['data']/row['image_path']) as image:
            original=image.convert('RGB'); original.save(target/'original.png')
            combined,heat=overlay(original,matrix.mean(0).reshape(14,14))
            Image.fromarray(combined).save(target/'overall_response.png')
            token_stats=[]
            # 每个 Token 都真实导出，文件名采用索引以避免子词字符路径问题。
            for i,token in enumerate(f['tokens']):
                blended,_=overlay(original,matrix[i].reshape(14,14))
                Image.fromarray(blended).save(target/f'token_{i:03}.png')
                token_stats.append({'index':i,'token':str(token),'offset':f['offsets'][i].tolist(),
                    'max_cosine':float(matrix[i].max()),'mean_cosine':float(matrix[i].mean()),
                    'patch_std':float(matrix[i].std()),'argmax_patch':int(matrix[i].argmax())})
            geometry=resize_crop_geometry(original.width,original.height)
        figure,axis=plt.subplots(figsize=(12,max(3,len(matrix)*.2)))
        picture=axis.imshow(matrix,aspect='auto',cmap='coolwarm',vmin=-1,vmax=1)
        axis.set_yticks(range(len(matrix)),f['tokens']); axis.set_xlabel('Row-major patch index (14 x 14)')
        axis.set_title('Unvalidated local cosine response; not lesion localization')
        figure.colorbar(picture,ax=axis); figure.tight_layout(); figure.savefig(target/'token_patch_matrix.png',dpi=140); plt.close(figure)
        item={'id':row['id'],'category':category,'caption':row['caption'],'global_rank':int(before[index]),
            'reranked_rank':int(after[index]),'selected_on':'first query in fixed Validation order per category',
            'geometry':geometry,'tokens':token_stats,'not_grounding':True}
        atomic_json(target/'analysis.json',item); details.append(item)
    atomic_json(ROOT/'outputs/phase3a/token_response_analysis.json',details)
    print('Exported actual response cases:',[(x['id'],x['category']) for x in details])

if __name__=='__main__':main()
