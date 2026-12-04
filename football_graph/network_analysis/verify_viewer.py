from pathlib import Path
import sys,json
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE.parent/'analysis_vendor'))
from playwright.sync_api import sync_playwright

def main():
    errors=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=r'C:\Program Files\Google\Chrome\Application\chrome.exe',headless=True)
        page=browser.new_page(viewport={'width':1400,'height':1050},device_scale_factor=1)
        page.on('pageerror',lambda error:errors.append(str(error)))
        page.goto((BASE/'network.html').as_uri());page.wait_for_function('visible.length===746')
        assert page.locator('#pick option').count()==747
        page.locator('#search').fill('Huế');page.wait_for_timeout(200)
        assert 0<page.evaluate('visible.length')<746
        page.locator('#reset').click();assert page.evaluate('visible.length')==746
        page.locator('#kind').select_option('Câu lạc bộ');assert page.evaluate('visible.length')==132
        page.locator('#reset').click();page.locator('#relation').select_option('Đôn lên đội 1')
        assert '184' in page.locator('#status').inner_text()
        page.locator('#reset').click();page.locator('#pick').select_option('DTQG00002')
        assert 'Đội tuyển bóng đá quốc gia Việt Nam' in page.locator('#detail').inner_text()
        assert page.locator('#list li').count()==283
        page.screenshot(path=str(BASE/'viewer_desktop.png'),full_page=True)
        page.locator('#reset').click()
        for width in [390,320]:
            page.set_viewport_size({'width':width,'height':850});page.wait_for_timeout(100)
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'Overflow at {width}'
        page.screenshot(path=str(BASE/'viewer_mobile.png'),full_page=True)
        assert not errors,errors
        browser.close()
    (BASE/'viewer_verification.json').write_text(json.dumps({'status':'passed','checks':['full graph counts','search','reset','node type filter','relationship filter','keyboard node selection','original directed edge list','320px and 390px no overflow'],'javascript_errors':errors},indent=2),encoding='utf-8')
    print('Viewer checks passed')

if __name__=='__main__':main()
