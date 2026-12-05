"""检查已实际保存的前置审计产物；无产物时跳过，不以合成图替代。"""
import numpy as np
import pytest
from meddeep.config import ROOT
from scripts.audit_local_features import meaningful_token


def test_negation_and_wordpieces_are_kept():
    assert all(meaningful_token(t) for t in ["no","not","without","or","a","##sis","1"])
    assert not meaningful_token(".") and not meaningful_token(",")


@pytest.mark.parametrize("device",["cpu","cuda"])
def test_saved_real_intermediate_shapes_masks_and_patch_indices(device):
    path=ROOT / f"outputs/phase3/audit/{device}/intermediate_features.npz"
    if not path.exists():
        pytest.skip("先运行实际中间特征审计")
    with np.load(path,allow_pickle=False) as f:
        assert f["text_hidden"].shape==(4,256,768)
        assert f["patch_hidden"].shape==(3,196,768)
        assert f["projected_text"].shape==(4,256,512)
        for name in ["text_unit","patch_unit","projected_text","projected_patches"]:
            assert np.isfinite(f[name]).all()
            assert np.allclose(np.linalg.norm(f[name],axis=-1),1,atol=1e-5)
        mask=f["valid_text_mask"]
        assert not mask[:,0].any() and not mask[f["input_ids"]==0].any()
        boxes=f["patch_boxes_224"]
        assert tuple(boxes[0])==(0,0,16,16)
        assert tuple(boxes[13])==(208,0,224,16)
        assert tuple(boxes[14])==(0,16,16,32)
        assert tuple(boxes[-1])==(208,208,224,224)
