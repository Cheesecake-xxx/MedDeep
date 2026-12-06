"""MedDeep 统一产品入口；app.py / local_app.py 保留为历史兼容入口。"""
import json
import csv
from pathlib import Path
from time import perf_counter
from meddeep.i18n import ui as st
from meddeep.config import ROOT,configure_runtime
configure_runtime()
import numpy as np
import pandas as pd
import torch
from PIL import Image,ImageDraw
from meddeep.workspace import Workspace
from meddeep.storage import digest
from meddeep.visualization.responses import overlay,resize_crop_geometry
from meddeep.product import NAME,ENGLISH_NAME,apply_style,home,go
from meddeep.ui_theme import sidebar_brand,sidebar_status,model_card,card

st.set_page_config(page_title='MedDeep · Medical AI Studio',page_icon='🔬',layout='wide')
with st.sidebar: sidebar_brand()
st.sidebar.selectbox("Language / 语言", ["zh", "en"], format_func=lambda code: {"zh":"中文", "en":"English"}[code], key="language")
st.sidebar.caption("界面语言不改变模型查询，医学文本请使用英文。")
st.sidebar.caption("不清楚的地方，悬停或点击 ? 查看说明。")
apply_style()

@st.cache_resource(show_spinner=False,max_entries=2)
def workspace(device,library="demo",modality="all"): return Workspace(device,library,modality)

@st.cache_data
def read_report(path,mtime):
    return json.loads(Path(path).read_text(encoding='utf-8'))

def report(path):
    path=Path(path)
    return read_report(str(path),path.stat().st_mtime_ns) if path.exists() else None

@st.cache_data
def provenance(ids):
    path=ROOT/'data/phase2/metadata/license_information.csv'
    if not path.exists(): return {}
    with path.open(encoding='utf-8-sig',newline='') as f:
        return {r['ID']:r for r in csv.DictReader(f) if r['ID'] in ids}

page=st.sidebar.radio('工作台导航',['首页','统一检索','医学概念定位','细粒度交互','检索对比','模型中心','数据准备'],
    format_func=lambda name:'系统信息' if name=='数据准备' else name,key='nav')
with st.sidebar.expander('运行设置'):
    import os
    devices=['cpu']+(['cuda'] if torch.cuda.is_available() else [])
    initial=devices.index('cuda') if os.environ.get('MEDDEEP_DEVICE')=='cuda' and 'cuda' in devices else 0
    device=st.selectbox('推理设备',devices,index=initial,key='device')
with st.sidebar: sidebar_status(device,torch.cuda.is_available())
library_label=st.sidebar.selectbox('检索库',['快速演示 · 32','标准检索 · 1000','扩展检索 · 5000'],key='library_select')
library={'快速演示 · 32':'demo','标准检索 · 1000':'standard','扩展检索 · 5000':'extended'}[library_label]
modality_label=st.sidebar.selectbox('影像类型（由图注推断）',['全部','CT','MRI','X-ray','Ultrasound'],key='library_modality')
modality={'全部':'all','CT':'ct','MRI':'mri','X-ray':'xray','Ultrasound':'ultrasound'}[modality_label]
with st.sidebar.expander('使用指南',expanded=False):
    from meddeep.ui_help import help_text
    from meddeep.i18n import language
    guide_topics={
        '首页':['page_home','explore'],
        '统一检索':['task','budget','method','result'],
        '医学概念定位':['page_grounding','ground_concept','ground_boxes','region_metrics'],
        '细粒度交互':['token','fragment','matrix','maxsim'],
        '检索对比':['page_comparison','candidates','alpha'],
        '模型中心':['page_models','model_table','retrieval_metrics'],
        '数据准备':['runtime','data_sources'],
    }
    for number,topic in enumerate(guide_topics[page],1):
        st.write(str(number)+'. '+help_text(topic,language()))

if page=='首页':
    home(); st.stop()
st.title('MedDeep')
st.caption(NAME)
try:
    ws=workspace(device,library,modality)
except (ValueError,RuntimeError,OSError,KeyError) as error:
    if '当前库未找到符合该图像类型' in str(error):
        st.info(str(error));st.stop()
    st.warning('本地资源尚未准备完整，请先完成数据与模型准备。')
    st.write('基础检索：运行 scripts.download_model、scripts.prepare_data、scripts.build_index；区域功能还需要已训练的Phase3B资源。详见docs/setup.md。')
    with st.expander('查看具体原因'): st.code(str(error))
    st.stop()
rows=ws.base.records; ids=[r['id'] for r in rows]
sources=provenance(tuple(ids))
st.subheader('系统信息' if page=='数据准备' else page)
if page in {'细粒度交互','检索对比','模型中心','数据准备'}:
    st.caption(f'全局演示库：{len(rows)} 对 ROCOv2 图文 · 设备：{device} · NumPy 精确检索。NIH区域影像与正式检索实验均独立。')

def details(row,key):
    with st.expander('详情 · '+row['id']):
        image_path=ws.cfg['paths']['data']/row['image_path']
        st.image(str(image_path),use_container_width=True)
        st.download_button('保存当前图像',image_path.read_bytes(),file_name=image_path.name,key=key+'_save')
        st.write(row['caption']); st.caption('原始配对 ID：'+row['id'])
        st.write('医学概念 CUI：'+(', '.join(row['concepts']) or '未提供'))
        st.link_button('数据集来源',row['dataset_url'])
        source=sources.get(row['id'],{})
        link=row.get('paper_url') or source.get('Link')
        if link:
            st.link_button('来源论文',link)
            st.caption(source.get('Attribution') or row.get('paper_license') or '')
        else: st.caption('未提供逐图论文映射')
        st.caption(row['dataset_license'])
        st.json({'split':row['split'],'image_sha256':row['image_sha256'],'dataset_revision':row['dataset_revision']})

def cards(items,prefix):
    for i,row in enumerate(items):
        with card(f'result_{prefix}_{row["rank"]}'):
            st.markdown(f"**检索结果 #{row['rank']}**")
            st.image(str(ws.cfg['paths']['data']/row['image_path']),width=220)
            st.write(row['caption'])
            if 'global_score' in row:
                st.caption(f"Global {row['global_score']:.4f} · Local {row['local_score']:.4f}")
                st.caption(f"全局名次 {row['global_rank']} → 当前 {row['rank']}；变化 {row['rank_change']:+d}")
                if 'fusion_score' in row: st.caption(f"混合排序分数 {row['fusion_score']:.4f}（未校准）")
            else: st.caption(f"全局余弦：{row['score']:.4f}")
            details(row,f'{prefix}_{i}')

if page in ['统一检索','检索对比']:
    draft=st.session_state.get('search_draft',{'text':'Head CT demonstrating left parotiditis.','image':ids[0]})
    if draft['image'] not in ids: draft={**draft,'image':ids[0]}
    if 'candidates' in st.session_state and st.session_state['candidates']>min(100,len(rows)):
        st.session_state['candidates']=min(100,len(rows))
    st.caption(f'当前检索库：{len(rows)} 对 · NumPy 精确检索；影像类型来自图注文字推断。')
    mode_label=st.radio('检索任务',['文本搜图','图像搜文','图像搜图','图文联合检索'],horizontal=True,key='task')
    mode={'文本搜图':'text_to_image','图像搜文':'image_to_text','图像搜图':'image_to_image','图文联合检索':'image_text_to_image'}[mode_label]
    if page=='统一检索':
        with st.expander('演示场景一 · 四种检索怎么玩',expanded=False):
            st.write('选择上方任务，文本查询输入英文，图像查询从内置库选择。图文联合检索同时使用文字与图像；每次点击“开始检索”提交。结果可展开大图、原始配对与来源。')
            st.caption('已内置真实头部CT图文示例，无需上传。全局检索为默认，局部与融合仅供专业探索。')
    methods=['Global Retrieval','Local MaxSim（实验性）','Global + Local（实验性）'] if mode in {'text_to_image','image_to_text'} else ['Global Retrieval']
    from meddeep.translation import has_chinese,translate,translate_protected,validate,fixed_concept,REGISTRY
    query_language=st.selectbox('搜索语言',['自动识别','中文','English'],key='query_language')
    with st.expander('双语医学概念库',expanded=bool(st.session_state.get('concept_keep_open',False))):
        concept_choice=st.selectbox('医学概念',list(REGISTRY),format_func=lambda c:REGISTRY[c]['zh']+' · '+c,key='search_concept',on_change=lambda:st.session_state.update({'concept_keep_open':True}))
        concept_info=REGISTRY[concept_choice]
        st.caption('标准英文提示：'+concept_info['prompt']+' · '+('支持区域监督与全局检索' if 'region_supervised' in concept_info['functions'] else '仅支持全局检索'))
        if st.button('使用该概念',key='apply_concept'):
            st.session_state['concept_keep_open']=False
            st.session_state['search_draft']={'text':concept_info['prompt'],'image':draft['image']}
            st.session_state['search_text']=concept_info['prompt']
            st.rerun()
    with st.form('unified_query'):
        st.caption('支持中文或英文；中文翻译后需要确认。')
        text=st.text_input('英文医学文本',value=draft['text'],disabled=mode not in {'text_to_image','image_text_to_image'},key='search_text')
        image_id=st.selectbox('内置图像',ids,index=ids.index(draft['image']),key='search_image')
        k=st.slider('Top-K',1,20,5,key='budget')
        with st.expander('专业设置 · 模型与实验性排序',expanded=page=='检索对比'):
            method=st.selectbox('检索方式',methods,key='method')
            model_name=st.selectbox('全局模型',['Frozen BiomedCLIP','Phase 2 InfoNCE','Phase 2 Hard Negative'],disabled=method!='Global Retrieval' or page=='检索对比',key='global_model')
            candidates=st.slider('全局召回候选数',1,min(100,len(rows)),min(10,len(rows)),key='candidates')
            alpha=st.slider('融合中的全局权重 α',0.,1.,.75,.05,key='alpha')
            text_weight=st.slider('联合查询文字权重',0.,1.,.5,.05,disabled=mode!='image_text_to_image',key='joint_weight')
        submit=st.form_submit_button('开始检索',type='primary')
    if library!='demo': st.caption('扩展库的局部匹配仅在全局召回候选内计算。')
    if page=='检索对比' or method!='Global Retrieval':
        st.caption('局部匹配在演示库内排序；融合方法重排全局候选。两种方法仍处于实验阶段，分数未经校准。')
    if submit:
        st.session_state['search_draft']={'text':text,'image':image_id}
        st.session_state.pop('translation_pending',None)
        if mode in {'text_to_image','image_text_to_image'} and query_language=='English' and has_chinese(text):
            st.error('English 模式请使用英文；中文请切换到自动识别或中文。')
            submit=False
        if submit and mode in {'text_to_image','image_text_to_image'} and has_chinese(text):
            try:
                exact=fixed_concept(text)
                translation_result={'raw':None,'protected':exact,'concepts':[]} if exact else translate_protected(text)
                translated=translation_result['protected']
            except (RuntimeError,FileNotFoundError,ValueError) as error:
                translated=fixed_concept(text)
                translation_result={'raw':None,'protected':translated,'concepts':[]}
                if translated is None: st.error(str(error)+' 可直接输入八类固定中文概念，例如“肺结节”。')
                else: st.warning('本地翻译不可用，已使用固定概念词典；请确认译文。')
            if translated:
                st.session_state.pop('translation_edit',None)
                st.session_state['translation_pending']={'original':text,'translation':translated,'raw_translation':translation_result['raw'],'image':image_id,'mode':mode,'mode_label':mode_label,'k':k,'candidates':candidates,'alpha':alpha,'text_weight':text_weight,'method':method,'model_name':model_name,'page':page,'device':device,'library':library,'modality':modality}
            submit=False
    pending=st.session_state.get('translation_pending')
    if pending and pending['device']==device and pending.get('library','demo')==library and pending.get('modality','all')==modality:
        st.write('原始中文：'+pending['original'])
        st.write('机器原译：'+(pending['raw_translation'] or '固定概念词典映射（无需机器翻译）'))
        st.caption('已尝试保护医学术语；自动检查可能遗漏或误判，必须人工核对否定、位置、程度和不确定性。')
        edited=st.text_area('修改翻译后的英文表达',value=pending['translation'],key='translation_edit')
        for warning in validate(pending['original'],edited): st.warning(warning)
        if st.button('确认译文并执行检索',key='confirm_translation'):
            if not edited.strip() or has_chinese(edited): st.error('请填写不含中文的英文译文。')
            else:
                translation_audit={'original':pending['original'],'machine_raw':pending['raw_translation'],'protected_suggestion':pending['translation'],'user_confirmed':edited.strip()}
                text=edited.strip(); image_id=pending['image']; mode=pending['mode']; mode_label=pending['mode_label']; k=pending['k']; candidates=pending['candidates']; alpha=pending['alpha']; text_weight=pending['text_weight']; method=pending['method']; model_name=pending['model_name']; submit=True
                st.session_state.pop('translation_pending',None)
    if submit:
        try:
            with st.spinner('真实模型检索中；首次局部请求可能需要建立缓存…'):
                query_started=perf_counter()
                if page=='检索对比' and mode in {'text_to_image','image_to_text'} or method!='Global Retrieval':
                    result=ws.compare(mode,text,image_id,k,max(k,candidates),alpha)
                    selected={'Local MaxSim（实验性）':'Local MaxSim','Global + Local（实验性）':'Global + Local'}.get(method,'Global Retrieval')
                    payload={'comparison':result,'selected':selected,'model':'Frozen BiomedCLIP'}
                else:
                    name={'Frozen BiomedCLIP':'frozen','Phase 2 InfoNCE':'infonce','Phase 2 Hard Negative':'hard'}[model_name]
                    payload={'global':ws.search(name,mode,text,image_id,k,text_weight),'model':model_name}
                st.session_state['search_result']={**payload,'elapsed_seconds':perf_counter()-query_started,'context':{'text':text,'image_id':image_id,'mode':mode_label,'device':device,'library':library,'modality':modality,'k':k,'candidates':max(k,candidates),'alpha':alpha},'translation_audit':locals().get('translation_audit') if 'translation_audit' in locals() else None}
        except (ValueError,RuntimeError,OSError) as error:
            st.session_state.pop('search_result',None); st.error(str(error))
    result=st.session_state.get('search_result')
    if result and result['context']['device']==device and result['context'].get('library','demo')==library and result['context'].get('modality','all')==modality:
        st.divider(); st.caption('检索耗时：'+str(round(result.get('elapsed_seconds',0),3))+' 秒'); st.caption('本次检索：'+result['context']['mode']+' · '+(result['context']['text'] if result['context']['mode']=='文本搜图' else result['context']['image_id']))
        with st.expander('查看已提交的完整查询设置'): st.json(result['context'],help_topic='submitted_settings')
        if 'comparison' in result:
            st.caption('基础模型：'+result['model'])
            if page=='检索对比':
                st.info('同一查询下比较三种排序方式。')
                for column,(label,items) in zip(st.columns(3),result['comparison'].items()):
                    with column: st.markdown('### '+label); cards(items,label)
            else: cards(result['comparison'][result['selected']],'single_local')
        else:
            st.caption('模型：'+result['model'])
            columns=st.columns(2)
            for i,item in enumerate(result['global']['results']):
                with columns[i%2]: cards([item],f'single_global_{i}')
    elif not submit:
        st.markdown('<div class="meddeep-empty">准备好探索了吗？输入英文医学文本或选择内置图像，点击“开始检索”。</div>',unsafe_allow_html=True,help_topic='submit_search')
    if page=='统一检索':
        with st.expander('局部区域检索 ROI'):
            st.caption('选择内置图像和原图坐标，裁剪后使用原始 BiomedCLIP 编码；结果表示相似性。')
            roi_id=st.selectbox('ROI 内置图像',ids,key='roi_image')
            roi_row=rows[ws.base.id_to_position[roi_id]]
            with Image.open(ws.cfg['paths']['data']/roi_row['image_path']) as source:
                roi_original=source.convert('RGB');width,height=roi_original.size
                x_range=st.slider('水平范围（原图像素）',0,width,(0,width),key='roi_x_'+roi_id)
                y_range=st.slider('垂直范围（原图像素）',0,height,(0,height),key='roi_y_'+roi_id)
                box=(x_range[0],y_range[0],x_range[1],y_range[1])
                if box[0]<box[2] and box[1]<box[3]:
                    preview=roi_original.copy();ImageDraw.Draw(preview).rectangle(box,outline='#00DD77',width=max(2,width//250))
                    roi_columns=st.columns(2);roi_columns[0].image(preview,caption='原图及 ROI',use_container_width=True);roi_columns[1].image(roi_original.crop(box),caption='ROI 裁剪预览',use_container_width=True)
                    st.caption('原图坐标 (x0, y0, x1, y1)：'+str(box))
                    if st.button('开始 ROI 检索',key='roi_submit'):
                        from meddeep.roi_search import roi_retrieval
                        try:
                            with st.spinner('编码局部区域并检索…'):
                                st.session_state['roi_result']={'data':roi_retrieval(ws,roi_id,box,k),'library':library,'modality':modality,'device':device}
                        except (ValueError,RuntimeError,OSError) as error:st.error(str(error))
                else:st.warning('ROI 宽度和高度必须大于零。')
            rr=st.session_state.get('roi_result')
            if rr and rr['library']==library and rr['modality']==modality and rr['device']==device:
                data=rr['data'];st.caption('已提交 ROI：'+str(data['box'])+' · 耗时 '+str(round(data['seconds'],3))+' 秒')
                for pair in [[('全图查询：相关图像','full_images'),('局部查询：相关图像','roi_images')],[('全图查询：相关图注','full_texts'),('局部查询：相关图注','roi_texts')]]:
                    for column,(title,key) in zip(st.columns(2),pair):
                        with column:
                            st.markdown('#### '+title)
                            for item in data[key]:
                                st.image(str(ws.cfg['paths']['data']/item['image_path']),width=180)
                                st.write(item['caption'])
                                st.caption('#'+str(item['rank'])+' · '+str(round(item['score'],4))+' · '+item['id'])
                                st.caption('来源：'+item['dataset_url'])


elif page=='细粒度交互':
    st.caption('演示场景二 · 修改英文文本，选择Token或片段，观察真实响应变化。')
    st.button('查看两阶段检索对比',on_click=go,args=('检索对比',))
    st.warning('这里展示未经区域标注验证的局部相似度响应，不用于临床诊断。')
    draft=st.session_state.get('inspect_draft',{'text':'Head CT demonstrating left parotiditis.','image':ids[0]})
    if draft['image'] not in ids: draft={**draft,'image':ids[0]}
    with st.form('inspect_form'):
        selected=st.selectbox('内置图像',ids,index=ids.index(draft['image']),key='inspect_image')
        text=st.text_area('英文文本或片段（保留否定词）',value=draft['text'],key='inspect_text')
        clicked=st.form_submit_button('计算细粒度交互',type='primary')
    if clicked:
        st.session_state['inspect_draft']={'text':text,'image':selected}
        try:
            with st.spinner('读取缓存并计算真实 Token-Patch 响应…'):
                st.session_state['inspection']={**ws.inspect(selected,text),'input_text':text,'device':device,'library':library,'modality':modality}
        except (ValueError,RuntimeError,OSError) as error: st.session_state.pop('inspection',None); st.error(str(error))
    r=st.session_state.get('inspection')
    if r and r['device']==device and r.get('library','demo')==library and r.get('modality','all')==modality:
        st.caption('当前已提交：'+r['row']['id']+' · '+r['input_text'])
        matrix=r['matrix']; tokens=r['query']['tokens']; identity=digest({'id':r['row']['id'],'text':r['input_text'],'device':device})[:12]
        labels=['整体文本']+[f'{i}: {t}' for i,t in enumerate(tokens)]
        token=st.radio('点击 Token',labels,horizontal=True,key='token_'+identity)
        fragment=st.multiselect('文本片段：多选 Token 查看联合响应',range(len(tokens)),format_func=lambda i:f'{i}: {tokens[i]}',key='fragment_'+identity)
        chosen=fragment or ([int(token.split(':')[0])] if token and token!='整体文本' else list(range(len(tokens))))
        values=matrix[chosen].mean(0).reshape(14,14)
        opacity=st.slider('热图透明度',0.,1.,.45,.05,key='heat_alpha')
        with Image.open(ws.cfg['paths']['data']/r['row']['image_path']) as source:
            original=source.convert('RGB'); blended,_=overlay(original,values,opacity)
            g=resize_crop_geometry(original.width,original.height)
            crop=original.resize(tuple(g['resized_size']),Image.Resampling.BICUBIC).crop((g['crop_left'],g['crop_top'],g['crop_left']+224,g['crop_top']+224))
            draw=ImageDraw.Draw(crop)
            for point in range(0,225,16): draw.line((point,0,point,223),fill='#38BDF8'); draw.line((0,point,223,point),fill='#38BDF8')
            patch=int(matrix[chosen].mean(0).argmax()); y,x=divmod(patch,14); draw.rectangle((x*16,y*16,x*16+15,y*16+15),outline='#FF4040',width=3)
            columns=st.columns(3)
            columns[0].image(original,caption='原图保留',use_container_width=True)
            columns[1].image(crop,caption=f'224×224 / 14×14 网格 · 最大响应 Patch {patch}',use_container_width=True)
            columns[2].image(blended,caption='原图坐标响应；裁剪外区域不染色',use_container_width=True)
        st.write({'整句全局余弦':round(r['global_score'],4),'整句文本→图像 MaxSim':round(r['local_score'],4),
                  '当前片段 MaxSim':round(float(matrix[chosen].max(-1).mean()),4)},help_topic='maxsim')
        st.caption('全局与局部分数未校准；不能比较绝对数值。颜色固定映射 [-1,1]。')
        st.dataframe(pd.DataFrame({'Token':tokens,'字符区间':[str(x.tolist()) for x in r['query']['offsets']],
            '最佳 Patch':r['token_best_patch'],'行':r['token_best_patch']//14,'列':r['token_best_patch']%14}),hide_index=True,help_topic='token_table')
        with st.expander('完整 Token-Patch 相似度矩阵',expanded=True):
            frame=pd.DataFrame(matrix,index=[f'{i}:{t}' for i,t in enumerate(tokens)])
            st.dataframe(frame.style.background_gradient(cmap='coolwarm',axis=None,vmin=-1,vmax=1),help_topic='matrix')
        with st.expander('每个 Patch 的最佳 Token'): st.dataframe(pd.DataFrame(r['patch_best_token'].reshape(14,14)),help_topic='patch_token_table')

elif page=='医学概念定位':
    from meddeep.grounding_ui import render
    try: render(device,ws)
    except (ValueError,RuntimeError,OSError,KeyError) as error:
        st.warning('区域资源未就绪或读取失败。请核对本地数据与Phase3B权重；若显存不足，可在侧栏切换CPU。')
        with st.expander('查看原因与准备说明'):
            st.code(str(error)); st.write('参见docs/setup.md中的区域数据与权重准备。')

elif page=='模型中心':
    st.caption('产品检索支持三种库和 ROI 裁剪编码；14 类概念用于全局检索，其中八类支持区域监督响应。')
    st.info('默认使用原始 BiomedCLIP；区域监督模型支持八类医学概念。各阶段的评价结果见下方。')
    if ws.base.encoder is None and st.button('核实本地基础模型参数量'): ws.query('Chest X-ray.')
    parameter_count=sum(p.numel() for p in ws.base.encoder.model.parameters()) if ws.base.encoder else '尚未加载，点击上方统计'
    model_summaries=[('Frozen BiomedCLIP','预训练双塔',str(parameter_count)+' 基础参数','冻结 · 默认全局检索'),
        ('Phase 2 InfoNCE','自主训练 · 全局头','525,825 可训练参数','7轮 · 最佳第2轮 · 未超过Frozen'),
        ('Phase 2 Hard Negative','自主训练 · 全局头','525,825 可训练参数','7轮 · Train-only困难负例 · 未超过Frozen'),
        ('Phase 3A Local MaxSim','细粒度匹配','新增可训练参数 0','实验性 · 无区域监督 · 未证明可靠检索增量')]
    for start in range(0,len(model_summaries),2):
        for column,summary in zip(st.columns(2),model_summaries[start:start+2]):
            with column: model_card(*summary)
    st.dataframe([{'模型':'Frozen BiomedCLIP','结构':'PubMedBERT + ViT / 512维','参数量':str(parameter_count),'状态':'冻结，默认'},
        {'模型':'Phase 2 InfoNCE','结构':'双残差 512→256→512','参数量':'525,825 可训练参数','状态':'7轮，最佳第2轮'},
        {'模型':'Phase 2 Hard Negative','结构':'同上 + train-only top4 negatives','参数量':'525,825 可训练参数','状态':'7轮，最佳第2轮'},
        {'模型':'Phase 3A Local MaxSim','结构':'预训练投影外推 + Token/Patch MaxSim','参数量':'新增可训练参数 0','状态':'实验性，无区域监督训练'}],hide_index=True,help_topic='model_table')
    metrics=[]
    for variant in ['frozen','infonce','hard']:
        for split in ['validation','test']:
            name='baseline_validation' if variant=='frozen' and split=='validation' else variant+'_'+split
            r=report(ROOT/'outputs/phase2'/f'{name}.json')
            if r:
                for direction,m in r['metrics'].items(): metrics.append({'模型':variant,'划分':split,'方向':direction,'候选数':r['count'],**{k:m[k] for k in ['recall@1','recall@5','recall@10','mrr']}})
    r=report(ROOT/'outputs/phase3a/validation_results.json')
    if r:
        for d,entries in r['methods'].items():
            for name in ['local_full',r['best_nontrivial_fusion']]: metrics.append({'模型':name,'划分':'validation','方向':d,'候选数':r['count'],**entries[name]['metrics']})
    st.dataframe(metrics,hide_index=True,help_topic='retrieval_metrics')
    region_run=report(ROOT/'outputs/phase3b/alignment/run.json')
    region_eval=report(ROOT/'outputs/phase3b/evaluation.json')
    if region_run and region_eval:
        model_card('Phase 3B Local Alignment','自主训练 · 区域双头',f"{region_run['parameter_count']:,} 可训练参数",
            f"实际{region_run['epochs']}轮 · 最佳{region_run['best_epoch']}轮 · 八类固定概念，非开放词汇定位")
        st.markdown('### Phase 3B 区域监督模型')
        st.write({'架构':'冻结BiomedCLIP + 独立Text/Patch 768→256→128','可训练参数':region_run['parameter_count'],
            '实际轮数':region_run['epochs'],'最佳轮数':region_run['best_epoch'],'状态':'8类概念提示，非开放词汇定位'},help_topic='model_grounding')
        st.dataframe([{'划分':split,'方法':name,**entry['overall']} for split,data in region_eval['results'].items() for name,entry in data['methods'].items()],hide_index=True,help_topic='region_metrics')
    for variant in ['infonce','hard']:
        h=report(ROOT/'outputs/phase2'/variant/'history.json')
        if h:
            with st.expander('真实训练记录 · '+variant): st.line_chart(pd.DataFrame(h)[['epoch','train_loss','validation_loss']].set_index('epoch'))

else:
    import platform
    with card('system_runtime'):
        st.markdown('### 运行环境')
        for column,label,value in zip(st.columns(3),['Python','推理设备','PyTorch'],[platform.python_version(),device.upper(),torch.__version__]):
            column.metric(label,value)
        st.caption('系统：'+platform.system()+' · GPU：'+(torch.cuda.get_device_name(0) if torch.cuda.is_available() else '当前环境未启用CUDA；CPU路径可用'))
    with card('system_sources'):
        st.markdown('### 数据与模型来源')
        st.write('全局检索：真实ROCOv2演示库；区域响应：NIH胸片框子集。基础模型来自Microsoft官方BiomedCLIP，权重与来源版本保持原配置。')
    if (ROOT/'outputs/phase3b/data_audit.json').exists():
        st.success('NIH公开框子集已核验：880张影像 / 984框；自定义患者级定位划分，与NIH官方分类协议不同。')
        st.link_button('NIH官方数据','https://nihcc.app.box.com/v/ChestXray-NIHCC')
    st.info('MS-CXR与CheXlocalize仍未取得经验证的完整授权文件；未以它们生成训练或定位结果。')
    st.markdown('**MS-CXR**：需要 PhysioNet 认证、CITI 培训、MS-CXR DUA，以及对应 MIMIC-CXR/JPG 影像访问。')
    st.link_button('MS-CXR 官方访问条件','https://physionet.org/content/ms-cxr/1.1.0/')
    st.markdown('**CheXlocalize**：经 Stanford 官方门户完成当前授权和条款手续；使用类别提示与分割，不冒称自由短语框标注。')
    st.link_button('Stanford 官方数据入口','https://aimi.stanford.edu/datasets/chexlocalize')
    st.write('已准备 COCO 框解析、外部患者映射检查、患者级划分校验、多边形/RLE解析和裁剪映射。真实私有文件兼容性仍待合法获取后验收。')
    st.caption('完整操作与限制见 docs/phase3b_data_readiness.md。无需在聊天中发送密码或账号凭据。')
