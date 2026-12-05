"""Phase4真实浏览器验收；截图只在允许清单中挑选NIH或无图页面公开。"""
import shutil
from playwright.sync_api import sync_playwright
from meddeep.config import ROOT
from meddeep.storage import atomic_json


def main():
    out=ROOT/'outputs/phase4/screenshots'; out.mkdir(parents=True,exist_ok=True)
    public=ROOT/'docs/assets'; public.mkdir(parents=True,exist_ok=True)
    errors=[]; checks=[]; public_files=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=r'C:\Program Files\Google\Chrome\Application\chrome.exe',headless=True)
        page=browser.new_page(viewport={'width':1500,'height':1050})
        page.on('pageerror',lambda error:errors.append(str(error)))
        def stable():
            page.wait_for_timeout(900)
            page.locator('[data-testid="stStatusWidget"]').wait_for(state='hidden',timeout=180000)
            assert page.locator('[data-testid="stException"]').count()==0
        def shot(name,allow_public=False):
            stable(); path=out/(name+'.png'); page.screenshot(path=str(path))
            if allow_public:
                shutil.copy2(path,public/path.name); public_files.append(path.name)
        def nav(name): page.get_by_text(name,exact=True).first.click(); stable()
        def choose(label,value):
            box=page.locator('[data-testid="stSelectbox"]').filter(has=page.get_by_text(label,exact=True)).first
            box.get_by_role('combobox').click()
            page.get_by_role('option',name=value,exact=True).click(); stable()
        page.goto('http://127.0.0.1:8503',wait_until='networkidle',timeout=120000)
        page.get_by_role('button',name='进入多模态检索',exact=True).wait_for(timeout=60000)
        shot('final_home',True); checks.append('homepage and entry points')
        page.get_by_role('button',name='进入多模态检索',exact=True).click(); stable()
        shot('final_search_controls',True)
        for task in ['文本搜图','图像搜文','图像搜图','图文联合检索']:
            page.get_by_text(task,exact=True).first.click(); stable()
            page.get_by_role('button',name='开始检索',exact=True).click()
            page.get_by_text('本次检索：'+task,exact=False).wait_for(timeout=180000); stable()
            assert page.locator('[data-testid="stImage"]').count()>=5
            checks.append('real global '+task)
        page.locator('[data-testid="stImage"]').first.scroll_into_view_if_needed(); shot('local_only_search_results')
        nav('细粒度交互')
        page.get_by_role('textbox',name='英文文本或片段（保留否定词）').fill('No pleural effusion or pneumothorax.')
        page.get_by_role('button',name='计算细粒度交互',exact=True).click()
        page.get_by_text('0: no',exact=True).wait_for(timeout=180000); stable()
        page.get_by_text('0: no',exact=True).click(); stable()
        page.locator('[data-testid="stImage"]').first.scroll_into_view_if_needed(); shot('local_only_token_patch')
        checks.append('real token/patch, negation and heatmap')
        page.get_by_role('textbox',name='英文文本或片段（保留否定词）').fill('Cardiomegaly with pleural effusion.')
        page.get_by_role('button',name='计算细粒度交互',exact=True).click(); stable()
        assert page.get_by_text('当前已提交：',exact=False).count()==1
        checks.append('modified text recomputation')
        nav('检索对比')
        page.get_by_text('文本搜图',exact=True).first.click(); stable()
        page.get_by_role('button',name='开始检索',exact=True).click()
        page.get_by_text('同一查询、同一候选库。',exact=False).wait_for(timeout=180000); stable()
        assert page.get_by_role('heading',name='Local MaxSim',exact=True).count()==1
        checks.append('global/local/two-stage comparison')
        nav('医学概念定位')
        page.get_by_text('Phase 3B 区域监督响应',exact=True).wait_for(timeout=180000); stable()
        for preset,name in [('成功案例 · 心脏增大','final_grounding_success'),('失败案例 · 肺不张','final_grounding_failure'),('退化案例 · 胸腔积液','final_grounding_regressed')]:
            choose('内置演示',preset)
            page.locator('[data-testid="stImage"]').first.scroll_into_view_if_needed(); shot(name,True)
            checks.append(preset)
        choose('支持的医学概念','Nodule')
        page.get_by_text('该图没有当前概念的框标注',exact=False).wait_for(timeout=60000)
        checks.append('concept switch, unlabeled is not negative')
        page.get_by_text('Token-Patch 匹配过程',exact=True).click(); stable()
        page.get_by_text('Token-Patch 匹配过程',exact=True).scroll_into_view_if_needed(); shot('final_grounding_matrix',True)
        nav('模型中心'); shot('final_model_center',True); checks.append('real historical metrics')
        nav('首页'); checks.append('return home')
        browser.close()
    assert not errors,errors
    atomic_json(ROOT/'outputs/phase4/browser_check.json',{'url':'http://127.0.0.1:8503','browser':'Installed Chrome / Playwright 1.51.0',
        'checks':checks,'page_errors':errors,'public_screenshots':public_files,
        'media_policy':'Only screenshot pages without ROCO images, or NIH derived images with source attribution, are copied to docs/assets.'})
    print('最终浏览器验收通过，检查数：',len(checks))


if __name__=='__main__': main()
