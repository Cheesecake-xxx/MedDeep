"""用本机Chrome检查实际中英界面；不执行训练或改写模型数据。"""
import json,re,time
from pathlib import Path
from playwright.sync_api import sync_playwright
from meddeep.config import ROOT


def main():
    target=ROOT/'outputs/i18n/screenshots'; target.mkdir(parents=True,exist_ok=True)
    checks=[]
    with sync_playwright() as playwright:
        browser=playwright.chromium.launch(executable_path=r'C:\Program Files\Google\Chrome\Application\chrome.exe',headless=True,args=['--disable-gpu'])
        page=browser.new_page(viewport={'width':1440,'height':1050},device_scale_factor=1)
        page.set_default_timeout(60000)
        def settle():
            time.sleep(.8)
            page.locator('[data-testid="stStatusWidget"]').wait_for(state='hidden')
            assert page.locator('[data-testid="stException"]').count()==0
        def language(name):
            page.get_by_role('combobox').first.click()
            page.get_by_role('option',name=name,exact=True).click(); settle()
        page.goto('http://127.0.0.1:8503'); settle()
        language('English')
        assert page.get_by_role('button',name='Open Multimodal Search',exact=True).is_visible()
        checks.append('English homepage and navigation')
        pages=['Home','Multimodal Search','Medical Concept Grounding','Fine-grained Interaction','Retrieval Comparison','Model Center','System Information']
        untranslated={}
        for number,name in enumerate(pages,1):
            page.locator('[data-testid="stSidebar"]').get_by_text(name,exact=True).click(); settle()
            if name=='Multimodal Search':
                page.get_by_role('textbox',name='English Medical Text',exact=True).fill('No pleural effusion or pneumothorax.')
                page.get_by_role('button',name='Search',exact=True).click(); settle()
                assert page.get_by_text('Search Result #1',exact=True).is_visible()
                language('中文')
                assert page.get_by_role('textbox',name='英文医学文本',exact=True).input_value()=='No pleural effusion or pneumothorax.'
                assert page.get_by_text('检索结果 #1',exact=True).is_visible()
                language('English')
                checks.append('Real search results and query survive both language switches')
            if name=='Fine-grained Interaction':
                page.get_by_role('button',name='Compute Fine-grained Interaction',exact=True).click(); settle()
                assert page.locator('[data-testid="stDataFrame"]').count()>=2
                checks.append('Real token-patch matrix and image responses render')
            if name=='Retrieval Comparison':
                page.get_by_role('button',name='Search',exact=True).click(); settle()
                assert page.get_by_role('heading',name='Local MaxSim',exact=True).is_visible()
            if name=='Medical Concept Grounding':
                assert page.locator('[data-testid="stImage"]').count()==3
                checks.append('Real NIH original, unsupervised and supervised responses render')
            text=page.locator('[data-testid="stMain"]').inner_text()
            untranslated[name]=re.findall(r'[^\n]*[\u4e00-\u9fff][^\n]*',text)
            page.locator('[data-testid="stMain"]').evaluate('(e)=>e.scrollTo({top:0,behavior:"instant"})')
            page.screenshot(path=str(target/f'{number:02d}_english.png'),full_page=False,animations='disabled')
            checks.append('English page: '+name)
        language('中文')
        assert page.locator('[data-testid="stSidebar"]').get_by_text('系统信息',exact=True).is_visible()
        checks.append('Chinese navigation restored')
        browser.close()
    record={'checks':checks,'passed':len(checks),'untranslated_main_text':untranslated,'screenshots':7}
    (ROOT/'outputs/i18n/browser.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(record,ensure_ascii=False))


if __name__=='__main__': main()
