"""仅本地中文翻译及保守语义提示；不访问在线推理接口。"""
import re,sys
from pathlib import Path
from functools import lru_cache
from meddeep.config import ROOT

CONCEPTS={
 'Atelectasis':('肺不张','肺萎陷'), 'Cardiomegaly':('心脏增大','心影增大'),
 'Effusion':('胸腔积液','胸水'), 'Infiltration':('肺浸润','肺部浸润'),
 'Mass':('肺部肿块','肺肿块'), 'Nodule':('肺结节','肺部结节'),
 'Pneumonia':('肺炎',), 'Pneumothorax':('气胸',)}
PROMPTS={'Atelectasis':'Pulmonary atelectasis','Cardiomegaly':'Cardiomegaly','Effusion':'Pleural effusion','Infiltration':'Pulmonary infiltration','Mass':'Pulmonary mass','Nodule':'Pulmonary nodule','Pneumonia':'Pneumonia','Pneumothorax':'Pneumothorax'}
MODEL=ROOT/'checkpoints/translation/opus-mt-zh-en'


def has_chinese(text): return bool(re.search(r'[\u3400-\u9fff]',text))


def fixed_concept(text):
    normalized=re.sub(r'[\s，。,.]','',text)
    for key,aliases in CONCEPTS.items():
        if normalized in aliases: return PROMPTS[key]
    return None


def validate(source,translation):
    """提示可能的术语或否定遗漏；不声称能完整验证医学语义。"""
    warnings=[]; lower=translation.lower()
    checks=[(('无','没有','未见','否认','阴性','排除'),r'\b(no|not|without|negative|absence|absent|denies|rule out)\b','否定词'),
            (('左','左侧'),r'\bleft\b','左侧'),(('右','右侧'),r'\bright\b','右侧'),
            (('轻度','轻微'),r'\b(mild|slight|minimal)\b','轻度'),(('重度','严重'),r'\b(severe|marked|significant)\b','重度')]
    for needles,pattern,label in checks:
        if any(n in source for n in needles) and not re.search(pattern,lower): warnings.append(f'可能遗漏{label}，请核对。')
    for key,aliases in CONCEPTS.items():
        if any(alias in source for alias in aliases):
            terms={'Effusion':['effusion','fluid'],'Atelectasis':['atelectasis','collapse'],'Cardiomegaly':['cardiomegaly','enlarged heart','cardiac enlargement'],'Infiltration':['infiltrat'],'Mass':['mass'],'Nodule':['nodule'],'Pneumonia':['pneumonia'],'Pneumothorax':['pneumothorax']}[key]
            if not any(t in lower for t in terms): warnings.append(f'可能遗漏医学概念：{aliases[0]}。')
    for label,pattern in [('英文否定词',r'\b(no|not|without|negative)\b'),('英文左侧',r'\bleft\b'),('英文右侧',r'\bright\b')]:
        if re.search(pattern,source,re.IGNORECASE) and not re.search(pattern,translation,re.IGNORECASE): warnings.append(f'可能遗漏{label}，请核对。')
    for abbreviation in re.findall(r'(?<![A-Za-z])[A-Z]{2,6}(?![A-Za-z])',source):
        if not re.search(r'\b'+re.escape(abbreviation)+r'\b',translation,re.IGNORECASE): warnings.append(f'可能遗漏医学缩写 {abbreviation}，请核对。')
    if has_chinese(translation): warnings.append('译文仍含中文，请修改为英文。')
    return warnings


@lru_cache(maxsize=1)
def load_model():
    deps=ROOT/'.local/translation_deps'
    if deps.exists(): sys.path.insert(0,str(deps))
    if not (MODEL/'config.json').exists(): raise FileNotFoundError('本地翻译模型未安装；可使用八类固定概念，或参见安装说明。')
    try:
        import sentencepiece
        # Transformers可能在应用启动时先于独立依赖目录导入，刷新其依赖检测。
        import transformers.utils.import_utils as import_utils
        import_utils._sentencepiece_available=True
        from transformers.models.marian.tokenization_marian import MarianTokenizer
        from transformers.models.marian.modeling_marian import MarianMTModel
        # SentencePiece的Windows原生文件接口可能无法读取中文路径；从Python读取字节加载。
        import transformers.models.marian.tokenization_marian as marian
        original=marian.load_spm
        def load_spm_bytes(path,kwargs):
            processor=sentencepiece.SentencePieceProcessor(**kwargs)
            processor.LoadFromSerializedProto(Path(path).read_bytes())
            return processor
        try:
            marian.load_spm=load_spm_bytes
            tokenizer=MarianTokenizer.from_pretrained(str(MODEL),local_files_only=True)
        finally:
            marian.load_spm=original
        model=MarianMTModel.from_pretrained(str(MODEL),local_files_only=True).eval()
        return tokenizer,model
    except Exception as e: raise RuntimeError('本地翻译模型加载失败，请检查模型文件和依赖：'+str(e)) from e


def translate(text):
    if not has_chinese(text): return text
    tokenizer,model=load_model()
    import torch
    tokens=tokenizer(text,return_tensors='pt',truncation=False)
    if tokens['input_ids'].shape[1]>512: raise ValueError('文本过长，请缩短后翻译，避免静默截断。')
    with torch.inference_mode(): output=model.generate(**tokens,max_new_tokens=256,num_beams=4)
    return tokenizer.decode(output[0],skip_special_tokens=True)
