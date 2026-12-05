"""仅核查公开访问；不下载整库。"""
import json,re
import requests
from meddeep.config import ROOT


def main():
    root=ROOT/'data/phase3b/metadata'; root.mkdir(parents=True,exist_ok=True)
    s=requests.get('https://nihcc.app.box.com/v/ChestXray-NIHCC',timeout=40).text
    (root/'official_box_page.html').write_text(s,encoding='utf-8')
    for name in ['BBox_List_2017.csv','FAQ_CHESTXRAY.pdf','README_CHESTXRAY.pdf']:
        i=s.index(name); print(s[i:i+1800])
    params={'dataset':'timm/nih-chest-xray-14','config':'default','split':'test',
            'where':'"image_id"=\'00000032_037\'','length':1}
    r=requests.get('https://datasets-server.huggingface.co/filter',params=params,timeout=60)
    print('filter',r.status_code,r.text[-2500:])
    (root/'filter_probe.json').write_text(r.text,encoding='utf-8')


if __name__=='__main__': main()
