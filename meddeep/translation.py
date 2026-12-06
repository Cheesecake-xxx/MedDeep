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
# 词典仅用于可复核的术语替换；不对无关的“肿块/结节”等泛词擅自加肺部。
CONCEPTS.update({'Atelectasis':('肺不张','肺萎陷','肺叶不张'), 'Cardiomegaly':('心脏增大','心影增大','心脏扩大'),
 'Effusion':('胸腔积液','胸水','胸膜腔积液'), 'Infiltration':('肺浸润','肺部浸润','肺部浸润影'),
 'Mass':('肺部肿块','肺肿块','肺内肿块'), 'Nodule':('肺结节','肺部结节','肺内结节'),
 'Pneumonia':('肺炎','肺部炎症'), 'Pneumothorax':('气胸','胸膜腔积气')})
ENGLISH_TERMS={'Atelectasis':('atelectasis','lung collapse'), 'Cardiomegaly':('cardiomegaly','cardiac enlargement','enlarged heart'),
 'Effusion':('pleural effusion','pleural fluid'), 'Infiltration':('pulmonary infiltration','lung infiltrate','pulmonary infiltrate'),
 'Mass':('pulmonary mass','lung mass'), 'Nodule':('pulmonary nodule','lung nodule'),
 'Pneumonia':('pneumonia',), 'Pneumothorax':('pneumothorax',)}

# 额外六类仅用于全局检索；不改变八类区域监督模型。
CONCEPTS.update({'Consolidation':('肺实变','实变'), 'Edema':('肺水肿',),
 'Emphysema':('肺气肿',), 'Fibrosis':('肺纤维化',),
 'Pleural Thickening':('胸膜增厚','胸膜肥厚'), 'Hernia':('疝','疝气','膈疝')})
PROMPTS.update({'Consolidation':'Pulmonary consolidation','Edema':'Pulmonary edema',
 'Emphysema':'Pulmonary emphysema','Fibrosis':'Pulmonary fibrosis',
 'Pleural Thickening':'Pleural thickening','Hernia':'Hernia'})
ENGLISH_TERMS.update({'Consolidation':('consolidation',),'Edema':('edema','oedema'),
 'Emphysema':('emphysema',),'Fibrosis':('fibrosis','fibrotic'),
 'Pleural Thickening':('pleural thickening','thickened pleura'),'Hernia':('hernia','herniation')})
REGISTRY={key:{'zh':aliases[0],'en':key,'aliases':aliases,'english_aliases':ENGLISH_TERMS[key],
 'prompt':PROMPTS[key],'functions':['global_retrieval','region_supervised'] if key in {'Atelectasis','Cardiomegaly','Effusion','Infiltration','Mass','Nodule','Pneumonia','Pneumothorax'} else ['global_retrieval'],
 'source':'NIH ChestX-ray14 class names; regional annotations only for original eight'} for key,aliases in CONCEPTS.items()}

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
    checks=[(('不能排除','不排除'),r'\b(cannot|can not|could not)\b.{0,40}\b(exclud(?:e|ed)|rule(?:d)? out)\b|\b(possible|may|might)\b','不能排除的不确定性'),
            (('无','没有','未见','否认','阴性'),r'\b(no|not|without|negative|absence|absent|denies)\b','否定词'),
            (('左','左侧'),r'\bleft\b','左侧'),(('右','右侧'),r'\bright\b','右侧'),
            (('轻度','轻微'),r'\b(mild|slight|minimal)\b','轻度'),(('重度','严重'),r'\b(severe|marked|significant)\b','重度'),
            (('中度',),r'\b(moderate|moderately)\b','中度'),
            (('双肺','双侧'),r'\b(bilateral|bilaterally|both|two lungs)\b','双侧'),
            (('疑似','可能','考虑'),r'\b(possible|possibly|suspected|suspect|may|might|suggest|consider|likely)\b','不确定性'),
            (('上叶',),r'\b(upper|superior)\b','上叶'),(('下叶',),r'\b(lower|inferior)\b','下叶')]
    for needles,pattern,label in checks:
        if any(n in source for n in needles) and not re.search(pattern,lower): warnings.append(f'可能遗漏{label}，请核对。')
    for key,aliases in CONCEPTS.items():
        if any(alias in source for alias in aliases):
            terms=ENGLISH_TERMS[key]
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


def translate_protected(source, raw=None):
    """对命中词做分段翻译并拼接标准术语，保留未保护的机器原译供对照。

    分段可能破坏上下文和语序，不保证否定的作用范围；必须人工确认。
    """
    raw = translate(source) if raw is None else raw
    aliases=sorted(((alias,key) for key,values in CONCEPTS.items() for alias in values),key=lambda x:len(x[0]),reverse=True)
    lookup=dict(aliases); pattern=re.compile('|'.join(re.escape(alias) for alias,_ in aliases))
    matches=list(pattern.finditer(source))
    if not matches: return {'raw':raw,'protected':raw,'concepts':[]}
    pieces=[]; concepts=[]; last=0
    for match in matches:
        part=source[last:match.start()]
        if part.strip(): pieces.append(translate(part) if has_chinese(part) else part)
        key=lookup[match.group()];pieces.append(PROMPTS[key]);concepts.append(key);last=match.end()
    part=source[last:]
    if part.strip():pieces.append(translate(part) if has_chinese(part) else part)
    candidate=' '.join(p.strip() for p in pieces if p.strip())
    return {'raw':raw,'protected':candidate,'concepts':concepts}
