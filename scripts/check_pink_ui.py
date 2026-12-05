"""七页实际Chrome验收与截图；不产生或修改模型实验结果。"""
import shutil
from playwright.sync_api import sync_playwright
from meddeep.config import ROOT
from meddeep.storage import atomic_json


def main():
    out=ROOT/'outputs/phase5/screenshots'; out.mkdir(parents=True,exist_ok=True)
    public=ROOT/'docs/assets/pink'; public.mkdir(parents=True,exist_ok=True)
    errors=[]; checks=[]; screenshots=[]; scientific_images=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=r'C:\Program Files\Google\Chrome\Application\chrome.exe',headless=True,args=['--disable-gpu'])
        page=browser.new_page(viewport={'width':1440,'height':1050})
        page.on('pageerror',lambda error:errors.append(str(error)))
        def stable():
            page.wait_for_timeout(750)
            page.locator('[data-testid="stStatusWidget"]').wait_for(state='hidden',timeout=180000)
            assert page.locator('[data-testid="stException"]').count()==0
        def nav(label):
            sidebar=page.locator('[data-testid="stSidebar"]')
            sidebar.get_by_text(label,exact=True).click(); stable()
            selected=sidebar.locator('label:has(input:checked)')
            colors=selected.evaluate('(e)=>({bg:getComputedStyle(e).backgroundColor,text:getComputedStyle(e.querySelector("p")).color})')
            assert colors=={'bg':'rgb(169, 67, 112)','text':'rgb(255, 255, 255)'},colors
            checks.append('navigation '+label)
        def shot(name,publish=False):
            stable(); path=out/(name+'.png'); page.screenshot(path=str(path),animations='disabled',timeout=60000); screenshots.append(str(path.relative_to(ROOT)))
            if publish: shutil.copy2(path,public/path.name)
        def choose(label,value):
            page.locator('[data-testid="stSelectbox"]').filter(has=page.get_by_text(label,exact=True)).first.get_by_role('combobox').click()
            page.get_by_role('option',name=value,exact=True).click(); stable()
        def verify_images():
            # UI主题绝不能改变科学图像滤镜/透明度/混合模式。
            images=page.locator('[data-testid="stImage"] img')
            for i in range(min(images.count(),3)):
                values=images.nth(i).evaluate('(e)=>({filter:getComputedStyle(e).filter,opacity:getComputedStyle(e).opacity,blend:getComputedStyle(e).mixBlendMode})')
                assert values=={'filter':'none','opacity':'1','blend':'normal'},values
                scientific_images.append(values)
        page.goto('http://127.0.0.1:8503',wait_until='networkidle',timeout=120000)
        page.get_by_role('button',name='进入多模态检索',exact=True).wait_for(timeout=60000)
        assert page.locator('[data-testid="stAppViewContainer"]').evaluate('(e)=>getComputedStyle(e).backgroundColor')=='rgb(255, 247, 250)'
        nav('首页'); shot('01_home',True)
        caption=page.locator('[data-testid="stCaptionContainer"]').first
        assert caption.evaluate('(e)=>getComputedStyle(e).opacity')=='1'
        checks.append('secondary text full opacity and contrast')
        nav('统一检索'); shot('02_search_inputs',True)
        page.get_by_role('textbox',name='英文医学文本',exact=True).fill('Head CT demonstrating left parotiditis.')
        page.get_by_role('button',name='开始检索',exact=True).click()
        page.get_by_text('本次检索：文本搜图',exact=False).wait_for(timeout=180000); stable()
        page.locator('[data-testid="stImage"]').first.scroll_into_view_if_needed(); shot('02_search'); verify_images()
        checks.append('text input and real result cards')
        nav('医学概念定位')
        page.get_by_text('Phase 3B 区域监督响应',exact=True).wait_for(timeout=180000); stable()
        choose('内置演示','成功案例 · 心脏增大')
        page.locator('[data-testid="stImage"]').first.scroll_into_view_if_needed(); shot('03_grounding',True); verify_images()
        page.get_by_text('专业探索 · Token与局部交互',exact=True).click(); stable()
        token_group=page.locator('[data-testid="stRadio"]').filter(has=page.get_by_text('区域模型 Token',exact=True))
        token_group.locator('label[data-baseweb="radio"]').nth(1).click(); stable()
        checks.append('grounding real image, heatmap and token switch')
        nav('细粒度交互')
        page.get_by_role('textbox',name='英文文本或片段（保留否定词）').fill('No pleural effusion or pneumothorax.')
        page.get_by_role('button',name='计算细粒度交互',exact=True).click()
        page.get_by_text('0: no',exact=True).wait_for(timeout=180000); page.get_by_text('0: no',exact=True).click(); stable()
        page.locator('[data-testid="stImage"]').first.scroll_into_view_if_needed(); shot('04_interaction'); verify_images()
        matrix=page.locator('[data-testid="stExpander"]').filter(has=page.get_by_text('完整 Token-Patch 相似度矩阵',exact=True))
        matrix.scroll_into_view_if_needed(); stable()
        assert matrix.locator('[data-testid="stDataFrame"]').count()==1
        matrix.screenshot(path=str(out/'04b_similarity_matrix.png'),animations='disabled',timeout=60000)
        screenshots.append(str((out/'04b_similarity_matrix.png').relative_to(ROOT)))
        checks.append('negation, patch grid and scientific matrix')
        nav('检索对比')
        page.get_by_text('文本搜图',exact=True).first.click(); stable()
        page.get_by_role('button',name='开始检索',exact=True).click()
        page.get_by_text('同一查询、同一候选库。',exact=False).wait_for(timeout=180000); stable()
        page.locator('[data-testid="stImage"]').first.scroll_into_view_if_needed(); shot('05_comparison')
        checks.append('three-column comparison')
        nav('模型中心'); shot('06_models',True)
        assert page.get_by_text('525,825 可训练参数',exact=True).count()>=1
        checks.append('model cards and historical table')
        nav('系统信息'); shot('07_system',True)
        assert page.get_by_text('运行环境',exact=True).count()==1
        checks.append('real environment metrics and data source cards')
        page.set_viewport_size({'width':1280,'height':800}); nav('首页')
        page.locator('[data-testid="stMain"]').evaluate('(e)=>e.scrollTo({top:0,behavior:"instant"})')
        shot('08_laptop_home',True)
        # Streamlit主体内部允许竖向滚动，禁止整体横向溢出。
        geometry=page.locator('[data-testid="stMain"]').evaluate('(e)=>({client:e.clientWidth,scroll:e.scrollWidth})')
        assert geometry['scroll']<=geometry['client']+2,geometry
        checks.append('1280x800 laptop layout')
        page.set_viewport_size({'width':390,'height':844}); stable()
        page.locator('[data-testid="stMain"]').evaluate('(e)=>e.scrollTo({top:0,behavior:"instant"})')
        # 小屏保留原生侧栏折叠和卡片换行。
        shot('09_small_screen_home'); checks.append('small-screen layout snapshot')
        browser.close()
    assert not errors,errors
    atomic_json(ROOT/'outputs/phase5/browser_check.json',{'url':'http://127.0.0.1:8503','browser':'Chrome / existing Playwright 1.51.0',
        'checks':checks,'page_errors':errors,'screenshots':screenshots,'seven_routes':['首页','统一检索','医学概念定位','细粒度交互','检索对比','模型中心','数据准备'],
        'display_alias':{'数据准备':'系统信息'},'selected_navigation_white_on_rose':True,'scientific_image_styles':scientific_images,
        'public_media':'Only no-ROCO or NIH-derived images copied into docs/assets/pink; full seven-page screenshots remain local.'})
    print('七页粉色主题浏览器检查通过',len(checks))


if __name__=='__main__': main()
