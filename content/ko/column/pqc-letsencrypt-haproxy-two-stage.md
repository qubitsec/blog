---
title: "PQC 전환, 어렵지 않아요. 지금 바로 시작하는 방법"
date: 2026-12-13
draft: false
description: "Let’s Encrypt와 HAProxy·OpenSSL로 시작하는 2단계 PQC 전환을 소개합니다. 기존 인증서로 브라우저와 HAProxy 사이에 하이브리드 PQC 키 교환을 먼저 적용하고, Let’s Encrypt의 PQC 인증서와 운영 지원이 준비되면 인증까지 확대합니다. 인증서 관리는 HAProxy에 모아 사용자 웹서버에는 인증서를 설치하거나 관리하지 않는 구조입니다."
featured_image: "/cdn/column/pqc_letsencrypt_haproxy_two_stage.png"
tags: ["PQC", "양자내성암호", "하이브리드 PQC", "Let's Encrypt", "HAProxy", "OpenSSL", "TLS 1.3", "ML-KEM", "인증서", "인증서 자동 갱신"]
content_kind: "guide"
topic_keys: ["pqc"]
params:
  plura:
    key_points: ["브라우저와 HAProxy 사이의 하이브리드 키 교환과 인증서 전환을 두 단계로 나눕니다.", "인증서 관리 지점과 요청 흐름을 두 개의 구성도로 살펴봅니다."]
    audience: ["웹 서비스 운영자", "인증서 관리자"]
    applicable_environment: ["HAProxy", "OpenSSL", "Let’s Encrypt", "TLS 1.3"]
---

**Let’s Encrypt와 HAProxy로 시작하는 두 단계 암호 전환**

*작성 기준: 2026년 12월 13일*

사용자 웹서버에는 인증서를 설치하지 않는다. 인증서의 갱신 일정을 확인하거나 교체하는 일도 맡기지 않는다.

우리가 제안하는 PQC 전환 구조의 출발점이다. 브라우저의 HTTPS 연결은 앞단의 **HAProxy**에서 처리하고, **Let’s Encrypt 인증서의 발급·갱신·적용도 이곳에 모은다.** 사용자 웹서버는 접근이 제한된 내부 구간에서 웹서비스를 제공한다.

전환은 두 단계로 진행한다. **지금은 기존 Let’s Encrypt 인증서와 하이브리드 PQC 키 교환을 함께 사용하고, 다음에는 Let’s Encrypt의 PQC 인증서 지원이 준비되면 인증까지 확대한다.**

## AI가 암호 전환의 시간을 앞당기고 있다

AI의 발전은 기존 암호체계를 언제까지 신뢰할 수 있는지에 대한 판단에도 영향을 주고 있다.

Anthropic과 OpenAI는 2026년 12월 5일 공동성명에서, 미공개 모델을 평가하는 과정에서 인터넷을 보호하는 일부 암호의 기초 수학에 존재하는 약점을 각각 발견했다고 밝혔다. 구체적인 공격 방법은 공개하지 않았으며, NIST의 PQC 표준에는 영향을 주지 않는다고 설명했다. 두 회사는 자체 시스템의 전환 목표도 2027년 상반기로 앞당겼다. [3]

NIST 역시 12월 3일 고위험·핵심 시스템을 우선해 PQC 전환을 적극적으로 가속하라고 권고했다. AI의 분석 역량이 빠르게 발전하는 만큼, 기존 암호가 적정한 보호 수준을 얼마나 오래 유지할 수 있는지 재평가해야 한다는 것이다. [4]

우리는 앞선 글에서 PQC를 국제 표준과 구현체 생태계의 변화 속에서 보아야 한다고 설명했고, 격자 기반 암호의 강점과 불확실성도 살펴봤다. [1][2] 이제는 최근의 공식 권고와 실제 지원 현황을 반영해 적용 범위를 구체화할 시점이다.

브라우저와 오픈소스가 이미 제공하는 기능부터 적용할 수 있다. 일반적인 웹서비스에서는 그 출발점을 HAProxy와 OpenSSL, Let’s Encrypt에 둘 수 있다.

## 1단계: 현재의 Let’s Encrypt 인증서로 하이브리드 PQC부터

PQC 인증서가 나와야 PQC 통신을 시작할 수 있는 것은 아니다.

TLS에서 **키 교환**과 **서버 인증**은 서로 다른 역할을 한다. 키 교환은 통신에 사용할 비밀키를 안전하게 설정하는 과정이고, 서버 인증은 인증서와 서명을 이용해 접속 대상의 신원을 확인하는 과정이다. 따라서 기존 Let’s Encrypt 인증서를 사용하면서 키 교환부터 하이브리드 PQC로 바꿀 수 있다. Let’s Encrypt도 서버 운영자에게 이 방식을 먼저 적용하도록 권고하고 있다. [5]

대표적인 방식이 **TLS 1.3**의 `X25519MLKEM768`이다. 기존 X25519와 양자내성 키 캡슐화 알고리즘인 ML-KEM-768을 결합한다. OpenSSL은 3.5부터 이러한 하이브리드 키 교환을 지원하며 기본 설정에도 반영했다. 주요 브라우저 역시 이를 지원하고 있어, 서버 측 지원과 설정을 갖추면 실제 연결에 적용할 수 있다. [5][6]

우리가 제안하는 1단계에서는 HAProxy가 PQC를 지원하는 OpenSSL을 사용하도록 구성하고, 브라우저와의 TLS 연결에서 하이브리드 키 교환을 우선 적용한다. Let’s Encrypt 인증서는 기존 발급·갱신 체계를 활용한다. HAProxy도 이러한 구성을 공식적으로 안내하고 있다. [7]

**1단계의 목표는 브라우저와 HAProxy 사이에서 수집되는 암호화 통신의 미래 해독 위험을 줄이는 것이다.** 이 단계에서 기존 인증서의 서명까지 PQC로 바뀌는 것은 아니다. 인증 부분은 다음 단계에서 전환한다.

운영 중에는 실제로 어떤 키 교환이 선택됐는지 확인해야 한다. 호환성을 위해 기존 방식도 허용하면, 일부 클라이언트는 그 방식으로 접속할 수 있다. 서버의 지원 여부와 실제 연결의 적용 여부를 함께 확인하는 것이 전환의 기준이다. [7]

## 인증서는 HAProxy에서 관리한다

이 구조에서 브라우저가 HTTPS로 접속하는 대상은 HAProxy다. HAProxy가 TLS 연결을 처리하고, 복호화한 요청을 사용자 웹서버에 전달한다.

Let’s Encrypt 인증서는 HAProxy에 적용한다. 인증서의 발급·갱신과 HAProxy 반영은 {{< term "acme" >}} 클라이언트 등을 이용해 자동화한다.

**ACME**(Automatic Certificate Management Environment)는 도메인 관리 권한 확인과 TLS 인증서의 발급·갱신을 자동화하는 표준 프로토콜이다. [10]

암호 라이브러리 업데이트와 TLS 정책 변경도 이 앞단에서 관리한다.

**사용자 웹서버에는 공인 인증서도, 별도의 사설 인증서도 설치하지 않는다. 인증서를 갱신하거나 교체하는 작업도 수행하지 않는다.**

이 설계는 HAProxy와 사용자 웹서버가 동일 호스트의 내부 연결 또는 접근을 제한한 내부망으로 연결되는 구성을 전제로 한다. 후단은 HTTP로 연결하고, 원본 웹서버에 대한 외부 직접 접속은 차단해 HAProxy를 통해서만 서비스를 제공한다. HAProxy와 웹서버가 원격지에 있다면 두 시스템 사이의 네트워크 보호도 별도로 확보해야 한다.

PQC가 적용되는 곳은 **브라우저와 HAProxy 사이의 TLS 구간**이다. HAProxy 뒤의 HTTP 구간은 암호화되지 않으므로, 접근이 제한된 내부 연결로 운영한다. TLS를 종료하는 프록시 앞뒤는 별도의 연결이다. [7]

인증서 운영을 앞단에 모으면 새로운 암호 방식이 필요할 때마다 각 웹서버의 인증서 설정을 다시 바꿀 필요가 줄어든다. 사용자 웹서버는 애플리케이션과 서비스 운영에 집중할 수 있다.

**Let’s Encrypt를 기준으로 삼는 이유도 여기에 있다.** 무료 발급과 ACME 자동화라는 익숙한 운영 방식을 이어가면서 PQC 인증서로 확장할 수 있기 때문이다. Let’s Encrypt도 PQC 인증서를 무료·자동화된 방식으로 제공하는 방향을 밝히고 있다. [5] 새로운 암호 기술을 도입하더라도, 운영자가 다시 배워야 할 범위와 반복 작업은 줄여야 한다.

### 전체 구성도 — Flowchart

브라우저의 HTTPS 연결과 인증서 관리를 HAProxy에 모으고, 사용자 웹서버는 접근이 제한된 내부 HTTP 구간에서 운영한다.

```mermaid
flowchart TD
    B["브라우저"]
    L["Let's Encrypt"]

    subgraph T["TLS 처리 및 인증서 관리"]
        A["ACME 자동화"]
        H["HAProxy + OpenSSL"]
    end

    subgraph I["접근을 제한한 내부망"]
        W["사용자 웹서버 · 인증서 없음"]
    end

    B <-->|"HTTPS · TLS 1.3 · 하이브리드 PQC 키 교환"| H
    H <-->|"내부 HTTP"| W
    A -.->|"발급·갱신 요청"| L
    L -.->|"인증서 발급"| A
    A -.->|"인증서·키 적용"| H
```

실선은 웹서비스 통신, 점선은 인증서 발급·갱신·적용 경로다. ACME 자동화는 웹 요청과 별도로 동작하며, 발급받은 인증서와 관리하는 개인키를 HAProxy에 적용한다. **사용자 웹서버에 대한 외부 직접 접속은 차단하고 HAProxy만 접근하도록 구성한다.** [5][7]

### 연결과 요청 처리 순서 — Sequence Diagram

다음은 1단계에서 하이브리드 PQC 키 교환이 선택된 연결의 핵심 흐름이다. TLS 핸드셰이크를 단순화했으며, 인증서는 미리 HAProxy에 적용한 상태다.

```mermaid
sequenceDiagram
    autonumber
    participant B as 브라우저
    participant H as HAProxy + OpenSSL
    participant W as 사용자 웹서버

    Note over H: Let's Encrypt 인증서·키 사전 적용

    B->>H: TLS 1.3 연결 및 하이브리드 키 교환 제안
    H-->>B: 키 교환 응답·인증서·인증 서명
    B->>B: 인증서 신뢰 경로·서명 검증
    B->>H: TLS 핸드셰이크 완료

    Note over B,H: X25519MLKEM768로 통신키 설정

    B->>H: 암호화된 HTTPS 요청
    H->>H: TLS 복호화
    H->>W: 내부 HTTP 요청
    W-->>H: 내부 HTTP 응답
    H->>H: TLS 암호화
    H-->>B: 암호화된 HTTPS 응답

    Note over W: 인증서 설치·관리 없음
```

하이브리드 PQC는 통신키를 설정하는 과정에 사용하고, 실제 요청·응답은 TLS의 대칭키 암호로 보호한다. HAProxy는 브라우저의 TLS 연결을 종료해 내부 HTTP 요청으로 전달하고, 웹서버의 응답은 다시 암호화해 브라우저로 보낸다. [7]

**2단계에서도 요청 처리 구조는 유지한다.** Let’s Encrypt의 PQC 인증서와 관련 구현의 운영 지원이 준비되면 HAProxy의 인증서·인증키를 전환하고, 브라우저가 검증하는 신뢰 경로와 인증 서명까지 확인한다. 사용자 웹서버에는 인증서를 추가하지 않는다.

## 2단계: Let’s Encrypt의 PQC 인증서가 준비되면 인증까지

Let’s Encrypt는 2026년 12월 3일 **ML-DSA를 사용하는 Merkle Tree Certificates, MTC** 기반 PQC 인증서를 준비하고 있다고 발표했다. 일반 공개 목표는 **2027년 2월 초**다. 다만 확정 일정은 아니며, 개발 진척과 브라우저·루트 프로그램 등 관련 생태계의 준비에 따라 달라질 수 있다고 설명했다. [8]

우리가 제안하는 2단계는 Let’s Encrypt의 발급 지원과 함께 **HAProxy·OpenSSL·ACME 클라이언트·브라우저의 운영 호환성이 확인되면**, HAProxy 앞단의 인증서와 인증키를 PQC 방식으로 전환하는 것이다.

여기서 확인할 대상은 인증서 발급 성공만이 아니다. CA가 인증서를 보증하는 방식과 서버가 TLS 연결에서 자신을 인증하는 방식이 모두 준비되어야 한다. Chromium도 CA 측부터 전환하는 중간 단계와 서버의 인증키까지 전환하는 단계를 구분하고 있다. [9]

따라서 2단계에서는 지원되는 브라우저와 서버 조합에서 **인증서의 신뢰 경로와 실제 TLS 인증 서명까지 확인한 뒤** 적용 범위를 넓힌다. 발급뿐 아니라 접속 환경의 운영 지원까지 갖춰진 구간부터 전환하는 것이다.

**이 단계에서도 사용자 웹서버에는 인증서를 설치하지 않는다.** 새 인증서와 인증키의 적용, 갱신 자동화, TLS 정책 변경은 모두 HAProxy 앞단에서 처리한다.

두 단계의 운영 구조는 다음과 같다.

| No. | 단계 | HAProxy에서 적용할 내용 | 사용자 웹서버 |
|---:|---|---|---|
| 1 | 지금 적용 | 기존 Let’s Encrypt 인증서 + TLS 1.3 하이브리드 PQC 키 교환 | 인증서 설치·관리 없이 제한된 내부 HTTP 연결 |
| 2 | Let’s Encrypt의 PQC 인증서와 관련 구현의 운영 지원 확인 후 | Let’s Encrypt PQC 인증서·인증키 적용으로 인증까지 확대 | 동일한 구조 유지, 인증서 설치·관리 없음 |

## 전환하기 쉬운 구조를 먼저 만들자

PQC 전환을 추진하면서 사용자 웹서버마다 인증서 설치와 갱신, 키 교체, 호환성 점검을 반복하도록 만들면 운영 부담도 함께 커진다. 다음 암호 전환이 필요해졌을 때도 같은 작업을 되풀이하게 된다.

브라우저와 만나는 앞단에 TLS 처리와 인증서 운영을 모으면, 변화가 필요한 지점을 분명하게 관리할 수 있다. 새로운 암호 알고리즘과 인증서가 준비될 때도 같은 HAProxy 앞단에서 검증하고 적용한다.

**지금은 기존 Let’s Encrypt 인증서로 하이브리드 PQC 키 교환을 시작한다. 이후 Let’s Encrypt의 PQC 인증서와 관련 구현의 운영 지원이 준비되면, 같은 앞단에서 인증까지 전환한다.**

Let’s Encrypt와 HAProxy를 중심으로, 운영자가 실제로 적용하고 지속해서 관리할 수 있는 PQC 전환을 시작하자.

---

## 참고 자료

1. PLURA, [왜 동형암호와 PQC는 모두 격자를 택했을까: 양자 알고리즘이 아직 없기 때문일까](https://blog.plura.io/ko/column/homomorphic-why-lattices/), 2026-04-05.
2. PLURA, [Q26. PQC(양자내성암호), 지금 도입해야 하나요?](https://blog.plura.io/ko/qna/q26-pqc/), 2026-06-01. 이전 논의의 배경 자료이며, 이번 칼럼은 2026년 12월의 공식 발표와 지원 현황을 반영한 전환 제안이다.
3. Anthropic·OpenAI, [Joint statement from Anthropic and OpenAI on recent advances in cryptography](https://www.anthropic.com/news/joint-statement-cryptography), 2026-12-05.
4. NIST, [NIST Statement on Implications of Recent Research on Cryptographic Security](https://www.nist.gov/pqc/nist-statement-implications-recent-research-cryptographic-security), 2026-12-03.
5. Let’s Encrypt, [A Post-Quantum Future for Let’s Encrypt](https://letsencrypt.org/2026/06/03/pq-certs), 2026-06-03. 키 교환 선행 적용 및 공인 인증서 전환의 배경 설명. 최신 목표 일정은 아래 8번 자료 참조.
6. OpenSSL, [OpenSSL 3.5 Series Release Notes](https://openssl-library.org/news/openssl-3.5-notes/).
7. HAProxy Technologies, [How to enable post-quantum cryptography & TLS termination with HAProxy](https://www.haproxy.com/blog/how-to-enable-post-quantum-cryptography-and-tls-termination-with-haproxy).
8. Let’s Encrypt, [Cryptographic Algorithm Plans and Recommendations](https://letsencrypt.org/2026/12/03/crypto-algorithms.html), 2026-12-03.
9. Chromium, [Post-Quantum HTTPS Authentication Roadmap](https://www.chromium.org/Home/chromium-security/post-quantum-auth-roadmap/), 2026-02-27.
10. IETF, [RFC 8555: Automatic Certificate Management Environment (ACME)](https://www.rfc-editor.org/rfc/rfc8555.html), 2019-03.
