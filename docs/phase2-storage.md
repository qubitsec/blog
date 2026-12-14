# 브라우저 기록과 이전

프로토콜·호스트·포트가 같은 브라우저의 localStorage만 사용한다. 기기 또는 미리보기와 운영 사이에서 자동 동기화하지 않는다. 개인 상태 화면에는 외부 분석과 배지를 넣지 않는다. 일반 글은 기존 분석을 유지하되 저장 상태를 이벤트, 링크 또는 서버 요청에 넣지 않는다.

## 저장 키

- `plura.blog.phase2.readingList.v1`은 모든 언어의 글을 함께 보관한다. 문서는 product 값 plura.blog, kind 값 readingList, schema 값 1, items 배열을 갖는다. 항목은 id, lang, path, read, savedAt, updatedAt을 가진다. 경로는 언어가 포함된 정규화된 내부 경로다. ID는 언어, 콜론, 경로를 이은 값이다. 저장 시각과 변경 시각은 ISO 8601 UTC다.
- `plura.blog.phase2.checklists.v1.<list>`는 점검표 단위다. kind는 checklists다. 문서에 list와 definition이 추가된다. 항목에는 id, version, status, updatedAt을 보관한다. 상태는 unreviewed, confirmed, action_required, not_applicable 중 하나다. 현재 기준 버전만 완료율에 포함한다. 이전 기준과 삭제된 ID의 기록은 같은 배열에 남는다.
- `plura.blog.phase2.migration`은 쓰기 호환성 표식이다. 미설정은 첫 버전에 해당한다. 예를 들어 `{"schema":2,"minimumWriter":2}`를 만나면 1 버전은 기존 키에 저장하지 않는다. 다음 개정 시 같은 Web Lock인 `plura.blog.phase2.write` 안에서 기존 값을 읽고 새 키로 복사한다. 다시 읽어 스키마와 내용 일치 여부를 확인한 뒤 표식을 마지막에 전환한다. 실패한 경우 기존 키와 표식을 보존한다. 최초 릴리스에는 이전할 전용 키가 없다.

다른 탭의 변경은 storage 이벤트와 쓰기 직전 재조회로 반영한다. 미리보기 중 기록이 바뀌면 적용을 중단한다. 저장소 차단, 손상, 할당량 초과, Web Locks 미지원 시 현재 화면에서만 임시 사용한다. 영구 저장됐다고 표시하지 않는다. 기존 site_lang과 검색 기록을 건드리지 않는다. 서버 코드를 원복해도 기록은 남는다.

## 파일 이동

내보낸 문서에는 exportedAt이 추가된다. 파일은 2 MiB 이하, 읽기 목록은 합산 500건, 점검표는 이전 기준을 포함해 최대 2,000건이다. 가져오기 전 제품·종류·필드·시각·버전을 확인한다. 추가, 중복, 변경, 제외 수를 보여주며 선택한 충돌만 적용한다. 글 제목과 링크에는 빌드에서 생성한 공개 manifest만 쓴다. 알려진 이전 경로는 별칭을 통해 연결한다. 현재 없는 글은 확인 필요 상태로 유지하고 임의 주소로 이동시키지 않는다. 내보낸 파일에는 독자의 열람 기록이 포함될 수 있으므로 사용자가 직접 관리한다.
