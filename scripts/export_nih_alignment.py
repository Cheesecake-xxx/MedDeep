"""从锁定模型/已有独立测试记录导出曲线及按固定顺序的成功、失败案例。"""
import json
import numpy as np
from meddeep.config import ROOT,configure_runtime
configure_runtime()
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image,ImageDraw
from meddeep.grounding_service import GroundingService
from meddeep.visualization.responses import overlay
from meddeep.storage import atomic_json,atomic_npz


def main():
    configure_runtime(); root=ROOT/'outputs/phase3b'; output=root/'cases'; output.mkdir(parents=True,exist_ok=True)
    history=json.loads((root/'alignment/history.json').read_text(encoding='utf-8'))
    fig,axes=plt.subplots(1,2,figsize=(11,4))
    axes[0].plot([r['epoch'] for r in history],[r['train_loss'] for r in history],label='Train CE')
    axes[0].plot([r['epoch'] for r in history],[r['validation_loss'] for r in history],label='Validation CE')
    axes[0].set(xlabel='Epoch',ylabel='Spatial cross entropy'); axes[0].legend()
    axes[1].plot([r['epoch'] for r in history],[r['validation_pointing'] for r in history],label='Validation pointing')
    axes[1].set(xlabel='Epoch',ylabel='Pointing accuracy',ylim=(0,1)); axes[1].legend(); fig.tight_layout(); fig.savefig(root/'training_curve.png',dpi=160); plt.close(fig)
    service=GroundingService('cuda'); cases=json.loads((root/'cases.json').read_text(encoding='utf-8')); exports=[]
    for group,items in cases.items():
        for number,case in enumerate(items):
            identifier=case['trained']['image_id']; concept=case['trained']['concept']; r=service.inspect(identifier,concept)
            with Image.open(ROOT/'data/phase3b'/r['row']['image_path']) as source: image=source.convert('RGB')
            a,_=overlay(image,r['baseline_scores'].reshape(14,14),.45); b,_=overlay(image,r['trained_scores'].reshape(14,14),.45)
            frames=[image.copy(),Image.fromarray(a),Image.fromarray(b)]
            for frame in frames:
                draw=ImageDraw.Draw(frame)
                for x,y,w,h in r['boxes']: draw.rectangle((x,y,x+w,y+h),outline='#00FF77',width=5)
            fig,axes=plt.subplots(1,3,figsize=(12,4))
            for ax,frame,title in zip(axes,frames,['Original + annotation','Phase3A response','Phase3B supervised response']): ax.imshow(frame); ax.set_title(title); ax.axis('off')
            fig.suptitle(f'{group}: {identifier} / {concept}'); fig.tight_layout()
            name=f'{group}_{number}_{identifier}_{concept}'; fig.savefig(output/(name+'.png'),dpi=150); plt.close(fig)
            atomic_npz(output/(name+'.npz'),baseline_matrix=r['baseline_matrix'],trained_matrix=r['trained_matrix'],coverage=r['coverage'],tokens=r['tokens'])
            exports.append({'group':group,'id':identifier,'concept':concept,'image':str((output/(name+'.png')).relative_to(ROOT)),**case})
    atomic_json(output/'index.json',exports); print('导出真实案例',len(exports))


if __name__=='__main__': main()
