"""一次性下载公开翻译权重；正常运行时不联网。"""
from huggingface_hub import snapshot_download
from meddeep.translation import MODEL

if __name__=='__main__':
    snapshot_download('Helsinki-NLP/opus-mt-zh-en',local_dir=str(MODEL),allow_patterns=['*.json','*.spm','pytorch_model.bin'],max_workers=2)
