# 아무나 내 문서를 삭제하지 못하게 하기 (Codyssey 4-1, Linux 권한)

여러 사람이 같이 쓰는 서버에서 계정과 그룹, 파일·디렉토리 권한으로 "누가 무엇을 할 수 있는지"를 정하고, 실제로 그렇게 막히는지 실험해 기록했다.

| 산출물 | 내용 |
|---|---|
| [docs/checklist.md](docs/checklist.md) | 계정과 권한 점검 체크리스트 (항목 · 확인 명령어 · 결과), 읽기 전용 파일 삭제 실험, rwx 대응표 |
| [docs/failure-recovery.md](docs/failure-recovery.md) | 읽기 · 실행 · 디렉토리 진입 거부 재현과 복구, 같은 `Permission denied` 를 구분한 절차 |
| [docs/bonus.md](docs/bonus.md) | 보너스: 계정 3개 × 디렉토리 2개의 목록 읽기 · 파일 만들기 · 진입 결과표 |
| [scripts/lab.sh](scripts/lab.sh) | 실습 전체를 실제로 실행하고 출력 원문을 남긴 스크립트 |
| [scripts/lab_group.sh](scripts/lab_group.sh) | 보충 실험: 디렉토리 권한은 그대로 두고 그룹 소속만 바꿔 접근을 열고 닫기 |
| [scripts/gen_docs.py](scripts/gen_docs.py) | `logs/` 의 원문만 골라 docs 세 문서를 만든 스크립트 (기록에 없는 명령을 찾으면 멈춤) |
| [logs/](logs/) | 위 스크립트가 남긴 단계별 원문 기록 (`lab_full.log` 가 전체) |

## 한눈에 보기

| 확인한 것 | 결과 |
|---|---|
| 444 파일 삭제, 디렉토리 755 | 지워짐 (`rm -f` 종료 코드 0) |
| 같은 444 파일 삭제, 디렉토리 555 | `rm: cannot remove 'readonly.txt': Permission denied`, 파일 남음 |
| `/srv/practice/shared` (`drwxrws---`, devuser:devteam) | devuser 읽기·쓰기 됨, guestuser 와 ignim 은 기타 자리 `---` 라 거부 |
| 실행 권한 없는 `run.sh` | 직접 실행 126 + `Permission denied`, sudo 경유 1 + `command not found` |
| sudo 로 띄운 `sleep` 을 일반 계정이 `kill` | `Operation not permitted` |
| guestuser 를 devteam 에 넣었다 빼기 (디렉토리 2770 그대로) | 넣으면 `memo.txt` 읽힘, 빼면 다시 `Permission denied` → 사람이 늘어도 바뀌는 건 그룹 목록뿐 |

## 환경

| 항목 | 값 |
|---|---|
| 리눅스 | Ubuntu 22.04.5 LTS, WSL 2 (Windows 11 노트북 안의 가상 머신 1대) |
| 시작 계정 | `ignim` (sudo 그룹의 일반 계정, 암호는 직접 설정) |
| 실습에서 만든 계정 | `devuser` (devteam 소속), `guestuser` (소속 없음). 둘 다 로그인 암호 없이 잠가 두고(`passwd -S` 결과 `L`) `sudo -u` 로만 전환 |
| 실습 경로 | `/srv/practice` (소유자 ignim), `/srv/practice/shared` (devuser:devteam, 2770) |

환경을 WSL 로 고른 이유: 노트북에 Docker 가 없었고, WSL 의 Ubuntu 22.04 는 미션이 요구하는 "Ubuntu 22.04 가상 머신 1대"를 가장 가볍게 만들 수 있으며 이후 미션에서도 그대로 이어 쓸 수 있다. 첫 계정을 root 가 아닌 sudo 가능한 일반 계정으로 만들어, 거부 상황과 sudo 로 띄운 프로세스의 차이를 그대로 볼 수 있게 했다.

## 최소 권한으로 얻은 것과 감수한 것

| 설정 | 보안 효과 | 불편 (실습에서 실제로 겪은 것) |
|---|---|---|
| 실습 계정을 root 가 아닌 일반 계정으로 | 실수해도 `/srv` 같은 시스템 경로는 못 건드림 | `/srv/practice` 를 만들 때 `mkdir: ... Permission denied` → sudo 로 다시 만들어야 했음 |
| shared 의 기타 자리 `---` | 팀 밖 계정은 목록·읽기·쓰기 모두 거부 | 실습 디렉토리 주인인 ignim 도 shared 에 못 들어감 (보너스 표) |
| devuser·guestuser 로그인 암호 없음 | 쓰지 않는 로그인 수단이 없음 | 전환할 때마다 `sudo -u` 를 거쳐야 함 |
| root 프로세스는 일반 계정이 못 건드림 | 다른 사람이 서비스를 마음대로 죽이지 못함 | 내가 sudo 로 띄운 sleep 도 `sudo kill` 로만 정리 가능 |

devuser·guestuser 에 암호를 주지 않은 이유: 실습에서는 관리자(ignim)가 `sudo -u` 로 전환해 확인만 하면 되므로, 로그인할 수 있는 암호를 만들 필요가 없다. 쓰지 않는 로그인 수단을 열어 두지 않는 것도 최소 권한이다.

## 다시 실행하는 방법

```bash
# sudo 가능한 일반 계정으로, /srv/practice 가 없는 새 환경에서
bash scripts/lab.sh ~/lab-out     # sudo 암호를 처음 한 번 묻는다
```

기록 방법: 내 계정 명령은 `script` 로 터미널을 붙여 대화형 bash 로 실행해 사람이 친 것과 같은 오류 문구를 받았고, `sudo` 가 들어간 명령은 처음 입력한 sudo 인증이 유지되도록 같은 터미널에서 바로 실행했다. devuser·guestuser 의 명령은 `sudo -u <계정>` 으로 그 계정의 셸을 띄워 하나씩 실행했으며, 기록의 프롬프트(`devuser@...$`)는 그 셸의 실제 계정이다. 기록은 모두 표준 출력 원문이고 고친 곳이 없다.

## 보안

비밀번호, API 키, 키 파일은 저장소에 넣지 않았다. 암호는 실행 중 터미널에 직접 입력했고 기록에는 남지 않는다.
