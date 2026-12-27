# 계정과 권한 점검 체크리스트

- 환경: Ubuntu 22.04.5 LTS (WSL 2, 커널 `6.18.58.1-microsoft-standard-WSL2`), 호스트 이름 `DESKTOP-0CC0OQH`
- 실행 계정: `ignim` (sudo 그룹의 일반 계정). 관리자 권한이 필요한 명령에만 `sudo` 를 붙였다.
- 표의 결과는 모두 [`scripts/lab.sh`](../scripts/lab.sh) 가 실제로 실행해 남긴 표준 출력 원문이다. 전체 기록은 [`logs/`](../logs/) 에 있다.

요구사항의 "화면"은 스크린샷 대신 표준 출력 원문을 코드 블록으로 붙이라는 제출 규칙에 따라 텍스트로 남겼다. 공유 디렉토리 접근 성공(devuser)과 거부(guestuser) 화면은 [5. 원문 기록 > 공유 디렉토리](#공유-디렉토리)에 있다.

## 0. 계정·그룹 생성과 소속 확인

| 계정·그룹 | 만든 명령 | 소속 확인 (`id` / `getent group`) |
|---|---|---|
| devteam (그룹) | `sudo groupadd devteam` | `devteam:x:1001:devuser` |
| devuser (그룹 안) | `sudo useradd -m -s /bin/bash devuser`<br>`sudo usermod -aG devteam devuser` | `uid=1001(devuser) gid=1002(devuser) groups=1002(devuser),1001(devteam)` |
| guestuser (그룹 밖) | `sudo useradd -m -s /bin/bash guestuser` | `uid=1002(guestuser) gid=1003(guestuser) groups=1003(guestuser)` |
| ignim (실습 계정) | 처음부터 있던 sudo 가능 일반 계정 | `uid=1000(ignim) gid=1000(ignim) groups=1000(ignim),27(sudo)` |

`gid=` 는 계정을 만들 때 자동으로 생긴 같은 이름의 기본 그룹이고, 팀 그룹 devteam 은 `groups=` 에 추가 그룹으로 붙는다.

## 1. 점검표

| 항목 | 확인 명령어 | 결과 |
|---|---|---|
| 실습 디렉토리 소유자 | `mkdir /srv/practice`<br>`sudo mkdir /srv/practice`<br>`sudo chown ignim:ignim /srv/practice`<br>`ls -ld /srv/practice` | 일반 계정으로는 `mkdir: cannot create directory ‘/srv/practice’: Permission denied` → sudo 로 만든 뒤 소유자를 바꿈<br>`drwxr-xr-x 2 ignim ignim 4096 Dec 27 22:05 /srv/practice` |
| 그룹 안 사용자 devuser | `id devuser` | `uid=1001(devuser) gid=1002(devuser) groups=1002(devuser),1001(devteam)` |
| 그룹 밖 사용자 guestuser | `id guestuser` | `uid=1002(guestuser) gid=1003(guestuser) groups=1003(guestuser)` |
| 그룹 devteam 구성원 | `getent group devteam` | `devteam:x:1001:devuser` |
| 계정 전환 후 실행 주체 | `sudo -u devuser` 셸에서 `whoami`<br>`sudo su - guestuser -c whoami` | `devuser` / `guestuser` |
| 새 계정의 암호 상태 | `sudo passwd -S devuser guestuser` | `devuser L 12/27/2026 0 99999 7 -1`<br>`guestuser L 12/27/2026 0 99999 7 -1`<br>(L = 잠김. 로그인 암호 없이 sudo 로만 전환) |
| 읽기 전용 파일 444 | `chmod 444 readonly.txt`<br>`ls -l readonly.txt` | `-r--r--r-- 1 ignim ignim 15 Dec 27 22:05 readonly.txt` |
| 삭제 시도 1 (디렉토리 755) | `rm -f readonly.txt; echo $?`<br>`ls -l readonly.txt` | `0` → `ls: cannot access 'readonly.txt': No such file or directory` (삭제됨) |
| 삭제 시도 2 (디렉토리 555) | `chmod 555 /srv/practice`<br>`rm -f readonly.txt; echo $?`<br>`ls -l readonly.txt` | `rm: cannot remove 'readonly.txt': Permission denied`<br>`1` → `-r--r--r-- 1 ignim ignim 15 Dec 27 22:05 readonly.txt` (남아 있음) |
| 디렉토리 쓰기 권한 복구 | `chmod 755 /srv/practice`<br>`ls -ld /srv/practice` | `drwxr-xr-x 2 ignim ignim 4096 Dec 27 22:05 /srv/practice` |
| 공유 디렉토리 권한 | `ls -ld /srv/practice/shared` | `drwxrws--- 2 devuser devteam 4096 Dec 27 22:05 /srv/practice/shared` |
| devuser 읽기·쓰기 (devuser 셸) | `echo 'team memo' > /srv/practice/shared/memo.txt`<br>`cat /srv/practice/shared/memo.txt` | 쓰기 성공, 읽기 `team memo` |
| guestuser 접근 (guestuser 셸) | `ls /srv/practice/shared`<br>`touch /srv/practice/shared/memo2.txt` | `ls: cannot open directory '/srv/practice/shared': Permission denied`<br>`touch: cannot touch '/srv/practice/shared/memo2.txt': Permission denied` |
| 거부를 만든 자리 | `stat -c '%A %a owner=%U group=%G %n' /srv/practice/shared` | `drwxrws--- 2770 owner=devuser group=devteam /srv/practice/shared`<br>guestuser 는 소유자도 그룹도 아니라 **기타 자리(0 = ---)** 로 검사받아 거부 |
| 그룹 소속만 바꿔 접근 열고 닫기 | `sudo usermod -aG devteam guestuser`<br>`sudo gpasswd -d guestuser devteam`<br>(각각 뒤에 guestuser 로 `ls /srv/practice/shared`) | 추가 후 `bonus_devuser.txt  memo.txt`, 제거 후 `ls: cannot open directory '/srv/practice/shared': Permission denied`. 디렉토리 권한은 내내 `drwxrws--- 2770 owner=devuser group=devteam /srv/practice/shared` |
| 프로세스 실행 계정 | `sleep 300 > /dev/null 2>&1 &`<br>`sudo sleep 300 > /dev/null 2>&1 &`<br>`ps -eo user:20,pid,ppid,comm \| grep -E 'sleep\|sudo'` | `ignim                   2404     458 sleep`<br>`root                    2418     458 sudo`<br>`root                    2420    2418 sudo`<br>`root                    2421    2420 sleep` |
| sudo 로 띄운 프로세스 kill | `kill 2421` | `bash: kill: (2421) - Operation not permitted` |

## 2. 읽기 전용 파일 삭제 실험

| 시도 | 결과 |
|---|---|
| 실습 디렉토리(`drwxr-xr-x`)에 읽기 전용 파일(444)을 만들고 삭제해 본다 | `rm -f` 가 메시지 없이 종료 코드 `0` 로 끝났고, 다시 보니 `ls: cannot access 'readonly.txt': No such file or directory` → **삭제됨** |
| 같은 이름의 읽기 전용 파일을 다시 만들고, 디렉토리의 쓰기 권한을 제거(`dr-xr-xr-x`, 555)한 뒤 삭제해 본다 | `rm: cannot remove 'readonly.txt': Permission denied`<br>`1` → 파일이 `-r--r--r-- 1 ignim ignim 15 Dec 27 22:05 readonly.txt` 그대로 **남아 있음** |

**한 줄 요약: 파일의 444 는 내용을 지키고, 파일이 지워지는지는 디렉토리의 w 가 정한다.**

**두 시도의 결과가 달랐던 이유.** 파일을 지운다는 것은 파일 내용을 고치는 일이 아니라, 그 파일이 들어 있는 디렉토리의 목록에서 이름 한 줄을 빼는 일이다. 그래서 삭제할 수 있는지는 파일 자신의 권한(444)이 아니라 **상위 디렉토리의 w(그리고 들어갈 수 있는 x) 권한**이 정한다. 첫 번째 시도에서는 `/srv/practice` 가 `rwx`(755)라서 444 파일도 지워졌고, 두 번째 시도에서는 같은 444 파일인데도 디렉토리를 `r-x`(555)로 바꾸자 목록을 고칠 수 없어 `Permission denied` 가 나왔다. 파일의 444 는 내용을 고치는 것(`echo 'more' >> readonly.txt` → `bash: readonly.txt: Permission denied`)만 막는다. 두 시도 모두 일반 계정 `ignim` 로 했다. root 로 했다면 디렉토리 권한 검사를 건너뛰어 두 번 다 지워졌을 것이다.

## 3. rwx 권한 대응표

| 대상 | r로 할 수 있던 것 | w로 할 수 있던 것 | x로 할 수 있던 것 | 숫자 표기 |
|---|---|---|---|---|
| 파일 | 내용 읽기: `cat readonly.txt` → `read only memo` | 내용 고치기. 444 라 꺼져 있어서 `echo 'more' >> readonly.txt` → `bash: readonly.txt: Permission denied` | 프로그램으로 실행: `run.sh` 에 x 가 있을 때 `./run.sh` → `ignim`<br>`0`, 뺐을 때 `bash: ./run.sh: Permission denied` | 444 (`-r--r--r--`) |
| 디렉토리 | 안의 이름 목록 보기: 555 에서도 `ls /srv/practice` → `readonly.txt` | 안에 파일 만들기·지우기·이름 바꾸기. 555 라 꺼져 있어서 `touch` → `touch: cannot touch '/srv/practice/new.txt': Permission denied`, `rm` → `rm: cannot remove 'readonly.txt': Permission denied` | 안으로 들어가기와 안의 파일에 닿기: `cd /srv/practice && pwd` → `/srv/practice` | 555 (`dr-xr-xr-x`) |

## 4. 그룹으로 권한을 관리하는 이유 (확장성과 운영)

공유 디렉토리 권한을 사람 단위가 아니라 그룹 단위로 준 효과를 직접 확인했다. guestuser 를 devteam 에 잠깐 넣었다가 빼는 동안 `/srv/practice/shared` 의 권한(2770, devuser:devteam)은 한 번도 바꾸지 않았다.

```console
ignim@DESKTOP-0CC0OQH:/srv/practice$ id guestuser
uid=1002(guestuser) gid=1003(guestuser) groups=1003(guestuser)
ignim@DESKTOP-0CC0OQH:/srv/practice$ stat -c '%A %a owner=%U group=%G %n' /srv/practice/shared
drwxrws--- 2770 owner=devuser group=devteam /srv/practice/shared
guestuser@DESKTOP-0CC0OQH:/srv/practice$ ls /srv/practice/shared
ls: cannot open directory '/srv/practice/shared': Permission denied
ignim@DESKTOP-0CC0OQH:/srv/practice$ sudo usermod -aG devteam guestuser
ignim@DESKTOP-0CC0OQH:/srv/practice$ id guestuser
uid=1002(guestuser) gid=1003(guestuser) groups=1003(guestuser),1001(devteam)
ignim@DESKTOP-0CC0OQH:/srv/practice$ getent group devteam
devteam:x:1001:devuser,guestuser
guestuser@DESKTOP-0CC0OQH:/srv/practice$ ls /srv/practice/shared
bonus_devuser.txt  memo.txt
guestuser@DESKTOP-0CC0OQH:/srv/practice$ cat /srv/practice/shared/memo.txt
team memo
ignim@DESKTOP-0CC0OQH:/srv/practice$ stat -c '%A %a owner=%U group=%G %n' /srv/practice/shared
drwxrws--- 2770 owner=devuser group=devteam /srv/practice/shared
ignim@DESKTOP-0CC0OQH:/srv/practice$ sudo gpasswd -d guestuser devteam
Removing user guestuser from group devteam
ignim@DESKTOP-0CC0OQH:/srv/practice$ id guestuser
uid=1002(guestuser) gid=1003(guestuser) groups=1003(guestuser)
guestuser@DESKTOP-0CC0OQH:/srv/practice$ ls /srv/practice/shared
ls: cannot open directory '/srv/practice/shared': Permission denied
ignim@DESKTOP-0CC0OQH:/srv/practice$ stat -c '%A %a owner=%U group=%G %n' /srv/practice/shared
drwxrws--- 2770 owner=devuser group=devteam /srv/practice/shared
```

접근을 바꾼 것은 `usermod -aG` / `gpasswd -d` 한 줄씩뿐이고, 파일과 디렉토리는 손대지 않았다. 사람별로 권한을 주는 방식과 비교하면 이렇다.

| 상황 | 사람별로 권한을 줄 때 | 그룹(devteam)으로 줄 때 |
|---|---|---|
| 팀원 1명 합류 | 공유 파일·디렉토리마다 그 사람 권한을 추가해야 한다. 기본 rwx 는 소유자 1명·그룹 1개·기타뿐이라 사람을 더 넣을 자리도 없다 (결국 기타에 열어 주게 됨) | `sudo usermod -aG devteam <계정>` 한 줄. 위 실험에서 바로 읽기가 열렸다 |
| 팀원 1명 이탈 | 그 사람이 손댄 모든 경로를 찾아 권한을 거둬야 하고, 하나라도 빠뜨리면 접근이 남는다 | `sudo gpasswd -d <계정> devteam` 한 줄. 위 실험에서 바로 다시 거부되었다 |
| 공유 파일이 늘어남 | 파일 수 × 사람 수 만큼 설정이 늘어난다 | setgid(2770 의 `s`) 덕분에 새 파일도 자동으로 devteam 그룹이 되어 추가 설정이 없다 |
| 지금 누가 접근하는지 확인 | 경로마다 권한을 하나씩 열어 봐야 한다 | `getent group devteam` 한 줄이 곧 접근 가능한 사람 목록이다 |
| 실수했을 때 영향 | 귀찮아서 `chmod 777`/기타 자리를 열면 팀 밖 모두에게 열린다 | 기타 자리는 `---` 로 닫아 둔 채 구성원만 바꾸므로 팀 밖으로 새지 않는다 |

사용자가 3명에서 30명이 되어도 그룹 방식에서 디렉토리 권한은 그대로이고, 바뀌는 것은 그룹 구성원 목록뿐이다. 그래서 운영할 때 "누구에게 무엇을 허용하나"를 파일이 아니라 계정·그룹 관리에서 한 곳으로 정할 수 있다.

## 5. 원문 기록

### 계정과 그룹
```console
########## 1. 실습 디렉토리, 사용자 2개와 그룹 1개 ##########
ignim@DESKTOP-0CC0OQH:~$ ls -ld /srv
drwxr-xr-x 2 root root 4096 Mar  9  2026 /srv
ignim@DESKTOP-0CC0OQH:~$ mkdir /srv/practice
mkdir: cannot create directory ‘/srv/practice’: Permission denied
ignim@DESKTOP-0CC0OQH:~$ sudo mkdir /srv/practice
ignim@DESKTOP-0CC0OQH:~$ sudo chown ignim:ignim /srv/practice
ignim@DESKTOP-0CC0OQH:~$ ls -ld /srv/practice
drwxr-xr-x 2 ignim ignim 4096 Dec 27 22:05 /srv/practice
ignim@DESKTOP-0CC0OQH:~$ sudo groupadd devteam
ignim@DESKTOP-0CC0OQH:~$ sudo useradd -m -s /bin/bash devuser
ignim@DESKTOP-0CC0OQH:~$ sudo useradd -m -s /bin/bash guestuser
ignim@DESKTOP-0CC0OQH:~$ sudo usermod -aG devteam devuser
ignim@DESKTOP-0CC0OQH:~$ id ignim
uid=1000(ignim) gid=1000(ignim) groups=1000(ignim),27(sudo)
ignim@DESKTOP-0CC0OQH:~$ id devuser
uid=1001(devuser) gid=1002(devuser) groups=1002(devuser),1001(devteam)
ignim@DESKTOP-0CC0OQH:~$ id guestuser
uid=1002(guestuser) gid=1003(guestuser) groups=1003(guestuser)
ignim@DESKTOP-0CC0OQH:~$ getent group devteam
devteam:x:1001:devuser
ignim@DESKTOP-0CC0OQH:~$ sudo passwd -S devuser guestuser 2>/dev/null || { sudo passwd -S devuser; sudo passwd -S guestuser; }
devuser L 12/27/2026 0 99999 7 -1
guestuser L 12/27/2026 0 99999 7 -1
# --- devuser 로 전환 (sudo -u devuser 로 그 계정의 셸을 띄움) ---
devuser@DESKTOP-0CC0OQH:/tmp$ whoami
devuser
devuser@DESKTOP-0CC0OQH:/tmp$ id
uid=1001(devuser) gid=1002(devuser) groups=1002(devuser),1001(devteam)
# --- guestuser 로 전환 ---
guestuser@DESKTOP-0CC0OQH:/tmp$ whoami
guestuser
guestuser@DESKTOP-0CC0OQH:/tmp$ id
uid=1002(guestuser) gid=1003(guestuser) groups=1003(guestuser)
# --- su 로 전환해도 같은지 확인 (root 가 su 를 실행하므로 대상 계정 암호 불필요) ---
ignim@DESKTOP-0CC0OQH:/tmp$ sudo su - devuser -c whoami
devuser
ignim@DESKTOP-0CC0OQH:/tmp$ sudo su - guestuser -c whoami
guestuser
# --- 다시 내 계정 ---
ignim@DESKTOP-0CC0OQH:~$ whoami
ignim
```

### 삭제 실험
```console
########## 2. 읽기 전용 파일(444) 삭제 실험 ##########
# [시도 1] 디렉토리 쓰기 권한이 있는 상태에서 444 파일 삭제
ignim@DESKTOP-0CC0OQH:/srv/practice$ echo 'read only memo' > readonly.txt
ignim@DESKTOP-0CC0OQH:/srv/practice$ chmod 444 readonly.txt
ignim@DESKTOP-0CC0OQH:/srv/practice$ ls -l readonly.txt
-r--r--r-- 1 ignim ignim 15 Dec 27 22:05 readonly.txt
ignim@DESKTOP-0CC0OQH:/srv/practice$ ls -ld /srv/practice
drwxr-xr-x 2 ignim ignim 4096 Dec 27 22:05 /srv/practice
ignim@DESKTOP-0CC0OQH:/srv/practice$ cat readonly.txt
read only memo
ignim@DESKTOP-0CC0OQH:/srv/practice$ echo 'more' >> readonly.txt
bash: readonly.txt: Permission denied
ignim@DESKTOP-0CC0OQH:/srv/practice$ rm -f readonly.txt; echo $?
0
ignim@DESKTOP-0CC0OQH:/srv/practice$ ls -l readonly.txt
ls: cannot access 'readonly.txt': No such file or directory
# [시도 2] 같은 이름·같은 권한으로 다시 만들고, 상위 디렉토리 쓰기 권한을 뺀 뒤 삭제
ignim@DESKTOP-0CC0OQH:/srv/practice$ echo 'read only memo' > readonly.txt
ignim@DESKTOP-0CC0OQH:/srv/practice$ chmod 444 readonly.txt
ignim@DESKTOP-0CC0OQH:/srv/practice$ ls -l readonly.txt
-r--r--r-- 1 ignim ignim 15 Dec 27 22:05 readonly.txt
ignim@DESKTOP-0CC0OQH:/srv/practice$ chmod 555 /srv/practice
ignim@DESKTOP-0CC0OQH:/srv/practice$ ls -ld /srv/practice
dr-xr-xr-x 2 ignim ignim 4096 Dec 27 22:05 /srv/practice
ignim@DESKTOP-0CC0OQH:/srv/practice$ rm -f readonly.txt; echo $?
rm: cannot remove 'readonly.txt': Permission denied
1
ignim@DESKTOP-0CC0OQH:/srv/practice$ ls -l readonly.txt
-r--r--r-- 1 ignim ignim 15 Dec 27 22:05 readonly.txt
# 디렉토리 555 에서 r, w, x 가 각각 무엇을 허용하는지
ignim@DESKTOP-0CC0OQH:/srv/practice$ ls /srv/practice
readonly.txt
ignim@DESKTOP-0CC0OQH:/srv/practice$ touch /srv/practice/new.txt
touch: cannot touch '/srv/practice/new.txt': Permission denied
ignim@DESKTOP-0CC0OQH:/srv/practice$ cd /srv/practice && pwd
/srv/practice
# 상위 디렉토리 쓰기 권한 되돌리기
ignim@DESKTOP-0CC0OQH:/srv/practice$ chmod 755 /srv/practice
ignim@DESKTOP-0CC0OQH:/srv/practice$ ls -ld /srv/practice
drwxr-xr-x 2 ignim ignim 4096 Dec 27 22:05 /srv/practice
ignim@DESKTOP-0CC0OQH:/srv/practice$ rm -f readonly.txt; echo $?
0
ignim@DESKTOP-0CC0OQH:/srv/practice$ ls /srv/practice
```

### 공유 디렉토리
```console
########## 3. 공유 디렉토리 /srv/practice/shared (devteam 만 읽기·쓰기) ##########
ignim@DESKTOP-0CC0OQH:/srv/practice$ sudo mkdir /srv/practice/shared
ignim@DESKTOP-0CC0OQH:/srv/practice$ sudo chown devuser:devteam /srv/practice/shared
ignim@DESKTOP-0CC0OQH:/srv/practice$ sudo chmod 2770 /srv/practice/shared
ignim@DESKTOP-0CC0OQH:/srv/practice$ ls -ld /srv/practice/shared
drwxrws--- 2 devuser devteam 4096 Dec 27 22:05 /srv/practice/shared
# --- devuser 로 전환 (devteam 소속) ---
devuser@DESKTOP-0CC0OQH:/srv/practice$ whoami
devuser
devuser@DESKTOP-0CC0OQH:/srv/practice$ cd /srv/practice/shared && pwd
/srv/practice/shared
devuser@DESKTOP-0CC0OQH:/srv/practice$ echo 'team memo' > /srv/practice/shared/memo.txt
devuser@DESKTOP-0CC0OQH:/srv/practice$ cat /srv/practice/shared/memo.txt
team memo
devuser@DESKTOP-0CC0OQH:/srv/practice$ ls -l /srv/practice/shared
total 4
-rw-rw-r-- 1 devuser devteam 10 Dec 27 22:05 memo.txt
# --- guestuser 로 전환 (devteam 비소속) ---
guestuser@DESKTOP-0CC0OQH:/srv/practice$ whoami
guestuser
guestuser@DESKTOP-0CC0OQH:/srv/practice$ id
uid=1002(guestuser) gid=1003(guestuser) groups=1003(guestuser)
guestuser@DESKTOP-0CC0OQH:/srv/practice$ ls /srv/practice/shared
ls: cannot open directory '/srv/practice/shared': Permission denied
guestuser@DESKTOP-0CC0OQH:/srv/practice$ cat /srv/practice/shared/memo.txt
cat: /srv/practice/shared/memo.txt: Permission denied
guestuser@DESKTOP-0CC0OQH:/srv/practice$ touch /srv/practice/shared/memo2.txt
touch: cannot touch '/srv/practice/shared/memo2.txt': Permission denied
guestuser@DESKTOP-0CC0OQH:/srv/practice$ cd /srv/practice/shared
bash: cd: /srv/practice/shared: Permission denied
# --- 거부 뒤 파일이 정말 안 생겼는지 devuser 로 확인 ---
devuser@DESKTOP-0CC0OQH:/srv/practice$ ls -l /srv/practice/shared
total 4
-rw-rw-r-- 1 devuser devteam 10 Dec 27 22:05 memo.txt
# --- 어느 자리가 거부를 만드는지: 소유자/그룹/기타 ---
ignim@DESKTOP-0CC0OQH:/srv/practice$ stat -c '%A %a owner=%U group=%G %n' /srv/practice/shared
drwxrws--- 2770 owner=devuser group=devteam /srv/practice/shared
```

### 프로세스 실행 계정
```console
########## 5. 프로세스 실행 계정과 sudo 범위 ##########
ignim@DESKTOP-0CC0OQH:/srv/practice$ sleep 300 > /dev/null 2>&1 &
ignim@DESKTOP-0CC0OQH:/srv/practice$ sudo sleep 300 > /dev/null 2>&1 &
ignim@DESKTOP-0CC0OQH:/srv/practice$ ps -eo user:20,pid,ppid,comm | grep -E 'sleep|sudo'
ignim                   2404     458 sleep
root                    2418     458 sudo
root                    2420    2418 sudo
root                    2421    2420 sleep
ignim@DESKTOP-0CC0OQH:/srv/practice$ kill 2421
bash: kill: (2421) - Operation not permitted
ignim@DESKTOP-0CC0OQH:/srv/practice$ ps -o user,pid,comm -p 2421
USER         PID COMMAND
root        2421 sleep
# 정리
ignim@DESKTOP-0CC0OQH:/srv/practice$ kill 2404; echo $?
0
ignim@DESKTOP-0CC0OQH:/srv/practice$ sudo kill 2421; echo $?
0
ignim@DESKTOP-0CC0OQH:/srv/practice$ ps -eo user:20,pid,stat,comm | grep sleep; echo $?
1
```

**ps 결과의 의미.** `USER` 열이 그 프로세스가 무엇을 읽고 쓰고 죽일 수 있는지를 정한다.

**차이.** 같은 `sleep 300` 이라도 내 셸에서 띄운 것은 `ignim`, `sudo` 로 띄운 것은 `root` 로 돈다. sudo 도 root 프로세스로 남아 그 sleep 의 부모가 된다(Ubuntu 22.04 기본 설정 `use_pty` 때문에 가상 터미널을 관리하는 sudo 가 하나 더 보인다). 프로세스는 실행한 계정의 권한을 그대로 갖기 때문에, root 로 도는 프로세스는 일반 계정이 신호를 보낼 수 없어 `kill` 이 `Operation not permitted` 로 거부되었고 `sudo kill` 로만 끝낼 수 있었다. 그래서 서비스가 파일을 못 읽거나 못 쓸 때는 먼저 `ps` 로 그 프로세스의 계정을 보고, 그 계정 기준으로 권한을 따져야 한다. 반대로 서비스를 필요 이상으로 root 로 띄우면, 그 서비스에 버그나 취약점이 하나만 있어도 공격자가 root 권한으로 `/etc/shadow` 를 읽거나 다른 팀원의 실험 결과를 지울 수 있다. 그래서 웹 서버 같은 서비스는 전용 일반 계정으로 돌리고, root 는 포트 열기처럼 꼭 필요한 순간에만 쓴다.

| 구분 | 이번 실습에서 한 일 | 실행 계정 |
|---|---|---|
| 관리 작업 (sudo 사용) | `/srv/practice`·`shared` 만들기와 소유자 변경, `groupadd`·`useradd`·`usermod`·`gpasswd`, 다른 계정으로 전환(`sudo -u`), root 프로세스 정리(`sudo kill`) | root (sudo) |
| 일반 작업 (sudo 없음) | 실습 디렉토리 안의 파일 만들기·chmod, 삭제 실험, 거부 3종 재현과 복구, 내 프로세스 kill | ignim |

`sudo` 는 `/srv` 아래 디렉토리 만들기, 계정·그룹 만들기, 남의 소유 디렉토리 권한 바꾸기, root 프로세스 정리처럼 관리자만 할 수 있는 일에만 썼고, 실습 디렉토리 안의 파일 작업과 거부 재현은 모두 일반 계정으로 했다.
