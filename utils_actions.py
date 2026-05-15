import os
import time
import subprocess
import requests
from pathlib import Path
from playwright.sync_api import sync_playwright
import winreg

def get_chrome_path():
    paths = [
        r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\chrome.exe",
        r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\App Paths\chrome.exe"
    ]
    for path in paths:
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path) as key:
                return winreg.QueryValue(key, None)
        except: continue
    common_paths = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        str(Path.home() / "AppData" / "Local" / "Google" / "Chrome" / "Application" / "chrome.exe")
    ]
    for p in common_paths:
        if Path(p).exists(): return p
    raise FileNotFoundError("크롬 브라우저를 찾을 수 없습니다.")

CHROME_PATH = get_chrome_path()
DEBUG_PORT = 9222
USER_DATA_DIR = str(Path.home() / "AppData" / "Local" / "Google" / "Chrome" / "User Data" / "AutomationProfile")

class BrowserManager:
    def __init__(self):
        self.playwright = None
        self.browser = None
        self._page = None

    def _is_chrome_running(self):
        try:
            return requests.get(f"http://localhost:{DEBUG_PORT}/json/version", timeout=1).status_code == 200
        except: return False

    def connect(self):
        if not self._is_chrome_running():
            Path(USER_DATA_DIR).mkdir(parents=True, exist_ok=True)
            cmd = [CHROME_PATH, f"--remote-debugging-port={DEBUG_PORT}", f"--user-data-dir={USER_DATA_DIR}", "--lang=ko-KR", "--no-first-run", "--no-default-browser-check", "about:blank"]
            subprocess.Popen(cmd)
            time.sleep(3)
        if not self.playwright:
            self.playwright = sync_playwright().start()
            self.browser = self.playwright.chromium.connect_over_cdp(f"http://localhost:{DEBUG_PORT}")
            context = self.browser.contexts[0]
            self._page = context.pages[0] if context.pages else context.new_page()
        return self._page

    def page(self):
        return self._page

    def wait_for_js(self, timeout=30):
        self._page.wait_for_load_state("networkidle", timeout=timeout*1000)
        self._page.wait_for_function("document.readyState === 'complete'", timeout=timeout*1000)

browser = BrowserManager()

def find_element(selector):
    return browser.page().locator(selector)

def chromeopen(url, check_selector=None):
    for i in range(3):
        try:
            page = browser.connect()
            page.goto(url, wait_until="domcontentloaded")
            browser.wait_for_js()
            if check_selector:
                page.wait_for_selector(check_selector, state="visible", timeout=5000)
            print(f"✓ 접속 성공: {url}")
            return page  # <<< 이 부분이 추가되었습니다.
        except Exception as e:
            if i == 2: raise e
            time.sleep(2)

def inputext(selector, text):
    el = find_element(selector)
    el.scroll_into_view_if_needed()
    el.click()
    browser.page().keyboard.press("Control+A")
    browser.page().keyboard.press("Backspace")
    el.fill(str(text))

def click_and_wait(selector, next_page_check=None):
    el = find_element(selector)
    el.click()
    browser.page().wait_for_load_state("load")
    if next_page_check:
        browser.page().wait_for_selector(next_page_check, state="visible", timeout=7000)
