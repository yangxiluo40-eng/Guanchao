"""Optional interactive reader. Run on the desktop, never as a server endpoint."""
import argparse
from pathlib import Path
from urllib.parse import urlsplit

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--port',choices=('8768','8771'),default='8771')
    args=parser.parse_args()
    try:from playwright.sync_api import sync_playwright
    except ImportError:raise SystemExit('Install with python -m pip install playwright, then python -m playwright install chromium')
    script=(Path(__file__).parent/'browser-addon'/'capture.js').read_text('utf8')
    origin='http://127.0.0.1:'+args.port
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=False,chromium_sandbox=True)
        # Separate sessions. Only the local control window can request an explicit snapshot.
        local=browser.new_context(accept_downloads=False)
        other=browser.new_context(accept_downloads=False,permissions=[])
        control=local.new_page()
        remote=other.new_page()
        remote.set_content('<title>观潮 · 来源窗口</title><h2>在上方地址栏打开目标网站，按需在原站登录。</h2><p>找到目标列表后，回到观潮窗口，点击浏览器授权，再读取来源窗口。</p>')
        def read(source):
            if source['page']!=control or source['frame']!=control.main_frame or control.url!=origin+'/':return None
            pages=[p for p in other.pages if not p.is_closed() and urlsplit(p.url).scheme=='https']
            if len(pages)!=1:return None
            page=pages[0]
            host=urlsplit(page.url).hostname
            result=page.evaluate('('+script+')()')
            if isinstance(result,dict) and result.get('host')==host==urlsplit(page.url).hostname:
                return result
            return None
        control.expose_binding('gcReadSource',read)
        control.goto(origin+'/')
        control.bring_to_front()
        try:control.wait_for_event('close',timeout=0)
        finally:browser.close()

if __name__=='__main__':main()
