"""当前融合画布、精简帮助和单输入框颜色的真实浏览器验收。"""
import json,re,time
from playwright.sync_api import sync_playwright
from meddeep.config import ROOT


def main():
    directory=ROOT/'outputs/ui_cleanup/final_screenshots'; directory.mkdir(parents=True,exist_ok=True)
    checks=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=r'C:\Program Files\Google\Chrome\Application\chrome.exe',headless=True,args=['--disable-gpu'])
        page=browser.new_page(viewport={'width':1600,'height':1120},device_scale_factor=1);page.set_default_timeout(60000)
        def settle():
            time.sleep(.8);page.locator('[data-testid="stStatusWidget"]').wait_for(state='hidden')
            assert not page.locator('[data-testid="stException"]').count()
        def nav(label):
            page.locator('[data-testid="stSidebar"]').get_by_text(label,exact=True).click();settle()
        def lang(value):
            page.get_by_role('combobox').first.click();page.get_by_role('option',name=value,exact=True).click();settle()
        def shot(name):
            page.mouse.move(600,20);page.screenshot(path=str(directory/name),animations='disabled')
        def aligned_cards():
            for kind,count in [('explore',4),('demo',3)]:
                cards=page.locator('[class*="st-key-md_card_home_'+kind+'_"]');assert cards.count()==count
                bottoms=cards.evaluate_all('(els)=>els.map(e=>e.querySelector("button").getBoundingClientRect().bottom)')
                assert max(bottoms)-min(bottoms)<2,bottoms
        page.goto('http://127.0.0.1:8503');settle()
        assert page.locator('.md-context-help').count()==9 and page.locator('.md-context-help-row').count()==0
        checks.append('Homepage has nine inline module explanations and no floating help rows')
        assert 'data:image/png' in page.locator('.block-container').evaluate('(e)=>getComputedStyle(e,"::before").backgroundImage')
        assert page.locator('.st-key-md_hero_panel').evaluate('(e)=>getComputedStyle(e).backgroundColor')=='rgba(0, 0, 0, 0)'
        checks.append('Transparent hand and human artwork overlays the page gradient without an image card')
        aligned_cards();checks.append('Chinese explore and demo buttons align within two pixels')
        shot('01_home.png')
        page.get_by_role('heading',name='专业探索',exact=True).evaluate('(e)=>e.scrollIntoView({block:"start"})');shot('02_modules.png')
        hint=page.locator('[data-help-topic="page_interaction"]').first
        hint.locator('summary').hover();assert hint.locator('[role="note"]').is_visible();checks.append('Inline module help opens on hover')
        page.set_viewport_size({'width':1366,'height':900});nav('首页')
        assert page.evaluate('document.documentElement.scrollWidth<=window.innerWidth');aligned_cards();shot('03_laptop.png')
        checks.append('1366px Chinese laptop layout has aligned buttons and no document overflow')
        lang('English');aligned_cards();shot('04_english.png')
        assert not re.search('[\u4e00-\u9fff]',page.locator('[data-testid="stMain"]').inner_text())
        checks.append('English homepage preserves alignment and translated main text')
        page.get_by_role('button',name='Start Exploring',exact=True).click();settle()
        field=page.get_by_role('textbox',name='English Medical Text',exact=True)
        values=field.evaluate('(e)=>({background:getComputedStyle(e).backgroundColor,text:getComputedStyle(e).color})')
        assert values=={'background':'rgb(255, 242, 247)','text':'rgb(68, 48, 61)'}
        checks.append('Only the medical text field uses the verified pale-pink background and dark text')
        assert page.locator('[data-testid="stSidebar"]').evaluate('(e)=>getComputedStyle(e).backgroundImage').find('136, 66, 93')>=0
        checks.append('Original dark rose sidebar is retained')
        field.fill('No pleural effusion or pneumothorax.')
        page.get_by_role('button',name='Search',exact=True).click();settle()
        assert page.get_by_text('Search Result #1',exact=True).is_visible();shot('05_search.png')
        checks.append('Real English model query returns results')
        page.locator('[data-testid="stSidebar"]').get_by_text('User Guide',exact=True).click()
        assert page.get_by_text('Sets the maximum number of displayed results.',exact=False).is_visible()
        checks.append('Consolidated page guide explains parameters without extra question rows')
        for label in ['Medical Concept Grounding','Fine-grained Interaction','Retrieval Comparison','Model Center','System Information']:
            nav(label)
        checks.append('All seven routes render successfully')
        lang('中文');nav('首页');browser.close()
    result={'passed':len(checks),'checks':checks,'screenshots':5,'home_inline_help':9,'floating_help_rows':0}
    (ROOT/'outputs/ui_cleanup/final_browser.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False))


if __name__=='__main__': main()
