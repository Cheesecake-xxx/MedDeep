"""NIH官方公开元数据和许可保存；仅小文件。"""
import requests
from meddeep.config import ROOT
from meddeep.storage import atomic_json,file_sha256


def main():
    root=ROOT/'data/phase3b/metadata'; root.mkdir(parents=True,exist_ok=True)
    files={'BBox_List_2017.csv':'219760940956'}
    provenance={}
    for name,identifier in files.items():
        url='https://nihcc.app.box.com/index.php'
        r=requests.get(url,params={'rm':'box_download_shared_file','shared_name':'ChestXray-NIHCC','file_id':'f_'+identifier},timeout=90)
        official_status=r.status_code
        if official_status==403:
            mirror='36778e3b0e4f4b4fad31d1728d6190f3eda5b543'
            r=requests.get(f'https://huggingface.co/datasets/alkzar90/NIH-Chest-X-ray-dataset/resolve/{mirror}/data/BBox_List_2017.csv',timeout=90)
        r.raise_for_status()
        if r.headers.get('content-type','').startswith('text/html'): raise RuntimeError('公开下载返回HTML，停止并核查访问条件')
        (root/name).write_bytes(r.content)
        provenance[name]={'url':r.request.url,'sha256':file_sha256(root/name),'bytes':len(r.content),'official_legacy_download_status':official_status,
            'note':'public original-format CSV mirror; official Box folder lists same filename and 92416 bytes; not claimed byte-verified against inaccessible official endpoint'}
        print(name,len(r.content),r.headers.get('content-type'))
    api=requests.get('https://huggingface.co/api/datasets/timm/nih-chest-xray-14',timeout=60).json()
    revision=api['sha']; provenance['mirror_revision']=revision
    card=requests.get(f'https://huggingface.co/datasets/timm/nih-chest-xray-14/raw/{revision}/README.md',timeout=60)
    card.raise_for_status(); (root/'mirror_README.md').write_text(card.text,encoding='utf-8')
    atomic_json(root/'provenance.json',provenance)


if __name__=='__main__': main()
