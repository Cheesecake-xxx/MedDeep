from playwright.sync_api import sync_playwright
from meddeep.config import ROOT


def main():
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=r'C:\Program Files\Google\Chrome\Application\chrome.exe',headless=True)
        page=browser.new_page()
        root=ROOT/'data/phase3b/metadata'
        for name,identifier in [('BBox_List_2017.csv','219760940956'),('FAQ_CHESTXRAY.pdf','249502714403')]:
            page.goto('https://nihcc.app.box.com/v/ChestXray-NIHCC/file/'+identifier,wait_until='domcontentloaded',timeout=90000)
            try:
                with page.expect_download(timeout=30000) as download:
                    page.get_by_role('button',name='下载',exact=True).click(timeout=30000)
                download.value.save_as(str(root/('official_'+name)))
                print('Downloaded public file:',name)
            except Exception as error: print('Public UI download unavailable:',name,type(error).__name__)
        browser.close()


if __name__=='__main__': main()
