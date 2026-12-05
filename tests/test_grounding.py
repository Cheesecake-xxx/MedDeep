"""合成张量只验证数学、梯度与坐标工程不变量。"""
import numpy as np
import pytest
import torch
from meddeep.grounding import union_area,patch_coverage,spatial_targets,spatial_loss,LocalAlignment,settings,pointing_hit


def test_union_overlap_not_double_counted():
    assert union_area([[0,0,10,10],[5,0,15,10]])==150
    c=patch_coverage([[0,0,16,16],[0,0,16,16]],224,224)
    assert c[0]==1 and c.sum()==1
    c=patch_coverage([[8,0,16,16]],224,224)
    assert np.allclose(c[:2],[.5,.5]) and c.sum()==1


def test_crop_and_point_inverse_agree():
    c=patch_coverage([[112,0,16,16]],448,224)
    assert c[0]==1 and pointing_hit(c,[[112,0,16,16]],448,224)
    assert not pointing_hit(c,[[0,0,16,16]],448,224)
    assert patch_coverage([[0,0,50,50]],448,224).sum()==0


def test_soft_loss_gradient_and_mask():
    torch.manual_seed(42); model=LocalAlignment(settings())
    t=torch.randn(2,5,768); p=torch.randn(2,196,768); mask=torch.tensor([[1,1,0,0,0],[1,1,1,0,0]],dtype=torch.bool)
    c=torch.zeros(2,196); c[:,10]=.5; c[:,11]=1
    model.eval(); a=model(t,p,mask)
    b=model(torch.cat([t,torch.randn(2,3,768)],1),p,torch.cat([mask,torch.zeros(2,3,dtype=torch.bool)],1))
    assert torch.allclose(a['scores'],b['scores'],atol=1e-6)
    loss=spatial_loss(a['logits'],c); loss.backward()
    assert all(x.grad is not None and torch.isfinite(x.grad).all() for x in model.parameters())
    assert torch.allclose(spatial_targets(c).sum(-1),torch.ones(2))
    with pytest.raises(ValueError): spatial_targets(torch.zeros(1,196))


@pytest.mark.skipif(not torch.cuda.is_available(),reason='CUDA unavailable')
def test_local_head_cpu_cuda_consistency():
    torch.manual_seed(4); a=LocalAlignment(settings()).eval(); b=LocalAlignment(settings()).cuda().eval(); b.load_state_dict(a.state_dict())
    t=torch.randn(2,3,768); p=torch.randn(2,196,768); m=torch.ones(2,3,dtype=torch.bool)
    assert torch.allclose(a(t,p,m)['scores'],b(t.cuda(),p.cuda(),m.cuda())['scores'].cpu(),atol=1e-5,rtol=1e-5)
