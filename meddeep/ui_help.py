"""集中上下文帮助；只解释界面，不读取或修改推理数据。"""
import json
from functools import lru_cache
from html import escape
from pathlib import Path


@lru_cache(maxsize=1)
def help_catalog() -> dict:
    return json.loads(Path(__file__).with_name('help_texts.json').read_text(encoding='utf-8'))


CONTROL_TOPICS = {key:key for key in [
    'language','nav','device','task','search_text','search_image','method','global_model',
    'candidates','alpha','joint_weight','budget','inspect_image','inspect_text','ground_demo',
    'ground_partition','ground_image','ground_concept','ground_boxes']}
CONTROL_TOPICS.update({'library_select':'page_search','library_modality':'page_search','roi_image':'search_image','search_concept':'ground_concept','contrast_enabled':'page_grounding','contrast_concepts':'ground_concept','contrast_first':'ground_concept','contrast_second':'ground_concept','query_language':'language','translation_edit':'search_text','heat_alpha':'opacity','ground_opacity':'opacity'})
LABEL_TOPICS = {
    '01 · 多模态检索':'demo_search','02 · 细粒度交互':'demo_interaction','03 · 医学概念定位':'demo_grounding',
    '首页':'page_home','统一检索':'page_search','多模态智能检索':'page_search',
    '医学概念定位':'page_grounding','细粒度交互':'page_interaction','检索对比':'page_comparison',
    '模型中心':'page_models','系统信息':'page_system','数据准备':'page_system',
    '影像与医学概念':'ground_image','区域响应对照':'page_grounding',
    'Frozen BiomedCLIP':'model_frozen','Phase 2 InfoNCE':'model_infonce',
    'Phase 2 Hard Negative':'model_hard','Phase 3A Local MaxSim':'model_local',
    'Phase 3B Local Alignment':'model_grounding','Phase 3B 区域监督模型':'model_grounding',
    '运行环境':'runtime','数据与模型来源':'data_sources','专业探索':'explore','内置演示':'explore',
    '01 · 医学多模态检索':'demo_search','02 · 细粒度视觉语言交互':'demo_interaction',
    '03 · 医学概念区域响应':'demo_grounding','开始检索演示':'demo_search',
    '开始交互演示':'demo_interaction','开始定位演示':'demo_grounding',
    '进入多模态检索':'page_search','进入医学概念定位':'page_grounding',
    '开始检索':'submit_search','计算细粒度交互':'submit_interaction',
    '查看两阶段检索对比':'page_comparison','查看模型中心':'page_models',
    '核实本地基础模型参数量':'count_parameters','保存当前图像':'save_image',
    'Global Retrieval':'method','Local MaxSim':'model_local','Global + Local':'alpha',
    '原图保留':'source_image','原图 / 人工框':'ground_original',
    '原图坐标响应；裁剪外区域不染色':'response_image',
    'Phase 3A 未监督响应':'ground_before','Phase 3B 区域监督响应':'ground_after',
    '运行设置':'runtime','专业探索与模型说明':'explore','查看具体原因':'error_details',
    '查看原因与准备说明':'error_details','演示场景一 · 四种检索怎么玩':'demo_search',
    '专业设置 · 模型与实验性排序':'advanced','查看已提交的完整查询设置':'submitted_settings',
    '完整 Token-Patch 相似度矩阵':'matrix','每个 Patch 的最佳 Token':'patch_token_table',
    '专业设置 · 数据划分':'ground_partition','专业探索 · Token与局部交互':'ground_token',
    'Token-Patch 匹配过程':'matrix','独立测试真实指标与模型版本':'region_metrics',
    'Python':'runtime','PyTorch':'runtime','推理设备':'device',
}


def topic_for_label(label: str) -> str | None:
    if not isinstance(label,str): return None
    label=label.strip('#* ')
    if label in LABEL_TOPICS: return LABEL_TOPICS[label]
    if label.startswith('打开'): return LABEL_TOPICS.get(label[2:])
    if label.startswith('详情 ·'): return 'details'
    if label.startswith('检索结果 #'): return 'result'
    if label.startswith('真实训练记录 ·'): return 'training_history'
    if label.startswith('224×224 /'): return 'patch_grid'
    if '来源' in label or label in {'数据集来源','来源论文','原始论文','NIH官方数据','MS-CXR 官方访问条件','Stanford 官方数据入口'}: return 'source'
    return None


def topic_for_control(key: str | None, label: str) -> str | None:
    if key in CONTROL_TOPICS: return CONTROL_TOPICS[key]
    for prefix,topic in [('roi_x_','search_image'),('roi_y_','search_image'),('ground_token_','ground_token'),('token_','token'),('fragment_','fragment')]:
        if isinstance(key,str) and key.startswith(prefix): return topic
    return topic_for_label(label)


def help_text(topic: str, locale: str) -> str:
    return help_catalog()[topic]['en' if locale=='en' else 'zh']


def help_markup(topic: str, locale: str, inline: bool = False) -> str:
    """原生details支持点击/键盘；CSS补充hover与focus，不需要JS或第三方依赖。"""
    label='Help: hover or click' if locale=='en' else '说明：悬停或点击查看'
    details=('<div class="md-context-help" data-help-topic="'+escape(topic,quote=True)+'"><details>'
             '<summary aria-label="'+escape(label,quote=True)+'">?</summary>'
             '</details><div class="md-context-help-body" role="note">'+escape(help_text(topic,locale))+'</div></div>')
    data_topics={'matrix','token_table','patch_token_table','region_token_table','region_metrics','retrieval_metrics','model_table','training_history','source_image','patch_grid','response_image','ground_original','ground_before','ground_after'}
    row_class='md-context-help-row md-context-help-data' if topic in data_topics else 'md-context-help-row'
    return details if inline else '<div class="'+row_class+'">'+details+'</div>'


def render_help(target, topic: str, locale: str):
    target.markdown(help_markup(topic,locale),unsafe_allow_html=True)


def render_heading(target, title: str, topic: str, locale: str, level: int = 3):
    """标题与唯一说明图标同一行，不另占布局行。"""
    from meddeep.i18n import translate
    heading='h'+str(max(1,min(level,6)))
    return target.markdown('<div class="md-help-heading"><'+heading+'>'+escape(translate(title,locale))+'</'+heading+'>'+help_markup(topic,locale,inline=True)+'</div>',unsafe_allow_html=True)
