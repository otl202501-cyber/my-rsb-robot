import sys
import types
from robocorp.tasks import task
'''
# [초필살기] pkg_resources 오류 원천 차단
if "pkg_resources" not in sys.modules:
    mock_pkg = types.ModuleType("pkg_resources")
    sys.modules["pkg_resources"] = mock_pkg
    def get_distribution(dist):
        class MockDist: version = "0.0.0"
        return MockDist()
    mock_pkg.get_distribution = get_distribution
'''

@task
def main_process():
    # 함수 내부에서 임포트하여 실행 시점의 환경 변수(한글 경로 등)를 안정화
    import Sub_01_작업
    import Sub_02_네이버부동산
    from utils_framework import with_recording_and_retry

    # 데코레이터 적용된 실행 로직
    @with_recording_and_retry(retries=1, delay=0, log_expiry_days=14)
    def run_logic():
        print("비즈니스 자동화 로직을 시작합니다.")
        #Sub_01_작업.Sub_01_작업()
        #Sub_02_네이버부동산.Sub_02_네이버부동산()
        Sub_02_네이버부동산.Sub_02_네이버부동산()

    run_logic()
