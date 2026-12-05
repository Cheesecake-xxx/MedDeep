"""仅按原始CSV中的880个ID获取公开区域子集，逐文件原子落盘与续跑。"""
import csv,json,time,io
from concurrent.futures import ThreadPoolExecutor,as_completed
from collections import defaultdict,Counter
import requests
import numpy as np
from PIL import Image
from meddeep.config import ROOT
from meddeep.storage import atomic_json,file_sha256,digest

CLASSES=['Atelectasis','Cardiomegaly','Consolidation','Edema','Effusion','Emphysema','Fibrosis','Hernia','Infiltration','Mass','Nodule','Pleural_Thickening','Pneumonia','Pneumothorax']


def get(url,**kwargs):
    for attempt in range(5):
        try:
            r=requests.get(url,timeout=90,**kwargs); r.raise_for_status(); return r
        except requests.RequestException:
            if attempt==4: raise
            time.sleep(min(2**attempt,8))


def main():
    root=ROOT/'data/phase3b'; meta=root/'metadata'; images=root/'images'; images.mkdir(parents=True,exist_ok=True)
    provenance=json.loads((meta/'provenance.json').read_text(encoding='utf-8')); revision=provenance['mirror_revision']
    original=defaultdict(list)
    with (meta/'BBox_List_2017.csv').open(newline='',encoding='utf-8-sig') as f:
        reader=csv.reader(f); next(reader)
        for r in reader:
            if not r: continue
            original[r[0].removesuffix('.png')].append({'label':{'Infiltrate':'Infiltration'}.get(r[1],r[1]),'bbox':list(map(float,r[2:6]))})
    assert len(original)==880 and sum(map(len,original.values()))==984
    groups=[list(sorted(original))[i:i+20] for i in range(0,len(original),20)]
    def fetch(ids):
        where=' OR '.join('"image_id"=\''+key+'\'' for key in ids)
        result=get('https://datasets-server.huggingface.co/filter',params={'dataset':'timm/nih-chest-xray-14','config':'default','split':'test','where':where,'length':100}).json()
        if result['partial'] or result['num_rows_total']!=len(ids): raise ValueError('镜像缺失或重复ID')
        rows=[x['row'] for x in result['rows']]
        if {r['image_id'] for r in rows}!=set(ids): raise ValueError('ID选择不一致')
        for r in rows:
            if '/--/'+revision+'/--/' not in r['image']['src']: raise ValueError('远端revision变化，禁止混用')
            expected=sorted(original[r['image_id']],key=lambda x:(x['label'],x['bbox']))
            actual=sorted([{'label':CLASSES[b['label']],'bbox':b['bbox']} for b in r['bboxes']],key=lambda x:(x['label'],x['bbox']))
            if len(expected)!=len(actual): raise ValueError('原CSV框数与镜像不符')
            for a,b in zip(expected,actual):
                if a['label']!=b['label'] or not np.allclose(a['bbox'],b['bbox'],atol=1e-4,rtol=0): raise ValueError('原标注坐标/类别不符')
            if r['patient_id']!=int(r['image_id'].split('_')[0]): raise ValueError('患者元数据和图像ID不符')
        return rows
    remote=[]
    with ThreadPoolExecutor(max_workers=6) as pool:
        jobs=[pool.submit(fetch,group) for group in groups]
        for i,job in enumerate(as_completed(jobs)):
            remote.extend(job.result())
            if (i+1)%5==0: print(f'核验区域元数据 {len(remote)}/880',flush=True)
    def save(row):
        identifier=row['image_id']; path=images/(identifier+'.jpg')
        if not path.exists():
            content=get(row['image']['src']).content
            with Image.open(io.BytesIO(content)) as image:
                image.load()
                if image.size!=(1024,1024): raise ValueError('镜像实际图像不是1024方图')
            tmp=path.with_suffix('.jpg.part'); tmp.write_bytes(content); tmp.replace(path)
        with Image.open(path) as image:
            image.load(); width,height=image.size
            if (width,height)!=(1024,1024): raise ValueError('本地图像尺寸错误')
        return {'image_id':identifier,'patient_id':str(row['patient_id']),'width':width,'height':height,
            'original_source_width':row['original_width'],'original_source_height':row['original_height'],
            'image_path':'images/'+path.name,'image_sha256':file_sha256(path),'bboxes':original[identifier],
            'source_split':'NIH official test','source_revision':revision,'source_row_index':None,
            'image_encoding':'HF mirror JPEG quality95; original NIH PNG is not downloaded'}
    records=[]
    with ThreadPoolExecutor(max_workers=8) as pool:
        jobs=[pool.submit(save,row) for row in remote]
        for i,job in enumerate(as_completed(jobs)):
            records.append(job.result())
            if (i+1)%100==0: print(f'真实区域图像 {i+1}/880',flush=True)
    records.sort(key=lambda r:r['image_id'])
    atomic_json(root/'records.json',records)
    summary={'images':len(records),'boxes':sum(len(r['bboxes']) for r in records),'patients':len({r['patient_id'] for r in records}),
        'classes':dict(Counter(b['label'] for r in records for b in r['bboxes'])),
        'all_original_format_csv_boxes_match_mirror_atol':1e-4,'source_split':'NIH official test',
        'revision':revision,'manifest_digest':digest(records),'downloaded_image_bytes':sum(p.stat().st_size for p in images.glob('*.jpg')),
        'official_bbox_csv_sha256':file_sha256(meta/'official_BBox_List_2017.csv') if (meta/'official_BBox_List_2017.csv').exists() else None,
        'mirror_bbox_csv_sha256':file_sha256(meta/'BBox_List_2017.csv')}
    atomic_json(ROOT/'outputs/phase3b/data_audit.json',summary); print(json.dumps(summary,ensure_ascii=False))


if __name__=='__main__': main()
