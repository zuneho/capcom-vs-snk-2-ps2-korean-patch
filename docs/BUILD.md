# 재빌드

## 준비물

- Python 3.11 이상과 `pip install pillow numpy numba opencv-python`
- 원본 일본판 ISO. 이름을 `Capcom vs. SNK 2 - Millionaire Fighting 2001 (Japan).iso`으로 하고 저장소 최상위에 둡니다. MD5가 README 표와 같아야 합니다.
- 글꼴(`docs/FONT_CREDITS.md`): 저장소 최상위에 둡니다.
- (배포 파일을 만들 때) xdelta3

## 순서

저장소 최상위에서 실행합니다.

```powershell
python -X utf8 tools/ex.py      # 원본에서 실행 파일과 자료 묶음을 꺼냄 → work/orig
python -X utf8 tools/build.py   # 한글판 ISO 생성
```

- 처음에는 그림을 모두 다시 그리므로 10분 넘게 걸릴 수 있습니다. 그린 그림은 `work/cache`에 남아 다음부터는 빨라집니다.
- 정상이라면 마지막에 `빌드 완료: AFS02 여유 538624`가 나옵니다. 이 저장소의 파일만으로 만든 결과가 배포판과 바이트 단위로 같은 것을 확인했습니다.
- 문장이 자리보다 길거나 통신 약관의 문단이 원본 줄 수를 넘으면 빌드가 멈추고 위치를 알려 줍니다.

## 번역 고치기

| 파일 | 내용 |
| --- | --- |
| `translation/win/*.tsv` | 승리 대사(캐릭터 번호별) |
| `translation/dm.tsv` | 데모·엔딩 대사 |
| `translation/elf.tsv`, `ascii.tsv` | 실행 파일 안의 문구, 1바이트 메뉴 |
| `translation/cmd.tsv` | 커맨드 리스트 |
| `translation/images.txt` | 그림 글자 |
| `translation/terms.txt` | 통신 게임 이용 규약 |

## 배포 파일 만들기

```powershell
xdelta3 -e -f -0 -S none -s 'Capcom vs. SNK 2 - Millionaire Fighting 2001 (Japan).iso' 'Capcom vs. SNK 2 - Millionaire Fighting 2001 (Japan) (Korean).iso' CapcomVsSNK2_PS2_KO_v1.2.xdelta
```

## 와이드 패치 만들기

한글판 ISO를 만든 뒤 실행합니다. CRC가 바뀌면 파일 이름도 바뀌므로 새 판을 낼 때마다 다시 만들어 함께 배포합니다.

```powershell
python -X utf8 tools/widescreen.py   # widescreen/SLPM-65047_<CRC>.pnach
```

## 확인용 도구

`emu.py`는 PCSX2를 화면 밖에서 실행해 조작·촬영하는 데, `gal.py`와 `view.py`는 게임 그림을 살펴보는 데 쓴 도구입니다. 빌드에 `emu.py`와 `gal.py`는 필요하지 않습니다.
