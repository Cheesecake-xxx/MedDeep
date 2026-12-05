"""界面语言适配器；仅翻译展示文本，原始选项、查询与模型结果保持不变。"""
import json
import re
from functools import lru_cache
from pathlib import Path
import streamlit as _st


@lru_cache(maxsize=1)
def catalog():
    return json.loads(Path(__file__).with_name('translations.json').read_text(encoding='utf-8'))


def language():
    return _st.session_state.get('language', 'zh')


@lru_cache(maxsize=1)
def translation_pattern():
    return re.compile("|".join(re.escape(key) for key in sorted((key for key in catalog() if len(key)>1), key=len, reverse=True)))


def translate(value, locale=None):
    """按显式文案目录翻译，不调用翻译服务，不改写输入或推理数据。"""
    if (locale or language()) != 'en' or not isinstance(value, str):
        return value
    entries = catalog()
    if value in entries:
        return entries[value]
    # 动态数值/ID所在的文案使用目录中的固定片段；单次替换避免二次翻译。
    return translation_pattern().sub(lambda match: entries[match.group()], value)


def display_data(value):
    if isinstance(value, str): return translate(value)
    if isinstance(value, dict): return {translate(k): display_data(v) for k,v in value.items()}
    if isinstance(value, list): return [display_data(v) for v in value]
    return value


class Interface:
    """显式展示层代理，不修改Streamlit全局API或模型对象。"""
    widgets = {'radio','selectbox','multiselect','text_input','text_area','slider','checkbox'}
    messages = {'markdown','write','caption','title','subheader','header','info','warning','error','success',
                'button','download_button','link_button','form_submit_button','expander','spinner','metric'}

    def __init__(self, target): self.target = target
    def __enter__(self): self.target.__enter__(); return self
    def __exit__(self, *args): return self.target.__exit__(*args)

    def __getattr__(self, name):
        if name == 'sidebar': return Interface(self.target.sidebar)
        method = getattr(self.target, name)
        if name == 'columns':
            return lambda *a,**kw: [Interface(c) for c in method(*a,**kw)]
        if name not in self.widgets | self.messages | {'image','dataframe','json','line_chart','code','form'}: return method
        def render(*args, **kwargs):
            args = list(args)
            from meddeep.ui_help import topic_for_control, topic_for_label, help_text, render_help, render_heading
            locale = language()
            topic = kwargs.pop('help_topic',None)
            label = args[0] if args and isinstance(args[0],str) else ''
            native_help = self.widgets | {'button','download_button','link_button','form_submit_button','metric'}
            if topic is None:
                if name in native_help: topic = topic_for_control(kwargs.get('key'),label)
                elif name == 'image': topic = topic_for_label(kwargs.get('caption','')) or 'source_image'
                elif name in {'subheader','header','expander'}: topic = topic_for_label(label)
                elif name == 'markdown' and (label.startswith('#') or label.startswith('**检索结果')): topic = topic_for_label(label)
                elif name in {'json','line_chart','code'}: topic = {'json':'metadata','line_chart':'training_history','code':'error_details'}[name]
                elif name in {'warning','error','info','success'}:
                    if '资源' in label or name == 'error': topic = 'error_details'
                    elif '中文' in label or '英文医学查询' in label: topic = 'search_text'
                    else: topic = topic_for_label(_st.session_state.get('nav','首页'))
                elif name == 'form': topic = {'unified_query':'page_search','inspect_form':'page_interaction'}.get(label)
            if topic:
                if name in native_help and kwargs.get('key') not in {'language','nav'}:
                    kwargs['help'] = kwargs.get('help') or help_text(topic,locale)
                # 每个模块只在标题旁保留一个说明入口；不再为按钮/图片/表格
                # 或折叠框额外插入独占一行的问号，避免撑开布局。
                if name in {'header','subheader'}:
                    return render_heading(self.target,label,topic,locale,2 if name=='subheader' else 1)
                if name=='markdown' and label.startswith('#') and topic!='explore':
                    return render_heading(self.target,label.lstrip('# '),topic,locale,min(len(label)-len(label.lstrip('#')),6))
                if name=='markdown' and label.startswith('**检索结果'):
                    return render_heading(self.target,label.strip('*'),topic,locale,4)
            if 'help' in kwargs: kwargs['help'] = translate(kwargs['help'])
            if name in self.widgets:
                key = kwargs.get('key')
                # 翻译label会改变Streamlit widget ID。将既有原始值标记为用户状态，
                # 使中英切换不重置导航、表单、Token或透明度。
                if key and key in _st.session_state and name in {'radio','selectbox','multiselect'}:
                    options = list(args[1] if len(args)>1 else kwargs['options'])
                    current = _st.session_state[key]
                    if name == 'multiselect':
                        _st.session_state[key] = [v for v in current if v in options]
                    elif current not in options:
                        # 任务/划分变化时沿用原来选项失效后的默认回退行为。
                        del _st.session_state[key]
                if key and key in _st.session_state:
                    _st.session_state[key] = _st.session_state[key]
                    if name in {'text_input','text_area','checkbox','multiselect'}: kwargs.pop('value' if name != 'multiselect' else 'default',None)
                    if name == 'slider':
                        if len(args)>3: args[3]=None
                        else: kwargs['value']=None
                    if name in {'radio','selectbox'}: kwargs['index']=0
                if name in {'radio','selectbox','multiselect'}:
                    formatter = kwargs.get('format_func',str)
                    locale = language()
                    kwargs['format_func'] = lambda v: translate(formatter(v), locale)
            if args and name in self.widgets | self.messages: args[0] = display_data(args[0])
            if name == 'image' and 'caption' in kwargs: kwargs['caption']=display_data(kwargs['caption'])
            if name == 'dataframe' and args:
                import pandas as pd
                if isinstance(args[0], (list,dict)): args[0]=display_data(args[0])
                elif isinstance(args[0],pd.DataFrame): args[0]=args[0].rename(columns=translate)
            return method(*args,**kwargs)
        return render


ui = Interface(_st)
