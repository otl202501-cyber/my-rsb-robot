from utils_actions import chromeopen, inputext, click_and_wait, browser

def Sub_02_네이버부동산():
    # 1. 네이버 부동산 접속 (검색창이 나올 때까지 대기)
    page = chromeopen("https://land.naver.com/", check_selector="#wrap .inner_wrap:nth-child(1)")

    # 2. 지역 선택 (예: "경기도")
    page.locator("#loc_view1 > .selectbox-box").click()

    # 3. 지역 옵션 추출 (예: "서울시, 경기도, 인천시 등") 및 "서울시" 선택

    selected_region = page.locator("body > div:nth-child(3) > div > ul > li").all_inner_texts()
    
        
    # 4. 결과 확인 (검색 결과 영역인 #search 가 보일 때까지 대기)
    try:
        print("selected_region:", selected_region)
    except:
        print("! 검색 결과를 찾을 수 없습니다.")

if __name__ == "__main__":
    Sub_02_네이버부동산()
