# 캡콤 vs SNK 2 PS2 한글패치

PS2 일본판 **캡콤 vs SNK 2 밀리어네어 파이팅 2001(CAPCOM VS. SNK 2 MILLIONAIRE FIGHTING 2001, SLPM-65047)**용 비공식 한국어 패치입니다. 승리 대사와 엔딩, 커맨드 리스트, 메뉴, 그림 글자, 통신 이용 규약까지 한국어로 바꿨습니다. 모든 문장은 직접 번역했습니다. 현재 배포판은 **v1.2 (2026-12-23)**입니다.

[패치 다운로드](https://github.com/snake759494/capcom-vs-snk-2-ps2-korean-patch/releases/latest) · [기술 설명](docs/TECHNICAL.md) · [재빌드](docs/BUILD.md) · [변경 기록](CHANGELOG.md) · [권리 안내](RIGHTS.md)

릴리즈에 첨부한 파일은 한글패치 **CapcomVsSNK2_PS2_KO_v1.2.xdelta** 하나입니다. 원본·완성 ISO, 게임에서 추출한 파일, 일본어 원문, 글꼴 파일과 외부 실행 파일은 넣지 않았습니다.

![타이틀](docs/images/01_title.jpg)

## 게임 소개

『캡콤 vs SNK 2』는 캡콤이 2001년 9월 13일 일본에서 PS2로 발매한 2D 대전 격투 게임입니다. 「스트리트 파이터」와 「더 킹 오브 파이터즈」·「아랑전설」 등 두 회사의 캐릭터가 한자리에 모입니다. 한 팀은 최대 3명이며, 합계 4인 **레시오**를 나누어 캐릭터의 강함을 정합니다. 게이지와 방어 방식이 다른 여섯 가지 **그루브**(C·A·P·S·N·K) 가운데 하나를 골라 싸웁니다.

## 적용할 원본

| 항목 | 값 |
| --- | --- |
| 게임 ID | SLPM-65047 |
| 원본 형식 | 수정되지 않은 일본판 PS2 디스크 ISO (223,936,512 바이트) |
| **원본 ISO MD5** | `9a05eeb10c0e06d16ee3c9ecbf6f0384` |
| 원본 ISO SHA-1 | `0a0cc8964c4ad776da092126b3158e0f7bfab9bf` |
| 원본 ISO SHA-256 | `34051266d26f584b9a7f81618a6625d13c53ae43986f1f02b7f91f8308026704` |
| xdelta 파일 크기 | 5,622,617 바이트 |
| xdelta SHA-256 | `57cdb32834c3e50b57e3c744d43cd2da0c3b9afef03b43ea1d73145af466f5a7` |
| 결과 ISO 크기 | 223,936,512 바이트 |
| 결과 ISO MD5 | `21e44e07b665728332691376fab95237` |
| 결과 ISO SHA-256 | `c79616e22a3ad06bcfd0d95f0e3d73ccc39e0ef8edc738a5d6e92e6157c3a886` |
| 결과 PCSX2 CRC | `5A3831EE` |

원본 게임 파일은 사용자가 직접 준비해야 합니다. 파일 이름보다 위 표의 크기와 해시가 맞는지가 중요합니다.

## 적용 방법

1. 원본 ISO의 MD5가 위 표와 같은지 확인합니다. CHD·CSO 등이면 먼저 ISO로 바꿉니다.
   ```powershell
   Get-FileHash -Algorithm MD5 -LiteralPath '.\Capcom vs. SNK 2 - Millionaire Fighting 2001 (Japan).iso'
   ```
2. xdeltaUI의 **Apply Patch**에서 **Patch**에 xdelta 파일, **Source File**에 원본 ISO, **Output File**에 새 이름(예: `Capcom vs. SNK 2 (Korean).iso`)을 지정하고 적용합니다. 명령줄에서는 다음과 같습니다.
   ```powershell
   .\xdelta3.exe -d -s '.\Capcom vs. SNK 2 - Millionaire Fighting 2001 (Japan).iso' '.\CapcomVsSNK2_PS2_KO_v1.2.xdelta' '.\Capcom vs. SNK 2 (Korean).iso'
   ```
3. 만들어진 ISO를 PCSX2에서 실행합니다.

원본판에서 만든 상태저장(세이브 스테이트)은 쓰지 마세요. 게임 ID는 원본과 같습니다.

## 한글화 범위

- **대사:** 승리 대사 4,388개(48명), 데모·엔딩 대사 250개
- **커맨드 리스트:** 캐릭터 전원의 기술 이름
- **메뉴·설명:** 모드 선택, 옵션, 일시정지, 트레이닝, 컬러·그루브 에디트, 리플레이, 저장·불러오기와 메모리 카드 안내
- **그림 글자:** 모드·캐릭터·스테이지 이름, 그루브, 레시오, 라운드·보너스 표시, 결과, 랭킹 등을 원본의 위치와 크기를 재서 다시 그림
- **통신 화면:** 메뉴·로비·요금 안내와 「통신 게임 이용 규약」 전문(목차, 어린이용 안내 3장, 규약 13장)
- **타이틀:** 원본 로고는 가리지 않고 아래에 작은 한글 자막 추가

### 그대로 둔 것

- 음성과 음악
- 타이틀 로고, 스테이지 배경의 간판·전광판, 스태프 롤
- 1P/2P·VS·K.O. 등 기호처럼 쓰이는 영문, 커맨드 리스트 제목·컬러 에디트·리플레이 결과의 캐릭터 영문 이름
- 통신용 가나 글자판
- PS2 본체 브라우저에 나오는 저장 데이터 제목(본체 글꼴을 써서 영문으로 표기)

## 확인 범위와 알려진 한계

- 원본 → xdelta → 결과가 배포용 한글판과 바이트 단위로 같은 것을 확인했습니다.
- PCSX2에서 모든 모드와 엔딩까지 확인했습니다. 치트로 이기며 넘긴 화면이 많아, **모든 캐릭터로 처음부터 끝까지 플레이하지는 않았습니다.**
- 통신 대전 서비스가 끝나 실제 접속은 할 수 없습니다. 요금 안내와 이용 규약은 강제로 열어 게임 화면으로 확인했고, **통신 메뉴·로비·핸들 네임 입력 등 접속 뒤의 화면은 게임 자료를 합성한 그림으로만 확인했습니다.**
- **PS2 실기에서는 확인하지 못했습니다.**
- 리플레이 종료 창에서 2P가 START를 누르면 타이틀로 돌아가는 것은 원본에도 있는 동작입니다.

문제를 발견하면 이슈로 알려 주세요. 스크린샷을 함께 올려 주시면 빨리 고칠 수 있습니다.

## 스크린샷

| | |
| --- | --- |
| ![모드 선택](docs/images/02_mode.jpg)<br>모드 선택 | ![그루브 선택](docs/images/03_groove.jpg)<br>그루브 선택 |
| ![캐릭터 선택](docs/images/04_player.jpg)<br>캐릭터 선택 | ![레시오 배분](docs/images/05_ratio.jpg)<br>레시오 배분 |
| ![대전 순서 변경](docs/images/06_versus.jpg)<br>대전 순서 변경 | ![다음 스테이지 안내](docs/images/07_stage.jpg)<br>다음 스테이지 안내 |
| ![라운드 시작](docs/images/08_round.jpg)<br>라운드 시작 | ![승리 보너스 표시](docs/images/09_bonus.jpg)<br>승리 보너스 표시 |
| ![승리 대사](docs/images/10_win.jpg)<br>승리 대사 | ![일시정지 메뉴](docs/images/11_pause.jpg)<br>일시정지 메뉴 |
| ![커맨드 리스트](docs/images/12_command.jpg)<br>커맨드 리스트 | ![서바이벌 모드](docs/images/13_survival.jpg)<br>서바이벌 모드 |
| ![게임 옵션](docs/images/14_option.jpg)<br>게임 옵션 | ![통신 게임 이용 규약](docs/images/15_terms.jpg)<br>통신 게임 이용 규약 |
| ![통신 약관 본문](docs/images/16_terms_text.jpg)<br>통신 약관 본문 |  |

## 재빌드

[docs/BUILD.md](docs/BUILD.md)를 참고하세요.
