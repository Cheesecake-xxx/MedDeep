"""纯展示主题的对比度、原路由和科学色阶隔离；不作为真实浏览器证明。"""
import tomllib
from meddeep.config import ROOT
from meddeep.ui_theme import theme,css,icon


def luminance(value):
    rgb=[int(value[i:i+2],16)/255 for i in (1,3,5)]
    return sum(weight*(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4) for v,weight in zip(rgb,[.2126,.7152,.0722]))


def test_theme_native_configuration_and_original_routes():
    t=theme(); native=tomllib.loads((ROOT/'.streamlit/config.toml').read_text(encoding='utf-8-sig'))['theme']
    for field,key in [('primaryColor','action'),('backgroundColor','background'),('secondaryBackgroundColor','sidebar'),('textColor','text')]:
        assert native[field]==t['colors'][key]
    assert t['navigation']==['首页','统一检索','医学概念定位','细粒度交互','检索对比','模型中心','数据准备']


def test_interactive_text_contrast_and_no_scientific_image_filters():
    colors=theme()['colors']
    for a,b in [('action','card'),('text','background'),('secondary','card'),('sidebar_secondary','sidebar'),('sidebar_secondary','sidebar_end'),('secondary','canvas_top')]:
        x,y=sorted([luminance(colors[a]),luminance(colors[b])])
        assert (y+.05)/(x+.05)>=4.5
    rules=css()
    assert 'filter:' not in rules and '@import' not in rules and 'st-emotion-cache-' not in rules
    assert 'prefers-reduced-motion' in rules and 'input:focus-visible' in rules
    assert '<svg' in icon('studio') and 'http' not in icon('studio').split('xmlns=')[0]
