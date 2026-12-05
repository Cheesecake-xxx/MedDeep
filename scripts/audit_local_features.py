"""Phase 3 前置审计：真实中间特征，不输出定位预测。"""
import argparse
import json
import unicodedata
from importlib.metadata import version
from meddeep.config import configure_runtime,load_config,ROOT
configure_runtime()
import numpy as np
from PIL import Image
import torch
from torch.nn import functional as F
from transformers import AutoTokenizer
from meddeep.models.biomedclip import BiomedCLIPEncoder
from meddeep.storage import atomic_json,atomic_npz,read_manifest


def meaningful_token(token: str) -> bool:
    """保留否定词、短词、数值及 WordPiece；仅排除纯标点/符号。"""
    value=token.removeprefix("##")
    return any(unicodedata.category(c)[0] in {"L","N"} for c in value)


def audit(device: str):
    configure_runtime()
    cfg=load_config(); cfg["model"]["device"]=device
    encoder=BiomedCLIPEncoder(cfg)
    model=encoder.model
    tokenizer=AutoTokenizer.from_pretrained(str(cfg["paths"]["model"]),local_files_only=True)
    rows=read_manifest(cfg["paths"]["data"] / "train/manifest.jsonl")[:3]
    texts=[r["caption"] for r in rows]+["No pleural effusion or pneumothorax."]
    encoded=tokenizer(texts,padding="max_length",truncation=True,max_length=256,
                      return_special_tokens_mask=True,return_offsets_mapping=True,return_tensors="pt")
    ids=encoded["input_ids"].to(encoder.device)
    assert torch.equal(ids,encoder.tokenizer(texts,context_length=256).to(encoder.device))
    tokens=[tokenizer.convert_ids_to_tokens(row.tolist()) for row in ids]
    valid=encoded["attention_mask"].bool() & ~encoded["special_tokens_mask"].bool()
    lexical=torch.tensor([[meaningful_token(t) for t in row] for row in tokens])
    valid &= lexical
    images=[]
    for r in rows:
        with Image.open(cfg["paths"]["data"] / r["image_path"]) as image:
            images.append(encoder.preprocess(image.convert("RGB")))
    inputs=torch.stack(images).to(encoder.device)
    trunk=model.visual.trunk
    with torch.inference_mode():
        hidden=model.text.transformer(input_ids=ids,attention_mask=encoded["attention_mask"].to(encoder.device)).last_hidden_state
        sequence=trunk.forward_features(inputs)
        prefix=trunk.num_prefix_tokens
        patches=sequence[:,prefix:]
        assert prefix==1 and sequence.shape[1]==197
        assert tuple(trunk.patch_embed.grid_size)==(14,14)
        text_global=F.normalize(model.text.proj(hidden[:,0]),dim=-1)
        image_global=F.normalize(model.visual.head(trunk.forward_head(sequence)),dim=-1)
        text_error=(text_global-model.encode_text(ids,normalize=True)).abs().max().item()
        image_error=(image_global-model.encode_image(inputs,normalize=True)).abs().max().item()
        assert text_error<1e-5 and image_error<1e-5
        # 仅用于未训练局部基线的待验证候选映射，不等同于经过区域监督的局部头。
        projected_text=F.normalize(model.text.proj(hidden),dim=-1)
        projected_patches=F.normalize(model.visual.head(patches),dim=-1)
    def array(x):
        return x.detach().float().cpu().numpy()
    boxes=np.array([[col*16,row*16,(col+1)*16,(row+1)*16] for row in range(14) for col in range(14)])
    destination=ROOT / "outputs/phase3/audit" / device
    atomic_npz(destination / "intermediate_features.npz",text_hidden=array(hidden),patch_hidden=array(patches),
        text_unit=array(F.normalize(hidden,dim=-1)),patch_unit=array(F.normalize(patches,dim=-1)),
        projected_text=array(projected_text),projected_patches=array(projected_patches),
        valid_text_mask=valid.numpy(),input_ids=ids.cpu().numpy(),offsets=encoded["offset_mapping"].numpy(),
        patch_boxes_224=boxes,image_ids=np.array([r["id"] for r in rows]))
    metadata={"device":device,"model_signature":encoder.signature,"versions":{p:version(p) for p in ["torch","torchvision","open_clip_torch","timm","transformers"]},
        "text_shape":list(hidden.shape),"vision_sequence_shape":list(sequence.shape),"patch_shape":list(patches.shape),
        "projected_text_shape":list(projected_text.shape),"projected_patch_shape":list(projected_patches.shape),
        "valid_token_counts":valid.sum(1).tolist(),"valid_tokens":[[t for t,k in zip(row,mask) if k] for row,mask in zip(tokens,valid.tolist())],
        "texts":texts,"global_reconstruction_max_error":{"text":text_error,"image":image_error},
        "text_pooler":repr(model.text.pooler),"text_projection":repr(model.text.proj),
        "vision_norm":repr(trunk.norm),"vision_norm_pre":repr(trunk.norm_pre),"vision_fc_norm":repr(trunk.fc_norm),
        "vision_projection":repr(model.visual.head),"text_embedding_layernorm":repr(model.text.transformer.embeddings.LayerNorm),
        "text_final_layernorm":repr(model.text.transformer.encoder.layer[-1].output.LayerNorm),
        "preprocess":repr(encoder.preprocess),"patch_order":"row-major; index = row*14+col; coordinates refer ONLY to preprocessed 224x224 image",
        "alignment_status":"unvalidated: neither raw 768D equality nor reuse of global projections proves local alignment",
        "phase2_heads_reused":False,"grounding_evaluated":False}
    assert "no" in metadata["valid_tokens"][-1]
    atomic_json(destination / "report.json",metadata)
    print(json.dumps(metadata,ensure_ascii=False,indent=2))


if __name__=="__main__":
    parser=argparse.ArgumentParser(); parser.add_argument("--device",choices=["cpu","cuda"],default="cpu")
    audit(parser.parse_args().device)
