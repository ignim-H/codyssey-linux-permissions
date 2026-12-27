# 보너스: 계정별 접근 범위

요구사항 1·3 에서 만든 계정(`ignim`, devuser, guestuser)과 디렉토리(`/srv/practice`, `/srv/practice/shared`)를 그대로 썼다. 계정마다 `ls <디렉토리>` (목록 읽기), `touch <디렉토리>/bonus_<계정>.txt` (파일 만들기), `cd <디렉토리> && pwd` (진입)를 실행했다. 칸은 성공하면 "됨", 아니면 거부 메시지 원문이다.

| 계정 | 디렉토리 | 목록 읽기 | 파일 만들기 | 진입 |
|---|---|---|---|---|
| 자기 계정 (ignim) | `/srv/practice` | 됨 | 됨 | 됨 |
| 자기 계정 (ignim) | `/srv/practice/shared` | `ls: cannot open directory '/srv/practice/shared': Permission denied` | `touch: cannot touch '/srv/practice/shared/bonus_ignim.txt': Permission denied` | `bash: cd: /srv/practice/shared: Permission denied` |
| devuser | `/srv/practice` | 됨 | `touch: cannot touch '/srv/practice/bonus_devuser.txt': Permission denied` | 됨 |
| devuser | `/srv/practice/shared` | 됨 | 됨 | 됨 |
| guestuser | `/srv/practice` | 됨 | `touch: cannot touch '/srv/practice/bonus_guestuser.txt': Permission denied` | 됨 |
| guestuser | `/srv/practice/shared` | `ls: cannot open directory '/srv/practice/shared': Permission denied` | `touch: cannot touch '/srv/practice/shared/bonus_guestuser.txt': Permission denied` | `bash: cd: /srv/practice/shared: Permission denied` |

두 디렉토리의 권한은 `/srv/practice` = `drwxr-xr-x` (소유자 ignim), `/srv/practice/shared` = `drwxrws---` (소유자 devuser, 그룹 devteam) 이다.

- `/srv/practice` 는 소유자인 `ignim` 만 w 가 있어 파일을 만들 수 있고, devuser·guestuser 는 기타 자리(`r-x`)라 목록과 진입만 된다.
- `/srv/practice/shared` 는 기타 자리가 `---` 라 그룹 밖 계정은 셋 다 막힌다. 실습 디렉토리의 주인인 `ignim` 도 shared 의 소유자나 devteam 구성원이 아니라서 guestuser 와 똑같이 거부되었다. 상위 디렉토리의 주인이라고 하위 디렉토리 권한이 따라오지는 않는다.
- devuser 는 그룹 자리(`rws`)로 검사받아 셋 다 된다. setgid(s) 덕분에 devuser 가 만든 파일의 그룹이 개인 그룹이 아니라 devteam 으로 붙는다(`bonus_devuser.txt` 그룹 열).

## 원문 기록

```console
########## 6. 보너스 - 계정별 접근 범위 ##########
# --- ignim : /srv/practice ---
ignim@DESKTOP-0CC0OQH:/srv/practice$ ls /srv/practice
locked	notes.txt  run.sh  shared
ignim@DESKTOP-0CC0OQH:/srv/practice$ touch /srv/practice/bonus_ignim.txt
ignim@DESKTOP-0CC0OQH:/srv/practice$ cd /srv/practice && pwd
/srv/practice
# --- ignim : /srv/practice/shared ---
ignim@DESKTOP-0CC0OQH:/srv/practice$ ls /srv/practice/shared
ls: cannot open directory '/srv/practice/shared': Permission denied
ignim@DESKTOP-0CC0OQH:/srv/practice$ touch /srv/practice/shared/bonus_ignim.txt
touch: cannot touch '/srv/practice/shared/bonus_ignim.txt': Permission denied
ignim@DESKTOP-0CC0OQH:/srv/practice$ cd /srv/practice/shared && pwd
bash: cd: /srv/practice/shared: Permission denied
# --- devuser : /srv/practice ---
devuser@DESKTOP-0CC0OQH:/srv/practice$ ls /srv/practice
bonus_ignim.txt  locked  notes.txt  run.sh  shared
devuser@DESKTOP-0CC0OQH:/srv/practice$ touch /srv/practice/bonus_devuser.txt
touch: cannot touch '/srv/practice/bonus_devuser.txt': Permission denied
devuser@DESKTOP-0CC0OQH:/srv/practice$ cd /srv/practice && pwd
/srv/practice
# --- devuser : /srv/practice/shared ---
devuser@DESKTOP-0CC0OQH:/srv/practice$ ls /srv/practice/shared
memo.txt
devuser@DESKTOP-0CC0OQH:/srv/practice$ touch /srv/practice/shared/bonus_devuser.txt
devuser@DESKTOP-0CC0OQH:/srv/practice$ cd /srv/practice/shared && pwd
/srv/practice/shared
# --- guestuser : /srv/practice ---
guestuser@DESKTOP-0CC0OQH:/srv/practice$ ls /srv/practice
bonus_ignim.txt  locked  notes.txt  run.sh  shared
guestuser@DESKTOP-0CC0OQH:/srv/practice$ touch /srv/practice/bonus_guestuser.txt
touch: cannot touch '/srv/practice/bonus_guestuser.txt': Permission denied
guestuser@DESKTOP-0CC0OQH:/srv/practice$ cd /srv/practice && pwd
/srv/practice
# --- guestuser : /srv/practice/shared ---
guestuser@DESKTOP-0CC0OQH:/srv/practice$ ls /srv/practice/shared
ls: cannot open directory '/srv/practice/shared': Permission denied
guestuser@DESKTOP-0CC0OQH:/srv/practice$ touch /srv/practice/shared/bonus_guestuser.txt
touch: cannot touch '/srv/practice/shared/bonus_guestuser.txt': Permission denied
guestuser@DESKTOP-0CC0OQH:/srv/practice$ cd /srv/practice/shared && pwd
bash: cd: /srv/practice/shared: Permission denied

account	dir	list	create	enter
ignim	/srv/practice	됨	됨	됨
ignim	/srv/practice/shared	ls: cannot open directory '/srv/practice/shared': Permission denied	touch: cannot touch '/srv/practice/shared/bonus_ignim.txt': Permission denied	bash: cd: /srv/practice/shared: Permission denied
devuser	/srv/practice	됨	touch: cannot touch '/srv/practice/bonus_devuser.txt': Permission denied	됨
devuser	/srv/practice/shared	됨	됨	됨
guestuser	/srv/practice	됨	touch: cannot touch '/srv/practice/bonus_guestuser.txt': Permission denied	됨
guestuser	/srv/practice/shared	ls: cannot open directory '/srv/practice/shared': Permission denied	touch: cannot touch '/srv/practice/shared/bonus_guestuser.txt': Permission denied	bash: cd: /srv/practice/shared: Permission denied
```

### 최종 상태
```console
########## 7. 최종 상태 ##########
ignim@DESKTOP-0CC0OQH:/srv/practice$ ls -la /srv/practice
total 24
drwxr-xr-x 4 ignim   ignim   4096 Dec 27 22:05 .
drwxr-xr-x 3 root    root    4096 Dec 27 22:05 ..
-rw-r--r-- 1 ignim   ignim      0 Dec 27 22:05 bonus_ignim.txt
drwxr-xr-x 2 ignim   ignim   4096 Dec 27 22:05 locked
-rw-r--r-- 1 ignim   ignim     12 Dec 27 22:05 notes.txt
-rwxr--r-- 1 ignim   ignim     19 Dec 27 22:05 run.sh
drwxrws--- 2 devuser devteam 4096 Dec 27 22:05 shared
devuser@DESKTOP-0CC0OQH:/srv/practice$ ls -la /srv/practice/shared
total 12
drwxrws--- 2 devuser devteam 4096 Dec 27 22:05 .
drwxr-xr-x 4 ignim   ignim   4096 Dec 27 22:05 ..
-rw-rw-r-- 1 devuser devteam    0 Dec 27 22:05 bonus_devuser.txt
-rw-rw-r-- 1 devuser devteam   10 Dec 27 22:05 memo.txt
ignim@DESKTOP-0CC0OQH:/srv/practice$ getent group devteam
devteam:x:1001:devuser

[완료] 기록 폴더: /mnt/c/Users/CEO/Documents/linux41-kit/logs/lab
```
