"""图像条件响应与训练集空间先验的探索性比较。"""
import numpy as np
from meddeep.grounding import patch_coverage


def distribution(scores,temperature=.07):
    x=np.asarray(scores,dtype=np.float64).reshape(-1)
    if x.size!=196 or not np.isfinite(x).all() or temperature<=0: raise ValueError('需要196个有限响应和正温度')
    x=x/temperature; p=np.exp(x-x.max());return p/p.sum()


def compare(a,b,k=40):
    a=np.asarray(a,dtype=np.float64).reshape(-1);b=np.asarray(b,dtype=np.float64).reshape(-1)
    if len(a)!=196 or len(b)!=196 or not np.isfinite(a).all() or not np.isfinite(b).all() or (a<0).any() or (b<0).any() or a.sum()<=0 or b.sum()<=0 or not 1<=k<=196: raise ValueError('无效空间分布')
    a=a/a.sum();b=b/b.sum();m=(a+b)/2
    def kl(p,q):
        mask=p>0;return float(np.sum(p[mask]*np.log(p[mask]/q[mask])))
    x,y=int(a.argmax()),int(b.argmax()); ar,ac=divmod(x,14);br,bc=divmod(y,14)
    return {'cosine':float(a@b/(np.linalg.norm(a)*np.linalg.norm(b))),'js_divergence':.5*(kl(a,m)+kl(b,m)),
            'top_k_overlap':len(set(np.argsort(-a,kind='stable')[:k])&set(np.argsort(-b,kind='stable')[:k]))/k,
            'peak_a':x,'peak_b':y,'peak_distance_patches':float(np.hypot(ar-br,ac-bc))}


def train_priors(records):
    """每个训练图像/概念以同类别真实框并集归一化，再在图像间求平均。"""
    buckets={}
    for row in records:
        if row['split']!='train':continue
        for concept in sorted({box['label'] for box in row['bboxes']}):
            cov=patch_coverage([b['bbox'] for b in row['bboxes'] if b['label']==concept],row['width'],row['height'])
            if cov.sum()>0:buckets.setdefault(concept,[]).append(cov/cov.sum())
    return {key:{'distribution':np.mean(values,axis=0),'count':len(values)} for key,values in buckets.items()}
