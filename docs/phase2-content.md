# 콘텐츠 편집

## 점검표

`data/plura/checklists.json`의 각 목록에 id와 version, 현지화한 title, description, items를 둔다. 항목별로 별도 id, version, title, how, done, 원문 page와 절 anchor를 작성한다. URL과 절은 실제 빌드에서 점검한다. 현재 점검표 3종은 각 10항목이다. 수량이나 목록을 바꿀 때는 번역과 scripts/phase2_policy.py 및 검사 기대값을 함께 갱신한다.

문구만 다듬을 때는 기준 버전을 유지한다. 의미가 달라질 때는 정의와 해당 항목 버전을 올린다. 다른 기준에 기존 ID를 재사용하지 않는다. 확인 완료율은 확인 완료 수를 해당 없음 이외의 항목 수로 나눈 값이다. 대상 항목이 없다면 백분율을 표시하지 않는다. EN·JA 안내는 한국어 원문에 연결한다.

## 용어

`data/plura/glossary.json`에 고정 영문 소문자 id, name, full, aliases, 언어별 definition, 근거 source를 넣는다. 본문 설명이 필요한 첫 등장에 `{{< term "acme" >}}`처럼 명시한다. 링크·코드·제목·도표에는 넣지 않는다. JS가 없어도 해당 언어의 사전 앵커로 이동한다.

## 구독과 중요한 수정

홈, 태그와 수정 안내의 실제 RSS OutputFormats를 사용한다. 주제별 구독은 주제 가이드와 동일한 태그와 언어를 따른다. 번역이 없으면 원문 안내를 유지한다.

중요한 내용 변경이 확인됐을 때만 `data/plura/content_updates.json`에 이벤트를 등록한다. 실제 공개 이벤트가 없을 때는 빈 배열을 유지한다.

| 필드 | 작성 규칙 |
|---|---|
| event_id | 전체에서 유일한 영문·숫자·하이픈·밑줄 ID. 피드 GUID로 고정 |
| changed_at | 실제 변경 시각에 시간대를 포함한 RFC 3339 문자열 |
| page, lang | 기존 원문 페이지 경로와 언어 코드 |
| summary | 원문 언어 요약과 존재하는 번역 요약을 언어별로 작성 |
| public | 검토를 마친 공개 항목에만 불리언 true |

빌드나 UI 변경을 기술 검토일로 기록하지 않는다. 기존 새 글 발행일을 갱신하지 않는다. 별도 수정 RSS는 원문으로 연결하며 번역 요약이 없을 때 원문 언어를 함께 표시한다. 브라우저 주소 복사는 RSS 리더의 구독 완료를 의미하지 않는다.

기능 전환 값은 config.toml의 params.plura.phase2 아래 checklists, glossary, reading_list, subscriptions다. 장기 중단하는 경우 비활성 섹션을 검색 대상과 배포 검사 정책에서도 함께 조정한다. 긴급 원복은 검증된 공개본을 사용한다.
