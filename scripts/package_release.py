"""公开源码仓库与ZIP：允许清单复制、凭据扫描、链接检查，绝不上传。"""
import json,re,shutil,subprocess,zipfile
from pathlib import Path
from datetime import datetime
from meddeep.config import ROOT
from meddeep.storage import atomic_json,file_sha256

ROOT_FILES={'README.md','PROGRESS.md','PROJECT_PLAN.md','LICENSE.md','THIRD_PARTY_NOTICES.md','pytest.ini',
    '.gitignore','start.ps1','start.cmd','start_gpu.cmd','app.py','local_app.py','workbench.py'}
SOURCE_DIRS={'meddeep','scripts','tests','configs','docs'}
TEXT_SUFFIXES={'.py','.md','.json','.yaml','.yml','.toml','.txt','.ps1','.cmd','.ini'}
MEDIA={'14_medical_glow_cutout.png','15_integrated_canvas.png','16_final_home.png','12_rose_hero.png','13_rose_dashboard_preview.png','training_curve.png','improved_0_00000398_003_Cardiomegaly.png','failed_0_00000147_001_Atelectasis.png',
    'final_home.png','final_search_controls.png','final_grounding_success.png','final_grounding_failure.png','final_grounding_regressed.png','final_grounding_matrix.png','final_model_center.png'}


def allowed(relative:Path) -> bool:
    if '__pycache__' in relative.parts or '.git' in relative.parts: return False
    if relative.as_posix()=='.streamlit/config.toml': return True
    if relative.as_posix() in {'data/.gitkeep','checkpoints/.gitkeep','indexes/.gitkeep','outputs/.gitkeep'}: return True
    if relative.parts[0] in SOURCE_DIRS:
        if relative.parts[:2]==('docs','assets'): return relative.name in MEDIA
        return relative.suffix in TEXT_SUFFIXES
    return len(relative.parts)==1 and (relative.name in ROOT_FILES or relative.name.startswith('requirements') and relative.suffix=='.txt')


def scan_text(text:str) -> list[str]:
    patterns={'private_key':r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',
        'hf_credential':r'\bhf_[A-Za-z0-9]{25,}\b','github_credential':r'\bgh[pousr]_[A-Za-z0-9]{30,}\b',
        'cloud_key':r'\bAKIA[A-Z0-9]{16}\b','signed_or_credential_url':r'[?&](?:X-Amz-Signature|Signature|access_token|token)=[^\s\)]+',
        'personal_home':r'[A-Za-z]:\\Users\\[^\s/\\]+'}
    return [name for name,pattern in patterns.items() if re.search(pattern,text)]


def rewrite_links(text:str,source:Path,target:Path,destination:Path) -> str:
    # 历史文档的运行资产仍本地保留，但公共副本不生成指向未分发文件的失效链接。
    def replace(match):
        image,label,url=match.groups()
        if re.match(r'^[a-zA-Z]+:|^#',url): return match.group(0)
        address=url.split('#')[0]; actual=(source.parent/address).resolve()
        if not actual.is_relative_to(ROOT): return f'{label}（本地文件，未随公开包分发）'
        relative=actual.relative_to(ROOT)
        if (destination/relative).exists(): return match.group(0)
        # 归档旧README的原始相对链接以旧根目录为基准。
        fallback=ROOT/address
        if fallback.exists() and (destination/address).exists():
            import os
            corrected=os.path.relpath(destination/address,target.parent).replace('\\','/')
            return ('!' if image else '')+f'[{label}]({corrected})'
        return f'{label}（本地运行产物，公开包未包含：{address}）'
    return re.sub(r'(!?)\[([^\]]*)\]\(([^)]+)\)',replace,text)


def audit_links(root:Path) -> list[dict]:
    broken=[]
    for path in root.rglob('*.md'):
        for url in re.findall(r'!?\[[^\]]*\]\(([^)]+)\)',path.read_text(encoding='utf-8-sig')):
            if re.match(r'^[a-zA-Z]+:|^#',url): continue
            if not (path.parent/url.split('#')[0]).exists(): broken.append({'file':path.relative_to(root).as_posix(),'target':url})
    return broken


def main():
    candidates=[]
    for directory in SOURCE_DIRS:
        candidates.extend(p for p in (ROOT/directory).rglob('*') if p.is_file() and allowed(p.relative_to(ROOT)))
    candidates.extend(p for p in ROOT.iterdir() if p.is_file() and allowed(p.relative_to(ROOT)))
    candidates.append(ROOT/'.streamlit/config.toml')
    candidates.extend(ROOT/name/'.gitkeep' for name in ['data','checkpoints','indexes','outputs'] if (ROOT/name/'.gitkeep').exists())
    risks=[]
    for source in candidates:
        if source.suffix in TEXT_SUFFIXES:
            matches=scan_text(source.read_text(encoding='utf-8-sig'))
            if matches: risks.append({'file':source.relative_to(ROOT).as_posix(),'categories':matches})
        if source.stat().st_size>8*1024**2: risks.append({'file':source.relative_to(ROOT).as_posix(),'categories':['unexpected_large_file']})
    if risks:
        atomic_json(ROOT/'outputs/phase4/release_scan_rejected.json',risks)
        raise RuntimeError('公开候选文件扫描不通过；只记录文件与类别，不输出凭据内容')
    stamp=datetime.now().strftime('%Y%m%d-%H%M%S'); destination=ROOT/'dist'/('MedDeep-public-'+stamp)
    destination.mkdir(parents=True,exist_ok=False)
    for source in candidates:
        target=destination/source.relative_to(ROOT); target.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(source,target)
    for target in destination.rglob('*.md'):
        source=ROOT/target.relative_to(destination)
        target.write_text(rewrite_links(target.read_text(encoding='utf-8-sig'),source,target,destination),encoding='utf-8')
    broken=audit_links(destination)
    if broken: raise RuntimeError('公开包内部文档链接失败：'+json.dumps(broken,ensure_ascii=False))
    files=sorted(p for p in destination.rglob('*') if p.is_file())
    manifest={p.relative_to(destination).as_posix():{'bytes':p.stat().st_size,'sha256':file_sha256(p)} for p in files}
    subprocess.run(['git','init','-b','main',str(destination)],check=True,capture_output=True)
    subprocess.run(['git','-C',str(destination),'add','--all'],check=True,capture_output=True)
    archive=destination.with_suffix('.zip')
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for p in files: z.write(p,p.relative_to(destination))
    atomic_json(ROOT/'outputs/phase4/release_audit.json',{'directory':str(destination),'zip':str(archive),'files':manifest,
        'file_count':len(files),'zip_bytes':archive.stat().st_size,'credential_findings':[],'broken_internal_links':[],
        'local_git_initialized':True,'remote_configured':False,'uploaded':False,
        'excluded':['data','checkpoints','indexes','outputs','virtual environments','credentials','ROCO image-bearing media'],
        'historical_assets_deleted':False,'public_copy_links_to_unshipped_artifacts':'converted to explicit local-only text; original docs preserved'})
    print(json.dumps({'directory':str(destination),'zip':str(archive),'files':len(files),'bytes':archive.stat().st_size},ensure_ascii=False))


if __name__=='__main__': main()
