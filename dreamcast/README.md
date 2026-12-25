# 드림캐스트판 이식

이 폴더는 이 저장소의 **PS2판 한글패치를 드림캐스트판(일본판 v1.001)으로 옮긴 것**입니다.
번역과 도구의 대부분을 원 저장소에서 가져왔습니다. 원작업에 감사드립니다.

## 원 저장소에서 가져온 것

| 가져온 것 | 쓰는 곳 |
| --- | --- |
| `translation/` 의 승리·데모·엔딩 대사, 커맨드 리스트 | 그대로 사용 |
| `translation/images.txt` 의 그림 글자 좌표와 문구 | 그대로 사용 (두 기종의 배치가 거의 같음) |
| `tools/` 의 `codec` `strings_ko` `texts` `draw` `lz` | 파일을 고치지 않고 불러다 씀 |
| 그루브 설명·주의 문구 (`images.py`), 일시정지·트레이닝 메뉴 문구 (`ascii.tsv`) | 옮겨 적음 |

## 드림캐스트판에서 새로 한 것

- GDI 데이터 트랙의 파일을 제자리에서 바꾸는 도구와 LZ 압축기
- 드림캐스트 실행 파일의 주소에 맞춘 문자열 삽입, 메모리 카드·모드 설명 등 메뉴 글 번역
- 게임이 영문 그림 글자를 조각내 이어 그리는 자리(`AUTO`, `CONTROLER`) 맞춤
- 일시정지 메뉴는 영문 글꼴을 고치지 않고 게임 글꼴(전각)로 출력
- 공격 데이터 5줄의 줄 간격을 넓힘 (16 → 20)

## 빌드

필요한 것

- Python 3.10 이상, `numpy`, `Pillow`
- 원본 GDI: `track01.bin`, `track02.raw`, `track03.bin`, `.gdi`
  `track03.bin` MD5 `ff8e199324fc11d4f638e5c99315cdbb`
- 글꼴 원본 `S20RM04.BIN`: **저장소에 없습니다.** 기존에 돌던 드림캐스트 한글판(CDI)의 게임 글꼴 파일에서
  한글 2,350자 칸을 옮겨 옵니다. 이 파일이 없으면 지금 도구로는 빌드할 수 없습니다.
- 그림 글자 글꼴: Noto Sans KR 가변 글꼴. 기본 경로는 `C:/Windows/Fonts/NotoSansKR-VF.ttf`,
  다른 곳이면 환경 변수 `CVS2DC_FONT`

저장소 최상위에서

```
python dreamcast/build.py --gdi <원본 폴더> --font-donor <S20RM04.BIN> --out <새 폴더>
```

원본 폴더는 읽기만 하고, `--out` 에 한글판 GDI 한 벌을 만듭니다.

## 패처 exe

`patcher/` 는 xdelta 패치를 더블클릭으로 적용하는 창 프로그램입니다. 원본 `.gdi` 를 고르면 새 폴더에 한글판을 만듭니다.

```
python dreamcast/patcher/build_exe.py <track03.xdelta> --xdelta3 <xdelta3.exe> --out <Patcher.exe>
```

xdelta3 3.1.0 (© Joshua MacDonald, Apache License 2.0, https://github.com/jmacd/xdelta)을 exe 안에 넣습니다.

## 범위

한글: 승리·데모·엔딩 대사, 커맨드 리스트, 오프라인 메뉴와 안내, 옵션 화면, 그루브 설명과 기술 이름,
일시정지·트레이닝 메뉴, 건강 주의 문구.

원본 그대로: 그루브 이름, ROUND 등 연출 그림, 모드 이름, `ON`/`OFF` 같은 짧은 영문 값,
통신 대전 화면과 이름 입력 글자판.

에뮬레이터(Flycast)에서 확인했고 실기는 확인하지 않았습니다. 데모·엔딩 대사와 녹화 안내, 리플레이 결과,
파일 선택 문구는 화면으로 보지 못했습니다.

## 권리

상위 폴더의 [RIGHTS.md](../RIGHTS.md) 를 따릅니다. 게임 데이터, 일본어 원문, 글꼴 파일은 넣지 않았습니다.
