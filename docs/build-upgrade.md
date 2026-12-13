# PLURA 블로그 빌드와 업데이트

## 고정 버전

- [Hugo 0.172.2 표준판](https://github.com/gohugoio/hugo/releases/tag/v0.172.2)을 쓴다. 기준 파일은 `.hugo-version`이다. Linux amd64 공식 tar.gz SHA-256은 `8f27e562529248dad36756f6f21a9b9564bf0bfa0e6e1c7157c35c8469e32980`이다. Windows amd64 zip은 `c1fe46a50ec1bf51b9ec65b5e87d3ee7791462ff32a49b3e0ff791589437adbb`이다.
- [Ananke v2.23.0](https://github.com/gohugo-ananke/ananke/releases/tag/v2.23.0)은 `go.mod`와 `go.sum`에 고정한다. `_vendor`는 Hugo가 배포용으로 생성한 모듈 사본이다. [라이선스](ananke-LICENSE.md)를 함께 관리한다. 사이트 자체 수정은 `layouts`, `static`, `i18n`, `config.toml`에서만 한다.
- 평상시 빌드에는 Go가 필요 없다. 모듈을 바꿀 때는 Go 환경에서 원하는 버전을 명시해 모듈을 갱신하고 `hugo mod vendor`로 사본을 재생성한다. `go mod verify`와 `hugo mod graph`를 확인하고 잠금 파일과 생성물을 함께 검토한다. 운영에서 자동으로 버전을 올리지 않는다.

## 운영에 영향 없이 시험

아래 명령은 별도 빈 폴더에만 출력한다. `HUGO_BIN`으로 시험 바이너리를 지정할 수 있다. `--compare`에는 **같은 글과 이미지**로 만든 이전 공개본을 지정한다. 글을 추가한 뒤에는 URL과 RSS가 달라질 수 있어 이 비교는 버전 전환 검토에 사용한다.

```bash
hugo version
hugo mod graph
out=$(mktemp -d)
bash update_and_build_new.sh --build-only "$out"
python3 scripts/check-production.py "$out" --compare /path/to/baseline
```

기본 실행은 운영 main에서 fast-forward로만 갱신하고 임시 빌드를 검사한 뒤 기존 public에 rsync로 게시한다. 추적 파일에 로컬 수정이 있으면 중단한다. 일반 운영 스크립트에는 이전 릴리스 보관이나 자동 복구 기능이 없다. 버전을 바꾸는 배포에서는 실행 파일, 설정, 기존 공개본을 웹 루트 외부에 보존하고 검증한 출력으로 전환한다.

## 프로젝트가 관리하는 동작

- 기본 언어 en, 언어별 하위 경로, 미래 게시 허용, 언어별 메뉴와 외부 뉴스 링크를 유지한다. `static/index.html`에서는 유효한 lang 쿼리, 저장된 언어, 브라우저 기본 언어, 영어 순으로 선택한다. 브라우저 저장소가 차단돼도 이동할 수 있고 스크립트가 꺼지면 홈 링크 3개를 표시한다. 명시된 언어 URL은 이 로직을 통과하지 않는다.
- Ananke의 baseof, site-header, site-navigation, site-scripts를 그대로 쓴다. `layouts/_partials/hooks/header`의 컴포넌트는 기사 제목 패널, 외부 뉴스 링크와 언어 선택을 담당한다. `head-end`와 `body-start`에 운영용 추적 코드를 넣는다. 네이버는 KO·JA 홈에만 적용한다. GA4는 services 설정과 테마의 기본 구현을 쓴다. GTM과 GA4의 이벤트 중복 여부는 분석 서비스에서 확인할 항목이다.
- `body-end`에서 확대 보기와 Mermaid 11.17.2를 불러온다. 도식 원문은 HTML 텍스트로 이스케이프한다. 기존 본문의 HTML 허용 설정은 보존한다. 코드 복사와 모바일 내비게이션은 Ananke가 제공한다.
- `term.html`과 `taxonomy.html`은 기존 태그와 분류 목록의 비페이지 분할 방식을 유지한다. KO·JA의 특수 공백이 든 MITRE ATT&CK 태그 두 개를 같은 표기로 정리했다. 기존 태그 URL에 두 글이 모두 포함된다.
- Hugo가 Ananke의 `layouts/baseof.html`에서 사용한 `.Params.Title`에 대해 폐기 예정 경고를 낸다. 모듈 원본은 수정하지 않는다. 다음 업그레이드 전 이 경고를 재확인한다. EN·JA QnA와 루트 404의 파일 부재는 별도 이슈다.
- [기존 테마 분리 기록](theme-overrides.md)은 0.138.0 시점의 기준 기록이다. 해당 버전의 출력 비교 스크립트는 위 버전 간 검증용으로 사용하지 않는다.
