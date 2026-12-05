"""真实Chrome验收上下文帮助：悬停、点击、键盘、中英及七页覆盖。"""
import json,time
from playwright.sync_api import sync_playwright
from meddeep.config import ROOT


def main():
    directory=ROOT/'outputs/ui_help/screenshots'; directory.mkdir(parents=True,exist_ok=True)
    checks=[]; counts={}
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=r'C:\Program Files\Google\Chrome\Application\chrome.exe',headless=True,args=['--disable-gpu'])
        page=browser.new_page(viewport={'width':1440,'height':1080},device_scale_factor=1)
        page.set_default_timeout(60000)
        def settle():
            time.sleep(.8)
            page.locator('[data-testid="stStatusWidget"]').wait_for(state='hidden')
            assert not page.locator('[data-testid="stException"]').count()
        def choose(label):
            page.locator('[data-testid="stSidebar"]').get_by_text(label,exact=True).click(); settle()
        def language(label):
            page.get_by_role('combobox').first.click(); page.get_by_role('option',name=label,exact=True).click(); settle()
        page.goto('http://127.0.0.1:8503'); settle()
        hint=page.locator('[data-help-topic="page_home"]').first
        hint.locator('summary').hover()
        assert hint.locator('[role="note"]').is_visible()
        checks.append('Custom help opens on hover')
        hint.locator('summary').click(); page.mouse.move(700,20)
        assert hint.locator('details').evaluate('(el)=>el.open') and hint.locator('[role="note"]').is_visible()
        checks.append('Click keeps explanation open after pointer leaves')
        page.screenshot(path=str(directory/'01_home_help.png'),animations='disabled')
        hint.locator('summary').click(); hint.locator('summary').focus(); page.keyboard.press('Enter')
        assert hint.locator('details').evaluate('(el)=>el.open')
        checks.append('Keyboard Enter opens explanation')
        choose('统一检索')
        block=page.locator('[data-testid="stSlider"]').filter(has=page.get_by_text('Top-K',exact=True))
        icon=block.locator('[data-testid="stTooltipIcon"]')
        icon.hover(); time.sleep(.4)
        assert page.get_by_text('控制页面最多展示多少条结果。',exact=False).is_visible()
        checks.append('Native Top-K help displays plain-language explanation')
        page.screenshot(path=str(directory/'02_topk_help.png'),animations='disabled')
        page.get_by_role('button',name='开始检索',exact=True).click(); settle()
        assert page.get_by_text('检索结果 #1',exact=True).is_visible()
        result_hint=page.locator('[data-help-topic="result"]').first
        result_hint.locator('summary').click(); page.mouse.move(700,20)
        assert result_hint.locator('[role="note"]').is_visible()
        assert page.get_by_text('检索结果 #1',exact=True).is_visible()
        checks.append('Result explanation opens without losing real retrieved results')
        page.screenshot(path=str(directory/'03_result_help.png'),animations='disabled')
        routes=['首页','统一检索','医学概念定位','细粒度交互','检索对比','模型中心','系统信息']
        for name in routes:
            choose(name)
            if name=='细粒度交互':
                page.get_by_role('button',name='计算细粒度交互',exact=True).click(); settle()
                matrix_hint=page.locator('[data-help-topic="matrix"]').last
                matrix_hint.locator('summary').click(); page.mouse.move(700,20)
                assert matrix_hint.locator('[role="note"]').is_visible()
                page.screenshot(path=str(directory/'04_matrix_help.png'),animations='disabled')
                checks.append('Real Token-Patch matrix has explanatory help')
            if name=='医学概念定位':
                assert page.locator('[data-testid="stImage"]').count()==3
                assert page.locator('[data-help-topic="ground_before"]').count()==1
                assert page.locator('[data-help-topic="ground_after"]').count()==1
                checks.append('Real original and both NIH response images have specific explanations')
            counts[name]={'custom':page.locator('.md-context-help').count(),'native':page.locator('[data-testid="stTooltipIcon"]').count()}
            assert counts[name]['custom']>0 and counts[name]['native']>0
        checks.append('All seven pages expose native and custom help')
        language('English')
        choose('Home')
        hint=page.locator('[data-help-topic="page_home"]').first
        hint.locator('summary').hover()
        assert 'Start here.' in hint.locator('[role="note"]').inner_text()
        page.screenshot(path=str(directory/'05_english_help.png'),animations='disabled')
        checks.append('English help follows language switch')
        language('中文'); assert page.locator('[data-testid="stSidebar"]').get_by_text('首页',exact=True).is_visible()
        checks.append('Chinese navigation restored')
        browser.close()
    report={'passed':len(checks),'checks':checks,'page_help_counts':counts,'screenshots':5}
    (ROOT/'outputs/ui_help/browser.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False))


if __name__=='__main__': main()
