"""从当前工作区整理GitHub源码副本，不复制数据/权重，不处理认证或上传。"""
import argparse,json,re,shutil,subprocess
from pathlib import Path
from meddeep.config import ROOT
from meddeep.storage import atomic_json,file_sha256
from scripts.package_release import SOURCE_DIRS,TEXT_SUFFIXES,allowed,scan_text,rewrite_links,audit_links

PINK_MEDIA={'01_home.png','02_search_inputs.png','03_grounding.png','06_models.png','07_system.png','08_laptop_home.png','09_english_home.png','10_home_help.png','11_english_help.png','12_rose_hero.png','13_rose_dashboard_preview.png','14_medical_glow_cutout.png','15_integrated_canvas.png','16_final_home.png'}


def publishable(path:Path) -> bool:
    if path.parts[:3]==('docs','assets','pink'):
        return path.name in PINK_MEDIA
    return allowed(path)


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--repository-url',required=True)
    args=parser.parse_args()
    if not re.fullmatch(r'https://github\.com/[A-Za-z0-9-]+/[A-Za-z0-9_.-]+',args.repository_url): raise ValueError('需要标准GitHub仓库URL')
    destination=ROOT/'release/github/MedDeep'
    if destination.exists() and any(destination.iterdir()): raise ValueError('目标非空，不覆盖已有本地仓库')
    files=[]
    for name in SOURCE_DIRS:
        files.extend(p for p in (ROOT/name).rglob('*') if p.is_file() and publishable(p.relative_to(ROOT)))
    files.extend(p for p in ROOT.iterdir() if p.is_file() and publishable(p.relative_to(ROOT)))
    files.append(ROOT/'.streamlit/config.toml')
    files.extend(ROOT/name/'.gitkeep' for name in ['data','indexes','checkpoints','outputs'])
    risks=[]
    for p in files:
        if p.suffix in TEXT_SUFFIXES:
            findings=scan_text(p.read_text(encoding='utf-8-sig'))
            if findings: risks.append({'path':p.relative_to(ROOT).as_posix(),'categories':findings})
        if p.stat().st_size>8*1024**2: risks.append({'path':p.relative_to(ROOT).as_posix(),'categories':['large_file']})
    if risks:
        atomic_json(ROOT/'outputs/github_publish/rejected.json',risks)
        raise RuntimeError('源码副本扫描失败；报告只包含路径与类别')
    destination.mkdir(parents=True,exist_ok=True)
    for p in files:
        target=destination/p.relative_to(ROOT); target.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(p,target)
    # 旧文档保留阶段当时的状态，当前README明确当前GitHub发布目标。
    readme=destination/'README.md'; body=readme.read_text(encoding='utf-8-sig')
    body=body.replace('尚未推送到外部GitHub账号。','当前源码仓库：['+args.repository_url.removeprefix('https://github.com/')+']('+args.repository_url+')。')
    body=body.replace('此次不重新制作/上传GitHub包','Phase5当时不重新制作/上传GitHub包')
    body+='\n\n## GitHub发布范围\n\n本仓库发布包含Phase5粉色UI的最新源码、文档和许可允许的截图。历史文档中的“未推送”描述记录对应阶段当时状态。数据、权重、特征缓存和环境不随源码上传，恢复方法见[安装说明](docs/setup.md)。\n'
    readme.write_text(body,encoding='utf-8')
    regression=json.loads((ROOT/'outputs/phase5/regression_report.json').read_text(encoding='utf-8'))
    atomic_json(destination/'docs/evidence/phase5_ui_checks.json',{
        key:regression[key] for key in ['phase','theme','tests','protected_original_files','all_protected_hashes_unchanged',
            'algorithms_modified','training_experiments_added','dependencies_changed','route_values_changed','scientific_colormaps_changed']})
    for target in destination.rglob('*.md'):
        target.write_text(rewrite_links(target.read_text(encoding='utf-8-sig'),ROOT/target.relative_to(destination),target,destination),encoding='utf-8')
    broken=audit_links(destination)
    if broken: raise RuntimeError('发布文档存在失效内部链接')
    result_files=sorted(p for p in destination.rglob('*') if p.is_file())
    for p in result_files:
        if p.suffix in TEXT_SUFFIXES and scan_text(p.read_text(encoding='utf-8-sig')): raise RuntimeError('最终文件扫描失败')
    subprocess.run(['git','init','-b','main',str(destination)],check=True,capture_output=True)
    subprocess.run(['git','-C',str(destination),'add','--all'],check=True,capture_output=True)
    tracked=subprocess.run(['git','-C',str(destination),'ls-files'],check=True,capture_output=True,text=True).stdout.splitlines()
    assert len(tracked)==len(result_files)
    manifest={p.relative_to(destination).as_posix():{'bytes':p.stat().st_size,'sha256':file_sha256(p)} for p in result_files}
    record={'repository_url':args.repository_url,'directory':str(destination),'file_count':len(result_files),
        'total_bytes':sum(p.stat().st_size for p in result_files),'files':manifest,'credential_findings':[],'broken_links':[],
        'excluded':['data and patient manifests','all model weights','feature caches','virtual environments','credentials','ROCO image-bearing screenshots'],
        'uploaded':False,'source_workspace_untouched':True}
    atomic_json(ROOT/'outputs/github_publish/prepared.json',record)
    print(json.dumps({key:record[key] for key in ['repository_url','directory','file_count','total_bytes','credential_findings','broken_links']},ensure_ascii=False))


if __name__=='__main__': main()
