"""从既有真实产物整理公开的紧凑证据；不训练、不重算指标。"""
import json,shutil
from pathlib import Path
from importlib.metadata import distribution,version
from packaging.requirements import Requirement
from meddeep.config import ROOT
from meddeep.storage import atomic_json,file_sha256


def read(path): return json.loads((ROOT/path).read_text(encoding='utf-8'))


def lock_environment(requirements:Path,target:Path):
    pending=[]
    for line in requirements.read_text().splitlines():
        if line.strip() and not line.startswith('#'): pending.append(Requirement(line).name)
    found={}
    while pending:
        name=pending.pop(); key=name.lower().replace('_','-')
        if key in found: continue
        item=distribution(name); found[key]=name+'=='+item.version
        for spec in item.requires or []:
            requirement=Requirement(spec)
            if requirement.marker is None or requirement.marker.evaluate({'extra':''}): pending.append(requirement.name)
    target.write_text('# Actual installed dependency closure; see docs/setup.md for wheel indexes.\n'+'\n'.join(found[k] for k in sorted(found))+'\n',encoding='utf-8')


def main():
    target=ROOT/'docs/evidence'; target.mkdir(parents=True,exist_ok=True)
    assets=ROOT/'docs/assets'; assets.mkdir(exist_ok=True)
    phase2=[]
    for model in ['frozen','infonce','hard']:
        r=read(f'outputs/phase2/{model}_test.json')
        for direction,m in r['metrics'].items(): phase2.append({'model':model,'direction':direction,'candidates':r['count'],**{k:m[k] for k in ['recall@1','recall@5','recall@10','mrr']}})
    local=read('outputs/phase3a/validation_results.json'); region=read('outputs/phase3b/evaluation.json')
    summary={'phase2_test':phase2,'phase3a_validation':{d:{name:entry['metrics'] for name,entry in methods.items() if name in ['global','local_full',local['best_nontrivial_fusion']]} for d,methods in local['methods'].items()},
        'phase3a_test_evaluated':False,'phase3b_test':{name:entry['overall'] for name,entry in region['results']['test']['methods'].items()},
        'phase3b_per_concept':region['results']['test']['methods']['phase3b_supervised']['per_concept'],
        'phase3b_center_pointing':region['results']['test']['center_pointing'],'phase3b_splits':read('outputs/phase3b/split_audit.json')['summary'],
        'phase3b_checkpoint_sha256':region['checkpoint_sha256'],'note':'Copied from actual historical reports; no new experiment or evaluation in Phase4.'}
    atomic_json(target/'experiment_summary.json',summary)
    for name,path in [('phase2_infonce_history','outputs/phase2/infonce/history.json'),('phase2_hard_history','outputs/phase2/hard/history.json'),('phase3b_history','outputs/phase3b/alignment/history.json')]:
        atomic_json(target/(name+'.json'),read(path))
    files=[*list((ROOT/'checkpoints/phase2').glob('*/*.pt')),*list((ROOT/'checkpoints/phase3b').glob('*/*.pt'))]
    atomic_json(target/'weights_manifest.json',{'files':{p.relative_to(ROOT).as_posix():{'sha256':file_sha256(p),'bytes':p.stat().st_size} for p in files},
        'base_model':{'repo':'microsoft/BiomedCLIP-PubMedBERT_256-vit_base_patch16_224','revision':'9f341de24bfb00180f1b847274256e9b65a3a32e'},'binary_weights_in_public_repo':False})
    for name in ['training_curve.png','cases/improved_0_00000398_003_Cardiomegaly.png','cases/failed_0_00000147_001_Atelectasis.png']:
        source=ROOT/'outputs/phase3b'/name; shutil.copy2(source,assets/source.name)
    atomic_json(target/'source_hashes.json',{str(p.relative_to(ROOT).as_posix()):file_sha256(p) for p in [ROOT/'outputs/phase2/frozen_test.json',ROOT/'outputs/phase2/infonce_test.json',ROOT/'outputs/phase2/hard_test.json',ROOT/'outputs/phase3a/validation_results.json',ROOT/'outputs/phase3b/evaluation.json',ROOT/'data/phase3b/metadata/official_BBox_List_2017.csv',ROOT/'data/phase3b/metadata/official_FAQ_CHESTXRAY.pdf']})
    print('公开证据已从历史产物整理，未重算指标。')


if __name__=='__main__': main()
