# 검색 평가

구현 전에 기본 글에서 기대 문서·절을 선정했다. [23개 사례](../scripts/search-cases.json)는 한국어 13건, 영어 5건, 일본어 5건이다. KO에는 결과 없음 1건이 포함된다. 기대한 글이 상위 5편에 있고, 소제목을 지정했다면 해당 앵커가 실제 결과에 있어야 통과한다. 순위는 글 단위로 센다.

[Hugo 0.172.2의 내장 검색](https://gohugo.io/methods/site/searchclient/)을 사용한다. 검색 JS와 인덱스가 Hugo 빌드에 함께 포함된다. 문서별 묶음과 절 단위 링크가 필요해 fragments, groupByPage를 켰다. 가중치는 제목 9, 키워드 7, 소제목 5, 설명 3, 태그 2, 본문 1이다. [공식 설정](https://gohugo.io/configuration/search/)의 실험적 기능이므로 결과 구조와 순위를 업그레이드 때 재확인한다.

## 동일 자료 비교

최초 Hugo 시험에서 ‘웹셸’은 제목에 ‘웹쉘’을 쓴 기대 글을 찾지 못했다. 비교용 [Pagefind 1.4.0](https://pagefind.app/docs/multilingual/)은 같은 공개 글 459편의 main 영역과 언어로 별도 색인했다. Pagefind 열은 상위 5개 문서 순위만 비교한다. Pagefind에는 별도 동의어를 추가하지 않았다. 결과 없음은 0편으로 표기했다. 출력에 Pagefind 의존성은 포함하지 않는다.

기대 글의 최상위 keywords에 실제 세 가지 표기를 보완한 뒤 Chrome에서 같은 질의를 반복했다. 최종 23건이 모두 통과했다. 존재하는 기대 글 22편은 1~2위다. 한글 조사·일본어 표기나 임의의 동의어까지 모두 포괄하는 품질 지표는 아니다. 결과 설명은 빌드 때 만든 고정 발췌다.

|언어|검색어|기대한 글 또는 절|선정 이유|Hugo 최초|Pagefind|Hugo 최종|
|---|---|---|---|---:|---:|---:|
|ko|PQC 전환, 어렵지 않아요. 지금 바로 시작하는 방법|[pqc-letsencrypt-haproxy-two-stage](https://blog.plura.io/ko/column/pqc-letsencrypt-haproxy-two-stage/)|전환 가이드의 전체 제목|1|1|1|
|ko|CVE-2024-1019|[java4shell-waf-get-post-put](https://blog.plura.io/ko/respond/java4shell-waf-get-post-put/)|본문 각주의 식별자|1|1|1|
|ko|SecRequestBodyNoFilesLimit|[java4shell-waf-get-post-put](https://blog.plura.io/ko/respond/java4shell-waf-get-post-put/)|본문 설정 키|1|1|1|
|ko|인증서는 HAProxy에서 관리한다|[pqc-letsencrypt-haproxy-two-stage · 절](https://blog.plura.io/ko/column/pqc-letsencrypt-haproxy-two-stage/#인증서는-haproxy에서-관리한다)|한글과 제품명이 섞인 절|1|1|1|
|ko|PQC|[pqc-current-state](https://blog.plura.io/ko/column/pqc-current-state/)|표준화 현황을 설명하는 글|2|1|2|
|ko|OpenVPN PQC|[q27-pqc-vpn](https://blog.plura.io/ko/qna/q27-pqc-vpn/)|제품별 지원 질문|1|1|1|
|ko|ARTEX LLM|[howto-artex-llm](https://blog.plura.io/ko/column/howto-artex-llm/)|모의시험의 두 구성 요소|1|1|1|
|ko|웹쉘|[webshell_create_function_vulnerability](https://blog.plura.io/ko/threats/webshell_create_function_vulnerability/)|제목에 사용된 표기|1|—|1|
|ko|웹셸|[webshell_create_function_vulnerability](https://blog.plura.io/ko/threats/webshell_create_function_vulnerability/)|같은 용어의 다른 표기|—|—|1|
|ko|webshell|[webshell_create_function_vulnerability](https://blog.plura.io/ko/threats/webshell_create_function_vulnerability/)|같은 개념의 영문 표기|2|2|2|
|ko|ML-KEM|[pqc-current-state](https://blog.plura.io/ko/column/pqc-current-state/)|하이픈이 포함된 알고리즘|2|3|2|
|ko|WAF 화면과 독립 수집 기록의 대조|[howto-artex-llm · 절](https://blog.plura.io/ko/column/howto-artex-llm/#waf-화면과-독립-수집-기록의-대조)|기록 대조 소제목|1|1|1|
|en|Why Do We Analyze GET/POST Logs?|[why_analyze_get_post_logs](https://blog.plura.io/en/column/why_analyze_get_post_logs/)|구두점이 있는 제목|1|3|1|
|en|POST Log Analysis|[why_analyze_get_post_logs · 절](https://blog.plura.io/en/column/why_analyze_get_post_logs/#post-log-analysis)|요청 분석 소제목|1|4|1|
|en|Zero-Day Attacks|[responding_to_zero_day_attacks](https://blog.plura.io/en/column/responding_to_zero_day_attacks/)|하이픈과 공백|1|1|1|
|en|ShimCache Amcache|[shimcache_prefetch_comparison](https://blog.plura.io/en/tech/shimcache_prefetch_comparison/)|포렌식 도구 조합|1|1|1|
|en|Odido|[case-odido_breach](https://blog.plura.io/en/threats/case-odido_breach/)|사건 명칭|1|1|1|
|ja|ログ分析ツール、私たちの会社には何を選ぶべきか？|[log-analysis-tool-selection-guide](https://blog.plura.io/ja/column/log-analysis-tool-selection-guide/)|일본어 문장 전체|1|4|1|
|ja|ChatGPTとの比較分析|[is-sentinelone-really-ai · 절](https://blog.plura.io/ja/column/is-sentinelone-really-ai/#3-chatgptとの比較分析)|영문과 일문 혼합 소제목|1|5|1|
|ja|ShimCache|[shimcache_prefetch_comparison](https://blog.plura.io/ja/tech/shimcache_prefetch_comparison/)|포렌식 흔적|1|1|1|
|ja|クラウドネイティブ|[xwaf_cloud_native](https://blog.plura.io/ja/respond/xwaf_cloud_native/)|가타카나 합성어|1|3|1|
|ja|NAC 自己診断|[nac_evaluation_self_checklist](https://blog.plura.io/ja/tech/nac_evaluation_self_checklist/)|영문 약어와 일문 조합|1|1|1|
|ko|zzpluraxxyy987654321|결과 없음|존재하지 않는 고유 문자열|0편|0편|0편|

## 재검사 방법

1. [빌드 안내](phase1-blog-ux.md)에 따라 정적 staging 출력을 HTTP로 제공한다. 선택한 언어의 /search/ 화면에서 검색어를 입력하고 Enter로 제출한다.
2. 검색어와 필터가 URL과 새로고침 후 유지되는지 확인한다. 절이 여러 개면 해당 글의 관련 절을 펼쳐 앵커 위치로 이동한다.
3. 한국어 PQC에서 추가 결과를 모두 열고 고유한 문서 URL 수와 결과 수를 대조한다. PQC 주제와 가이드 필터를 함께 적용한다. 언어를 바꾸면 검색어는 유지하고 필터는 초기화한다.
4. 한글 조합 중 제출과 지연된 응답, 네트워크 오류 후 재시도, 입력에 포함된 기호, 빈 입력, 0건, JS가 꺼진 경우를 확인한다.

색인 생성 당시의 공개 글만 검색한다. 새 글 추가 후에는 색인과 페이지를 함께 빌드해야 한다. 검토일이 없는 글은 날짜로 가중하지 않는다. 외부 검색 API를 호출하지 않으며 서버 요청 로그와 브라우저 기록에는 q가 남을 수 있다.
