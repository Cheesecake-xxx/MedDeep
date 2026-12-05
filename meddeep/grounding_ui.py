"""区域响应页面，按需导入；不改原全局工作流。"""
import json
import numpy as np
import pandas as pd
from PIL import Image,ImageDraw
from meddeep.i18n import ui as st
from meddeep.config import ROOT
from meddeep.grounding_service import GroundingService
from meddeep.visualization.responses import overlay
from meddeep.storage import file_sha256
from meddeep.ui_theme import feature_heading


@st.cache_resource(show_spinner=False)
def grounding(device,checkpoint_sha,_workspace):
    service=GroundingService(device,_workspace.base.encoder)
    if service.sha!=checkpoint_sha: raise ValueError('checkpoint载入期间发生变化')
    return service


def render(device,workspace):
    st.warning('八类医学概念提示的实验性区域响应；不是任意短语或开放词汇定位，不用于诊断。框内也不等于逐像素病变。')
    evaluation=ROOT/'outputs/phase3b/evaluation.json'
    if not evaluation.exists(): st.info('区域模型尚未完成独立测试，当前不展示未验收的模型。'); return
    service=grounding(device,file_sha256(ROOT/'checkpoints/phase3b/alignment/best.pt'),workspace)
    if workspace.base.encoder is not None: service.store.encoder=workspace.base.encoder
    e=json.loads(evaluation.read_text(encoding='utf-8')); methods=e['results']['test']['methods']
    a=methods['phase3a_pretrained']['overall']; b=methods['phase3b_supervised']['overall']
    st.caption('演示场景三 · 对照人工标注，观察医学概念区域响应。示例不代表总体性能。')
    if b['pointing']<=a['pointing'] or b['mass_in_box_union']<=a['mass_in_box_union']:
        st.error('当前独立测试未证明两项主要响应指标均改善；保留真实结果，不宣传为成功的定位模型。')
    def choose_case():
        name=st.session_state['ground_demo']
        presets={'成功案例 · 心脏增大':('00000398_003','Cardiomegaly'),
                 '失败案例 · 肺不张':('00000147_001','Atelectasis'),
                 '退化案例 · 胸腔积液':('00025787_027','Effusion')}
        if name in presets:
            image,concept=presets[name]
            st.session_state.update({'ground_partition':'test','ground_image':image,'ground_concept':concept})
    feature_heading('影像与医学概念','focus')
    st.selectbox('内置演示',['自由选择','成功案例 · 心脏增大','失败案例 · 肺不张','退化案例 · 胸腔积液'],key='ground_demo',on_change=choose_case)
    with st.expander('专业设置 · 数据划分'):
        partition=st.selectbox('区域案例划分',['test','validation','train'],key='ground_partition')
    rows=[r for r in service.records.values() if r['split']==partition]
    image_id=st.selectbox('内置胸片',[r['image_id'] for r in rows],key='ground_image')
    row=service.records[image_id]; marked=sorted({b['label'] for b in row['bboxes']})
    st.caption('该图已有框类别：'+', '.join(marked)+'；其他类别未标注不能解释为不存在。')
    concepts=marked+[c for c in service.config['prompts'] if c not in marked]
    from meddeep.translation import CONCEPTS
    concept=st.selectbox('支持的医学概念',concepts,format_func=lambda c: c+' · '+CONCEPTS[c][0],key='ground_concept')
    per_concept=methods['phase3b_supervised']['per_concept'][concept]
    st.caption('固定英文类别提示：'+service.config['prompts'][concept]+'（不是医生原始报告）。')
    with st.spinner('读取冻结特征与真实模型响应…'): result=service.inspect(image_id,concept)
    if workspace.base.encoder is None and service.store.encoder is not None: workspace.base.encoder=service.store.encoder
    tokens=result['tokens'].tolist()
    with st.expander('专业探索 · Token与局部交互'):
        selected=st.radio('区域模型 Token',['整体概念']+[f'{i}: {t}' for i,t in enumerate(tokens)],horizontal=True,key='ground_token_'+image_id+'_'+concept)
    index=None if selected=='整体概念' else int(selected.split(':')[0])
    feature_heading('区域响应对照','compare')
    opacity=st.slider('区域响应透明度',0.,1.,.45,.05,key='ground_opacity')
    draw_boxes=st.checkbox('显示该概念的人工标注框',value=True,key='ground_boxes')
    cols=st.columns(3)
    with Image.open(ROOT/'data/phase3b'/row['image_path']) as image:
        original=image.convert('RGB')
        responses=[original]
        for name in ['baseline_matrix','trained_matrix']:
            matrix=result[name]; values=matrix.mean(0) if index is None else matrix[index]
            array,_=overlay(original,values.reshape(14,14),opacity); responses.append(Image.fromarray(array))
        if draw_boxes:
            for frame in responses:
                draw=ImageDraw.Draw(frame)
                for x,y,w,h in result['boxes']: draw.rectangle((x,y,x+w,y+h),outline='#00FF77',width=4)
        for col,frame,label in zip(cols,responses,['原图 / 人工框','Phase 3A 未监督响应','Phase 3B 区域监督响应']): col.image(frame,caption=label,use_container_width=True)
    if not result['boxes']: st.info('该图没有当前概念的框标注，不能评价此概念的定位对错；不将其当作阴性。')
    st.caption('色阶固定为余弦[-1,1]，两种投影的分数未经校准；颜色不能作为跨模型置信度比较。')
    with st.expander('Token-Patch 匹配过程'):
        columns=st.columns(2)
        for col,key,label in zip(columns,['baseline_matrix','trained_matrix'],['Phase3A','Phase3B']):
            with col:
                matrix=result[key]; st.write(label)
                st.dataframe(pd.DataFrame({'Token':tokens,'最佳Patch':matrix.argmax(-1),'峰值':matrix.max(-1)}),hide_index=True,help_topic='region_token_table')
                st.dataframe(pd.DataFrame(matrix,index=[f'{i}:{t}' for i,t in enumerate(tokens)]).style.background_gradient(cmap='coolwarm',axis=None,vmin=-1,vmax=1),help_topic='matrix')
    with st.expander('独立测试真实指标与模型版本'):
        st.caption(f"该类别独立Test：{per_concept['count']}个标注对，Pointing {per_concept['pointing']:.1%}；不是当前影像的诊断置信度。")
        st.caption(f"患者 {row['patient_id']} · 自定义 {row['split']} · 来源 NIH 官方分类test · 影像1024×1024 JPEG镜像")
        if result['boxes']:
            st.dataframe([{'方法':name,**values} for name,values in result['metrics'].items()],hide_index=True,help_topic='region_metrics')
            st.caption('Pointing为峰值Patch中心命中真值框；没有预测框，不计算BBox IoU。框内响应质量与top20区域覆盖不是诊断准确率。')
        st.json({'checkpoint_sha256':result['checkpoint_sha256'],'best_epoch':e['best_epoch'],'test':{k:v['overall'] for k,v in methods.items()},'center_pointing':e['results']['test']['center_pointing']})
    st.caption('数据：NIH Clinical Center；Wang et al., CVPR 2017。')
    st.link_button('NIH官方来源','https://nihcc.app.box.com/v/ChestXray-NIHCC')
    st.link_button('原始论文','https://arxiv.org/abs/1705.02315')
