"""最终产品的导航、演示与视觉样式；不参与模型计算。"""
from meddeep.i18n import ui as st
from meddeep.ui_theme import inject_theme,feature_heading,card

NAME='基于视觉语言模型与细粒度跨模态对齐的医学多模态智能系统'
ENGLISH_NAME='Medical Multimodal Intelligence System with Fine-grained Vision-Language Alignment'


def apply_style():
    inject_theme()


def go(page:str,**state):
    for key,value in state.items(): st.session_state[key]=value
    st.session_state['nav']=page


def home():
    st.markdown('''<div class="md-hero"><div class="md-eyebrow">MEDDEEP</div>
    <h1>医学多模态智能平台</h1>
    <p class="md-subtitle">Medical Multimodal Intelligence Studio</p>
    <p class="md-intro">探索医学视觉语言模型，连接医学图像与文本的语义空间。</p></div>''',unsafe_allow_html=True)
    left,right=st.columns(2)
    with left:
        with card('home_search'):
            feature_heading('多模态智能检索','search')
            st.write('文字、图像或图文联合查询，浏览原始配对、相关影像与数据来源。')
            st.button('进入多模态检索',type='primary',on_click=go,args=('统一检索',),use_container_width=True)
    with right:
        with card('home_grounding'):
            feature_heading('医学概念定位','focus')
            st.write('选择内置胸片和支持的概念，对照训练前后响应与人工区域标注。')
            st.button('进入医学概念定位',on_click=go,args=('医学概念定位',),use_container_width=True)
    st.markdown('### 专业探索')
    for column,(title,page,name) in zip(st.columns(4),[
            ('细粒度交互','细粒度交互','grid'),('检索对比','检索对比','compare'),
            ('模型中心','模型中心','model'),('系统信息','数据准备','info')]):
        with column:
            with card('home_explore_'+page):
                feature_heading(title,name)
                st.button('打开'+title,on_click=go,args=(page,),use_container_width=True)
    st.markdown('### 内置演示')
    columns=st.columns(3)
    descriptions=[('01 · 医学多模态检索','四种查询模式，跟随内置真实配对体验完整检索流程。','开始检索演示','统一检索',{'task':'文本搜图','search_result':None}),
        ('02 · 细粒度视觉语言交互','修改英文文本，查看Token、Patch、MaxSim与两阶段排序。','开始交互演示','细粒度交互',{'inspect_text':'No pleural effusion or pneumothorax.'}),
        ('03 · 医学概念区域响应','查看独立测试中的成功与失败案例，切换支持的医学概念。','开始定位演示','医学概念定位',{})]
    for col,(title,description,label,page,state) in zip(columns,descriptions):
        with col:
            with card('home_demo_'+page):
                st.markdown('#### '+title); st.write(description)
                st.button(label,on_click=go,args=(page,),kwargs=state,use_container_width=True)
    st.caption('研究与教学用途，不用于临床诊断。仅支持八类固定概念的实验性区域响应；示例不代表总体模型性能。')
    with st.expander('专业探索与模型说明'):
        st.write('细粒度交互和检索对比页保留完整算法过程；模型中心展示真实参数、训练记录与评价结果，包括没有取得提升的实验。')
        st.button('查看模型中心',on_click=go,args=('模型中心',))
