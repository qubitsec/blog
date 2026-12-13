# PLURA Blog 1차 화면과 기능

## 빌드와 확인

Hugo standard 0.172.2와 Ananke v2.23.0을 유지한다. 테마 모듈 사본은 변경하지 않는다. 지시된 Hugo 실행 파일이 PATH에 있을 때 저장소 루트에서 실행한다. 기준 출력과 새 출력에는 같은 글 집합을 사용한다.

```sh
hugo version
grep 'ananke' go.mod _vendor/modules.txt
baseline=$(mktemp -d)
staging=$(mktemp -d)
production=$(mktemp -d)
# 기존 main의 별도 체크아웃 위치를 MAIN_DIR에 지정한다.
hugo --source "$MAIN_DIR" --environment production --destination "$baseline" --printPathWarnings
hugo --environment staging --destination "$staging" --printPathWarnings
bash update_and_build_new.sh --build-only "$production"
python3 scripts/check-production.py "$production" --compare "$baseline"
python3 scripts/compare-phase1.py "$baseline" "$production" paths.csv
# 검색 회귀 검사에만 Node.js 24를 사용한다.
node scripts/check-search.mjs "$production"
python3 -m http.server 13131 --bind 127.0.0.1 --directory "$staging"
```

위 명령은 공개 서버 갱신을 실행하지 않는다. 로컬에서 `http://127.0.0.1:13131/ko/`로 시작한다. ES 모듈과 JSON 요청을 사용하므로 파일 탐색기에서 HTML을 직접 열면 검색이 동작하지 않는다. Python 3.9 이상으로 로컬 미리보기를 권장한다.

## 독자 동선

- `layouts/home.html`은 기존 날짜 역순, 최대 50편과 언어별 소개를 유지한다. 계절 제목과 인용문은 검색창 아래에서 펼친다. 최근 글과 주제 카드의 목적을 분리했다.
- 언어 선택은 실제 Hugo 번역이 있으면 해당 페이지로 연결한다. 없는 경우에는 목적지를 홈으로 표기한다. 명시적인 언어 URL은 변경하지 않는다.
- `data/plura/topics.json`의 언어별 배열에서 태그와 추천 단계를 관리한다. 각 단계에는 site.GetPage로 조회할 문서 경로, 단계 이름, 추천 설명, 필요한 경우 정확한 소제목 id를 지정한다. 링크가 없으면 빌드가 실패한다. 목록은 기존 .Pages 전체를 사용한다. 태그에는 원래 페이지 분할이 없고 섹션의 8편 단위 이동은 유지한다.
- 한국어는 `/ko/tags/pqc/`, `/ko/tags/ai공격/`, `/ko/tags/waf/`를 사용한다. 영어는 ai-security와 web-security, 일본어는 ai와 waf 태그를 활용한다. 영어와 일본어 PQC 카드는 원문 언어를 명시하고 한국어 안내로 이동한다.
- `layouts/single.html`은 대표 제목 한 개, 발행일, Hugo ReadingTime과 TableOfContents, 실제 태그 및 이전·다음 글을 출력한다. CJK 감지를 켰다. 기본 Ananke의 목차·관련 글 사이드바와 이중 출력하지 않는다. 별도의 관련 글 추천 기능은 추가하지 않았다.
- 본문 heading hook는 기존 앵커를 유지한다. 목차는 넓은 화면에서 따라오고 좁은 화면에선 접힌다. JS를 끄면 기본 details와 소제목 링크가 남는다. `assets/js/plura/read.js`는 현재 위치, 코드 언어와 해시 복사를 담당한다. 코드 복사 자체는 Ananke의 기본 렌더러와 site-scripts를 사용한다. 기존 이미지·Mermaid 확대 코드는 SVG 포커스 복귀와 언어별 접근성 문구를 보완했다.

## 정적 검색

[검색 설정](https://gohugo.io/configuration/search/)과 [SearchClient](https://gohugo.io/methods/site/searchclient/)의 실험적 API를 고정한 Hugo에서 시험했다. `config.toml`의 search 설정은 kind=page로 제한한다. 공개 경로가 생성된 일반 글만 포함하고 기존 buildFuture 정책을 유지한다. 비공개 콘텐츠는 저장소의 공개 content 밖에 두거나 draft로 처리한다. 목록 숨김이나 robots 설정만으로는 접근을 막을 수 없다.

`/ko/search/`, `/en/search/`, `/ja/search/`에서 언어별로 Hugo의 내장 모듈과 인덱스를 읽는다. 검색 화면은 전용 baseof를 사용해 운영 분석 태그와 외부 배지를 제외하고 no-referrer로 검색어 노출을 줄인다. GET 요청의 q는 브라우저 방문 기록과 서버 요청 로그에 남을 수 있다. 기존 글의 분석 범위는 유지한다.

`assets/js/plura/search.js`는 명시적 제출 후 groupByPage와 facets를 사용한다. 제목·설명·검토일은 빌드 때 만든 문서 정보에서 읽는다. 발췌는 고정된 설명 또는 Hugo snippet이다. 8편씩 추가하며 같은 절은 한 번만 표시한다. 필터는 현재 언어에서 실제로 선택할 수 있는 값만 사용한다. 주제 필터는 편집자가 분류한 글에 한정된다. 키워드 추가는 [문서 정보](content-metadata.md)를 참고한다.

향후 배포 시 JS와 각 언어의 `_search`를 같은 정적 출력에서 함께 게시한다. `meta.json`에는 장기 고정 캐시를 적용하지 않는다. 내장 검색 API는 실험적이므로 버전 변경 시 [검색 평가](search-evaluation.md)를 반복한다. Pagefind는 대조 실험에만 사용했다.

## 후속 범위

다크 모드, AI 질의응답, 회원제, 댓글, 이메일 전송, 읽기 목록, 대화형 체크리스트와 영업 접수는 이번 기능에 포함하지 않았다. 운영 병합, 배포와 서버 설정 변경도 별도 작업이다.
