from utils_actions import chromeopen, inputext, click_and_wait

def Sub_01_작업():
    # 1. 구글 접속 (검색창이 나올 때까지 대기)
    chromeopen("https://google.com", check_selector="//textarea[@id='APjFqb']")

    # 2. 검색어 입력 (구글 검색창 셀렉터: [name='q'])
    inputext("[name='q']", "Robocorp Playwright")
    
    # 3. 엔터 키 입력으로 검색 실행
    from utils_actions import browser
    browser.page().keyboard.press("Enter")
    
    # 4. 결과 확인 (검색 결과 영역인 #search 가 보일 때까지 대기)
    try:
        browser.page().wait_for_selector("#search", state="visible", timeout=5000)
        print("✓ 검색 결과 확인 완료")
    except:
        print("! 검색 결과를 찾을 수 없습니다.")

if __name__ == "__main__":
    Sub_01_작업()
