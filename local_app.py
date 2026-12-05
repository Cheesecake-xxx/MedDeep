"""独立诊断工作台；保留 app.py 和所有原始检索行为。"""
import streamlit as st
from meddeep.config import load_config,configure_runtime
configure_runtime()
import numpy as np
import torch
from PIL import Image
from meddeep.models.local_features import LocalFeatureStore
from meddeep.storage import read_manifest
from meddeep.retrieval.late_interaction import interaction
from meddeep.visualization.responses import overlay

st.set_page_config(page_title='MedDeep 局部响应诊断',layout='wide')
st.title('Token–Patch 局部响应诊断')
st.warning('未经过医学区域标注验证的局部相似度响应，不是病灶定位，也不是诊断依据。预训练全局投影未经过专门局部对齐训练。')
cfg=load_config()
@st.cache_resource
def store(): return LocalFeatureStore(load_config())
rows=read_manifest(cfg['paths']['data']/'train/manifest.jsonl')
index=st.selectbox('内置真实图像',range(len(rows)),format_func=lambda i:rows[i]['id'])
text=st.text_input('英文文本',rows[index]['caption'])
if st.button('计算真实局部响应'):
    try:
        feature=store().get_many([rows[index]])[0]
        query=store().encode_query(text)
        with torch.inference_mode():
            q=torch.tensor(query['text'][None]); result=interaction(q,torch.tensor(feature['patch'][None]),torch.ones(q.shape[:2],dtype=torch.bool))
        st.session_state['local_result']={'query':query,'matrix':result['matrix'][0].numpy(),
            'text_score':result['text_to_image'].item(),'image_score':result['image_to_text'].item(),'row':rows[index]}
    except ValueError as error: st.error(str(error))
if 'local_result' in st.session_state:
    r=st.session_state['local_result']; matrix=r['matrix']; tokens=r['query']['tokens']
    st.caption('当前响应对应 '+r['row']['id']+'；若改动输入，请重新计算。')
    token=st.selectbox('响应 Token',['整体文本']+[f'{i}: {t}' for i,t in enumerate(tokens)])
    values=matrix.mean(0) if token=='整体文本' else matrix[int(token.split(':')[0])]
    alpha=st.slider('响应叠加透明度',0.,1.,.45)
    with Image.open(cfg['paths']['data']/r['row']['image_path']) as image:
        original=image.convert('RGB'); blended,heat=overlay(original,values.reshape(14,14),alpha)
        left,right=st.columns(2); left.image(original,caption='原图保留'); right.image(blended,caption='局部相似度响应；裁剪外区域未着色')
    st.write({'Text-to-Image MaxSim':r['text_score'],'Image-to-Text MaxSim':r['image_score']})
    import pandas as pd
    st.dataframe(pd.DataFrame(matrix,index=[f'{i}: {t}' for i,t in enumerate(tokens)]).style.background_gradient(cmap='coolwarm',axis=None,vmin=-1,vmax=1),row_height=24)
    st.caption('矩阵行对应下列 WordPiece，列 k=row×14+col。颜色固定映射余弦 [-1,1]，未逐图放大。')
    st.write(tokens.tolist())
    st.dataframe(values.reshape(14,14))
