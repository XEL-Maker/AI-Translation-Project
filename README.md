# AI 번역 프로젝트 (AI Translation Project)

영어-한국어 번역을 위한 다양한 AI 모델을 활용한 대규모 데이터셋 번역 프로젝트입니다.

## 📋 프로젝트 개요

이 프로젝트는 여러 AI 번역 모델을 사용하여 대용량 JSONL.ZST 파일을 영어에서 한국어로 번역하는 시스템입니다. 진행 상황 추적, 재개 기능, 그리고 여러 번역 모델 지원을 포함합니다.

### ⚠️ 프로젝트 상태

**현재 이 프로젝트는 중단된 상태입니다.**

프로젝트 중단 이유: SlimPajama-627B 데이터셋 전체를 번역하는 데 소요되는 시간을 계산한 결과, 단일 GPU 환경에서는 처리 시간이 현실적으로 불가능한 수준으로 계산되어 프로젝트를 중단하게 되었습니다. 대규모 데이터셋 번역 작업을 위해서는 다중 GPU 환경 또는 분산 처리 시스템이 필요합니다.

## 🚀 주요 기능

- **다중 모델 지원**: ExaOne3, Gemago, NLLB 등 여러 번역 모델 지원
- **대용량 파일 처리**: JSONL.ZST 압축 파일 형식 지원
- **진행 상황 추적**: 번역 진행 상황을 JSON 파일로 저장 및 관리
- **재개 기능**: 중단된 번역 작업을 이어서 진행 가능
- **부분 저장**: 주기적으로 중간 결과를 저장하여 데이터 손실 방지

## 🛠️ 기술 스택

- **Python 3.12+**
- **PyTorch**: 딥러닝 모델 실행
- **Transformers**: Hugging Face 모델 로딩 및 사용
- **Zstandard**: 압축 파일 처리
- **tqdm**: 진행 상황 표시

## 📦 설치 방법

### 1. 저장소 클론

```bash
git clone <repository-url>
cd ai_study
```

### 2. 가상 환경 생성 및 활성화

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/Mac
python -m venv venv
source venv/bin/activate
```

### 3. 의존성 설치

```bash
pip install -r requirements.txt
```

## 📁 프로젝트 구조

```
ai_study/
├── do.py                          # 메인 번역 실행 스크립트
├── exaone3_en2ko_translator.py    # ExaOne3 모델 번역기
├── gemago_en2ko_translator.py     # Gemago 모델 번역기
├── nllb_en2ko_translator.py       # NLLB 모델 번역기
├── seed_translator.py             # Seed 모델 번역기 (예정)
├── temp.py                        # 테스트/임시 스크립트
├── requirements.txt               # Python 패키지 의존성
├── translation_progress.json      # 번역 진행 상황 저장 파일
└── translated_output/             # 번역된 출력 파일 저장 디렉토리
```

## 🔧 사용 방법

### 기본 사용법

1. **SlimPajama-627B 데이터셋 준비**
   
   이 프로젝트는 SlimPajama-627B 데이터셋을 사용합니다. 데이터셋을 다운로드하고 압축을 해제한 후, 아래 경로 설정에서 해당 위치를 지정해야 합니다.
   
   - 데이터셋 다운로드: [SlimPajama-627B](https://huggingface.co/datasets/cerebras/SlimPajama-627B) (Hugging Face)
   - 데이터셋 구조: `{root_path}/train/{chunk_name}/{file_name}.jsonl.zst` 형식이어야 합니다.

2. `do.py` 파일에서 입력 경로와 모델 경로를 설정합니다:

```python
root_path = r"<SlimPajama-627B 데이터셋 경로>"  # SlimPajama-627B 데이터셋의 루트 경로 (본인의 환경에 맞게 수정 필요)
dir_name = "train"                  # 데이터 디렉토리명 (일반적으로 "train")
new_root = "./translated_output"   # 번역된 출력 파일 저장 경로
model_path = "Translation-EnKo/exaone3-instrucTrans-v2-enko-7.8b"  # 사용할 번역 모델 경로
```

**주의**: `root_path`는 본인의 로컬 환경에서 SlimPajama-627B 데이터셋이 위치한 실제 경로로 수정해야 합니다.

3. 번역 실행:

```bash
python do.py
```

### 개별 모델 테스트

각 번역 모델을 개별적으로 테스트할 수 있습니다:

#### ExaOne3 모델

```bash
python exaone3_en2ko_translator.py
```

#### Gemago 모델

```bash
python gemago_en2ko_translator.py
```

#### NLLB 모델

```bash
python nllb_en2ko_translator.py
```

## 📝 모델별 특징

### ExaOne3 (exaone3-instrucTrans-v2-enko-7.8b)
- **모델 크기**: 7.8B 파라미터
- **특징**: 대화형 프롬프트 기반 번역
- **장점**: 높은 번역 품질, 자연스러운 한국어 표현

### Gemago (devworld/gemago-2b)
- **모델 크기**: 2B 파라미터
- **특징**: 경량 모델, 빠른 처리 속도
- **장점**: 리소스 효율적, 빠른 번역 속도

### NLLB (nllb-200-3.3B)
- **모델 크기**: 3.3B 파라미터
- **특징**: 다국어 번역 모델
- **장점**: 다양한 언어 쌍 지원

## ⚙️ 설정 옵션

### 진행 상황 저장 주기

`do.py`에서 `SAVE_INTERVAL` 변수를 조정하여 진행 상황 저장 주기를 설정할 수 있습니다:

```python
SAVE_INTERVAL = 1  # 매 라인마다 저장 (기본값)
```

### 번역 최대 토큰 수

각 모델의 `translate` 메서드에서 `max_new_tokens` 또는 `max_length` 파라미터를 조정할 수 있습니다.

## 📊 진행 상황 관리

번역 진행 상황은 `translation_progress.json` 파일에 저장됩니다:

- **completed_files**: 완료된 파일 목록
- **partial_files**: 부분적으로 완료된 파일 정보
- **current_chunk**: 현재 처리 중인 청크
- **current_file**: 현재 처리 중인 파일
- **current_line_index**: 현재 처리 중인 라인 인덱스

작업이 중단되면 다음 실행 시 자동으로 중단된 지점부터 이어서 진행됩니다.

## 🔍 문제 해결

### CUDA 메모리 부족 오류

모델이 너무 크거나 GPU 메모리가 부족한 경우:

1. `device_map="auto"` 대신 CPU 사용 고려
2. 모델을 더 작은 모델로 변경
3. 배치 크기 조정

### 압축 파일 읽기 오류

ZST 파일이 손상된 경우:

1. 원본 파일의 무결성 확인
2. `zstandard` 라이브러리 재설치: `pip install --upgrade zstandard`

## 📄 라이선스

이 프로젝트는 개인 학습 및 포트폴리오 목적으로 제작되었습니다.