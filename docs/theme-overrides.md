# PLURA 테마 변경 관리

## 1차 화면 개편 · Hugo 0.172.2 / Ananke 2.23.0

기준은 [Ananke 2.23.0](https://github.com/gohugo-ananke/ananke/tree/v2.23.0)의 공식 모듈 사본이다. 아래쪽의 0.138.0 기록은 이전 이행 이력이다.

| 프로젝트 경로 | 소유 범위와 업데이트 시 확인할 항목 |
|---|---|
| layouts/home.html, term.html, summary.html | 홈의 검색·주제와 최신 글, 기존 태그 전체 목록, 제목 계층. 섹션의 페이지 이동은 list.html을 유지한다. |
| layouts/_partials/plura/masthead.html, hooks/header/search.html | 헤더는 테마의 site-navigation과 header 구성 요소를 호출한다. header hook에는 .page가 전달된다. |
| layouts/_partials/hooks/header/plura-languages.html | 실제 .Translations 또는 대상 언어 홈으로 연결한다. |
| layouts/single.html, _markup/render-heading.html | 대표 제목, ReadingTime, TableOfContents와 permalink를 제공한다. 기존 id와 텍스트를 유지하고 콘텐츠 훅에는 페이지를 직접 전달한다. |
| layouts/_partials/hooks/content-before.html, content-after.html | 실제 메타데이터와 공개 자료를 정적 HTML로 만든다. 파일 바이트 계산은 plura/file.html에서 담당한다. |
| layouts/search/baseof.html, section.html | 분석 및 외부 배지가 없는 검색 전용 셸이다. 테마의 site-style, site-scripts, 내비게이션과 프로젝트 footer를 재사용한다. |
| layouts/_partials/hooks/head-end.html, body-end.html | 기존 분석, Mermaid 및 이미지 확대를 유지한다. SVG의 포커스를 복원한다. |
| assets/css/phase1.css, assets/js/plura/ | 화면 스타일, 읽기 위치, 코드 언어, 자료 해시, 검색을 담당한다. CSS는 코드의 flex 줄이 복사 시 빈 줄을 추가하지 않도록 조정한다. |

Ananke의 기본 코드 렌더러, site-scripts, 메뉴 토글, 코드 복사 로직을 그대로 쓴다. 테마의 단일 글 템플릿에는 목차와 관련 글, 읽기 시간 옵션이 있다. PLURA는 기존 프로젝트의 single.html에서 필요한 영역을 한 번씩만 출력하고 이전·다음 글 이동을 유지한다. 테마 원본을 수정하지 않는다.

[현재 빌드 안내](phase1-blog-ux.md) · [회귀 확인](phase1-validation.md)

## 이전 이행 기록

**2026-12-13 검토** · [main 3ae9b9c2](https://github.com/qubitsec/blog/tree/3ae9b9c2ecf4defd326b0bf82ec9183a8a35fc32) · Hugo 0.138.0 Extended · [Ananke v2.11.2 비교본](https://github.com/gohugo-ananke/ananke/tree/892eaf2f18a8af63e4c586230332be86d772a26a)

이 표의 모든 행에 위 검토 기준을 적용한다. `package.json`의 버전으로 비교본을 선정했다. 최초 커밋 `7a1c814e`에도 이미 수정된 파일이 있어 최초 반입 SHA는 확정할 수 없다. 이전 조사 기준 `9c94b012` 이후 PQC 글과 PNG가 추가됐고 하나저축은행 글이 수정됐다. 테마는 그 사이 바뀌지 않았다.

## 빌드와 소유 범위

- `config.toml`이 `theme = "ananke"`로 Git에 들어 있는 일반 디렉터리를 사용한다. 루트 `go.mod`는 `github.com/theNewDynamic/gohugo-theme-ananke/exampleSite`, Go 1.23, 간접 의존성 `v0.0.0-20241018002841-8e1a6dc21313`과 `replace github.com/theNewDynamic/gohugo-theme-ananke => ../`를 유지한다. 이 빌드에 Go CLI는 필요하지 않았다.
- 공개 KO/EN/JA 홈의 generator는 Hugo 0.138.0이다. 이 PC에는 PATH에서 Hugo가 발견되지 않아 같은 버전의 공식 Windows amd64 Extended를 별도 설치 없이 실행했다. 현 테마의 `GetMainCSS`가 `css.Sass`를 쓴다. 운영 서버에서도 같은 버전의 Linux amd64 Extended를 확인했다. Nginx 설정 검사를 통과했으며 현재 public의 표본 7개는 응답 본문과 SHA-256이 같다.
- `layouts` 41개, `assets` 501개, `i18n` 24개, `config` 2개는 분리 후 위 비교본과 Git blob이 모두 같다. 검토 자료와 동일하게 dist·fonts 디렉터리를 제외한 4개 영역에서는 기존 555개가 같고 수정 12개·추가 7개였다.
- 테마 전체는 비교본과 607개가 같다. 기존 README와 PR 양식 차이, 예제 config 및 생성 캐시 2개의 부재는 유지했다. upstream 기본 JPG를 원래 이름으로 추가하면 공개 경로가 늘어나므로 기존 이름을 유지했다. 테마 전체 교체는 후속 작업이다.

## 파일별 차이와 다음 검토 지점

표에서 `_default/`와 `partials/`는 프로젝트 `layouts/` 아래다. 원본은 위 Ananke 태그의 같은 경로를 가리킨다. 추후 업데이트 때 이전 원본, 새 원본, 사이트 파일을 함께 대조한다.

| 사이트 경로 | 현재 역할과 원본 대비 차이 | 버전 전환 시 우선 검토 |
|---|---|---|
| `config.toml` | 암묵적 기본 EN과 언어별 하위 경로, `buildFuture = true`, 메뉴·배경·본문 글꼴·페이지 크기·GA4 유지 | 언어별 설정과 메뉴 키 변환 |
| `static/css/custom.css` | 프로젝트의 표, Mermaid 흰 배경, 확대 오버레이·초점·모바일 스타일. 공개 파일과 SHA-256 일치 | 캐시 키와 로딩 순서를 유지한 뒤 fingerprint 검토 |
| `partials/head-additions.html` | 기존 빈 확장 지점에서 GA4 다음 GTM을 실행하고 `/css/custom.css?v=20260624-content-lightbox`를 한 번 연결 | head-end와 CSS 설정 |
| `partials/plura/gtm-noscript.html` | 사이트 전용. body 시작 직후 GTM iframe 유지 | body 시작 hook이 같은 위치를 지원하는지 확인 |
| `_default/baseof.html` | 위 noscript가 모든 헤더 변형보다 앞서야 해서 유지. GA와 canonical, RSS, Open Graph는 기존 구성 유지 | body 시작 hook을 쓸 수 있으면 전체 override 제거 |
| `partials/site-navigation.html` | `menu.ko/en/ja` 순서, 외부 News의 새 창, 언어별 홈 전환, 바깥 클릭 닫기 | 언어별 main 메뉴, 헤더 hook 및 언어 선택 JS |
| `partials/site-header.html` | 페이지 대표 이미지 → 언어 기본 배경 → 샘플 경로 순서, cover·어둡기·여백·`omit_header_text` 유지. 일반 글(`.IsPage`)의 제목과 설명에만 운영 서버의 반투명 검정 패널과 그림자를 적용한다. `featured_image_class` 지역값은 미사용 | 헤더 설정과 구성요소 hook |
| `partials/site-footer.html` | 언어별 회사 링크, 사이트 copyright, social과 PLURA 배지 스크립트 | footer hook, 회사 주소 설정 |
| `layouts/index.html` | `mainSections` 제한 없이 언어별 `RegularPages.ByDate.Reverse` 상위 50개. 대표 이미지, 글 요약, 번역 제목 | 전체 섹션 정렬과 한도 지원 시 기본 홈 재검토 |
| `_default/list.html` | 8개씩 표시. 대표 이미지와 제목, Description → summary → Plain의 텍스트를 150자로 줄이고 번역 링크 및 페이지 이동 제공 | 기본 카드와 요약 hook |
| `partials/plura/list-styles.html` | 목록에만 쓰는 그리드 스타일을 별도 partial로 분리. 300px 최소 폭, 768px 이하 한 열. 기존 인라인 적용 순서 유지 | 사이트 CSS로 통합 시 적용 범위와 캐시 비교 |
| `_default/single.html` | 제목·저자·날짜·본문 서체·태그·섹션 내 이전/다음. 기본 사이드바·댓글·공유 영역 생략 | 본문 구성요소별 hook |
| `_default/summary.html` | 분류 화면에서 섹션명과 텍스트 요약 및 더 보기 제공. 기본 설정 500, 언어별 설정 30 | taxonomy와 terms 호출을 함께 검토 |
| `_default/summary-with-image.html` | 대표 이미지를 남기고 요약 안의 Markdown 및 HTML 이미지를 제거. 현재 빌드 호출 0회, 기존 사용자 정의 렌더링 경로 보존 | 새 홈에서도 호출이 없으면 제거 검토 |
| `i18n/ko.toml` | 비교본에 없는 한국어 19개 키. readingStats 등 포함 | 신규 번역과 중복되는 키 대조 |
| `i18n/en.toml` | 변경 6개와 추가 4개만 유지. readMore, taxonomyPageList, 읽기 시간 등 | 공통 키는 테마에 위임 |
| `i18n/ja.toml` | 변경 4개와 추가 4개만 유지. 이름·메일·전송·분류 문구 등 | 공통 키는 테마에 위임 |
| `_default/_markup/render-codeblock-mermaid.html` | 기존 사이트 hook. `.Inner \| safeHTML`을 `pre.mermaid`로 전달 | 새 경로 및 코드 escaping 회귀 검사 |
| `partials/site-scripts.html` | 기존 사이트 모듈. 이미지와 SVG 확대, 키보드와 초점 복귀, Mermaid 동적 import | 필수 테마 JS를 유지할 수 있는 body-end hook과 정확한 버전 고정 |
| `static/index.html` | 직접 빌드한 루트 진입 동작. 명시적 언어 주소는 유지 | 아래 루트 정책 결정 후 단일 소스화 |
| `static/images/back-gohugo-default-sample-hero-image.jpg`, `donotuse.md` | 테마에서 이동한 공개 파일 2개. JPG는 비교본의 샘플과 같은 바이트 | 기존 URL 사용 여부 확인 전 유지 |
| `examples/legacy-plura/content/{ko,ja}` | 테마 예제에만 있던 PLURA 파일 48개를 그대로 이동. Hugo의 활성 contentDir 밖에 둔다 | 예제 보관 정책 별도 결정 |

세 언어에서 추가한 공통 번역은 `copyright`, `latestPostsTitle`, `recentPosts`, `viewAll`이다. 번역의 2024 문구는 푸터가 읽지 않는다. 푸터는 설정의 2014–2026 표시를 쓴다.

### 제외 근거

- `themes/ananke/layouts/partials/header.html`과 `site-head.html`은 호출 기록이 없다. 산출물에는 실제 `site-navigation`의 언어 선택 UI, `head-additions`의 버전 쿼리 포함 링크만 있다. 두 중복 파일은 사이트로 옮기지 않았다.
- `themes/ananke/assets/ananke/css/fonts.css`와 `main.css`는 제거했다. `customCSS`와 `css_file`은 이 버전의 `site.Params.custom_css` 로더에 연결되지 않는다. 실제 번들 해시는 동일하다. `main.css.map`의 작업 폴더와 원본 이름만 달라진다. 별도 파일인 `static/css/fonts.css`, `static/css/main.css`는 공개 경로와 함께 남겼다.
- `config/_default/hugo.toml.1`과 `params.toml.1`은 각각 활성 파일과 SHA-256이 같아 테마에서 제거했다. 이전 파일은 위 main 커밋에서 확인할 수 있다.

## 분석 및 루트 진입

기존 `update_and_build_new.sh`는 임시 빌드 후 KO·JA 홈의 head 끝에만 네이버 스크립트를 삽입하고 루트를 다시 쓴다. 이 PR에서 배포 스크립트를 실행하거나 변경하지 않았다.

| 범위 | 확인한 동작 |
|---|---|
| Hugo production | 공통 레이아웃 2,251개에서 GA4, GTM head와 body fallback, PLURA 배지, 언어 메뉴, canonical, 확대 스크립트를 확인했다. GA4에는 production 조건이 있고 기존 GTM에는 없다. 로컬 미리보기는 외부 전송을 차단했다. |
| 공개 HTML 표본 | 3개 홈, 3개 Column, KO 글과 404, KO·JA 태그에 GA4/GTM과 배지 각각 1회. 네이버는 KO·JA 홈만 1회. 컨테이너 내부 이벤트나 수집 서버의 중복 여부는 미확인이다. |
| 직접 빌드한 루트 | `static/index.html`과 바이트 일치. `?lang=` → 저장한 `site_lang` → 브라우저 언어 목록 → EN 순서다. |
| 공개 루트 | 스크립트가 생성한 HTML과 일치한다. 브라우저 언어가 ko 또는 ja이면 해당 홈으로, 나머지는 EN으로 이동한다. 저장값과 쿼리는 쓰지 않는다. |

다음 전환에서는 먼저 production·홈·KO/JA 조건의 분석 partial을 head 끝에 연결한다. 외부 JS와 초기화 순서를 보존하고 해당 두 페이지만 한 번씩 출력되는지 확인한 뒤 같은 변경에서 sed를 제거한다. GA4와 GTM의 중복 이벤트를 검토하고 미리보기 전송을 차단한다. 루트는 쿼리와 저장값 우선순위를 확정한 뒤 정적 파일로 통합하고 배포 시 덮어쓰기를 제거한다. 세 언어 직접 주소와 JS 없는 진입을 함께 시험한다.

## 운영 헤더 회수와 배포 전 확인

2026-12-13 점검 시 운영 서버의 HEAD는 `3ae9b9c2`였다. 추적 파일 중 미커밋 변경은 `themes/ananke/layouts/partials/site-header.html` 한 건이었다. 일반 글에만 투명도 효과가 있는 배경(검정, 불투명도 72%)과 텍스트 그림자를 추가한 변경이다. 홈, 섹션, 분류 및 태그 화면에는 패널이 없다. 변경분을 `layouts/partials/site-header.html`로 회수했다. 테마 쪽 파일은 비교본 그대로 유지한다.

- 서버 원본과 프로젝트 헤더의 SHA-256은 `47fb61ebb0706ddc99f28b30a6adba500c30e37b78e6ca683c83e9b81229e060`이다.
- Git main과 운영 헤더 복원본을 별도로 비교했다. 기본 본문 458개에서 제목 패널이 추가됐고 다른 화면 1,788개는 헤더 공백만 달랐다. CSS 소스맵 1개의 경로를 제외한 나머지 2,249개 파일은 바이트가 같다.
- **배포 전 주의** · 서버의 기존 수정분과 PR의 테마 원본 복원을 3방향 병합하면 해당 파일에서 충돌이 발생한다. 서버에 미커밋 변경이 남아 있는 상태에서 `git pull --autostash --rebase`를 실행하면 복원 중 충돌할 수 있다. GitHub의 병합 가능 여부는 서버 작업 트리를 검사하지 않는다.
- 실제 배포 전 서버의 변경 내역과 해시를 다시 확인하고 서버 수정본과 현재 public을 백업한다. 추가 편집이 있으면 먼저 차이를 검토한다. 운영자가 보존을 확인한 뒤 서버에 남은 테마 수정분을 정리하고 검증한 커밋을 반영한다. 이 PR은 운영 작업을 수행하지 않는다.

## 재현과 검증

아래는 Linux에서 Hugo 0.138.0 Extended로 점검 시점의 동작을 비교하는 예시다. `main-src`는 `3ae9b9c2`가 있는 저장소, `branch-src`는 이 PR의 체크아웃이다. 임시 폴더에 Git main 소스를 내보낸 뒤 운영 서버 원본의 해시와 일치하는 헤더를 복원한다. 기존 checkout의 테마 파일은 건드리지 않는다. 배포 후처리 전의 두 Hugo 출력 전체를 비교한다.

```sh
set -eu
tmp=$(mktemp -d)
mkdir "$tmp/baseline"
git -C main-src archive -o "$tmp/main.tar" 3ae9b9c2ecf4defd326b0bf82ec9183a8a35fc32
tar -xf "$tmp/main.tar" -C "$tmp/baseline"
header=layouts/partials/site-header.html
cp "branch-src/$header" "$tmp/baseline/themes/ananke/$header"
echo "47fb61ebb0706ddc99f28b30a6adba500c30e37b78e6ca683c83e9b81229e060  $tmp/baseline/themes/ananke/$header" | sha256sum -c -
export GOMAXPROCS=1 HUGO_NUMWORKERMULTIPLIER=1
hugo --source "$tmp/baseline" --environment production --destination "$tmp/baseline-out" --templateMetrics --printPathWarnings
hugo --source branch-src --environment production --destination "$tmp/branch-out" --templateMetrics --printPathWarnings
python3 branch-src/scripts/compare-theme-builds.py "$tmp/baseline-out" "$tmp/branch-out" > "$tmp/urls.txt"
echo "$tmp/urls.txt"
```

| 검증 | 결과 |
|---|---|
| 운영 헤더 복원본과 PR | 단일 작업 빌드 모두 종료 코드 0. 4,496개 경로가 같고 2,244개는 바이트 일치, 2,251개는 custom.css 링크 끝 CRLF → LF만 다르며 1개는 소스맵 경로 차이다. |
| 콘텐츠 | Markdown KO 322, EN 28, JA 162, 비활성 FR 4개. `_index.md` 등을 포함한다. 기본 본문 279/23/156개 모두 패널 확인, 별도 `page/single` 2개. 홈 50/23/50개, 목록 66개. 표 532개와 코드 요소 2,550개가 유지됐다. |
| 주소와 검색 | 언어별 sitemap이 공개본과 바이트 일치. 고유 loc 1,345/145/706개. 홈 RSS 링크가 각각 같은 순서다. XML 1,740개 및 robots.txt 동일. 언어별 404 보존. hreflang은 sitemap에서 확인했으며 기존 공통 HTML에 별도 언어 alternate 링크는 없다. |
| Chrome | 1440×960과 390×844에서 언어별 홈·목록·본문, 메뉴 열기·외부 클릭·다른 언어 홈 주소, KO 페이지 이동, 이미지와 다이어그램 확대, Escape·Tab·초점, 루트 언어 선택을 비교했다. KO·EN·JA 글의 헤더와 PQC 글을 포함해 운영 헤더 복원본과 PR의 캡처 34쌍이 모두 일치했다. |
| Mermaid | 73개 문서의 실제 블록 102개를 기존 스크립트로 묶음 검증해 102개 모두 SVG 및 확대 대상이 됐다. 처음 확인한 CDN 버전 11.17.2를 캐시에서 다시 사용했다. 실제 PQC 글에서도 두 도식의 확대를 확인했다. |

### 기존 문제와 검토 한계

1. KO·JA의 `tags/mitre-attck/index.{html,xml}`에 공백 문자가 다른 태그들이 같은 경로를 쓴다. `--printPathWarnings`가 두 빌드 모두에서 경고한다. 헤더 회수 전의 기본 병렬 비교에서 JA 태그 HTML·RSS 내용이 달랐고 두 빌드를 단일 작업으로 실행하면 일치했다. 비교 스크립트는 이 충돌을 무시하지 않는다. 태그 정규화는 별도 콘텐츠 검토가 필요하다.
2. EN·JA의 QnA 메뉴는 해당 언어의 출력 대상이 없다. 기본 배경 `/images/ko-bg.png`, `/images/ja-bg.png`는 공개 요청도 404다. 홈은 `_index.md`의 JPG를 우선한다. 헤더와 본문의 같은 호스트 이미지 참조 중 상대경로 등을 포함한 198개 고유 경로가 로컬 파일과 연결되지 않았다. 모두 운영 404로 판정한 수치는 아니다. 두 빌드의 참조와 이미지 파일은 동일하다.
3. 점검한 내부 Nginx와 공개 HTTPS 응답 18건은 상태 코드와 본문이 일치했다. 배포 스크립트의 루트 대체와 네이버 삽입을 로컬에서 재현했을 때 정상 응답 15건은 운영 헤더 복원본과 바이트가 같았다. PR에서는 9건이 같고 PQC 본문을 포함한 HTML 6건은 CSS 링크 끝 줄바꿈만 달랐다. `/404.html`과 EN·JA QnA는 모두 404였다. HTTP 비교는 이 표본에 한정한다.
4. `git diff --check`는 원본 그대로 복원한 `themes/ananke/layouts/index.html` 7·58행의 공백을 지적한다. 이 파일은 비교 태그와 같은 blob이며 사이트 파일의 공백 검사는 통과한다.
