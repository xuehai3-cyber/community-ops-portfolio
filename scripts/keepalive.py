"""定时唤醒 P4 复盘台，避免 Streamlit 免费版休眠后 HR 打不开。"""
import sys
import time

from playwright.sync_api import sync_playwright

URL = "https://community-ops-portfolio-imtmpckintg4mnmdmbqbuz.streamlit.app/"
WAKE_TEXT = "Yes, get this app back up"


def main() -> int:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(URL, wait_until="domcontentloaded", timeout=90000)
        page.wait_for_timeout(8000)

        body = page.locator("body").inner_text()
        if "gone to sleep" in body.lower():
            try:
                page.get_by_text(WAKE_TEXT, exact=False).click(timeout=15000)
                print("已点击唤醒")
            except Exception as exc:  # noqa: BLE001
                print("唤醒按钮点击失败：", exc)
        else:
            print("应用在线，无需唤醒")

        deadline = time.time() + 300
        while time.time() < deadline:
            page.wait_for_timeout(10000)
            try:
                text = page.locator("body").inner_text()
            except Exception:  # noqa: BLE001
                text = ""
            if "帖子流" in text or "社区运营" in text:
                print("应用已就绪")
                browser.close()
                return 0
            print("等待中……")

        print("超时未就绪，页面文本：", text[:200])
        browser.close()
        return 1


if __name__ == "__main__":
    sys.exit(main())
