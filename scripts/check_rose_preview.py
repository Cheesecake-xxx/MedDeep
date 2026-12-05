"""参考图风格试版的真实七页和响应式浏览器验收。"""
import json,time,re
from playwright.sync_api import sync_playwright
from meddeep.config import ROOT


def main():
    directory=ROOT/'outputs/rose_preview/screenshots'; directory.mkdir(parents=True,exist_ok=True)
    checks=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=r'C:\Program Files\Google\Chrome\Application\chrome.exe',headless=True,args=['--disable-gpu'])
        page=browser.new_page(viewport={'width':1600,'height':1150},device_scale_factor=1)
        page.set_default_timeout(60000)
        def settle():
            time.sleep(.8); page.locator('[data-testid="stStatusWidget"]').wait_for(state='hidden')
            assert not page.locator('[data-testid="stException"]').count()
        def nav(label):
            page.locator('[data-testid="stSidebar"]').get_by_text(label,exact=True).click(); settle()
        def shot(name):
            page.mouse.move(600,20)
            page.locator('[data-testid="stMain"]').evaluate('(el)=>el.scrollTo({top:0,behavior:"instant"})')
            page.screenshot(path=str(directory/name),animations='disabled')
        def language(value):
            page.get_by_role('combobox').first.click(); page.get_by_role('option',name=value,exact=True).click(); settle()
        page.goto('http://127.0.0.1:8503'); settle()
        assert page.locator('.md-overview-stat').count()==4
        assert 'data:image/png' in page.locator('.st-key-md_hero_panel').evaluate('(el)=>getComputedStyle(el).backgroundImage')
        checks.append('Real dashboard loads artwork and four factual capability cards')
        colors=page.locator('[data-testid="stSidebar"] label[data-baseweb="radio"] p').evaluate_all('(els)=>els.map(el=>getComputedStyle(el).color)')
        assert colors and all(c=='rgb(255, 255, 255)' for c in colors),colors
        checks.append('All sidebar navigation labels are white on dark rose')
        shot('01_home.png')
        page.set_viewport_size({'width':1366,'height':900}); settle()
        assert page.evaluate('document.documentElement.scrollWidth<=window.innerWidth')
        shot('08_laptop.png'); checks.append('1366x900 laptop layout has no document horizontal overflow')
        language('English'); shot('09_english.png')
        assert page.get_by_role('button',name='Start Exploring',exact=True).is_visible()
        assert not re.search('[\u4e00-\u9fff]',page.locator('[data-testid="stMain"]').inner_text())
        checks.append('English dashboard and help render without untranslated main text')
        page.get_by_role('button',name='Start Exploring',exact=True).click(); settle()
        assert page.get_by_role('textbox',name='English Medical Text',exact=True).is_visible()
        checks.append('Hero call to action opens actual retrieval page')
        language('中文'); page.set_viewport_size({'width':1600,'height':1150})
        for i,label in enumerate(['统一检索','医学概念定位','细粒度交互','检索对比','模型中心','系统信息'],2):
            nav(label)
            if label=='统一检索':
                page.get_by_role('button',name='开始检索',exact=True).click(); settle()
                assert page.get_by_text('检索结果 #1',exact=True).is_visible()
                checks.append('Actual model retrieval returns results')
            elif label=='医学概念定位':
                assert page.locator('[data-testid="stImage"]').count()==3
                checks.append('Actual NIH images and response comparison preserved')
            elif label=='细粒度交互':
                page.get_by_role('button',name='计算细粒度交互',exact=True).click(); settle()
                assert page.locator('[data-testid="stDataFrame"]').count()>=2
                hint=page.locator('[data-help-topic="matrix"]').last
                hint.locator('summary').click(); page.mouse.move(600,20)
                assert hint.locator('[role="note"]').is_visible()
                checks.append('Actual matrix renders and contextual help remains clickable')
            shot(f'{i:02d}_page.png')
        checks.append('All seven routes render successfully')
        nav('首页'); browser.close()
    record={'passed':len(checks),'checks':checks,'screenshots':9}
    (ROOT/'outputs/rose_preview/browser.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(record,ensure_ascii=False))


if __name__=='__main__': main()
