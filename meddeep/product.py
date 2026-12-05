"""最终产品的导航、演示与视觉样式；不参与模型计算。"""
from meddeep.i18n import ui as st
from meddeep.ui_theme import inject_theme,feature_heading,card,icon,theme
from meddeep.i18n import language
from meddeep.ui_help import help_markup,topic_for_label
from meddeep.config import ROOT
import json
from html import escape

NAME='基于视觉语言模型与细粒度跨模态对齐的医学多模态智能系统'
ENGLISH_NAME='Medical Multimodal Intelligence System with Fine-grained Vision-Language Alignment'


def apply_style():
    inject_theme()


def go(page:str,**state):
    for key,value in state.items(): st.session_state[key]=value
    st.session_state['nav']=page


def home():
    st.markdown('<div class="md-topbar md-home-canvas"><div><div class="md-topbar-title">工作台概览</div><div class="md-topbar-sub">MEDDEEP / MEDICAL MULTIMODAL INTELLIGENCE</div></div><div class="md-topbar-badge"><span class="md-status-dot"></span>本地 AI 工作空间</div></div>',unsafe_allow_html=True)
    hero,overview=st.columns([3.15,1.05],gap='medium')
    with hero:
        with st.container(key='md_hero_panel'):
            st.markdown('''<div class="md-hero"><div class="md-eyebrow">MEDICAL VISION · LANGUAGE · ALIGNMENT</div>
                <h1>让医学图像与文字<br>在语义空间相遇。</h1>
                <p class="md-intro">探索医学视觉语言模型，连接医学图像与文本的语义空间。</p>
                <p class="md-hero-disclosure">AI生成的装饰插画 · 非医学影像或模型响应</p></div>''',unsafe_allow_html=True,help_topic='page_home')
            st.button('开始探索',type='primary',on_click=go,args=('统一检索',),key='hero_enter_search',help_topic='page_search')
    with overview:
        cfg=ROOT/'configs/phase3b.json'
        count=len(json.loads(cfg.read_text(encoding='utf-8'))['prompts']) if cfg.exists() else None
        cards=[]
        summaries=[('检索任务类型','4','文字、图像及联合查询','search','task'),
            ('支持的医学概念',str(count) if count is not None else '—','固定类别提示 · 区域响应','focus','ground_concept'),
            ('工作台页面',str(len(theme()['navigation'])),'从检索到细粒度探索','grid','nav'),
            ('当前推理设备',st.session_state.get('device','cpu').upper(),'本机运行 · 无需上传','studio','device')]
        for label,value,detail,symbol,topic in summaries:
            cards.append('<div class="md-overview-stat"><div><div class="md-stat-label">'+escape(label)+'</div><div class="md-stat-value">'+escape(value)+'</div><div class="md-stat-detail">'+escape(detail)+'</div></div><div><span class="md-stat-symbol">'+icon(symbol)+'</span>'+'</div></div>')
        st.markdown('<div class="md-overview-stack">'+''.join(cards)+'</div>',unsafe_allow_html=True)
    st.markdown('<div class="md-section-kicker">YOUR MEDICAL AI TOOLKIT</div>',unsafe_allow_html=True)
    left,right=st.columns(2)
    with left:
        with card('home_search'):
            feature_heading('多模态智能检索','search',show_help=False)
            st.write('文字、图像或图文联合查询，浏览原始配对、相关影像与数据来源。')
            st.button('进入多模态检索',type='primary',on_click=go,args=('统一检索',),use_container_width=True)
    with right:
        with card('home_grounding'):
            feature_heading('医学概念定位','focus',show_help=False)
            st.write('选择内置胸片和支持的概念，对照训练前后响应与人工区域标注。')
            st.button('进入医学概念定位',on_click=go,args=('医学概念定位',),use_container_width=True)
    st.markdown('### 专业探索')
    for column,(title,page,name) in zip(st.columns(4),[
            ('细粒度交互','细粒度交互','grid'),('检索对比','检索对比','compare'),
            ('模型中心','模型中心','model'),('系统信息','数据准备','info')]):
        with column:
            with card('home_explore_'+page):
                feature_heading(title,name,show_help=False)
                st.button('进入',key='explore_open_'+page,on_click=go,args=(page,),use_container_width=True,help_topic=topic_for_label(page))
    st.markdown('### 内置演示')
    columns=st.columns(3)
    descriptions=[('01 · 多模态检索','四种查询模式，跟随内置真实配对体验完整检索流程。','开始检索演示','统一检索',{'task':'文本搜图','search_result':None}),
        ('02 · 细粒度交互','修改英文文本，查看Token、Patch、MaxSim与两阶段排序。','开始交互演示','细粒度交互',{'inspect_text':'No pleural effusion or pneumothorax.'}),
        ('03 · 医学概念定位','查看独立测试中的成功与失败案例，切换支持的医学概念。','开始定位演示','医学概念定位',{})]
    for col,(title,description,label,page,state) in zip(columns,descriptions):
        with col:
            with card('home_demo_'+page):
                feature_heading(title,{'统一检索':'search','细粒度交互':'grid','医学概念定位':'focus'}[page],show_help=False); st.write(description)
                st.button(label,on_click=go,args=(page,),kwargs=state,use_container_width=True)
    st.caption('研究与教学用途，不用于临床诊断。仅支持八类固定概念的实验性区域响应；示例不代表总体模型性能。')
    with st.expander('专业探索与模型说明'):
        st.write('细粒度交互和检索对比页保留完整算法过程；模型中心展示真实参数、训练记录与评价结果，包括没有取得提升的实验。')
        st.button('查看模型中心',on_click=go,args=('模型中心',))
