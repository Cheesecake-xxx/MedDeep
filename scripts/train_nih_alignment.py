"""真实区域软标签训练；只读取train/validation样本及其冻结特征。"""
import argparse,json,random,time,copy
import numpy as np
import torch
from meddeep.config import ROOT,configure_runtime
from meddeep.grounding import settings,LocalAlignment,patch_coverage,spatial_loss,localization_metrics
from meddeep.grounding_features import GroundingStore
from meddeep.storage import atomic_json,digest
from meddeep.training.engine import atomic_checkpoint


def load_training_data(device:str):
    split=json.loads((ROOT/'data/phase3b/splits.json').read_text(encoding='utf-8'))
    # 不读取Test特征参与训练或验证；此过滤在任何特征读取之前。
    rows=[r for r in split['records'] if r['split'] in {'train','validation'}]
    samples=[s for s in split['samples'] if s['split'] in {'train','validation'}]
    store=GroundingStore(device); features=store.get_images(rows); texts=store.texts()
    positions={r['image_id']:i for i,r in enumerate(rows)}; concepts={c:i for i,c in enumerate(texts['concepts'])}
    patch=torch.tensor(np.stack([f['hidden'] for f in features]),dtype=torch.float32)
    text=torch.tensor(texts['hidden'],dtype=torch.float32); mask=torch.tensor(texts['mask'])
    coverage=torch.tensor(np.stack([patch_coverage(s['boxes'],s['width'],s['height']) for s in samples]))
    indexes=torch.tensor([positions[s['image_id']] for s in samples]); labels=torch.tensor([concepts[s['concept']] for s in samples])
    return split,samples,store,patch,text,mask,coverage,indexes,labels


def main():
    configure_runtime(); parser=argparse.ArgumentParser(); parser.add_argument('--device',default='cuda'); parser.add_argument('--smoke',action='store_true'); parser.add_argument('--resume',action='store_true'); args=parser.parse_args()
    cfg=settings(); seed=cfg['seed']; random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    if torch.cuda.is_available(): torch.cuda.manual_seed_all(seed)
    torch.set_num_threads(4); torch.use_deterministic_algorithms(True)
    started=time.perf_counter(); split,samples,store,patch,text,mask,coverage,indexes,labels=load_training_data(args.device)
    device=torch.device(args.device); train=torch.tensor([i for i,s in enumerate(samples) if s['split']=='train']); val=torch.tensor([i for i,s in enumerate(samples) if s['split']=='validation'])
    if args.smoke: train=train[:32]; val=val[:16]
    name='smoke' if args.smoke else 'alignment'; out=ROOT/'outputs/phase3b'/name; checkpoint=ROOT/'checkpoints/phase3b'/name; out.mkdir(parents=True,exist_ok=True)
    model=LocalAlignment(cfg).to(device); optimizer=torch.optim.AdamW(model.parameters(),lr=cfg['learning_rate'],weight_decay=cfg['weight_decay'])
    epochs=2 if args.smoke else cfg['max_epochs']; scheduler=torch.optim.lr_scheduler.CosineAnnealingLR(optimizer,T_max=epochs)
    generator=torch.Generator().manual_seed(seed); start_epoch=0; best=float('inf'); wait=0; best_epoch=0; history=[]
    contract={'settings':cfg,'sample_digest':split['sample_digest'],'base_identity':store.base_identity,'cache_signature':store.signature,'smoke':args.smoke}
    if args.resume:
        state=torch.load(checkpoint/'last.pt',map_location=device,weights_only=False)
        if state['contract']!=contract: raise ValueError('恢复配置/数据/冻结模型不一致')
        model.load_state_dict(state['model']); optimizer.load_state_dict(state['optimizer']); scheduler.load_state_dict(state['scheduler'])
        start_epoch=state['epoch']; best=state['best']; wait=state['wait']; best_epoch=state['best_epoch']; history=state['history']
        generator.set_state(state['shuffle_rng'].cpu()); torch.set_rng_state(state['cpu_rng'].cpu())
        if args.device=='cuda': torch.cuda.set_rng_state_all([s.cpu() for s in state['cuda_rng']])
    elif (checkpoint/'last.pt').exists(): raise RuntimeError('已有训练记录，请用--resume，不覆盖历史')
    def batch(ids):
        return text[labels[ids]].to(device),patch[indexes[ids]].to(device),mask[labels[ids]].to(device),coverage[ids].to(device)
    for epoch in range(start_epoch,epochs):
        if wait>=cfg['patience']: break
        tick=time.perf_counter(); model.train(); total=0.; order=train[torch.randperm(len(train),generator=generator)]
        lr=optimizer.param_groups[0]['lr']
        for offset in range(0,len(order),cfg['batch_size']):
            ids=order[offset:offset+cfg['batch_size']]; q,p,m,c=batch(ids)
            optimizer.zero_grad(set_to_none=True); prediction=model(q,p,m); loss=spatial_loss(prediction['logits'],c)
            if not torch.isfinite(loss): raise RuntimeError('真实训练出现非有限loss')
            loss.backward(); torch.nn.utils.clip_grad_norm_(model.parameters(),1.); optimizer.step(); total+=loss.item()*len(ids)
        model.eval(); validation=0.; hits=[]
        with torch.inference_mode():
            for offset in range(0,len(val),cfg['batch_size']):
                ids=val[offset:offset+cfg['batch_size']]; q,p,m,c=batch(ids); prediction=model(q,p,m)
                validation+=spatial_loss(prediction['logits'],c).item()*len(ids)
                for i,scores in zip(ids.tolist(),prediction['scores'].cpu().numpy()):
                    s=samples[i]; hits.append(localization_metrics(scores,coverage[i].numpy(),s['boxes'],s['width'],s['height'])['pointing'])
        validation/=len(val); scheduler.step()
        improved=validation<best-cfg['minimum_delta']
        if improved: best=validation; wait=0; best_epoch=epoch+1
        else: wait+=1
        row={'epoch':epoch+1,'train_loss':total/len(train),'validation_loss':validation,'validation_pointing':float(np.mean(hits)),
            'learning_rate':lr,'seconds':time.perf_counter()-tick,'train_samples':len(train),'validation_samples':len(val)}
        history.append(row)
        state={'model':copy.deepcopy(model.state_dict()),'optimizer':optimizer.state_dict(),'scheduler':scheduler.state_dict(),
            'epoch':epoch+1,'best':best,'best_epoch':best_epoch,'wait':wait,'contract':contract,'history':history,
            'shuffle_rng':generator.get_state(),'cpu_rng':torch.get_rng_state(),'cuda_rng':torch.cuda.get_rng_state_all() if args.device=='cuda' else []}
        atomic_checkpoint(checkpoint/'last.pt',state)
        if improved: atomic_checkpoint(checkpoint/'best.pt',state)
        atomic_json(out/'history.json',history); print(json.dumps(row),flush=True)
    atomic_json(out/'run.json',{'device':args.device,'gpu':torch.cuda.get_device_name(0) if args.device=='cuda' else None,
        'train_samples':len(train),'validation_samples':len(val),'epochs':len(history),'best_epoch':best_epoch,
        'parameter_count':sum(p.numel() for p in model.parameters()),'seconds_this_invocation':time.perf_counter()-started,'contract':contract})


if __name__=='__main__': main()
