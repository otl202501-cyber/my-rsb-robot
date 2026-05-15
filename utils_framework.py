import cv2
import pyautogui
import numpy as np
import time
import os
import threading
import win32api
import shutil
import traceback
import sys
import re
from datetime import datetime, timedelta
from functools import wraps
from pynput import mouse

# [중요] 실패 시 상황 보존을 위해 utils_actions의 객체를 참조합니다.
from utils_actions import browser 

# ---------------------------------------------------------------------------
# [클래스] ScreenRecorder: 화면 녹화 및 마우스 시각화
# ---------------------------------------------------------------------------
class ScreenRecorder(threading.Thread):
    def __init__(self, record_path, filename, fps=15.0):
        super().__init__()
        self.filepath = os.path.join(record_path, filename.replace(".avi", ".mp4"))
        self.fps = fps
        self.width, self.height = pyautogui.size()
        self.fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        self.out = cv2.VideoWriter(self.filepath, self.fourcc, self.fps, (self.width, self.height))
        self.stop_event = threading.Event()
        self.scroll_direction = 0
        self.scroll_display_ticks = 0
        self.listener = mouse.Listener(on_scroll=self._on_scroll)
        self.listener.start()

    def _on_scroll(self, x, y, dx, dy):
        if dy > 0: self.scroll_direction = 1
        else: self.scroll_direction = -1
        self.scroll_display_ticks = 10 

    def stop(self):
        self.stop_event.set()
        if self.listener:
            try: self.listener.stop()
            except: pass

    def run(self):
        try:
            if not self.out or not self.out.isOpened(): return
            while not self.stop_event.is_set():
                loop_start = time.perf_counter()
                img = pyautogui.screenshot()
                frame = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)
                mx, my = pyautogui.position()
                if win32api.GetKeyState(0x01) < 0: cv2.circle(frame, (mx, my), 20, (0, 0, 255), 3)
                elif win32api.GetKeyState(0x02) < 0: cv2.circle(frame, (mx, my), 20, (255, 0, 0), 3)
                if self.scroll_display_ticks > 0:
                    text = "SCROLL UP" if self.scroll_direction > 0 else "SCROLL DOWN"
                    cv2.putText(frame, text, (mx + 25, my - 20 if self.scroll_direction > 0 else my + 40), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                    self.scroll_display_ticks -= 1
                cursor_pts = np.array([[mx, my], [mx, my+19], [mx+5, my+14], [mx+9, my+22], [mx+12, my+20], [mx+8, my+12], [mx+14, my+12]], np.int32)
                cv2.fillPoly(frame, [cursor_pts], (255, 255, 255))
                cv2.polylines(frame, [cursor_pts], True, (0, 0, 0), 1)
                self.out.write(frame)
                elapsed = time.perf_counter() - loop_start
                time.sleep(max(0, (1.0 / self.fps) - elapsed))
        finally:
            if self.out:
                self.out.release()
                self.out = None

# ---------------------------------------------------------------------------
# [함수] cleanup_old_logs: 로그 및 데이터 정리
# ---------------------------------------------------------------------------
def cleanup_old_logs(base_path, days=30):
    if not os.path.exists(base_path): return
    cutoff_date = datetime.now() - timedelta(days=days)
    for folder_name in os.listdir(base_path):
        folder_path = os.path.join(base_path, folder_name)
        if os.path.isdir(folder_path) and len(folder_name) == 8:
            try:
                if datetime.strptime(folder_name, "%Y%m%d") < cutoff_date:
                    shutil.rmtree(folder_path)
            except: continue

# ---------------------------------------------------------------------------
# [데코레이터] with_recording_and_retry: 실패 즉시 캡처 우선 로직
# ---------------------------------------------------------------------------
def with_recording_and_retry(retries=3, delay=0, log_expiry_days=30):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            project_name = os.path.basename(os.getcwd())
            today_str = datetime.now().strftime("%Y%m%d")
            base_dir = os.path.abspath(os.path.join("C:\\RPA", project_name))
            record_dir = os.path.join("C:\\RPA", "RECORD", project_name, today_str)
            screenshot_dir = os.path.join(base_dir, "SCREENSHOT", today_str)
            log_dir = os.path.join(base_dir, "LOG", today_str)
            
            for d in [record_dir, screenshot_dir, log_dir]: os.makedirs(d, exist_ok=True)
            cleanup_old_logs(os.path.dirname(log_dir), log_expiry_days)
            cleanup_old_logs(os.path.dirname(record_dir), log_expiry_days)

            last_exception = None

            for attempt in range(1, retries + 1):
                ts = datetime.now().strftime("%H%M%S")
                filename_base = f"{project_name}_T{attempt}_{today_str}_{ts}"
                recorder = ScreenRecorder(record_path=record_dir, filename=f"{filename_base}.mp4")
                recorder.daemon = True
                recorder.start()
                
                print(f"\n>>> [{project_name}] 시도 {attempt}/{retries} 시작")
                
                try:
                    result = func(*args, **kwargs)
                    # [성공] 녹화 중단 및 스크린샷
                    recorder.stop()
                    pyautogui.screenshot(os.path.join(screenshot_dir, f"{filename_base}_SUCCESS.png"))
                    return result
                
                except KeyboardInterrupt:
                    recorder.stop()
                    try:
                        browser.close_all_browsers()
                    except Exception:
                        pass
                    print("!!! 실행이 사용자가 중단했습니다. 깨끗하게 종료합니다.")
                    raise

                except Exception as e:
                    # ★ [최우선] 실패 감지 즉시 '임시' 파일로 스크린샷부터 확보
                    temp_screenshot = os.path.join(screenshot_dir, f"{filename_base}_TEMP_FAIL.png")
                    pyautogui.screenshot(temp_screenshot)
                    
                    recorder.stop() # 녹화 중단
                    last_exception = e

                    # 에러 위치 추적 (라이브러리 제외 사용자 코드 우선)
                    exc_type, exc_value, exc_traceback = sys.exc_info()
                    stack = traceback.extract_tb(exc_traceback)
                    user_tb = next((f for f in reversed(stack) if all(l not in f.filename.lower() for l in ['rpa', 'selenium', 'utils_actions', 'utils_framework', 'site-packages'])), stack[-1])
                    
                    error_loc = f"FILE_{os.path.basename(user_tb.filename)}_LINE_{user_tb.lineno}"
                    # Windows 파일명 금지 문자 + 제어 문자 제거
                    clean_msg = re.sub(r'[\/:*?"<>|\\\n\r\t]', '_', str(e))[:50]
                    
                    # 분석된 파일명으로 이름 변경 (임시 파일이 없으면 새로 캡처)
                    final_name = f"{filename_base}_FAIL_[{error_loc}]_[{clean_msg}].png"
                    final_path = os.path.join(screenshot_dir, final_name)
                    if os.path.exists(temp_screenshot):
                        os.replace(temp_screenshot, final_path)
                    else:
                        pyautogui.screenshot(final_path)

                    # [촬영 후 정리] 브라우저는 스크린샷 촬영이 완전히 끝난 뒤에 닫음
                    try: browser.close_all_browsers()
                    except: pass
                    
                    print(f"!!! 실패 위치 기록완료: [{error_loc}]")
                    
                    # 에러 로그 작성
                    with open(os.path.join(log_dir, f"{filename_base}_ERROR.log"), "w", encoding="utf-8") as f:
                        f.write(f"Location: {error_loc}\n{traceback.format_exc()}")

                    if attempt < retries and delay > 0: time.sleep(delay)
                
                finally:
                    if recorder.is_alive(): recorder.join(timeout=0.3)
            
            raise last_exception
        return wrapper
    return decorator