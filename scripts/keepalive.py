"""定时唤醒 P4 复盘台，避免 Streamlit 免费版休眠后 HR 打不开。"""
import sys
import time

from playwright.sync_api import sync_playwright

URL = "https://community-ops-portfolio-imtmpckintg4mnmdmbqbuz.streamlit.app/"
READY_TITLE_KEYWORD = "复盘台"


def main() -> int:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(URL, wait_until="domcontentloaded", timeout=90000)
        page.wait_for_timeout(6000)

        if page.get_by_text("gone to sleep", exact=False).count():
            try:
                page.get_by_text("Yes, get this app back up", exact=False).first.click(timeout=15000)
                print("已点击唤醒")
            except Exception as exc:  # noqa: BLE001
                print("唤醒按钮点击失败：", exc)

        deadline = time.time() + 300
        while time.time() < deadline:
            title = page.title()
            if READY_TITLE_KEYWORD in title:
                print("应用已就绪：", title)
                browser.close()
                return 0
            print("等待中，当前标题：", title)
            page.wait_for_timeout(10000)

        print("超时未就绪，最后标题：", page.title())
        browser.close()
        return 1


if __name__ == "__main__":
    sys.exit(main())
