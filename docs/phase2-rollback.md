# 정적 공개본 게시와 원복

운영자는 웹 루트 외부의 보호된 경로에 이 문서와 검증한 publication.py 사본을 둔다. 배포 도구를 바꾸기 전에도 원복할 수 있도록 백업 ID·SHA와 함께 보관한다. 현재 사이트의 경로와 Nginx 설정이 일치해야 실행된다. 운영 명령은 사이트 체크아웃 최상위에서 root로 실행한다. GitHub의 PR을 여는 것만으로 이 절차가 실행되지 않는다.

## 글과 이미지 수동 게시

이 버전의 게시 도구를 처음 설치할 때는 아래의 지정 커밋 게시 절차로 검토한 버전을 적용한다. 이후 운영 서버에서 다음 명령을 실행하면 GitHub의 `origin/main`을 확인하고 게시할 버전을 고정한다. 실행 자체가 해당 버전의 게시 요청이다. 별도의 예약 작업은 등록하지 않는다.

```bash
cd /usr/share/nginx/html/blog
./update_and_build_new.sh
```

- 실행 전 PC에서 아래 수신기를 열어 둔다. 같은 세션에서 여러 번 게시할 수 있다. PC에 SSH 서버나 수신 포트를 열 필요가 없다.
- 운영 소스와 GitHub가 마지막 게시 커밋과 같고 공개 파일 목록·해시도 그대로면 `Already published`를 출력하고 종료한다. 이때는 수신기나 새 백업이 필요 없다.
- 서버에 아직 가져오지 않은 변경 중 `content/`와 `static/` 아래의 일반 파일 추가·수정·삭제만 자동 선택한다. 그 외 파일, 링크, 실행 파일 등은 검토 후 지정 커밋으로 게시한다.
- 매번 새 B를 만든 뒤 서버에서 별도 복원과 HTTP 검사를 진행한다. 수신기가 저장한 파일을 다시 읽어 백업 ID·크기·SHA-256을 확인해 응답해야 다음 단계로 넘어간다. 전송이 끊기면 공개본을 유지하며 이전 B로 진행하지 않는다.
- Git 반영 전과 게시 직전에 원격 커밋을 다시 확인한다. 빌드 실패 시 소스가 이미 갱신됐어도 공개본은 유지한다. 문제를 해결한 뒤 같은 명령을 다시 실행한다. `STOP` 또는 `publishing`이 있으면 아래 원복 절차부터 확인한다.
- `Published` 뒤에 게시 커밋과 백업 식별자가 나온다. `./update_and_build_new.sh status`로 기록을 확인한다. 백업은 자동 삭제하지 않는다. 서버 및 PC 여유 공간을 주기적으로 확인한다.

### PC 수신기

PC에 Python 3과 OpenSSH 클라이언트가 필요하다. 검증을 마친 SSH 호스트 키와 본인만 접근 가능한 저장소 밖의 로컬 경로를 사용한다. Windows PowerShell에서 저장소 최상위로 이동해 실행한다.

```powershell
python scripts/desktop_backup.py root@<운영호스트> "<보호된 백업 경로>" --known-hosts "<검증된 known_hosts 파일>"
```

기본 SSH 호스트 키 파일에 이미 등록돼 있으면 `--known-hosts`를 생략한다. SSH 암호는 OpenSSH 창에만 입력한다. `Ready`가 뜨면 다른 터미널에서 운영 명령을 실행한다. PC 수신기는 SSH 표준 입출력과 서버의 root 전용 로컬 소켓을 사용한다. 종료는 전송이 끝난 뒤 Ctrl+C로 한다. 연결이 끊겼거나 게시 도구를 업그레이드했다면 수신기를 다시 연다.

PC에는 B별로 `receipt.txt`, `site.tar.gz`, `verified.json`이 남는다. 미완성 파일은 `.partial` 확장자로 구분한다. 서버 B에도 수신 확인 시각과 해시를 기록한다. 단독 백업 명령은 PC로 전송하지 않는다.

## 빌드와 백업

1. 로컬 및 운영 변경, 잠금, 디스크, 자동 실행 목록, 원격 main과 배포 SHA를 확인한다. 기존 단독 Hugo 실행이나 예전 배포 명령은 비활성화하고 예약된 작업이 있으면 동일한 진입점으로 통일한다.
2. 빌드만 시험할 때는 `bash update_and_build_new.sh --build-only "$EMPTY_DIR"`를 사용한다. 기존 public이나 하위 경로를 지정할 수 없다. 빌드가 Git이나 public을 바꾸지 않는다.
3. `bash scripts/backup-public.sh`는 운영 공개본과 필요한 설정을 별도 보호 디렉터리로 묶고 실제 복원, 해시·권한·HTTP를 확인한다. 수신기의 경우에만 --stream을 사용한다. 첫 줄의 PLURA2 기록 다음부터 압축 데이터가 전송된다. 인증은 기존에 확인한 SSH 호스트 키와 계정으로 하고 PC 사본의 길이와 SHA-256을 확인한다. 압축본·기록과 격리 복원 경로를 유지한다.
4. `B_ID`에 디렉터리 이름만, `B_SHA`에 PC에서 검증한 압축물 SHA-256, `APPROVED_SHA`에 승인한 최종 main 커밋 전체를 지정한다. PR 브랜치 SHA를 main SHA로 대신 쓰지 않는다. 백업 전후 공개본이 달라졌거나 운영 소스가 바뀌었다면 B를 다시 만든다.

## 지정 커밋 게시

```bash
bash update_and_build_new.sh status
bash update_and_build_new.sh dry-run "$B_ID" "$B_SHA"
bash update_and_build_new.sh publish "$B_ID" "$B_SHA" "$APPROVED_SHA"
```

기존 환경 변수 `PLURA_BACKUP_ID`, `PLURA_BACKUP_SHA256`, `PLURA_APPROVED_SHA` 중 하나라도 값이 있으면 인자 없는 실행도 지정 커밋 게시로 처리한다. 세 값이 모두 있어야 하며 매번 새 영수증이 필요하다. 평소에는 세 변수를 설정하지 않는다. 첫 적용에는 체크아웃이 변경되기 전 승인한 스크립트를 외부에서 실행한다. 운영에서 검증한 Python 경로를 PY로 지정한다.

```bash
"$PY" "$CONTROLLER" dry-run "$B_ID" "$B_SHA"
"$PY" "$CONTROLLER" publish "$B_ID" "$B_SHA" "$APPROVED_SHA"
```

백업 셸과 게시·복구 실행기는 같은 /run/lock/plura-blog-publication.lock을 사용한다. PC 사본 전송 후 게시 잠금을 다시 얻어 공개본 전체 manifest, 체크아웃 HEAD, 관련 설정과 B를 대조한다. 새 Git 원격이 지정한 SHA와 다르면 중단한다. main을 fast-forward하고 별도 폴더에서 빌드와 검사를 마친다. rsync --delay-updates와 --delete-delay로 순차 반영하므로 교체 중 여러 시점의 파일이 섞일 수 있다.

## 복구

게시 전 작업이 실패하면 public은 유지된다. 이때 Git HEAD는 이미 전진했을 수 있다. 다시 배포하기 전 Git과 공개본을 모두 확인한다. 실제 게시에 들어갈 때 /var/lib/plura-blog-publication/publishing에 B와 대상 SHA를 먼저 기록한다. HEAD는 같은 커밋에서 임시 분리한다. 이전 배포 스크립트의 main 확인도 이 상태에서는 실패한다. 복사, 권한, restorecon, HTTP 검증 실패 시 같은 잠금에서 STOP을 남기고 B를 동기화한다. 정상 게시 시 HEAD를 main으로 다시 연결하고 latest에 커밋·시각·manifest·백업 식별자를 기록한다.

강제 중단 시 다음 게시를 막는다. 브라우저에서 뒤늦게 결함을 발견했을 때도 latest 또는 publishing에 기록된 같은 B를 사용한다. 외부에 보관한 스크립트로 다음을 수행한다.

```bash
"$PY" "$CONTROLLER" dry-run "$B_ID" "$B_SHA"
"$PY" "$CONTROLLER" restore "$B_ID" "$B_SHA"
```

- 복구 전에 dry-run의 삭제 목록을 검토한다. 원본과 대상의 실제 경로, 디렉터리, 심볼릭 링크, 백업 ID와 대상 기록, 아카이브와 manifest를 검증한다. 다른 B를 임의로 덮어쓸 수 없다.
- B의 실제 파일을 복원하고 755/644, root 소유권, restorecon, 대표 URL 응답을 검증한다. Nginx를 재시작하지 않는다. 실패하면 STOP과 기록을 그대로 두고 오류부터 해결한다. 정적 사이트 복구는 Git이나 브라우저 저장소를 되돌리지 않는다.
- 다음 실행 전에는 실제 장애 원인과 수정 커밋을 확인한다. 수정한 main을 별도 빌드해 검증하고 예약 작업을 계속 중지한 상태에서 공통 잠금을 확보한다. HEAD와 로컬 main이 같은 커밋이고 작업 폴더가 깨끗한 경우에만 main을 다시 연결한다. 운영자가 재개를 승인하면 STOP과 publishing을 별도 이력 디렉터리로 보존 이동한다. 잠금 해제 후 새 B부터 시작한다. 단순히 예전 스크립트를 복사하거나 예약 작업을 재개해서는 안 된다.

자동 복구는 배포 중 실행한 검사 범위에 한정된다. 외부 프록시와 캐시, 실제 브라우저, 사용자의 기록은 따로 확인한다. 고정된 서버 설정과 사용자별 실행 경로는 비공개 운영 기록을 따른다.

격리 장애 주입 시험은 Linux에서 `"$PY" scripts/test-publication.py`로 수행한다. 전용 임시 대상과 임시 Git 저장소만 사용한다.
