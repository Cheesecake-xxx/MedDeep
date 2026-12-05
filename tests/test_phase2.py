import math
import numpy as np
import pytest
import torch
from meddeep.models.projection import ResidualProjectionHead, DualResidualProjection
from meddeep.losses.contrastive import symmetric_infonce, explicit_negative_loss
from meddeep.evaluation.retrieval import retrieval_report
from meddeep.training.mining import negative_mask, mine_hard_negatives
from meddeep.data.benchmark import sample_splits


def test_identity_initialization_and_gradient_flow():
    torch.manual_seed(1)
    head = ResidualProjectionHead(hidden_dim=8,dropout=0)
    x = torch.nn.functional.normalize(torch.randn(4,512),dim=-1)
    assert torch.allclose(head(x),x,atol=1e-6)
    optimizer = torch.optim.AdamW(head.parameters(),lr=0.01)
    target = torch.randn(4,512)
    (head(x)*target).sum().backward()
    assert head.mlp[-1].weight.grad.abs().sum()>0
    optimizer.step(); optimizer.zero_grad()
    (head(x)*target).sum().backward()
    assert head.mlp[0].weight.grad.abs().sum()>0
    assert torch.allclose(head(x).norm(dim=-1),torch.ones(4),atol=1e-6)


def test_symmetric_loss_matches_analytic_value_and_masks_false_negatives():
    x = torch.eye(2)
    loss = symmetric_infonce(x,x,torch.tensor(2.0))
    assert loss.item()==pytest.approx(math.log1p(math.exp(-2)),rel=1e-6)
    assert symmetric_infonce(x,x,torch.tensor(2.),torch.eye(2,dtype=torch.bool)).item()==0
    assert symmetric_infonce(x,x.flip(0),torch.tensor(2.)).item()>loss


def test_temperature_receives_finite_gradient_and_head_state_is_portable(tmp_path):
    model = DualResidualProjection(hidden_dim=8)
    text,image = model(torch.randn(4,512),torch.randn(4,512))
    loss = symmetric_infonce(text,image,model.scale())
    loss.backward()
    assert torch.isfinite(model.logit_scale.grad) and model.logit_scale.grad.abs()>0
    path = tmp_path / "head.pt"
    torch.save(model.state_dict(),path)
    other = DualResidualProjection(hidden_dim=8)
    other.load_state_dict(torch.load(path,weights_only=True))
    assert all(torch.equal(a,b) for a,b in zip(model.parameters(),other.parameters()))


def test_full_candidate_metrics_do_not_depend_on_query_batch_size():
    x = np.eye(4,dtype=np.float32)
    text = x[[3,0,1,2]]
    a = retrieval_report(text,x,["a","b","c","d"],1)
    b = retrieval_report(text,x,["a","b","c","d"],3)
    assert a["ranks"]==b["ranks"]
    assert a["candidates"]==4 and a["recall@1"]==0
    assert a["median_rank"]==np.median(a["ranks"])


def test_train_only_mining_excludes_pair_and_known_positive():
    records = [{"id":str(i),"split":"train","caption":str(i),"source_paper_id":str(i//2),
                "image_sha256":str(i),"concepts":[]} for i in range(4)]
    text = np.eye(4,dtype=np.float32)
    mask,_ = negative_mask(records,text)
    assert not mask[0,1] and not mask[0,0] and mask[0,2]
    result = mine_hard_negatives(records,text,text,mask,2)
    assert set(result["t2i"][0])=={2,3}
    records[-1]["split"]="test"
    with pytest.raises(ValueError,match="train"):
        mine_hard_negatives(records,text,text,mask,2)


def test_explicit_negatives_have_zero_loss_when_all_excluded():
    q = torch.randn(3,4,requires_grad=True)
    scale = torch.tensor(2.,requires_grad=True)
    loss = explicit_negative_loss(q,q,torch.randn(3,2,4),scale,torch.zeros(3,2,dtype=torch.bool))
    assert loss.item()==0
    loss.backward()
    assert torch.isfinite(q.grad).all()
    assert torch.isfinite(scale.grad)


def test_random_sampling_is_reproducible_and_article_disjoint():
    def row(i,paper):
        return {"id":str(i),"caption":str(i),"source_paper_id":paper}
    all_rows = {"train":[row(i,str(i)) for i in range(20)],
                "validation":[row(100+i,str(10+i)) for i in range(8)],
                "test":[row(200+i,str(15+i)) for i in range(4)]}
    a,_=sample_splits(all_rows,{"train":5,"validation":3,"test":4},42)
    b,_=sample_splits(all_rows,{"train":5,"validation":3,"test":4},42)
    assert a==b
    assert not {r["source_paper_id"] for r in a["train"]} & {r["source_paper_id"] for r in a["validation"]}


def test_joint_query_endpoints_and_language_guard():
    from meddeep.retrieval.service import RetrievalService
    from meddeep.retrieval.index import ExactIndex
    service=RetrievalService.__new__(RetrievalService)
    service.records=[{"id":x} for x in ["a","b","c"]]
    service.id_to_position={x:i for i,x in enumerate(["a","b","c"])}
    service.image_features=service.text_features=np.eye(3,512,dtype=np.float32)
    service.images=service.texts=ExactIndex(service.image_features,["a","b","c"])
    service.projection=None; service.checkpoint_sha=None
    class FixtureEncoder:
        def encode_text(self,texts):
            return service.text_features[1:2]
    service.encoder=FixtureEncoder()
    def ids(result):
        return [r["id"] for r in result["results"]]
    assert ids(service.search("image_text_to_image","query","a",3,0))==ids(service.search("image_to_image",image_id="a",k=3))
    assert ids(service.search("image_text_to_image","query","a",3,1))==ids(service.search("text_to_image",text="query",k=3))
    with pytest.raises(ValueError,match="中文"):
        service.search("image_text_to_image","中文","a",3,0.5)
