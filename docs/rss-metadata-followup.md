# UAT2-RSS-001 후속 수정

## 범위

Hugo **0.172.2**, Ananke **2.23.0**을 유지한다. 여섯 문서의 front matter와 새 글 RSS 및 검증 코드만 수정한다. 원문 본문, 기존 HTML URL, draft 상태, 문서 유형, 일반 글 목록·검색·읽기 목록의 포함 정책은 바꾸지 않는다. 중요 수정 이벤트 템플릿 `layouts/tools/section.rss.xml`은 그대로 유지한다.

## 여섯 항목의 판단

| No. | 콘텐츠 | 처리 | 날짜 근거 |
| --- | --- | --- | --- |
| 1 | `content/ko/column/19089.md` | 공개 글. 제목을 원문의 첫 줄로 보완하고 `date: 2023-04-13` 적용 | 기존 본문 말미의 “By Creator / 4월 13th, 2023 / Categories: Column”. 2024년 Git 반입일을 발행일로 사용하지 않았다. |
| 2 | `content/ko/column/about-hss.md` | 공개 글. 첫 H1을 제목으로 사용하고 **발행일 확인 전까지 새 글 RSS만 제외** | 최초 및 수정 버전에 발행일 없음. 2025-07-04 Git 일자는 발행일 근거로 사용하지 않는다. |
| 3 | `content/ko/column/howto-artex-llm/04_waf_screen_correlation.md` | 공개 보조 검증 자료. 제목 보완 및 새 글 RSS만 제외 | 자료 자체가 WAF 화면을 전사한 공개용 파생 자료임을 명시한다. |
| 4 | `content/ko/column/howto-artex-llm/05_detection_candidates.md` | 공개 보조 검증 자료. 제목 보완 및 새 글 RSS만 제외 | 탐지 후보와 검증 범위를 설명하는 부속 자료다. |
| 5 | `content/ko/column/maebul-show.md` | 공개 영상 검토·팩트체크 보조 자료. 제목 보완 및 새 글 RSS만 제외 | 이전 파일명 `maebul-show. md`의 이력부터 검토했다. 2025-09-23은 영상·검토 메타데이터이며 블로그 최초 발행일로 확인되지 않았다. |
| 6 | `content/ja/merry_chrismas.md` | 공개 일본어 인사 글. 첫 H1을 제목으로 사용하고 **발행일 확인 전까지 새 글 RSS만 제외** | 최초 및 후속 버전에 발행일 없음. 2024-11-30 Git 생성일 또는 임의의 크리스마스 날짜를 발행일로 사용하지 않는다. |

19089의 발행 근거는 **날짜 단위**다. 정확한 시각과 원래 시간대는 확인되지 않았다. 날짜만 있는 front matter를 Hugo가 RSS에 직렬화한 `Thu, 13 Apr 2023 00:00:00 +0000`은 이 날짜 표현에 따른 값이며, 과거 실제 발행 시각을 새로 입증한 것이 아니다.

HSS와 일본어 인사 글의 발행일은 **미확보**다. 현재 처리는 사실을 임의로 채우지 않고 깨진 새 글 RSS 항목을 제거하기 위한 임시 정책이다. 원문·이관 자료 등의 근거를 확보하면, 해당 날짜와 RSS 재포함을 별도로 검토한다. 이 두 글은 계속 공개되며 일본어 인사 글의 유형 미지정 검색도 유지한다.

검토한 고정 소스는 [dcc1b16b12c7338a1a72ec04203fc1c3eaec9694](https://github.com/qubitsec/blog/tree/dcc1b16b12c7338a1a72ec04203fc1c3eaec9694)다. 원본 콘텐츠 blob과 각 항목의 이유는 [여섯 항목 변경 허용 목록](../data/plura/rss_metadata_corrections.json)에 명시한다.

## RSS만 제외하는 방식

콘텐츠의 명시적 `rssExclude: true`와 `rssExcludeReason`을 사용한다.

- 공개 글의 날짜 미확인: `publication-date-unverified`
- ARTEX 보조 검증 자료: `auxiliary-verification-material`
- 영상 검토 자료: `auxiliary-video-review`

사이트의 `layouts/rss.xml`은 [Hugo 0.172.2 공식 RSS 템플릿](https://github.com/gohugoio/hugo/blob/v0.172.2/tpl/tplimpl/embedded/templates/rss.xml)을 바탕으로 하며, 제외 필터를 RSS 개수 제한 **앞에** 적용한다. 제외 후 항목이 없는 피드도 유효한 XML로 출력하도록 lastBuildDate의 빈 목록 접근을 방지한다. 이 속성은 새 글 RSS만 처리하며 수정 이벤트 RSS에 적용하지 않는다.

현재 설정에는 RSS 개수 제한이 없다. 언어별 전체 피드의 항목 수는 KO **279 → 275**, JA **157 → 156**, EN **23 → 23**이다. 제외한 항목을 채우기 위한 다른 글의 추가는 없다. 19089는 원래 zero 날짜 위치에서 2023-04-13에 맞는 위치로 이동한다.

## 검사와 보존

`scripts/check-phase2.py`는 생성된 RSS 전체에 다음을 검사한다.

1. 제목이 없거나 공백뿐이면 실패한다.
2. 발행일이 없거나 파싱할 수 없으면 실패한다. 원시 연도 0000·0001 및 Unix epoch placeholder도 명시적으로 거부한다. Python 날짜 파서가 0000을 2000으로 해석하는 경우도 차단한다.
3. 중복 GUID를 거부한다.
4. 여섯 콘텐츠의 처리 결과를 개별 검증하고, 원래 HTML·검색·읽기 목록의 접근이 유지되는지 확인한다.

`phase2_policy.py`의 변경 비교는 원래 기준 출력을 그대로 읽는다. 여섯 항목의 정확한 이전 값·새 값 또는 제외를 검증한 뒤, 나머지 **공개 글 제목·GUID·링크·발행일·상대 순서**를 비교한다. 기존의 동일 발행 시각 내 순서 차이 허용은 유지한다. 이미 수정된 기준본에서 과거 zero 날짜로 되돌아가는 것은 허용하지 않는다.

허용 목록의 SHA-256을 코드에 고정하여 파일만 수정해 예외를 확대할 수 없게 한다. 허용 목록 변경에는 근거와 비교 코드의 함께 검토가 필요하다. `check-production.py`, `compare-phase1.py`, `check-phase2.py`가 같은 비교 함수를 사용한다.

태그·분류 **목록 피드의 항목은 게시글이 아니라 분류명**이다. 동일 소스의 재현 빌드에서도 Hugo가 `Webshell`과 `WEBSHELL`처럼 기존 태그의 대소문자 표기를 다르게 선택할 수 있다. 이 목록 피드에 한해서 분류명은 casefold 후 비교하며, GUID·링크·발행일·순서는 여전히 정확히 비교한다. 분류명 자체가 바뀌는 것은 허용하지 않는다. 개별 글의 제목에는 이 예외를 적용하지 않으며, 모든 피드의 빈 제목 검사도 유지한다.

## 재현 명령

변경 전과 변경 후에 같은 Hugo 바이너리와 동일한 비압축 production 빌드 조건을 사용한다. 이전 공개본에서 회수한 파일과 과거 소스 재현 빌드는 구분하여 보고한다.

```bash
HUGO_BIN=/path/to/hugo-0.172.2 bash update_and_build_new.sh --build-only /path/to/empty-candidate
python3 scripts/test-rss-policy.py
python3 scripts/check-production.py /path/to/candidate --compare /path/to/unchanged-baseline
python3 scripts/check-phase2.py /path/to/candidate /path/to/unchanged-baseline
python3 scripts/compare-phase1.py /path/to/unchanged-baseline /path/to/candidate /path/to/comparison.csv
node scripts/check-search.mjs /path/to/candidate
```

회귀 시험은 빈/공백 제목, 누락·zero·sentinel 날짜, 정상 글 메타데이터 변조, 부당한 추가·삭제, 허용 목록 변조, 보정된 항목의 원복, 동일 시각 정렬과 분류명 대소문자 범위를 확인한다. 실제 Chrome, 외부 RSS 리더, 운영 배포·복원은 이 오프라인 검사 결과로 대신하지 않는다.


## 이번 후보의 오프라인 검사 결과

수정 전후를 동일한 Hugo 0.172.2 비압축 production 옵션으로 재현 빌드했다. 다음은 수정 후보의 검사 결과이며 운영 배포 완료를 뜻하지 않는다.

| No. | 검사 | 결과 |
| --- | --- | --- |
| 1 | 원문 본문 | 여섯 파일의 front matter 아래 바이트 및 SHA-256이 모두 변경 전과 일치 |
| 2 | RSS 품질 | 1,739개 RSS에서 빈 제목·누락/zero/sentinel 발행일·중복 GUID 없음 |
| 3 | RSS 보존 비교 | 기존 새 글 RSS 1,736개를 비교하여 승인한 여섯 항목의 변화와 분류명 대소문자 변동 외 오류 0건 |
| 4 | 정상 글 | 여섯 대상 외 453개 글의 제목·GUID·발행일·URL·상대 순서 유지 |
| 5 | 전체 출력 비교 | 이전/후보 각각 4,811개 파일, 보존 대상 출력 경로 삭제 0건, 비교 오류 0건. 검색 조각과 fingerprint 파일은 내용 변화에 따라 교체 |
| 6 | 본문 구성 | 공개 글 459개, Mermaid 102개, 코드 512개, 표 532개, 이미지 참조 759개, 기존 소제목 앵커 7,403개 보존 |
| 7 | 정책 회귀 시험 | 13개 시험 통과. 정상 글 변조·허용 목록 변조·zero 날짜 등의 실패 검증 포함 |
| 8 | 범위 유지 | Hugo/Ananke 의존성, 저장 도구 JavaScript, 검색 코드, 중요 수정 이벤트 템플릿 변경 없음 |

분류명 대소문자 변동은 KO·JA의 tags/index.xml에 한정되며, 해당 항목의 GUID·링크·발행일은 일치한다. 새 글 피드의 실제 승인 변경은 KO 홈·Column 피드와 JA 홈 피드에만 발생했다.
