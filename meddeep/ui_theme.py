"""集中视觉系统：只生成CSS/SVG及展示组件，禁止参与模型或数据计算。"""
import json
from html import escape
from urllib.parse import quote
from meddeep.config import ROOT
from meddeep.i18n import ui as st, translate

# 自绘圆角线性图标，统一Lucide风格；无CDN、字体下载或新增依赖。
ICONS={
    'studio':'<rect x="3" y="3" width="18" height="18" rx="5"/><path d="M7 12h3l2-5 2 10 2-5h2"/>',
    'home':'<path d="m3 10 9-7 9 7v10H3Z"/><path d="M9 20v-7h6v7"/>',
    'search':'<circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5"/>',
    'focus':'<path d="M8 3H3v5m13-5h5v5M3 16v5h5m13-5v5h-5"/><circle cx="12" cy="12" r="4"/><path d="M12 10v4m-2-2h4"/>',
    'grid':'<rect x="3" y="3" width="7" height="7" rx="2"/><rect x="14" y="3" width="7" height="7" rx="2"/><rect x="3" y="14" width="7" height="7" rx="2"/><rect x="14" y="14" width="7" height="7" rx="2"/>',
    'compare':'<path d="M4 4h6v16H4Zm10 0h6v16h-6M7 8v4m10 0v4"/>',
    'model':'<path d="m12 3 9 5-9 5-9-5Zm-9 9 9 5 9-5m-18 5 9 5 9-5"/>',
    'info':'<circle cx="12" cy="12" r="9"/><path d="M12 11v6m0-10v.1"/>',
}


def theme() -> dict:
    return json.loads((ROOT/'configs/ui_theme.json').read_text(encoding='utf-8'))


def icon(name:str) -> str:
    return '<svg xmlns="http://www.w3.org/2000/svg" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+ICONS[name]+'</svg>'


def css() -> str:
    config=theme(); variables=';'.join('--md-'+k.replace('_','-')+':'+v for k,v in config['colors'].items())
    variables+=';--md-font:'+config['font_family']+';--md-radius:'+config['radius']+';--md-shadow:'+config['shadow']+';--md-content-width:'+config['content_width']
    rules='''
    html,body,[data-testid="stAppViewContainer"],button,input,textarea,select {font-family:var(--md-font);}
    [data-testid="stAppViewContainer"],.stApp {background:var(--md-background);color:var(--md-text);}
    [data-testid="stHeader"] {background:var(--md-background);}
    .block-container {max-width:var(--md-content-width);padding-top:2.3rem;padding-bottom:3rem;}
    h1,h2,h3,h4 {color:var(--md-text);letter-spacing:-.035em;font-weight:650;}
    h1 {font-size:2.15rem;} h2 {font-size:1.65rem;} h3 {font-size:1.25rem;}
    [data-testid="stCaptionContainer"] {color:var(--md-secondary);opacity:1;line-height:1.7;}
    a {color:var(--md-action);}
    hr {border-color:var(--md-border);margin:1.3rem 0;}
    [data-testid="stSidebar"] {background:var(--md-sidebar);border-right:1px solid var(--md-border);}
    [data-testid="stSidebar"] [data-testid="stRadio"] [data-testid="stWidgetLabel"] {font-size:.75rem;color:var(--md-secondary);letter-spacing:.08em;}
    [data-testid="stSidebar"] [role="radiogroup"] {gap:5px;}
    [data-testid="stSidebar"] label[data-baseweb="radio"] {position:relative;width:100%;box-sizing:border-box;padding:11px 14px;margin:0;border-radius:11px;color:var(--md-text);transition:background .15s;}
    [data-testid="stSidebar"] label[data-baseweb="radio"]>div:first-child {display:none;}
    [data-testid="stSidebar"] label[data-baseweb="radio"] p {display:flex;align-items:center;gap:12px;color:inherit;font-size:.94rem;font-weight:500;}
    [data-testid="stSidebar"] label[data-baseweb="radio"]:hover {background:var(--md-accent);}
    [data-testid="stSidebar"] label[data-baseweb="radio"]:has(input:checked) {background:var(--md-action);color:var(--md-card);box-shadow:var(--md-shadow);}
    [data-testid="stSidebar"] label[data-baseweb="radio"]:has(input:checked) [data-testid="stMarkdownContainer"] p {color:var(--md-card)!important;}
    [data-testid="stSidebar"] label[data-baseweb="radio"]:has(input:focus-visible) {outline:2px solid var(--md-action);outline-offset:3px;}
    [data-testid="stSidebar"] label:has(input[value="3"]) {margin-top:2.2rem;}
    [data-testid="stSidebar"] label:has(input[value="3"])::before {content:"专业探索";position:absolute;top:-1.7rem;left:14px;color:var(--md-secondary);font-size:.75rem;letter-spacing:.08em;}
    .md-brand {display:flex;align-items:center;gap:11px;margin:.2rem 0 1.8rem;}
    .md-brand-mark,.md-feature-icon {display:flex;align-items:center;justify-content:center;background:var(--md-soft);color:var(--md-action);border:1px solid var(--md-border);border-radius:12px;width:44px;height:44px;flex-shrink:0;}
    .md-brand-name {font-size:1.35rem;font-weight:750;letter-spacing:-.04em;}
    .md-brand-tag {font-size:.6rem;letter-spacing:.15em;color:var(--md-secondary);margin-top:2px;}
    .md-sidebar-footer {border-top:1px solid var(--md-border);margin-top:1.8rem;padding-top:1rem;font-size:.78rem;color:var(--md-secondary);line-height:1.9;}
    .md-status-dot {display:inline-block;width:7px;height:7px;border-radius:100%;background:var(--md-success-text);margin-right:6px;}
    [data-testid="stForm"] {border-color:var(--md-border);border-radius:var(--md-radius);}
    [data-testid="stForm"] {background:var(--md-card);padding:1.4rem;border:1px solid var(--md-border);box-shadow:var(--md-shadow);}
    [class*="st-key-md_card_"] {border-radius:var(--md-radius);background:var(--md-card);border:1px solid var(--md-border);box-shadow:var(--md-shadow);padding:1.15rem;box-sizing:border-box;}
    [data-testid="stButton"] button:disabled,[data-testid="stFormSubmitButton"] button:disabled {opacity:.55;cursor:not-allowed;}
    [data-testid="stExpander"] {background:var(--md-card);border:1px solid var(--md-border);border-radius:12px;box-shadow:none;}
    [data-testid="stExpander"] details {border:0;}
    [data-testid="stButton"] button,[data-testid="stFormSubmitButton"] button,[data-testid="stDownloadButton"] button,[data-testid="stLinkButton"] a {border-radius:11px;min-height:2.65rem;border-color:var(--md-border);font-weight:550;transition:background .15s,border-color .15s;}
    button[kind="primary"],button[data-testid="stBaseButton-primary"],[data-testid="stFormSubmitButton"] button[kind="primaryFormSubmit"] {background:var(--md-action);color:var(--md-card);border:1px solid var(--md-action);}
    button[kind="primary"]:hover,button[data-testid="stBaseButton-primary"]:hover,button[kind="primaryFormSubmit"]:hover {background:var(--md-action-hover);border-color:var(--md-action-hover);color:var(--md-card);}
    button[kind="secondary"],button[kind="secondaryFormSubmit"] {background:var(--md-card);color:var(--md-text);}
    button[kind="secondary"]:hover {background:var(--md-soft);color:var(--md-action);border-color:var(--md-primary);}
    button:focus-visible,input:focus-visible,textarea:focus-visible {outline:2px solid var(--md-action);outline-offset:2px;}
    [data-testid="stTextInput"] [data-baseweb="input"],[data-testid="stTextArea"] textarea,[data-testid="stSelectbox"] [data-baseweb="select"]>div,[data-testid="stMultiSelect"] [data-baseweb="select"]>div {background:var(--md-soft);border-radius:10px;border-color:var(--md-border);color:var(--md-text);}
    [data-testid="stTextInput"] input,[data-testid="stTextArea"] textarea {color:var(--md-text);}
    [data-baseweb="popover"] {border-radius:12px;box-shadow:var(--md-shadow);}
    [role="option"] {color:var(--md-text);}
    [role="option"][aria-selected="true"] {background:var(--md-soft);}
    [data-testid="stMultiSelect"] [data-baseweb="tag"] {background:var(--md-accent);color:var(--md-text);border-radius:7px;}
    [data-testid="stMain"] label[data-baseweb="radio"] {padding:5px 9px;border:1px solid var(--md-border);border-radius:9px;background:var(--md-card);}
    [data-testid="stMain"] label[data-baseweb="radio"]:has(input:checked) {background:var(--md-soft);border-color:var(--md-primary);}
    [data-testid="stTabs"] [role="tablist"] {gap:1rem;border-bottom:1px solid var(--md-border);}
    [data-testid="stTabs"] [aria-selected="true"] {color:var(--md-action);}
    [data-testid="stMetric"] {background:var(--md-card);border:1px solid var(--md-border);border-radius:var(--md-radius);padding:1rem;}
    [data-testid="stMetricValue"] {color:var(--md-action);font-weight:650;}
    [data-testid="stDataFrame"],[data-testid="stTable"] {border-radius:12px;border:1px solid var(--md-border);box-sizing:border-box;background:var(--md-card);}
    [data-testid="stTable"] th {background:var(--md-soft);color:var(--md-text);}
    [data-testid="stImage"] {padding:.45rem;border:1px solid var(--md-border);border-radius:12px;background:var(--md-card);box-sizing:border-box;max-width:100%;}
    [data-testid="stImage"] img {border-radius:7px;object-fit:contain;}
    [data-testid="stVegaLiteChart"],[data-testid="stArrowVegaLiteChart"] {background:var(--md-card);border-radius:var(--md-radius);padding:.6rem;}
    [data-testid="stAlert"] {border-radius:12px;border:1px solid var(--md-border);}
    [data-testid="stAlert"]:has([data-testid="stNotificationContentSuccess"]) {background:var(--md-success-background);color:var(--md-success-text);}
    [data-testid="stAlert"]:has([data-testid="stNotificationContentWarning"]) {background:var(--md-warning-background);color:var(--md-warning-text);}
    [data-testid="stAlert"]:has([data-testid="stNotificationContentError"]) {background:var(--md-error-background);color:var(--md-error-text);}
    [data-testid="stAlert"]:has([data-testid="stNotificationContentInfo"]) {background:var(--md-info-background);color:var(--md-info-text);}
    .md-hero {padding:1.7rem .15rem 2rem;max-width:920px;}
    .md-eyebrow {font-size:.76rem;letter-spacing:.22em;color:var(--md-action);font-weight:650;margin-bottom:1rem;}
    .md-hero h1 {font-size:clamp(2rem,3vw,2.7rem);line-height:1.35;margin:.2rem 0 .4rem;}
    .md-hero .md-subtitle {font-size:1rem;color:var(--md-secondary);letter-spacing:.02em;margin-bottom:1rem;}
    .md-hero .md-intro {font-size:1.05rem;line-height:1.9;color:var(--md-text);}
    .md-feature-heading {display:flex;align-items:center;gap:13px;margin:.2rem 0 .8rem;}
    .md-feature-heading h3 {margin:0;font-size:1.3rem;}
    [class*="st-key-md_card_home_explore_"] .md-feature-heading {gap:8px;}
    [class*="st-key-md_card_home_explore_"] .md-feature-icon {width:32px;height:32px;border-radius:9px;}
    [class*="st-key-md_card_home_explore_"] .md-feature-icon svg {width:18px;height:18px;}
    [class*="st-key-md_card_home_explore_"] .md-feature-heading h3 {font-size:1rem;white-space:nowrap;}
    [data-testid="stImageCaption"] {color:var(--md-secondary);opacity:1;}
    .md-model-label {display:inline-block;padding:3px 9px;background:var(--md-soft);color:var(--md-action);border:1px solid var(--md-border);border-radius:7px;font-size:.78rem;margin-bottom:.6rem;}
    .meddeep-empty {padding:1.8rem;border:1px dashed var(--md-border);background:var(--md-card);border-radius:var(--md-radius);color:var(--md-secondary);margin-top:1rem;}
    @media(max-width:1100px) {.block-container {padding-left:1.5rem;padding-right:1.5rem;} .md-hero {padding-top:1rem;} h3 {font-size:1.12rem;}}
    @media(max-width:700px) {.block-container {padding:1.2rem 1rem 2rem;} .md-hero h1 {font-size:1.9rem;} .md-hero {padding-bottom:1rem;} [data-testid="stHorizontalBlock"] {flex-wrap:wrap;} [data-testid="stHorizontalBlock"]>[data-testid="stColumn"] {min-width:min(100%,280px);flex:1 1 280px;}}
    @media(prefers-reduced-motion:reduce) {* {transition:none!important;}}
    '''
    for i,name in enumerate(['home','search','focus','grid','compare','model','info']):
        svg=icon(name).replace('currentColor','black'); mask='url("data:image/svg+xml,'+quote(svg,safe='')+'")'
        rules+=f'''[data-testid="stSidebar"] label:has(input[value="{i}"]) p::before {{content:"";width:19px;height:19px;display:inline-block;flex-shrink:0;background:currentColor;mask:{mask} center/contain no-repeat;-webkit-mask:{mask} center/contain no-repeat;}}'''
    return ':root{'+variables+'}'+rules.replace('专业探索',translate('专业探索'))


def inject_theme():
    st.markdown('<style>'+css()+'</style>',unsafe_allow_html=True)


def sidebar_brand():
    st.markdown('<div class="md-brand"><span class="md-brand-mark">'+icon('studio')+'</span><div><div class="md-brand-name">MedDeep</div><div class="md-brand-tag">MEDICAL AI STUDIO</div></div></div>',unsafe_allow_html=True)


def sidebar_status(device:str,cuda_available:bool):
    label='GPU · CUDA' if device=='cuda' else 'CPU · 本地推理'
    availability='CUDA 可用' if cuda_available else 'CPU 模式可用'
    st.markdown('<div class="md-sidebar-footer"><span class="md-status-dot"></span>'+escape(label)+'<br>'+escape(availability)+' · 无需上传<br>教学研究，不用于临床诊断</div>',unsafe_allow_html=True)


def feature_heading(title:str,name:str):
    st.markdown('<div class="md-feature-heading"><span class="md-feature-icon">'+icon(name)+'</span><h3>'+escape(title)+'</h3></div>',unsafe_allow_html=True)


def card(key:str):
    """明确由项目控制的白卡，不给Streamlit根布局/侧边栏误加边框。"""
    return st.container(border=False,key='md_card_'+key)


def model_card(title:str,kind:str,parameters:str,status:str):
    with card('model_'+title):
        st.markdown('<span class="md-model-label">'+escape(kind)+'</span>',unsafe_allow_html=True)
        feature_heading(title,'model')
        st.write(parameters)
        st.caption(status)
