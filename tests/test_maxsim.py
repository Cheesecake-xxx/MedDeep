import numpy as np
import pytest
import torch
from meddeep.retrieval.late_interaction import interaction,rerank
from meddeep.visualization.responses import map_response,resize_crop_geometry
from scripts.audit_local_features import meaningful_token


def test_masks_weights_and_matching_indices():
    t=torch.tensor([[[1.,0],[0,1],[99,0]]]); p=torch.eye(2)[None]
    result=interaction(t,p,torch.tensor([[True,True,False]]))
    assert result['text_to_image'].item()==1 and result['image_to_text'].item()==1
    assert result['token_best_patch'].tolist()==[[0,1,-1]]
    assert result['patch_best_token'].tolist()==[[0,1]]
    weighted=interaction(t,p,torch.tensor([[True,True,False]]),torch.tensor([[1.,2.,0]]))
    assert weighted['text_to_image'].item()==1
    with pytest.raises(ValueError): interaction(t,p,torch.zeros(1,3,dtype=torch.bool))


def test_padding_does_not_affect_scores_and_batch_broadcast():
    torch.manual_seed(4)
    t=torch.randn(1,5,8); p=torch.randn(3,9,8); mask=torch.ones(1,5,dtype=torch.bool)
    a=interaction(t,p,mask)
    b=interaction(torch.cat([t,torch.randn(1,7,8)],1),p,torch.cat([mask,torch.zeros(1,7,dtype=torch.bool)],1))
    assert torch.allclose(a['text_to_image'],b['text_to_image'])
    assert torch.allclose(a['image_to_text'],b['image_to_text'])


def test_negation_and_subwords():
    assert all(meaningful_token(t) for t in ['no','not','without','negative','a','##itis'])
    assert not meaningful_token('.')


def test_alpha_one_preserves_global_order_and_candidate_recall_limit():
    g=np.array([[.9,.8,.1],[.4,.6,.7],[.2,.1,.8]])
    l=-g
    assert np.array_equal(rerank(g,l,2,1),np.argsort(-g,axis=1,kind='stable'))
    assert set(rerank(g,l,2,0)[0,:2])=={0,1}


def test_crop_inverse_excludes_unseen_margins_and_preserves_origin():
    heat=np.ones((14,14),np.float32)
    values,visible=map_response(heat,448,224)
    assert not visible[:,:112].any() and not visible[:,336:].any()
    assert np.isnan(values[:,:112]).all() and np.allclose(values[visible],1)
    ramp=np.tile(np.linspace(-1,1,14),(14,1)).astype('float32')
    v,m=map_response(ramp,224,224)
    assert m.all() and v[100,10]<v[100,210]
    assert resize_crop_geometry(600,512)['resized_size']==[262,224]


@pytest.mark.skipif(not torch.cuda.is_available(),reason='CUDA unavailable')
def test_cpu_cuda_numeric_agreement():
    torch.manual_seed(2); t=torch.randn(2,13,512); p=torch.randn(2,196,512); m=torch.ones(2,13,dtype=torch.bool)
    a=interaction(t,p,m); b=interaction(t.cuda(),p.cuda(),m.cuda())
    for key in ['matrix','text_to_image','image_to_text']:
        assert torch.allclose(a[key],b[key].cpu(),atol=1e-5,rtol=1e-5)
