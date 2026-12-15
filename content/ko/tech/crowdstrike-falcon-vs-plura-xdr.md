---
title: "CrowdStrike Falcon과 PLURA-XDR, 엔드포인트 보호는 어떻게 다른가?"
date: 2026-12-15
draft: false
description: "CrowdStrike Falcon Prevent·Falcon Insight XDR과 PLURA-EDR의 예방·탐지·대응 방식을 비교합니다. 같은 시각에 들어온 두 건의 웹 요청 중 어느 요청이 서버의 외부 연결로 이어졌는지, Falcon Next-Gen SIEM과 PLURA-XDR에서 어떤 근거로 확인할 수 있는지 살펴봅니다."
featured_image: "/cdn/tech/crowdstrike-falcon-vs-plura-xdr.png"
tags: ["CrowdStrike", "Falcon Prevent", "Falcon Insight XDR", "PLURA-EDR", "PLURA-XDR", "엔드포인트 보호", "EDR", "XDR", "WAF", "SIEM", "Sysmon", "웹셸", "크리덴셜 스터핑", "AI 해킹"]
---

📉 오전 9시 12분, 두 직원이 사내 전자결재 시스템에서 각각 다른 문서의 **미리 보기**를 눌렀습니다.

웹서버 접속 로그에서 시각과 요청 경로, 응답 코드만 보면 두 요청은 똑같습니다.

| No | 시각 | 요청 | 응답 |
|---:|---|---|---|
| 1 | 09:12:00 | `POST /preview` | `200 OK` |
| 2 | 09:12:00 | `POST /preview` | `200 OK` |

1초 뒤, 문서 변환 프로세스 두 개 중 하나가 평소에 접속한 적 없는 외부 주소에 연결됐습니다.

보안 담당자가 해당 프로세스를 찾아냈습니다.  
그런데 여기서 한 가지 질문이 더 남습니다.

> **어느 직원이 어떤 문서를 열었을 때 이 연결이 발생했을까요?**

해당 문서가 무엇인지 알아야 다른 직원도 그 문서를 열어 봤는지 확인하고,  
필요하면 사내에서 더 이상 열리지 않도록 조치할 수 있습니다.

이 가상 사례를 바탕으로 엔드포인트 보호와 웹 공격 대응을 함께 살펴보겠습니다.

**CrowdStrike Falcon과 PLURA-EDR은 PC와 서버에서 어떤 행위를 탐지하고, 어떻게 대응할까요?**  
웹에서 시작된 공격이라면 **해당 행위를 일으킨 요청까지 어떻게 찾아갈 수 있을까요?**

---

## 1. 먼저 결론부터 말하면

**CrowdStrike Falcon**은 PC와 서버에 설치한 센서가 관찰한 행위에 위협 인텔리전스를 결합합니다.  
Falcon Prevent로 악성 행위를 예방하고, Falcon Insight XDR로 관련 프로세스와 계정을 조사해 원격 대응과 호스트 격리까지 이어갈 수 있습니다.

**PLURA-EDR**을 운영할 때는 PC와 서버에서 어떤 보안 이벤트를 기록할지 먼저 정합니다.  
운영체제의 감사 로그와 시스템 이벤트를 실시간으로 분석해 의심스러운 실행, 계정 사용, 권한 변경, 외부 연결을 탐지하고 정책에 따라 대응합니다.

웹서버를 보호할 때는 비교 범위가 넓어집니다.

- **CrowdStrike Falcon**에서는 Falcon Next-Gen SIEM에 웹서버 접속 로그나 웹방화벽(WAF) 로그를 연동해 센서가 관찰한 행위와 함께 조사할 수 있습니다.
- **PLURA-XDR**에서는 PLURA-WAF가 분석한 웹 요청·응답 본문과 PLURA-EDR이 수집한 호스트 이벤트를 PLURA-SIEM에서 연결합니다.

> **두 제품 모두 웹 요청과 서버 행위를 연결할 수 있습니다.**  
> 차이는 어떤 제품이 웹 요청과 응답을 기록하고, 그 내용을 서버의 실행 기록과 어떻게 연결하느냐에 있습니다.

이 글은 양사의 공식 제품 문서와 공개 기술 사례를 바탕으로 작성했습니다. 실제 탐지율이나 차단 속도를 측정한 비교 시험은 아닙니다.

---

## 2. CrowdStrike의 ‘엔드포인트 보호’는 어디까지인가?

CrowdStrike의 [엔드포인트 보안](https://www.crowdstrike.com/ko-kr/platform/endpoint-security/)을 살펴보면 두 제품이 눈에 들어옵니다.

### 2.1 Falcon Prevent

**Falcon Prevent**는 차세대 안티바이러스(NGAV)입니다.

머신러닝, 행위 분석, 메모리 검사, 공격 지표(IOA, Indicator of Attack)를 활용해 악성코드와 랜섬웨어, 파일리스 공격 등에 대응합니다. 네트워크 연결이 끊긴 상태에서도 단말에서 예방 기능이 동작합니다.

예를 들어 출장을 간 직원이 회사 네트워크에 접속하기 전에 의심스러운 파일을 열었다면,  
그 자리에서 실행을 막는 일이 중요합니다. Falcon Prevent가 담당하는 영역입니다.

### 2.2 Falcon Insight XDR

**Falcon Insight XDR**은 엔드포인트 탐지 및 대응(EDR)을 바탕으로 여러 보안 영역을 연결하는 확장 탐지 및 대응(XDR)을 제공합니다.

- 어떤 프로그램이 의심스러운 프로세스를 실행했는가?
- 어떤 계정으로 실행됐으며, 어떤 파일과 외부 주소에 접근했는가?
- 다른 단말에서도 같은 행위가 발생했는가?
- 지금 해당 단말을 네트워크에서 격리하거나 원격으로 조사할 수 있는가?

구성에 따라 계정과 접근 권한을 다루는 ID 보호 모듈, 클라우드·모바일·데이터 보호 모듈, 타사 보안 제품의 정보도 함께 활용합니다.

따라서 엔드포인트 보호를 검토할 때는 **Falcon Prevent의 예방 기능과 Falcon Insight XDR의 조사·대응 기능이 도입할 패키지에 각각 포함되는지** 확인해야 합니다.

---

## 3. PLURA-EDR은 엔드포인트에서 무엇을 보는가?

Windows PC에서 Microsoft Defender Antivirus가 악성 파일을 발견해 제거했다고 가정해 보겠습니다.

파일을 제거한 뒤에도 보안 담당자에게는 확인할 일이 남습니다.

> **파일이 실행되기 전에 차단됐을까요?**  
> **이미 실행됐다면 어떤 프로그램을 실행하고, 어디에 접속했을까요?**

PLURA에서는 Microsoft Defender Antivirus의 탐지·조치 로그를 수집하고, 같은 PC에서 발생한 프로세스·파일·네트워크 이벤트와 대조할 수 있습니다.

**PLURA-EDR은 행위 기반 탐지 필터와 사용자 정의 필터를 제공합니다.** 의심스러운 행위를 실시간으로 탐지하고, 해당 필터에 설정한 정책에 따라 자동 차단할 수 있습니다.

### 3.1 고급 감사 정책과 Sysmon이 중요한 이유

Windows의 프로세스 생성 감사 이벤트 `4688`은 새 프로세스가 만들어졌을 때 기록됩니다.  
그런데 감사 정책을 적용해 이 이벤트가 남더라도, **명령줄 기록을 별도로 설정하지 않으면 이 이벤트의 명령줄 항목은 비어 있습니다.**

문서 변환 프로그램의 이름만 남았을 때와 어떤 문서를 처리했는지까지 남았을 때, 조사할 수 있는 범위는 달라집니다.

| No | 로그 | 확인할 수 있는 내용 |
|---:|---|---|
| 1 | Windows 보안 이벤트 `4688` | 생성된 프로세스, 실행 계정, 정책에 따라 명령줄 |
| 2 | Sysmon 이벤트 `1` | 프로세스 생성, 부모 프로세스, 명령줄, 프로세스 고유 식별자 |
| 3 | Sysmon 이벤트 `3` | 프로세스별 네트워크 연결과 목적지 |
| 4 | Sysmon 이벤트 `11` | 어떤 프로세스가 어떤 파일을 생성하거나 덮어썼는지 |

Sysmon의 네트워크 연결 이벤트는 기본 설정에서 비활성화되어 있습니다.  
설치 후 실제 수집 정책과 이벤트 발생 여부를 확인해야 하는 이유입니다.

Linux에서는 Syslog, Auditd, 인증 로그와 프로세스 관련 기록을 활용합니다.  
예를 들어 평소 웹 서비스만 실행하던 계정으로 새로운 프로그램이 실행되거나 원격 접속이 발생하면, 해당 이벤트와 전후 행위를 함께 조사할 수 있습니다.

### 3.2 Windows 기본 백신을 어떻게 운영할 것인가?

Falcon Prevent는 기존 백신을 대체할 수 있는 제품입니다.  
PLURA-EDR은 위 사례처럼 Microsoft Defender Antivirus를 기본 백신으로 활용하면서 탐지와 대응을 강화할 수 있습니다.

타사 백신을 기본 백신으로 등록하면 Windows 클라이언트에서는 Microsoft Defender Antivirus가 비활성화되거나 수동 모드로 전환될 수 있습니다. Windows Server에서는 별도 설정이 필요할 수 있으므로 운영체제와 Microsoft Defender for Endpoint 등록 여부에 따라 실제 보호 상태를 확인해야 합니다.

---

## 4. CrowdStrike Falcon은 무엇에 강한가?

CrowdStrike Falcon의 강점은 **의심스러운 프로세스를 발견한 뒤, 그 프로세스가 시작된 경위와 영향을 받은 다른 단말을 찾아 대응하는 과정**에서 잘 드러납니다.

CrowdStrike가 공개한 [Falcon Insight XDR 시연](https://www.crowdstrike.com/en-us/resources/tech-hub/endpoint-security/falcon-insight-xdr-walkthrough/)에는 이메일 첨부파일을 통해 발생한 사건이 나옵니다.

1. 이메일 보안 제품 **Mimecast**가 의심스러운 첨부파일을 식별합니다.
2. 엔드포인트에서 사용자가 해당 첨부파일을 연 사실을 확인합니다.
3. 웹 프록시 **Zscaler**의 기록에서 의심스러운 외부 주소와의 통신을 확인합니다.
4. Falcon에서 관련 프로세스의 실행 명령과 부모·자식 관계를 조사하고, 필요한 경우 해당 단말을 격리합니다.

메일 정보까지 연결하면 조사 대상도 달라집니다.

**첨부파일을 연 직원 한 명**에서 출발해,  
**같은 메일을 받은 다른 직원들**까지 확인할 수 있기 때문입니다.

실시간 대응(RTR, Real Time Response) 기능을 사용하면 권한을 가진 담당자가 해당 단말을 원격으로 조사하고, 필요한 파일을 수집하거나 의심 프로세스를 종료할 수 있습니다.

### 웹서버에서도 마찬가지입니다

CrowdStrike가 공개한 [Linux 센서의 웹셸 탐지 사례](https://www.crowdstrike.com/en-us/blog/advanced-web-shell-detection-and-prevention/)도 주목할 만합니다.

지원 환경에서 관련 기능을 활성화하면 웹서버가 디스크에 기록한 스크립트의 내용과 생성 프로세스를 확인할 수 있습니다. PHP 실행 과정에서 난독화가 풀린 코드까지 조사하는 사례도 소개합니다.

웹셸이 의심될 때 **서버가 어떤 스크립트를 기록했고 실제로 무엇을 실행했는지** 확인할 수 있다는 점은 Falcon의 중요한 강점입니다.

---

## 5. CrowdStrike도 최초의 웹 요청까지 추적할 수 있는가?

**가능합니다.** CrowdStrike가 2026년 12월 9일 공개한 [IIS 웹서버 조사 사례](https://www.crowdstrike.com/en-us/resources/tech-hub/ng-siem/extend-iis-visibility-with-falcon-next-gen-siem/)를 보면 어떤 데이터가 필요한지 알 수 있습니다.

Microsoft IIS 웹서버에 설치한 Falcon 센서는 프로세스 실행, 명령줄 인수, 파일 작업, 네트워크 연결을 관찰합니다.

여기에 **IIS 접속 로그를 Falcon Next-Gen SIEM의 추가 데이터 원본으로 연결**합니다. 그러면 요청을 보낸 IP 주소, 요청 경로, HTTP 응답 상태 코드 등을 서버에서 관찰한 행위와 함께 조사할 수 있습니다.

AWS WAF를 사용하는 환경이라면 [AWS WAF 데이터 커넥터](https://marketplace.crowdstrike.com/listings/aws-web-application-firewall-data-connector/)로 웹방화벽 로그도 연동할 수 있습니다.

처음의 문서 미리 보기 사례로 돌아가 보겠습니다.

두 요청 모두 `POST /preview`였고, 응답도 `200 OK`였습니다.  
요청 경로와 상태 코드만 수집했다면 어떤 문서를 변환했는지 구별하기 어렵습니다.

- 문서 번호가 **요청 본문**에 들어 있었다면, 그 값을 기록한 곳은 어디일까요?
- 변환 작업 번호가 **응답 본문**에 들어 있었다면, 해당 번호를 확인할 수 있을까요?
- 변환 서버에는 **작업 번호와 실행 프로세스**를 연결할 기록이 있을까요?

**웹방화벽이 본문을 검사했더라도, SIEM에 전송하는 로그에서는 본문이 빠질 수 있습니다.**  
검증할 때는 같은 요청을 웹방화벽과 Falcon 양쪽에서 열어 보고, 어떤 필드가 전달됐는지 대조해 보십시오.

---

## 6. PLURA-XDR은 웹 요청과 서버 행위를 어떻게 연결하는가?

PLURA-XDR은 웹방화벽(WAF), 호스트 보안(EDR), 통합보안이벤트관리(SIEM), 보안 운영 자동화(SOAR), 포렌식(Forensic)을 수직 통합합니다.

웹서버에서 웹셸이 의심되는 상황을 예로 들어 보겠습니다.

```mermaid
flowchart TD
    W["PLURA-WAF"] --> R["업로드 요청과 서버 응답"]
    H["PLURA-EDR"] --> P["파일 생성과 프로세스 실행"]
    R --> S["PLURA-SIEM 상관분석"]
    P --> S
    S --> A["PLURA-SOAR 정책 대응"]
    S --> F["PLURA-Forensic 증거 확인"]
```

1. **PLURA-WAF**에서 업로드 요청과 응답을 살펴봅니다. 어떤 경로로 무엇이 전송됐고, 서버가 어떤 결과를 돌려줬는지 확인합니다.
2. **PLURA-EDR**에서 파일이 생성되거나 변경됐는지, 웹서버 프로세스가 해당 파일과 관련된 명령을 실행했는지 확인합니다.
3. **PLURA-SIEM**에서 같은 호스트의 웹 로그와 시스템 로그를 시간순으로 대조합니다. 요청 경로, 저장 경로, 실행 계정, 프로세스 관계를 따라갑니다.
4. 사전에 정한 정책에 따라 **PLURA-SOAR**로 차단·격리를 수행하고, **PLURA-Forensic**으로 호스트 상태와 스냅샷의 변경 흔적을 확인합니다.

> **업로드 요청을 탐지한 것, 서버에 파일이 생성된 것, 그 파일이 실행된 것은 각각 다른 사실입니다.**

PLURA-XDR에서 웹셸의 실제 실행과 후속 침해까지 추적하려면 **해당 웹서버에 PLURA-EDR을 설치하고 필요한 감사 이벤트를 수집해야 합니다.**

웹 요청·응답 본문 역시 HTTPS를 복호화해 분석할 수 있는 지점과 수집 정책에 따라 확인 범위가 달라집니다. 비밀번호와 인증 토큰 등 민감한 값은 수집에서 제외하거나 마스킹하고, 조사에 필요한 식별자가 남는지 점검해야 합니다.

---

## 7. 엔드포인트 보호를 비교하면서 왜 로그인 페이지를 살펴볼까?

다른 사이트에서 유출된 아이디와 비밀번호로 쇼핑몰에 대량 로그인을 시도하는 **크리덴셜 스터핑(Credential Stuffing)** 공격이 발생했다고 가정해 보겠습니다.

공격자가 일부 계정으로 로그인에 성공해 주문 내역과 배송지 정보를 조회했습니다.

이 과정에서 웹서버에 악성 파일이 생기거나 새로운 프로그램이 실행되지 않을 수 있습니다.  
공격자는 쇼핑몰이 제공하는 로그인과 배송지 조회 기능을 그대로 이용했기 때문입니다.

이 경우 보안 담당자가 먼저 찾아야 할 기록도 달라집니다.

- 짧은 시간에 몇 개의 서로 다른 ID로 로그인을 시도했는가?
- 그중 실제로 인증에 성공한 계정은 무엇인가?
- 로그인한 뒤 평소와 같은 경로로 이동했는가?
- 어느 계정으로 어떤 정보를 조회했고, 서버는 어떤 내용을 반환했는가?

**CrowdStrike Falcon**을 운영한다면 쇼핑몰의 인증 로그, 웹방화벽과 애플리케이션 로그가 Falcon Next-Gen SIEM에 어떤 형태로 들어오는지 살펴봐야 합니다. 사내 직원의 ID 보호와 쇼핑몰 고객의 로그인 분석은 대상 계정과 로그 출처가 다릅니다.

**PLURA-WAF**는 크리덴셜 스터핑 전용 필터를 제공합니다. 로그인 경로와 계정 식별 항목을 지정하고, 두 가지 방식으로 탐지 조건을 설정할 수 있습니다.

1. **임계치 기반**으로 로그인 시도 횟수와 사용한 ID 수를 살펴봅니다.
2. **세션 행위 기반**으로 로그인 성공 후 일정 시간 동안 정상 이용자가 주로 방문하는 경로와 얼마나 일치하는지 확인합니다.

로그인 성공과 실패에 모두 `200 OK`를 반환하는 서비스도 있습니다. 이때는 응답 크기 등 서비스별 조건을 실제 인증 결과와 대조해 필터를 조정하고, 탐지 결과를 검토한 뒤 차단 정책을 적용하는 것이 좋습니다.

---

## 8. AI 해킹 시대, 두 요청을 구별하려면 어떤 데이터가 필요한가?

다시 오전 9시 12분의 전자결재 시스템으로 돌아가 보겠습니다.

이 시스템은 요청마다 고유한 번호를 부여합니다. 인증 기록과 웹 로그에 같은 요청 번호를 남기고, 응답 본문에 변환 작업 번호를 돌려줍니다.

변환 서버는 작업마다 프로세스를 하나씩 실행하며, 작업 로그에 **작업 번호와 프로세스 ID(PID)를 함께 기록합니다.**

이제 웹 로그, 애플리케이션 로그, 호스트 이벤트를 대조해 보겠습니다.

| No | 기록이 남은 곳 | 첫 번째 요청 | 두 번째 요청 |
|---:|---|---|---|
| 1 | 인증 기록 | 직원 A · 요청 R1 | 직원 B · 요청 R2 |
| 2 | 웹 요청 본문 | R1 → 문서 101 | R2 → 문서 102 |
| 3 | 웹 응답 본문 | R1 → 작업 J41 | R2 → 작업 J42 |
| 4 | 변환 서버의 작업 로그 | J41 → PID 4180 | J42 → PID 4216 |
| 5 | 해당 시각의 서버 통신 기록 | PID 4180은 해당 주소에 접속한 기록 없음 | PID 4216이 해당 주소에 접속 |

**외부 주소에 접속한 프로세스는 직원 B가 미리 보기를 요청한 문서 102를 처리하고 있었습니다.**

따라서 보안팀은 문서 102의 배포 범위와 다른 열람 기록을 먼저 확인할 수 있습니다. 다만 이 사실만으로 문서에 악성코드가 들어 있었다거나 직원 B가 공격자였다고 판단할 수는 없습니다. 변환 프로그램의 정상 통신 여부도 함께 확인해야 합니다.

여기서 표의 **4번, 변환 서버의 작업 로그**를 가려 보면 어떨까요?

문서별 작업 번호를 알고, 외부에 접속한 프로세스도 알고 있습니다.  
그런데 **어떤 작업을 어느 프로세스가 처리했는지** 알 수 없습니다. 같은 시각에 같은 서버에서 실행됐다는 이유로 둘 중 하나를 고르면 오판할 수 있습니다. 한 프로세스가 여러 작업을 동시에 처리하는 서비스라면 작업별로 통신을 구별할 수 있는 기록도 필요합니다.

CrowdStrike의 **Charlotte AI**는 탐지 우선순위 판단과 사건 조사를 돕습니다. **PLURA-AI**는 웹·호스트 탐지 로그와 연관 이벤트를 분석하고 판단의 근거를 확인하도록 돕습니다.

이 사례에서 작업 번호를 발급하고 프로세스와 연결해 기록하는 일은 업무 애플리케이션이 맡습니다. 그 기록이 없다면 AI가 해야 할 일은 **두 문서 중 하나를 지목하기에 앞서 어떤 증거가 빠졌는지 알려주는 것**입니다.

> **가시성은 AI의 눈입니다.**  
> AI가 “문서 102를 확인하십시오”라고 답했다면, 담당자는 그 답을 뒷받침하는 작업 J42와 PID 4216을 직접 확인할 수 있어야 합니다.

---

## 9. 가장 중요한 차이는 어디에서 조사를 시작하느냐에 있습니다

### 9.1 CrowdStrike Falcon

**“이 프로세스를 실행한 것은 무엇이며, 다른 단말에서도 같은 행위가 발생했는가?”**

프로세스 트리에서 실행 경로를 확인하고, 위협 인텔리전스와 다른 보안 제품의 정보를 더해 조사 범위를 넓힙니다. 침해가 의심되는 단말을 격리하거나 원격으로 조치할 수 있습니다.

**핵심 키워드**

- **#FalconPrevent** · **#FalconInsightXDR** · **#공격지표**
- **#프로세스트리** · **#실시간대응** · **#FalconNextGenSIEM**

### 9.2 PLURA-XDR

**“이 요청에 서버가 무엇을 돌려줬고, 서버 안에서는 실제로 무슨 일이 일어났는가?”**

PLURA-WAF로 웹 요청과 응답을 확인하고, PLURA-EDR로 계정·파일·프로세스 행위를 추적합니다. 서버에서 이상 행위를 먼저 발견한 경우에도 관련 웹 요청으로 거슬러 올라가 조사할 수 있습니다.

**핵심 키워드**

- **#고급감사정책** · **#Sysmon** · **#PLURA_EDR**
- **#웹요청본문** · **#응답본문분석** · **#웹로그와시스템로그상관분석**

---

## 10. 두 제품을 표로 비교하면

1번부터 10번까지는 PC와 서버 보호 기능을, 11번부터는 웹 보안과 XDR로 확장한 구성을 비교합니다. 각 기능의 사용 범위는 계약한 모듈, 지원 환경, 수집 설정, 대응 권한에 따라 달라집니다.

| No | 항목 | CrowdStrike Falcon | PLURA-EDR / PLURA-XDR |
|---:|---|---|---|
| 1 | 엔드포인트 보호 구성 | Falcon Prevent와 Falcon Insight XDR | PLURA-EDR과 운영 환경에 맞는 기본 백신 |
| 2 | Windows 백신 운영 | Falcon Prevent를 기본 백신으로 사용 가능 | Microsoft Defender Antivirus 활용 및 탐지·조치 로그 분석 가능 |
| 3 | 위협 예방 | 단말에서 머신러닝·행위 분석·메모리 검사, 오프라인 예방 지원 | 기본 백신의 예방 기능과 PLURA-EDR의 행위 탐지·정책 차단 조합 |
| 4 | 주요 분석 데이터 | Falcon 센서가 관찰한 프로세스·파일·네트워크 활동 | 운영체제 감사 로그, 시스템 이벤트, 계정·프로세스·파일 기록 |
| 5 | Windows 상세 이벤트 | 센서 정보에 Windows 보안·시스템 로그 등을 커넥터로 추가 가능 | 고급 감사 정책, Sysmon, 이벤트 채널의 상세 기록 활용 |
| 6 | Linux 서버 | Linux 센서로 프로세스·스크립트 등 실행 행위 분석 | Syslog·Auditd·인증 및 프로세스 관련 로그 분석 |
| 7 | 프로세스 조사 | 프로세스 트리에서 실행 명령과 부모·자식 관계 확인 | 프로세스 생성·명령줄·계정·파일 이벤트와 원문 대조 |
| 8 | 계정 행위 | 엔드포인트 활동과 ID 보호 모듈 정보 연계 | 비정상 로그인, 원격 접속, 권한 상승, 측면 이동 징후 탐지 |
| 9 | 웹셸 탐지 | 지원 환경에서 스크립트 기록과 PHP 실행 내용 등 분석 | 웹서버의 파일 생성·변경과 웹 프로세스의 후속 실행 추적 |
| 10 | 호스트 대응 | 네트워크 격리, RTR을 통한 원격 조사와 프로세스 종료 | 지원 기능과 정책에 따라 차단·격리 및 포렌식 연계 |
| 11 | 웹 로그 확보 | IIS 접속 로그, AWS WAF 로그 등을 Next-Gen SIEM에 연동 | PLURA-WAF 웹 로그와 PLURA-EDR 호스트 이벤트 통합 |
| 12 | 요청 본문 | 웹 수집 지점과 연동 로그가 제공하는 본문·필드 확인 | PLURA-WAF에서 수집한 요청 본문과 파라미터 분석 |
| 13 | 응답 본문 | 응답 내용이 원본 로그에 기록되고 전달되는지 확인 | 지원 범위에서 서버 응답 본문과 정보 노출 징후 분석 |
| 14 | 고객 로그인 공격 | 고객 인증·WAF·애플리케이션 로그를 연동해 분석하는 구성 | PLURA-WAF 전용 필터로 시도 횟수·ID 수·세션 행위 분석 |
| 15 | 웹과 호스트 상관분석 | 웹 요청과 센서에 기록된 후속 행위를 함께 조사 | 같은 호스트의 웹·시스템 로그를 조건별로 검색하고 시간순 대조 |
| 16 | SIEM | Falcon Next-Gen SIEM에서 자사·타사 데이터 분석 | PLURA-SIEM에서 웹·호스트·계정 이벤트 연관 분석 |
| 17 | 자동 대응 | Falcon Fusion으로 대응 절차와 타사 조치 자동화 | PLURA-SOAR로 정책과 승인 기준에 따라 차단·격리 연계 |
| 18 | 포렌식 | Falcon Forensics로 엔드포인트 증거 수집 및 타임라인 조사 | PLURA-Forensic으로 호스트 상태·스냅샷 변경 내역 확인 |
| 19 | AI 활용 | Charlotte AI로 탐지 분류, 우선순위 판단, 조사 지원 | PLURA-AI로 웹·호스트 로그와 연관 이벤트 분석 지원 |
| 20 | 우선 검토할 환경 | 여러 단말의 위협 예방·실행 경로 조사·원격 대응이 중요한 조직 | 웹 서비스의 요청·응답과 서버 침해를 함께 조사하는 조직 |
| 21 | 도입 전 확인 사항 | 패키지별 예방·조사 기능, 연동 로그 필드, 원격 대응 권한 | 감사 이벤트 생성, 본문 수집 범위, 웹서버별 에이전트와 대응 정책 |

---

## 11. 그래서 어떤 조직에 무엇이 더 맞는가?

### 11.1 CrowdStrike Falcon을 먼저 검토할 만한 경우

- 외근과 재택근무가 많아 오프라인 상태에서도 단말의 악성코드 실행을 예방해야 하는 경우
- 여러 PC에서 같은 프로그램이 실행됐는지 조사하고, 영향을 받은 단말을 원격으로 격리해야 하는 경우
- 기존 이메일 보안, 웹 프록시, ID, 클라우드 보안의 정보를 Falcon에서 함께 조사하려는 경우

예를 들어 해외 지사 직원이 의심스러운 첨부파일을 열었을 때, **같은 메일을 받은 사람과 실제로 파일을 실행한 단말을 구분해 조치**하는 일이 중요하다면 Falcon의 조사 과정을 살펴볼 만합니다.

### 11.2 PLURA-EDR과 PLURA-XDR을 먼저 검토할 만한 경우

- Windows 기본 백신을 활용하면서 고급 감사 정책과 Sysmon으로 행위 탐지를 강화하려는 경우
- 고객 로그인, 결제, 파일 업로드, 개인정보 조회 API가 주요 보호 대상인 경우
- 웹방화벽의 차단 정책과 서버의 행위 탐지·조사·포렌식을 한 플랫폼에서 운영하려는 경우

예를 들어 고객정보 조회 사고가 의심될 때, **누가 어떤 정보를 요청했고 서버는 무엇을 반환했으며 그 과정에서 서버 침해까지 있었는지** 함께 확인해야 한다면 PLURA-XDR의 구성을 살펴볼 만합니다.

---

## 12. 두 제품은 대체재인가, 보완재인가?

PC와 서버의 행위 탐지·대응 영역에서는 Falcon Insight XDR과 PLURA-EDR이 경쟁합니다.  
보호 대상에 따라 역할을 나누는 구성도 가능합니다.

예를 들어 임직원 PC에서는 기존 CrowdStrike Falcon을 유지하고, 고객용 웹 서비스에는 PLURA-WAF를, 해당 웹서버에는 PLURA-EDR을 적용할 수 있습니다.

이때 두 콘솔의 사건이 자동으로 합쳐진다고 가정해서는 안 됩니다. 한 사건으로 관리하려면 연동할 로그와 식별자, 최종 판단을 내릴 담당자, 실제 차단·격리를 수행할 제품을 정해야 합니다.

### 도입 검증(PoC)에서 직접 확인할 세 가지

| No | 검증 상황 | 담당자가 확인할 결과 |
|---:|---|---|
| 1 | 테스트 PC에서 문서 변환 후 지정한 테스트 서버에 결과 전송 | 실행 계정, 부모·자식 프로세스, 테스트 목적지와의 연결을 한 흐름으로 설명할 수 있는가? |
| 2 | 두 테스트 계정이 같은 시각에 서로 다른 문서의 미리 보기 요청 | 어느 요청이 해당 프로세스로 이어졌는지 작업 번호와 실제 로그로 입증할 수 있는가? |
| 3 | 로그인 성공과 실패에 모두 `200 OK`를 반환하는 테스트 서비스 | 인증 결과를 구별하고, 고객 로그인 공격의 탐지 근거와 정책 적용 결과를 보여 줄 수 있는가? |

각 항목에서 **제품이 직접 기록한 데이터, 추가 연동으로 확보한 데이터, 업무 애플리케이션이 남겨야 하는 데이터**를 구분해 보면 도입 후 필요한 작업까지 알 수 있습니다.

---

## 13. 결론

“의심스러운 프로세스를 차단했습니다.”

직원 PC에서 이런 경보가 발생했다면 같은 파일을 실행한 다른 단말을 찾고, 추가 피해를 막아야 합니다. CrowdStrike Falcon의 프로세스 조사, 위협 인텔리전스, 원격 대응이 힘을 발휘하는 대목입니다.

같은 경보가 고객용 웹서버에서 발생했다면 질문이 더 이어집니다.

> **어떤 요청이 들어왔습니까?**  
> **그 요청으로 서버에서 무엇이 실행됐습니까?**  
> **서버는 이미 어떤 정보를 외부로 돌려줬습니까?**

CrowdStrike Falcon에서는 IIS 접속 로그나 WAF 로그를 센서 데이터와 연동해 이 경로를 조사할 수 있습니다. PLURA-XDR에서는 PLURA-WAF가 분석한 요청·응답 본문과 PLURA-EDR이 수집한 호스트 감사 로그를 대조합니다.

처음 사례에서 **PID 4216**을 찾으면 외부에 접속한 프로세스를 멈출 수 있습니다.  
**작업 J42를 거쳐 문서 102**까지 찾으면 다른 직원이 같은 문서를 열었는지 확인하고, 필요할 때 문서 열람도 제한할 수 있습니다.

> **엔드포인트 보호 제품 시연에서 차단 결과를 확인했다면, 한 가지 더 물어보십시오.**  
> **“어떤 문서를 열었을 때 이 일이 일어났습니까?”**

---

## 📖 참고 문서

- [CrowdStrike 엔드포인트 보안](https://www.crowdstrike.com/ko-kr/platform/endpoint-security/)
- [CrowdStrike Falcon Prevent — 차세대 안티바이러스](https://www.crowdstrike.com/ko-kr/platform/endpoint-security/falcon-prevent-ngav/)
- [CrowdStrike Falcon Insight XDR — 엔드포인트 탐지 및 대응](https://www.crowdstrike.com/ko-kr/platform/endpoint-security/falcon-insight-xdr/)
- [CrowdStrike Falcon Enterprise — 패키지 구성](https://www.crowdstrike.com/ko-kr/pricing/falcon-enterprise/)
- [CrowdStrike Falcon 평가판 가이드 — 기존 백신 대체와 오프라인 보호](https://www.crowdstrike.com/ko-kr/free-trial-guide/)
- [CrowdStrike Falcon Insight XDR — 이메일·단말·프록시 연계 조사](https://www.crowdstrike.com/en-us/resources/tech-hub/endpoint-security/falcon-insight-xdr-walkthrough/)
- [CrowdStrike Real Time Response — 원격 조사와 대응](https://www.crowdstrike.com/en-us/resources/tech-hub/endpoint-security/endpoint-security-real-time-response/)
- [CrowdStrike Linux 센서의 웹셸 탐지 및 예방](https://www.crowdstrike.com/en-us/blog/advanced-web-shell-detection-and-prevention/)
- [CrowdStrike Falcon Next-Gen SIEM — IIS 접속 로그와 센서 데이터 연계](https://www.crowdstrike.com/en-us/resources/tech-hub/ng-siem/extend-iis-visibility-with-falcon-next-gen-siem/)
- [CrowdStrike Marketplace — AWS WAF 데이터 커넥터](https://marketplace.crowdstrike.com/listings/aws-web-application-firewall-data-connector/)
- [CrowdStrike Marketplace — Microsoft Windows 데이터 커넥터](https://marketplace.crowdstrike.com/listings/microsoft-windows-data-connector/)
- [CrowdStrike Falcon Fusion — 대응 자동화](https://www.crowdstrike.com/ko-kr/platform/next-gen-siem/falcon-fusion/)
- [CrowdStrike Falcon Forensics — 포렌식 데이터 수집](https://www.crowdstrike.com/ko-kr/platform/endpoint-security/falcon-forensics/)
- [PLURA-XDR 통합 사이버보안 플랫폼](https://www.plura.io/ko/platform_xdr.html)
- [PLURA-EDR — 마이터 어택 기반 행위 탐지와 웹셸 추적](https://www.plura.io/ko/platform_edr.html)
- [PLURA 호스트보안 — 운영체제별 로그와 탐지 기능](https://docs.plura.io/ko/v6/fn/comm/edr)
- [PLURA에서 Microsoft Defender Antivirus 로그 확인하기](https://blog.plura.io/ko/respond/plura-microsoft-defender-logs/)
- [PLURA-WAF — 웹 요청·응답 본문과 수집 범위](https://www.plura.io/ko/platform_waf.html)
- [PLURA 크리덴셜 스터핑 필터 — 임계치와 세션 행위](https://docs.plura.io/ko/v6/fn/comm/filter/security/threshold)
- [PLURA 상관분석 — 웹 로그와 시스템 로그 연계](https://docs.plura.io/ko/v6/fn/comm/correlation)
- [PLURA-SIEM — 사건 상관분석](https://www.plura.io/ko/platform_siem.html)
- [PLURA-Forensic — 호스트 상태와 변경 흔적 조사](https://www.plura.io/ko/platform_forensic.html)
- [Microsoft Learn — 다른 보안 제품과 Microsoft Defender Antivirus의 호환성](https://learn.microsoft.com/ko-kr/defender-endpoint/microsoft-defender-antivirus-compatibility)
- [Microsoft Learn — Windows 보안 이벤트 4688과 명령줄 기록](https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-10/security/threat-protection/auditing/event-4688)
- [Microsoft Sysinternals — Sysmon 이벤트와 설정](https://learn.microsoft.com/en-us/sysinternals/downloads/sysmon)

### ✨ 함께 읽기

- [MS XDR과 PLURA-XDR, 무엇이 어떻게 다른가?](https://blog.plura.io/ko/tech/ms-xdr-vs-plura-xdr/)
- [SentinelOne과 PLURA-EDR, 무엇이 어떻게 다른가?](https://blog.plura.io/ko/tech/sentinelone-vs-plura-edr/)
- [마이터 어택 관점에서 고급감사정책 활용](https://blog.plura.io/ko/column/mitre_attack_audit_policy/)
- [PC와 서버의 백신은 윈도우즈 디펜더만으로 충분하다](https://blog.plura.io/ko/column/why-edr-is-necessary/)
- [AI가 주도하는 공세적 보안 시대, PLURA-XDR은 어떻게 대응하는가](https://blog.plura.io/ko/column/plura-xdr-mythos-ai-threat-response/)
