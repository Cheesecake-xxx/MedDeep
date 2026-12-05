"""只汇总已产生的真实数据/训练/测试/UI产物，不重新评价Test。"""
import json
import xml.etree.ElementTree as ET
from meddeep.config import ROOT
from meddeep.storage import atomic_json,file_sha256


def main():
    root=ROOT/'outputs/phase3b'; read=lambda p:json.loads(p.read_text(encoding='utf-8'))
    tests={}
    for name in ['unit','integration','gpu']:
        cases=ET.parse(root/f'{name}.xml').findall('.//testcase')
        counts={k:sum(c.find(k) is not None for c in cases) for k in ['skipped','failure','error']}
        assert not counts['failure'] and not counts['error']
        tests[name]={'passed':len(cases)-sum(counts.values()),**counts}
    audit=read(root/'data_audit.json'); metadata=ROOT/'data/phase3b/metadata'
    audit['official_and_mirror_csv_byte_identical']=file_sha256(metadata/'official_BBox_List_2017.csv')==file_sha256(metadata/'BBox_List_2017.csv')
    assert audit['official_and_mirror_csv_byte_identical']
    audit['official_FAQ_sha256']=file_sha256(metadata/'official_FAQ_CHESTXRAY.pdf')
    audit['terms_verified']='Official FAQ Q04: use permitted with NIH source link, acknowledgment and CVPR2017 citation'
    audit['official_public_file_urls']={'bbox':'https://nihcc.app.box.com/v/ChestXray-NIHCC/file/219760940956','faq':'https://nihcc.app.box.com/v/ChestXray-NIHCC/file/249502714403'}
    atomic_json(root/'data_audit.json',audit)
    runtime=read(root/'runtime_cuda.json'); assert runtime['protected_hashes_unchanged']
    browser=read(root/'browser_check.json'); assert not browser['page_errors']
    run=read(root/'alignment/run.json'); evaluation=read(root/'evaluation.json')
    assert runtime['model_sha']==evaluation['checkpoint_sha256']
    atomic_json(root/'delivery_report.json',{'data':audit,'splits':read(root/'split_audit.json'),'training':run,'tests':tests,
        'test_metrics':{k:v['overall'] for k,v in evaluation['results']['test']['methods'].items()},
        'test_center_pointing':evaluation['results']['test']['center_pointing'],'runtime':runtime,'browser':browser,
        'limitations':['custom NIH localization split, not official classification protocol','eight fixed category prompts, not open vocabulary',
            'no predicted bounding boxes or bbox IoU','small single-source patient test; coarse box annotations and 14x14 resolution',
            'weak nodule/atelectasis/pneumothorax; clinical efficacy not established'],
        'history_preserved':True,'phase2_phase3a_retuned':False})
    print(json.dumps({'tests':tests,'epochs':run['epochs'],'best_epoch':run['best_epoch'],'protected_unchanged':True},ensure_ascii=False))


if __name__=='__main__': main()
