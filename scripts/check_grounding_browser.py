"""最终Chrome界面操作截图，保留Phase3A.5历史截图。"""
import json
from playwright.sync_api import sync_playwright
from meddeep.config import ROOT
from meddeep.storage import atomic_json


def main():
    output=ROOT/'outputs/phase3b/screenshots'; output.mkdir(parents=True,exist_ok=True); errors=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=r'C:\Program Files\Google\Chrome\Application\chrome.exe',headless=True)
        page=browser.new_page(viewport={'width':1600,'height':1100})
        page.on('pageerror',lambda error:errors.append(str(error)))
        page.goto('http://127.0.0.1:8503',wait_until='networkidle',timeout=120000)
        page.get_by_text('医学概念定位',exact=True).first.click()
        page.get_by_text('Phase 3B 区域监督响应',exact=True).wait_for(timeout=180000)
        def stable():
            page.wait_for_timeout(1000); page.locator('[data-testid="stStatusWidget"]').wait_for(state='hidden',timeout=180000)
            assert page.locator('[data-testid="stException"]').count()==0
        stable(); page.screenshot(path=str(output/'01_grounding_controls.png'))
        page.locator('[data-testid="stImage"]').first.scroll_into_view_if_needed(); stable(); page.screenshot(path=str(output/'02_grounding_responses.png'))
        page.get_by_text('0: pulmonary',exact=True).first.click(); stable()
        page.screenshot(path=str(output/'03_token_response.png'))
        page.get_by_text('Token-Patch 匹配过程',exact=True).click(); stable()
        page.get_by_text('Token-Patch 匹配过程',exact=True).scroll_into_view_if_needed()
        page.screenshot(path=str(output/'04_grounding_matrix.png'))
        page.get_by_text('统一检索',exact=True).first.click()
        page.get_by_role('button',name='开始检索',exact=True).click()
        page.get_by_text('全局余弦：',exact=False).first.wait_for(timeout=180000); stable()
        page.locator('[data-testid="stImage"]').first.scroll_into_view_if_needed(); page.screenshot(path=str(output/'05_original_global.png'))
        browser.close()
    assert not errors,errors
    atomic_json(output.parent/'browser_check.json',{'url':'http://127.0.0.1:8503','browser':'Google Chrome / Playwright',
        'checks':['grounding page','real heatmaps and annotations','token click','matrix','return to original global search'],'page_errors':errors,
        'screenshots':[str(p.relative_to(ROOT)) for p in output.glob('*.png')]})
    print('区域页面与原始检索真实浏览器验收通过')


if __name__=='__main__': main()
