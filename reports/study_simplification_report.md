# 학습 항목 간소화 보고서 (2026-11-29)

학습 대상을 영어 표제어, 교재 뜻, 접두사, 접미사, 파생어, 동의어로 줄였다. 분석 자료는 지우지 않았다.

## 바뀐 파일

| 파일 | 내용 |
| --- | --- |
| `vocabulary/vocabulary.csv` | 학습용 9열: DAY, 구분, 영어 표제어, 품사, 뜻, 접두사, 접미사, 파생어, 동의어. 표제어 5,078개는 이전 파일과 같은 순서와 표기다 |
| `vocabulary/internal/vocabulary_full.csv` | 이전 14열 파일을 그대로 옮긴 것. 합성어·어근·공통 어원·유의어·사용 용법은 여기에 남아 있다 |
| `vocabulary/internal/study_relation_review.csv` | 접사 분석 1,139건 전부와, 제외하거나 뜻을 고친 동의어 92건의 판정과 사유 |
| `scripts/review_study_relations.py` | 위 검토 파일을 만든다(OEWN 2025, Kaikki Wiktionary 단어별 기록 필요) |
| `scripts/simplify_vocabulary_csv.py` | 전체 표와 검토 파일로 학습용 CSV를 만든다 |
| `vocabulary/study.html` | 검색 범위 6개, 상세 화면 6개 항목, 인출 유형 6개 |

배포: 저장소가 공개 상태라(2026-11-29 GitHub API 확인) 교재 뜻이 든 위 CSV 3개는 일단 커밋하지 않고 소유자에게 전달했다. AGENTS.md는 교재 뜻을 비공개 저장소에만 두도록 정했으나, 소유자 요청(2026-11-29)으로 삭제했다. 소유자가 저장소를 공개로 두기로 했고(2026-11-29), `internal/days/*/headwords.csv` 30개에서 `korean_textbook` 열을 뺐다. `rebuild_export.py`도 공개 폴더에는 이 열을 쓰지 않는다. `vocabulary_full.csv`와 `study_relation_review.csv`는 `.gitignore`에 올렸다. 그 뒤 소유자가 9열 `vocabulary.csv`를 공개 저장소에 올리라고 요청해 올렸다. 해커스의 공개 배포 허락은 확인되지 않았다.

다시 만들 때: `build_vocabulary_csv.py` → `review_study_relations.py --oewn … --kaikki-dir …` → `simplify_vocabulary_csv.py`.

## 판정 기준과 결과

검토는 규칙으로 근거를 모은 뒤 모델이 1건씩 판정했다. 사람은 확인하지 않았다. 검토 파일의 `확인 방법` 열에 이를 적었다.

### 접두사·접미사

기준: 단어 = 어기 + 접사일 때, (1) 어기가 현대 영어 단어이고 (2) 단어의 현대 뜻이 어기의 뜻과 연결될 때만 기록한다. 역사적 어원만 공유하는 분석(`tidy` = tide + -y)은 형태론적 관계가 확인된 것으로 보지 않았다.

자동 근거 열(검토 파일):
- `Wiktionary 분해 기록`: Wiktionary 어원 틀이 같은 분해를 적었는가. 유지·정정 1,051건 중 1,050건이 "예"다(예외 `unmet`은 원래 기록이 깨져 있어 un- + met으로 고쳤다).
- `OEWN 파생 연결`: OEWN이 단어와 어기를 derivation·pertainym·participle 관계로 잇는가.
- `정의에 어기 포함`: 단어의 OEWN 또는 Wiktionary 정의에 어기(어간)가 나오는가.

| 판정 | 건수 | 예 |
| --- | ---: | --- |
| 유지 | 1,033 | require + -ment, re- + apply |
| 정정 | 18 | 접두사 뜻: income·input·inform의 in-은 "부정"이 아니라 "안에, 안으로"; return·reclaim의 re-는 "뒤로, 되돌려". 분해 표기: irreplaceable(ir-), visitor(-or) |
| 제외 | 88 | 역사적 어원만 공유 42(tidy, party, grateful), 잘못된 분해 26(manner = man + -er, curious = curium + -ous, shower = show + -er), 어기가 현대 영어 단어가 아님 20(obvious, maximize, chronic) |

결과: 접두사가 있는 행은 207에서 183으로, 접미사가 있는 행은 936에서 871로 줄었다. 접미사 줄은 뜻과 기능을 함께 적는다(`-ment : 행위·결과·상태 (기능: 동사에 붙어 명사를 만듦)`). 기능은 OEWN(없으면 Wiktionary)에 기록된 단어의 품사에서 고른다. 기존 `품사` 열은 오류가 있어 쓰지 않았다. -ly는 어기의 품사로 고른다(neat → neatly는 부사, friend → friendly는 형용사).

반증 조건: 유지한 분석 중 어기가 현대 영어 사전에 없는 경우, 또는 단어의 현대 뜻을 어기의 어떤 현대 뜻으로도 설명할 수 없는 경우는 이 판정이 틀린 것이다. OEWN 연결과 정의 포함이 둘 다 "아니오"인 유지·정정 76건(예: `prerequisite`, `undergo`, `festive`)은 Wiktionary 분해 기록과 모델 판단에만 근거하므로 먼저 확인할 대상이다.

### 파생어

파생어 줄은 두 단어를 잇는 파생 기록(`internal/days/*/derivations.csv`)이 모두 유지된 경우에만 남긴다. 줄 1,594개 중 74개를 뺐다(예: tidy의 tide). 남은 줄은 모두 교재 뜻이 함께 적힌 교재 어휘다.

한계: 같은 어기에서 나온 형제 관계도 파생어로 적는다(income ↔ coming ↔ overcome은 어기 come을 공유). 뜻이 가까운 관계라는 뜻은 아니다.

### 동의어

기준: 동의어는 정렬된 WordNet 의미(같은 synset)에서 온다. 그 synset의 정의가 교재 뜻과 같은 의미일 때만 남긴다. 611개 행을 교재 뜻과 정의로 대조했다.

| 판정 | 줄 | 예 |
| --- | ---: | --- |
| 제외 | 79 | reader(독자) → referee(원고 심사자), projected(예상된) → protruding(돌출한), revenue(수입) → taxation(세수), infringement(침해) → misdemeanor(경범죄), desktop(데스크톱 컴퓨터) → screen background |
| 뜻 추가 | 14 | 교재 표기 동의어(`교재 표기 동의어`로만 적혀 있던 줄). 사전 정의가 있으면 Wiktionary/OEWN 정의를, 없으면 교재가 같은 뜻으로 제시한 표제어의 교재 뜻을 적었다(예: at no cost — 무료로) |

결과: 동의어 줄 1,495개 → 1,416개. 모든 동의어 줄은 `단어 — 뜻` 형식이다. 뜻은 그 의미의 영어 정의(WordNet), 교재 어휘의 교재 뜻, 또는 위 14건의 보충 뜻이다.

한계: 남은 동의어의 의미 정렬은 이전 분석의 근거(두 한국어 사전 기준 807건, 단의어 413건, 모델 검토 324건)에 이번 대조를 더한 것이다. WordNet synset에는 드물거나 비격식인 구성원(nix, sashay 등)도 들어 있으며, 의미가 같으면 남겼다.

## 학습 페이지

- 검색 범위: 영어 표제어, 한국어 뜻, 접두사, 접미사, 파생어, 동의어. 이전 설정이 '전체 항목'·'관련어 전체'·제외된 열이면 영어 표제어로 바뀐다. 한글을 영어 표제어 범위에서 찾으면 결과가 없을 때 범위 변경 안내가 나온다.
- 상세: 뜻, 접두사, 접미사, 파생어, 동의어, 학습 상태. 파생어·동의어를 누르면 그 단어를 찾는다.
- 인출 유형: 영어 → 뜻, 뜻 → 영어, 접두사와 뜻, 접미사와 뜻·기능, 파생어와 뜻, 동의어와 뜻, 섞기. 관계 유형은 접사나 단어를 입력하면 표기만 자동 비교하고, 뜻은 정답을 보고 스스로 평가한다. 동의어 유형은 교재 뜻을 함께 보여 준다(동의어가 그 뜻에 대한 것이므로).
- 간격 반복: 뜻 카드의 id는 이전과 같은 표제어 키다. 관계 카드는 `표제어::prefix` 등 별도 id로 일정을 따로 둔다. 이전 기록(카드·평가 로그·설정)은 그대로 읽히고, 현재 CSV에 없는 단어의 기록도 보존된다.
- 이전 14열 CSV를 보관한 기기에서도 페이지가 열리고 학습 대상 열만 보인다. 같은 폴더의 CSV가 이전 형식이고 직접 고른 새 형식 CSV가 있으면 고른 파일을 쓴다.

## 확인

- `python -m unittest discover -s tests`: 78개 통과(1개는 원래부터 건너뜀). 데이터베이스 검증기(`validate_database.py`)는 이 환경에 `data/` 데이터베이스가 없어 실행하지 못했다.
- Playwright Chromium + iPhone 13 에뮬레이션(터치, 390×844)으로 검색 6범위, DAY·구분·품사·학습 상태 필터, 상세, 관련어 이동, 6개 인출 유형의 출제·입력 비교·평가·'다시' 재출제, 새로고침 후 기록 유지, 이전 기록 보존, 내보내기·가져오기, 이전 CSV 열기를 확인했다. 실제 iOS Safari(WebKit)에서는 확인하지 않았다.
