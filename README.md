# font-manager

간단한 TTF → WOFF2 서브셋 변환 툴입니다. 입력 `assets` 폴더의
각 폰트 패밀리(예: `assets/MyFont/static/*.ttf`)를 찾아 서브셋을 만들고
`dist/<Family>/*.woff2`로 출력합니다. 처리 완료 후 각 가족 폴더에
웹에서 바로 사용할 수 있도록 `fonts.css` (`@font-face` 규칙)를 생성합니다.

**핵심 기능**
- 폰트 서브셋 생성(`fontTools.subset`) → WOFF2 출력
- 병렬 처리(Thread/Process) 및 subprocess 기반 실행 옵션
- 가족별 `fonts.css` 자동 생성 (`src/lib/css_generator.py` 사용)

## 프로젝트 구조

중요한 파일과 디렉토리 구조는 다음과 같습니다:

```
pyproject.toml         # 프로젝트 메타/의존성
README.md
src/
  main.py              # CLI 진입점
  core/
    processor.py       # 폰트 처리 파이프라인 (process_fonts)
  lib/
    css_generator.py   # @font-face CSS 생성기
    logging.py         # 로거 설정
    worker_optimizer.py# 워커 수/전략 유틸
assets/                # 샘플 폰트 자산(입력)
  <Family>/static/*.ttf
dist/                  # 출력 디렉토리 (생성됨)
tests/                 # pytest 테스트들
scripts/               # 벤치마크 및 헬퍼 스크립트
```

설명:
- `src/core/processor.py`는 TTF를 WOFF2로 변환하고 `dist/<Family>`에 결과를 씁니다.
- `src/lib/css_generator.py`는 변환된 WOFF2 파일을 읽어 가족별 `fonts.css`를 생성합니다.
- `scripts/benchmark.py`는 다양한 실행 모드(thread/process/subprocess)를 비교하는 간단한 벤치 도구입니다.

프로젝트를 확장할 때는 `process_fonts`의 인자(`executor_cls`, `subset_main_func`, `use_subprocess`)를 활용해 테스트/모킹 및 실행 전략을 쉽게 바꿀 수 있습니다.


## 요구사항
- Python 3.14 이상 권장 (프로젝트의 `pyproject.toml` 기준)
- 주요 의존성: `fonttools`, `tqdm`, `brotli`

로컬 개발/테스트 의존성은 `pyproject.toml`의 `[dependency-groups].dev`에 정의되어 있습니다 (`pytest`, 등).

## 빠른 시작 (개발 환경)
1. 가상환경 생성 및 활성화

```bash
python3 -m venv .venv
source .venv/bin/activate
```

2. 프로젝트 설치 (editable)

```bash
uv sync
```

3. 기본 실행 예시 (프로젝트 루트)

```bash
uv run python -m src.main --assets assets --dist dist --workers 4
```

명령어 인자 요약
- `--assets`: 소스 assets 디렉토리 (기본 `assets`)
- `--dist`: 출력 디렉토리 (기본 `dist`)
- `--workers`: 최대 병렬 워커 수

프로그램은 내부적으로 `process_fonts` 함수를 사용합니다. 테스트나 스크립트에서
직접 호출하려면 다음과 같이 사용할 수 있습니다:

```python
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from src.core.processor import process_fonts

process_fonts(assets_dir=Path('assets'), dist_dir=Path('dist'), max_workers=4,
             executor_cls=ProcessPoolExecutor, use_subprocess=True)
```

## CSS 출력
- 처리 완료 후 `dist/<Family>/fonts.css` 파일이 생성됩니다.
- CSS는 `src/lib/css_generator.py`의 `generate_font_face_css(font_family, filename)`를
  사용해 각 `*.woff2` 파일에 대해 `@font-face` 규칙을 생성합니다.

예: `dist/MyFamily/fonts.css` 내부에는 다음과 같은 규칙들이 포함됩니다.

```css
@font-face {
  font-family: 'MyFamily';
  src: url('./MyFamily-Regular.woff2') format('woff2');
  font-weight: 400;
  font-style: normal;
  font-display: swap;
}
```

## 테스트
로컬에서 pytest로 테스트를 실행하세요. (가상환경 활성화 후)

```bash
uv sync --all-groups
uv run python -m pytest -q
```

테스트는 유닛·통합·성능 비교를 포함합니다. 테스트 내에서는 `process_fonts`에
`subset_main_func`를 주입해 외부 의존성을 모킹합니다.

## 벤치마크
샘플 벤치마크 스크립트가 있습니다. 간단한 측정은 다음과 같이 실행합니다:

```bash
PYTHONPATH=. uv run python -m scripts.benchmark
```

## 린트 및 품질
- 코드 스타일은 PEP8 권장입니다. 추가로 `ruff`/`pylint` 등을 적용해 정리할 수 있습니다.
- `fontTools.subset.main`은 내부적으로 `sys.exit` 호출 가능성이 있어 `SystemExit` 처리에 유의합니다.

## 문제 해결
- `python` 명령이 없으면 `python3`를 사용하세요.
- 가상환경을 활성화한 후 의존성을 설치하면 테스트/실행이 원활합니다.

## 기여/확장 아이디어
- 생성되는 CSS의 포맷(파일명, 통합/분리)을 옵션화
- `font-family` 추출 로직 개선(공백/하이픈 처리, 메타데이터 사용)
- CLI 출력을 더 친절하게(요약 테이블, 실패 원인 링크)

필요하시면 README에 추가 예제(Windows/Mac 별 실행, CI 구성 등)를 더 작성해 드리겠습니다.

