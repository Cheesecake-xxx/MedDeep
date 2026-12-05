"""真实 Chrome/Streamlit UI 验收；需要已启动8503和项目 Playwright。"""
import json
from playwright.sync_api import sync_playwright
from meddeep.config import ROOT


def main():
    output=ROOT/'outputs/phase3a5/screenshots'; output.mkdir(parents=True,exist_ok=True)
    errors=[]; checks=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=r'C:\Program Files\Google\Chrome\Application\chrome.exe',headless=True)
        page=browser.new_page(viewport={'width':1500,'height':1000},device_scale_factor=1)
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto('http://127.0.0.1:8503',wait_until='networkidle',timeout=120000)
        page.get_by_text('统一检索',exact=True).first.click()
        def verify(name):
            page.wait_for_timeout(800)
            page.locator('[data-testid="stStatusWidget"]').wait_for(state='hidden',timeout=180000)
            page.wait_for_timeout(300)
            assert page.locator('[data-testid="stException"]').count()==0
            page.screenshot(path=str(output/f'{name}.png'),full_page=True)
            checks.append(name)
        page.get_by_role('button',name='开始检索',exact=True).click()
        page.get_by_text('全局余弦：',exact=False).first.wait_for(timeout=180000)
        verify('01_global')
        page.locator('[data-testid="stImage"]').first.scroll_into_view_if_needed()
        page.screenshot(path=str(output/'01b_global_results.png'))
        page.get_by_text('检索对比',exact=True).first.click()
        page.get_by_role('button',name='开始检索',exact=True).click()
        page.get_by_text('同一查询、同一候选库。',exact=False).wait_for(timeout=180000)
        verify('02_comparison')
        page.locator('[data-testid="stImage"]').first.scroll_into_view_if_needed()
        page.screenshot(path=str(output/'02b_comparison_results.png'))
        page.get_by_text('细粒度交互',exact=True).first.click()
        page.get_by_role('textbox',name='英文文本或片段（保留否定词）').fill('No pleural effusion or pneumothorax.')
        page.get_by_role('button',name='计算细粒度交互',exact=True).click()
        page.get_by_text('点击 Token',exact=True).wait_for(timeout=180000)
        page.get_by_text('0: no',exact=True).first.click()
        page.get_by_text('原图保留',exact=True).wait_for()
        verify('03_token_no')
        page.locator('[data-testid="stImage"]').first.scroll_into_view_if_needed()
        page.screenshot(path=str(output/'03b_response_detail.png'))
        page.get_by_text('完整 Token-Patch 相似度矩阵',exact=True).scroll_into_view_if_needed()
        page.screenshot(path=str(output/'03c_matrix.png'))
        page.get_by_text('模型中心',exact=True).first.click()
        page.get_by_text('真实训练记录 · infonce',exact=True).wait_for(timeout=30000)
        verify('04_models')
        page.get_by_text('数据准备',exact=True).first.click()
        page.get_by_text('完整操作与限制见',exact=False).wait_for()
        verify('05_data_readiness')
        browser.close()
    assert not errors,errors
    (output.parent/'browser_check.json').write_text(json.dumps({'url':'http://127.0.0.1:8503','browser':'Installed Google Chrome / Playwright 1.51.0',
        'checks':checks,'page_errors':errors,'screenshots':[str(p.relative_to(ROOT)) for p in output.glob('*.png')]},ensure_ascii=False,indent=2),encoding='utf-8')
    print('真实浏览器检查通过：'+', '.join(checks))


if __name__=='__main__': main()
