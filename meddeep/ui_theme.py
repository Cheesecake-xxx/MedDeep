"""集中视觉系统：只生成CSS/SVG及展示组件，禁止参与模型或数据计算。"""
import json
import base64
from functools import lru_cache
from html import escape
from urllib.parse import quote
from meddeep.config import ROOT
from meddeep.i18n import ui as st, translate, language
from meddeep.ui_help import help_markup, topic_for_label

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
    .md-context-help-row {position:relative;display:flex;justify-content:flex-end;min-height:20px;margin:0 0 .2rem;}
    .md-context-help {position:relative;width:22px;flex-shrink:0;margin-left:auto;color:var(--md-text);}
    .md-context-help summary {list-style:none;display:flex;align-items:center;justify-content:center;width:21px;height:21px;border:1px solid var(--md-action);border-radius:50%;font:600 13px/1 var(--md-font);color:var(--md-action);background:var(--md-soft);cursor:help;user-select:none;}
    .md-context-help summary::-webkit-details-marker {display:none;}
    .md-context-help summary:focus-visible {outline:2px solid var(--md-action);outline-offset:3px;}
    .md-context-help-body {display:none;position:absolute;top:100%;right:0;padding:14px 16px;width:min(340px,calc(100vw - 3rem));box-sizing:border-box;background:var(--md-card);color:var(--md-text);border:1px solid var(--md-border);border-radius:12px;box-shadow:var(--md-shadow);font-size:.88rem;line-height:1.8;font-weight:400;letter-spacing:normal;white-space:normal;z-index:1000;}
    .md-context-help:hover>.md-context-help-body,.md-context-help:focus-within>.md-context-help-body,.md-context-help:has(details[open])>.md-context-help-body {display:block;}
    .md-context-help-data {justify-content:flex-start;}
    .md-context-help-data>.md-context-help {position:static;margin-left:0;}
    .md-context-help-data .md-context-help-body {left:0;right:auto;width:min(340px,100%);}
    .md-feature-heading .md-context-help {margin-left:auto;}
    [data-testid="stTooltipIcon"] {color:var(--md-action);}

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
    [class*="st-key-md_card_home_explore_"] .md-feature-heading h3 {font-size:1rem;white-space:normal;}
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
    return ':root{'+variables+'}'+rules.replace('专业探索',translate('专业探索'))+dashboard_css()


def inject_theme():
    st.markdown('<style>'+css()+'</style>',unsafe_allow_html=True)


def sidebar_brand():
    st.markdown('<div class="md-brand"><span class="md-brand-mark">'+icon('studio')+'</span><div><div class="md-brand-name">MedDeep</div><div class="md-brand-tag">MEDICAL AI STUDIO</div></div></div>',unsafe_allow_html=True)


def sidebar_status(device:str,cuda_available:bool):
    label='GPU · CUDA' if device=='cuda' else 'CPU · 本地推理'
    availability='CUDA 可用' if cuda_available else 'CPU 模式可用'
    st.markdown('<div class="md-sidebar-footer"><span class="md-status-dot"></span>'+escape(label)+'<br>'+escape(availability)+' · 无需上传<br>教学研究，不用于临床诊断</div>',unsafe_allow_html=True,help_topic='runtime')


def feature_heading(title:str,name:str,show_help:bool=True):
    topic=topic_for_label(title)
    hint=help_markup(topic,language(),inline=True) if topic and show_help else ''
    st.markdown('<div class="md-feature-heading"><span class="md-feature-icon">'+icon(name)+'</span><h3>'+escape(title)+'</h3>'+hint+'</div>',unsafe_allow_html=True)


def card(key:str):
    """明确由项目控制的白卡，不给Streamlit根布局/侧边栏误加边框。"""
    return st.container(border=False,key='md_card_'+key)


def model_card(title:str,kind:str,parameters:str,status:str):
    with card('model_'+title):
        st.markdown('<span class="md-model-label">'+escape(kind)+'</span>',unsafe_allow_html=True)
        feature_heading(title,'model')
        st.write(parameters)
        st.caption(status)


@lru_cache(maxsize=1)
def hero_data() -> str:
    path=ROOT/'docs/assets/pink/14_medical_glow_cutout.png'
    return 'data:image/png;base64,'+base64.b64encode(path.read_bytes()).decode('ascii') if path.exists() else ''


def dashboard_css() -> str:
    """参考玫瑰色医疗仪表盘的展示试版；科学图像不参与主题着色。"""
    rules=r"""
    [data-testid="stAppViewContainer"],.stApp {background:linear-gradient(130deg,var(--md-canvas-top),var(--md-canvas-bottom) 70%);}
    [data-testid="stHeader"] {background:transparent;}
    .block-container {padding:1.4rem 1.8rem 3rem;}
    [data-testid="stMainBlockContainer"] {padding-top:2.5rem;}
    [data-testid="stSidebar"] {background:linear-gradient(155deg,var(--md-sidebar),var(--md-sidebar-end));border:1px solid rgba(255,255,255,.2);border-radius:22px;margin:14px 0 14px 14px;height:calc(100vh - 28px);color:var(--md-sidebar-text);box-shadow:0 15px 45px rgba(93,44,64,.12);}
    [data-testid="stSidebar"] [data-testid="stSidebarContent"] {padding-top:.8rem;}
    [data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {padding-top:.3rem;}
    [data-testid="stSidebar"] [data-testid="stSidebarHeader"] {height:48px;min-height:48px;padding:6px 14px;}
    [data-testid="stSidebar"] label[data-baseweb="radio"] [data-testid="stMarkdownContainer"] p {color:var(--md-sidebar-text)!important;}
    [data-testid="stSidebar"] [data-testid="stTooltipIcon"] svg {color:var(--md-sidebar-secondary);}
    [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p,[data-testid="stSidebar"] [data-testid="stCaptionContainer"], [data-testid="stSidebar"] [data-testid="stRadio"] [data-testid="stWidgetLabel"] {color:var(--md-sidebar-secondary);}
    [data-testid="stSidebar"] label[data-baseweb="radio"] {color:var(--md-sidebar-text);padding:11px 12px;}
    [data-testid="stSidebar"] label[data-baseweb="radio"]:hover {background:rgba(255,255,255,.10);}
    [data-testid="stSidebar"] label[data-baseweb="radio"]:has(input:checked) {background:rgba(255,255,255,.19);border:1px solid rgba(255,255,255,.10);box-shadow:none;}
    [data-testid="stSidebar"] label:has(input[value="3"])::before {color:var(--md-sidebar-secondary);}
    [data-testid="stSidebar"] .md-brand {color:var(--md-sidebar-text);margin:0 0 1.5rem;}
    [data-testid="stSidebar"] .md-brand-name {font-size:1.8rem;}
    [data-testid="stSidebar"] .md-brand-tag {color:var(--md-sidebar-secondary);font-size:.57rem;}
    [data-testid="stSidebar"] .md-brand-mark {background:rgba(255,255,255,.14);border-color:rgba(255,255,255,.2);color:white;}
    [data-testid="stSidebar"] .md-sidebar-footer {border-color:rgba(255,255,255,.20);color:var(--md-sidebar-secondary);}
    [data-testid="stSidebar"] .md-status-dot {background:#BCE6C8;}
    [data-testid="stSidebar"] [data-testid="stTooltipIcon"] {color:var(--md-sidebar-secondary);}
    [data-testid="stSidebar"] [data-testid="stExpander"] {background:rgba(255,255,255,.10);border-color:rgba(255,255,255,.20);}
    [data-testid="stSidebar"] [data-testid="stExpander"] summary {color:var(--md-sidebar-text);}
    [data-testid="stSidebar"] [data-testid="stExpander"] summary p {color:var(--md-sidebar-text);}
    [data-testid="stSidebar"] .md-context-help summary {background:rgba(255,255,255,.12);color:white;border-color:rgba(255,255,255,.65);}
    [data-testid="stSidebar"] .md-context-help-body {color:var(--md-text);}
    [data-testid="stSidebar"] [data-baseweb="select"]>div {background:#FFF8FB;}
    [class*="st-key-md_card_"] {border:1px solid rgba(255,255,255,.72);padding:1.2rem;}
    [data-testid="stForm"],[data-testid="stExpander"] {box-shadow:var(--md-shadow);}
    .md-topbar {display:flex;align-items:center;justify-content:space-between;margin:.1rem 0 .7rem;gap:16px;color:var(--md-text);}
    .md-topbar-title {font-size:.84rem;font-weight:650;letter-spacing:.05em;}
    .md-topbar-sub {color:var(--md-secondary);font-size:.77rem;margin-top:3px;}
    .md-topbar-badge {display:flex;align-items:center;gap:8px;background:rgba(255,255,255,.6);border:1px solid rgba(255,255,255,.8);padding:8px 13px;border-radius:100px;font-size:.72rem;white-space:nowrap;}
    .st-key-md_hero_panel {background-color:#8C4C67;background-size:cover;background-position:center;min-height:430px;border-radius:20px;padding:1.25rem 1.6rem 1.5rem;box-shadow:0 12px 30px rgba(101,49,72,.12);}
    .st-key-md_hero_panel .md-hero {padding:.15rem 0 0;max-width:64%;}
    .st-key-md_hero_panel .md-eyebrow {color:#FFF0F5;font-size:.64rem;letter-spacing:.18em;margin-bottom:1rem;}
    .st-key-md_hero_panel .md-hero h1 {color:white;font-size:clamp(1.9rem,2.7vw,3rem);font-weight:550;line-height:1.38;letter-spacing:-.035em;}
    .st-key-md_hero_panel .md-hero .md-intro {color:#FFF5F9;font-size:.92rem;line-height:1.8;max-width:330px;margin:1rem 0 .7rem;}
    .md-hero-disclosure {color:#FFF2F7;font-size:.66rem;line-height:1.6;max-width:300px;}
    .st-key-md_hero_panel .md-context-help-row {justify-content:flex-start;}
    .st-key-md_hero_panel .md-context-help-row>.md-context-help {margin-left:0;}
    .st-key-md_hero_panel .md-context-help-body {left:0;right:auto;}
    .st-key-md_hero_panel [data-testid="stButton"] button[kind="primary"] {background:var(--md-hero-action);border-color:var(--md-hero-action);color:white;padding:.6rem 1.2rem;}
    .st-key-md_hero_panel [data-testid="stButton"] button[kind="primary"]:hover {background:var(--md-hero-action-hover);}
    .md-overview-stack {display:grid;gap:12px;min-height:430px;}
    .md-overview-stat {background:var(--md-card);border:1px solid rgba(255,255,255,.8);border-radius:16px;padding:15px 18px;box-shadow:var(--md-shadow);display:flex;justify-content:space-between;align-items:center;gap:12px;}
    .md-stat-label {color:var(--md-secondary);font-size:.76rem;line-height:1.4;}
    .md-stat-value {color:var(--md-text);font-size:1.8rem;line-height:1.2;font-weight:650;margin:4px 0;letter-spacing:-.04em;}
    .md-stat-detail {font-size:.68rem;color:var(--md-secondary);line-height:1.4;}
    .md-stat-symbol {width:44px;height:44px;border-radius:50%;display:flex;align-items:center;justify-content:center;background:var(--md-soft);color:var(--md-action);flex-shrink:0;}
    .md-section-kicker {font-size:.68rem;letter-spacing:.15em;font-weight:650;color:var(--md-secondary);margin:.65rem 0 0;}
    [class*="st-key-md_card_home_explore_"] {padding:.9rem;}
    [class*="st-key-md_card_home_explore_"] .md-feature-heading {align-items:center;}
    [class*="st-key-md_card_home_demo_"] {min-height:225px;}
    @media(min-width:1000px) {[data-testid="stSidebar"] {width:280px!important;min-width:280px!important;max-width:280px!important;}}
    @media(max-width:1100px) {.block-container {padding-left:1.15rem;padding-right:1.15rem;} .st-key-md_hero_panel {padding:1rem;}.st-key-md_hero_panel .md-hero {max-width:75%;}.md-overview-stat {padding:14px 12px;}.md-stat-symbol {width:32px;height:32px;}}
    @media(max-width:700px) {[data-testid="stSidebar"] {margin:0;border-radius:0;height:100vh;} .st-key-md_hero_panel {min-height:410px;} .st-key-md_hero_panel .md-hero {max-width:80%;} .md-overview-stack {grid-template-columns:repeat(2,minmax(0,1fr));min-height:0;}.md-stat-symbol{display:none;} .md-topbar-badge {display:none;}}
    """
    asset=hero_data()
    return rules+clean_layout_css()+integrated_canvas_css()+('.st-key-md_hero_panel::before{background-image:url("'+asset+'");}' if asset else '')



def clean_layout_css() -> str:
    """收拢说明入口和卡片间距，只修正指定搜索框的底色。"""
    return r"""
    [data-testid="stSidebar"] [data-testid="stExpander"] [data-testid="stMarkdownContainer"] p {color:var(--md-sidebar-secondary);}
    .md-feature-heading,.md-help-heading {position:relative;display:flex;align-items:center;justify-content:flex-start;gap:10px;}
    .md-feature-heading {margin:0 0 .65rem;}
    .md-feature-heading h3 {font-size:1.12rem;line-height:1.5;font-weight:600;padding:0;}
    .md-help-heading {margin:.35rem 0 .7rem;}
    .md-help-heading h1,.md-help-heading h2,.md-help-heading h3,.md-help-heading h4 {margin:0;padding:0;line-height:1.5;}
    .md-help-heading h4 {font-size:1rem;}
    .md-feature-heading .md-context-help,.md-help-heading .md-context-help {position:static;margin:0 0 0 2px;width:17px;}
    .md-context-help summary {width:17px;height:17px;font-size:11px;font-weight:500;color:var(--md-secondary);background:transparent;border-color:#D9C5CF;}
    .md-context-help summary:hover {color:var(--md-action);border-color:var(--md-action);}
    .md-feature-heading .md-context-help-body,.md-help-heading .md-context-help-body {top:calc(100% + 4px);left:0;right:auto;width:min(340px,100%);}
    [class*="st-key-md_card_home_"] {box-shadow:none;border:1px solid var(--md-border);}
    [class*="st-key-md_card_home_explore_"] {padding:16px;min-height:132px;gap:12px;}
    [class*="st-key-md_card_home_explore_"] .md-feature-heading {margin:0;gap:8px;height:48px;min-height:48px;}
    [class*="st-key-md_card_home_explore_"] .md-feature-heading h3 {font-size:1rem;}
    [class*="st-key-md_card_home_demo_"] {min-height:232px;padding:18px;gap:10px;}
    [class*="st-key-md_card_home_demo_"] .md-feature-heading {min-height:48px;margin:0;}
    [class*="st-key-md_card_home_demo_"] .md-feature-heading h3 {font-size:1.02rem;line-height:1.5;}
    [class*="st-key-md_card_home_demo_"]>.stElementContainer:last-child,[class*="st-key-md_card_home_explore_"]>.stElementContainer:last-child {margin-top:auto;}
    [class*="st-key-md_card_home_demo_"] [data-testid="stMarkdownContainer"] p {font-size:.90rem;line-height:1.75;}
    [class*="st-key-md_card_home_"] [data-testid="stButton"] button {min-height:40px;font-weight:450;}
    [class*="st-key-md_card_home_"] [data-testid="stButton"] button p {font-size:.9rem;}
    /* 仅医学检索文本框：覆盖BaseWeb内层继承的深色背景，保留全站玫红。 */
    .st-key-search_text [data-baseweb="input"],.st-key-search_text [data-baseweb="input"]>div,.st-key-search_text input {background-color:#FFF2F7!important;color:#44303D!important;}
    .st-key-search_text input {-webkit-text-fill-color:#44303D;caret-color:#A94370;}
    .st-key-search_text input::placeholder {color:#806B77;opacity:1;}
    .st-key-search_text [data-baseweb="input"] {border-color:#EAD4DE;}
    """



def integrated_canvas_css() -> str:
    """透明插画叠在整页渐变上，主视觉不再塞进独立深色卡片。"""
    return r"""
    [data-testid="stAppViewContainer"]:has(.md-home-canvas) {background:linear-gradient(116deg,#AA6482 0%,#C58FA6 41%,#E4C6D2 76%,#F5E9EE 100%);}
    .block-container:has(.md-home-canvas) {position:relative;isolation:isolate;}
    .block-container:has(.md-home-canvas)::before {content:"";position:absolute;inset:0 -1rem auto -1rem;height:575px;z-index:-1;pointer-events:none;background-size:720px auto;background-position:calc(50% + 130px) 58px;background-repeat:no-repeat;}
    .st-key-md_hero_panel {background:transparent!important;box-shadow:none;border:0;border-radius:0;min-height:430px;padding:1.4rem .4rem 1rem;}
    .st-key-md_hero_panel .md-hero {max-width:64%;}
    .st-key-md_hero_panel .md-hero h1 {font-size:clamp(2rem,2.7vw,2.9rem);line-height:1.35;font-weight:500;}
    .st-key-md_hero_panel .md-hero .md-intro {font-size:.95rem;font-weight:400;max-width:315px;text-shadow:0 1px 3px rgba(75,33,54,.16);}
    .st-key-md_hero_panel .md-eyebrow {margin-bottom:1.4rem;}
    .md-topbar-title,.md-topbar-sub {color:#FFFFFF;}
    .md-topbar-badge {background:rgba(255,255,255,.8);}
    .md-overview-stat {box-shadow:0 3px 12px rgba(91,46,65,.035);}
    .md-hero-disclosure {max-width:310px;font-size:.65rem;opacity:.94;}
    @media(max-width:1400px) {.block-container:has(.md-home-canvas)::before {background-size:660px auto;background-position:calc(50% + 110px) 92px;} .st-key-md_hero_panel .md-hero {max-width:68%;}}
    @media(max-width:1000px) {.block-container:has(.md-home-canvas)::before {background-size:580px auto;background-position:calc(50% + 150px) 110px;}.st-key-md_hero_panel .md-hero {max-width:76%;}}
    @media(max-width:700px) {.block-container:has(.md-home-canvas)::before {background-size:550px auto;background-position:calc(50% + 190px) 120px;} .st-key-md_hero_panel .md-hero {max-width:80%;}}
    """


def integrated_canvas_css() -> str:
    return r"""
    .st-key-md_hero_panel {position:relative;isolation:isolate;overflow:hidden;border-radius:20px;min-height:430px;padding:1.5rem 1.7rem;background:linear-gradient(115deg,#A85F7B 0%,#BE849B 58%,#D6AAB9 100%);box-shadow:none;}
    .st-key-md_hero_panel::before {content:"";position:absolute;z-index:-1;inset:0;pointer-events:none;background-repeat:no-repeat;background-position:right center;background-size:auto 110%;}
    .st-key-md_hero_panel .md-hero {max-width:55%;}
    .st-key-md_hero_panel .md-hero h1 {color:white;font-size:clamp(1.9rem,2.7vw,2.8rem);line-height:1.35;}
    .st-key-md_hero_panel .md-hero .md-intro {color:white;}
    .md-feature-heading,.md-help-heading {justify-content:flex-start;gap:10px;}
    .md-feature-heading h3,.md-help-heading h2,.md-help-heading h3 {flex:0 1 auto;margin:0;padding:0;}
    .md-feature-heading .md-context-help,.md-help-heading .md-context-help {margin:0 0 0 3px;flex:0 0 17px;}
    [class*="st-key-md_card_home_demo_"] .md-feature-heading {height:auto;min-height:48px;}
    [class*="st-key-md_card_home_demo_"] [data-testid="stMarkdownContainer"] p {line-height:1.75;margin-top:4px;}
    [class*="st-key-md_card_home_demo_"] > [data-testid="stElementContainer"]:nth-child(2) {padding-top:16px;}
    @media(max-width:1100px) {.st-key-md_hero_panel::before {background-size:auto 95%;background-position:calc(100% + 100px) center;}.st-key-md_hero_panel .md-hero {max-width:65%;}}
    @media(max-width:700px) {.st-key-md_hero_panel::before {opacity:.55;background-position:calc(100% + 170px) center;}.st-key-md_hero_panel .md-hero {max-width:85%;}}
    """
