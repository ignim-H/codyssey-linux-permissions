# 권한 관련 실패 3종 재현과 복구

세 가지 모두 `/srv/practice` 안에서 일반 계정 `ignim` 로 재현했다. 출력은 [`scripts/lab.sh`](../scripts/lab.sh) 실행 기록 원문이다.

## 1. 읽기 거부

소유자 자리에서만 r 을 빼고(044) 그룹·기타에는 r 을 남겨 두었다.

```console
ignim@DESKTOP-0CC0OQH:/srv/practice$ echo 'secret plan' > notes.txt
ignim@DESKTOP-0CC0OQH:/srv/practice$ chmod 044 notes.txt
ignim@DESKTOP-0CC0OQH:/srv/practice$ ls -l notes.txt
----r--r-- 1 ignim ignim 12 Dec 27 22:05 notes.txt
ignim@DESKTOP-0CC0OQH:/srv/practice$ cat notes.txt
cat: notes.txt: Permission denied
```

**원인 확인.** 나는 소유자이므로 소유자 자리(`---`)로만 검사받고, 그룹·기타 자리의 r 은 보지 않는다. 같은 파일을 기타 부류인 devuser 는 읽을 수 있다.

```console
ignim@DESKTOP-0CC0OQH:/srv/practice$ id -un
ignim
ignim@DESKTOP-0CC0OQH:/srv/practice$ stat -c '%A %a owner=%U group=%G %n' notes.txt
----r--r-- 44 owner=ignim group=ignim notes.txt
devuser@DESKTOP-0CC0OQH:/srv/practice$ cat /srv/practice/notes.txt
secret plan
```

**복구.**

```console
ignim@DESKTOP-0CC0OQH:/srv/practice$ chmod 644 notes.txt
ignim@DESKTOP-0CC0OQH:/srv/practice$ ls -l notes.txt
-rw-r--r-- 1 ignim ignim 12 Dec 27 22:05 notes.txt
ignim@DESKTOP-0CC0OQH:/srv/practice$ cat notes.txt
secret plan
```

## 2. 실행 거부

`/srv/practice/run.sh` 는 자기 계정 이름을 출력하는 2줄짜리 셸 파일이다. 실행 권한을 준 상태와 뺀 상태를 비교하고, 실행 직후 `echo $?` 로 종료 코드를 읽었다.

```console
ignim@DESKTOP-0CC0OQH:/srv/practice$ printf '#!/bin/bash\nwhoami\n' > run.sh
ignim@DESKTOP-0CC0OQH:/srv/practice$ cat run.sh
#!/bin/bash
whoami
ignim@DESKTOP-0CC0OQH:/srv/practice$ chmod 755 run.sh
ignim@DESKTOP-0CC0OQH:/srv/practice$ ls -l run.sh
-rwxr-xr-x 1 ignim ignim 19 Dec 27 22:05 run.sh
ignim@DESKTOP-0CC0OQH:/srv/practice$ ./run.sh; echo $?
ignim
0
ignim@DESKTOP-0CC0OQH:/srv/practice$ chmod a-x run.sh
ignim@DESKTOP-0CC0OQH:/srv/practice$ ls -l run.sh
-rw-r--r-- 1 ignim ignim 19 Dec 27 22:05 run.sh
ignim@DESKTOP-0CC0OQH:/srv/practice$ ./run.sh; echo $?
bash: ./run.sh: Permission denied
126
```

같은 원인(x 없음)이라도 sudo 를 거치면 문구와 종료 코드가 바뀐다. sudo 는 실행 권한이 없는 파일을 "실행할 수 있는 명령"으로 찾지 못해 `command not found`, 종료 코드 1 을 낸다. x 가 소유자·그룹·기타 누구에게도 없으니 root 로도 직접 실행되지 않는다.

```console
ignim@DESKTOP-0CC0OQH:/srv/practice$ sudo -u ignim ./run.sh; echo $?
sudo: ./run.sh: command not found
1
ignim@DESKTOP-0CC0OQH:/srv/practice$ sudo /srv/practice/run.sh; echo $?
sudo: /srv/practice/run.sh: command not found
1
```

**원인 확인.** 파일에 x 가 없고 r 은 있다. 읽을 수는 있으니 `bash run.sh` 처럼 bash 가 파일을 읽어서 돌리는 방식은 된다. 즉 막힌 것은 "실행"뿐이다.

```console
ignim@DESKTOP-0CC0OQH:/srv/practice$ stat -c '%A %a owner=%U group=%G %n' run.sh
-rw-r--r-- 644 owner=ignim group=ignim run.sh
ignim@DESKTOP-0CC0OQH:/srv/practice$ bash run.sh; echo $?
ignim
0
```

**복구.**

```console
ignim@DESKTOP-0CC0OQH:/srv/practice$ chmod u+x run.sh
ignim@DESKTOP-0CC0OQH:/srv/practice$ ls -l run.sh
-rwxr--r-- 1 ignim ignim 19 Dec 27 22:05 run.sh
ignim@DESKTOP-0CC0OQH:/srv/practice$ ./run.sh; echo $?
ignim
0
```

## 3. 디렉토리 진입 거부

디렉토리 `locked` 에서 x 만 빼고(644) r, w 는 남겼다. 안의 `a.txt` 자체는 읽기 가능한 파일이다.

```console
ignim@DESKTOP-0CC0OQH:/srv/practice$ mkdir locked
ignim@DESKTOP-0CC0OQH:/srv/practice$ echo 'inside' > locked/a.txt
ignim@DESKTOP-0CC0OQH:/srv/practice$ ls -l locked/a.txt
-rw-r--r-- 1 ignim ignim 7 Dec 27 22:05 locked/a.txt
ignim@DESKTOP-0CC0OQH:/srv/practice$ chmod 644 locked
ignim@DESKTOP-0CC0OQH:/srv/practice$ ls -ld locked
drw-r--r-- 2 ignim ignim 4096 Dec 27 22:05 locked
ignim@DESKTOP-0CC0OQH:/srv/practice$ cd locked
bash: cd: locked: Permission denied
ignim@DESKTOP-0CC0OQH:/srv/practice$ cat locked/a.txt
cat: locked/a.txt: Permission denied
ignim@DESKTOP-0CC0OQH:/srv/practice$ ls -l locked
ls: cannot access 'locked/a.txt': Permission denied
total 0
-????????? ? ? ? ?            ? a.txt
```

**원인 확인.** `namei -l` 로 경로를 한 단계씩 따라가면 `locked` 다음에서 멈춘다. r 이 있어 이름(`a.txt`)은 보이지만, x 가 없어 그 이름이 가리키는 파일 정보에 닿지 못해 `ls -l` 이 `?` 로 채운다.

```console
ignim@DESKTOP-0CC0OQH:/srv/practice$ namei -l /srv/practice/locked/a.txt
f: /srv/practice/locked/a.txt
drwxr-xr-x root  root  /
drwxr-xr-x root  root  srv
drwxr-xr-x ignim ignim practice
drw-r--r-- ignim ignim locked
                       a.txt - Permission denied
ignim@DESKTOP-0CC0OQH:/srv/practice$ stat -c '%A %a owner=%U group=%G %n' locked
drw-r--r-- 644 owner=ignim group=ignim locked
```

**복구.**

```console
ignim@DESKTOP-0CC0OQH:/srv/practice$ chmod 755 locked
ignim@DESKTOP-0CC0OQH:/srv/practice$ ls -ld locked
drwxr-xr-x 2 ignim ignim 4096 Dec 27 22:05 locked
ignim@DESKTOP-0CC0OQH:/srv/practice$ cd locked && pwd
/srv/practice/locked
ignim@DESKTOP-0CC0OQH:/srv/practice$ cat locked/a.txt
inside
ignim@DESKTOP-0CC0OQH:/srv/practice$ namei -l /srv/practice/locked/a.txt
f: /srv/practice/locked/a.txt
drwxr-xr-x root  root  /
drwxr-xr-x root  root  srv
drwxr-xr-x ignim ignim practice
drwxr-xr-x ignim ignim locked
-rw-r--r-- ignim ignim a.txt
```

## 4. 같은 `Permission denied` 를 구분한 방법

| 상황 | 화면의 오류 | 실제 원인 | 원인을 가른 확인 명령어 | 복구 명령어 |
|---|---|---|---|---|
| 읽기 거부 | `cat: notes.txt: Permission denied` | 파일의 **소유자 자리 r** 없음 (그룹·기타에는 r 있음) | `ls -l notes.txt`, `stat -c '%A %a owner=%U group=%G %n' notes.txt`, `id -un` | `chmod 644 notes.txt` |
| 실행 거부 | `bash: ./run.sh: Permission denied` (종료 코드 126) | 파일의 **x** 없음 | `ls -l run.sh`, `bash run.sh` (읽기는 되는지) | `chmod u+x run.sh` |
| 디렉토리 진입 거부 | `bash: cd: locked: Permission denied` | 디렉토리의 **x** 없음 | `ls -ld locked`, `namei -l /srv/practice/locked/a.txt` | `chmod 755 locked` |
| (진입 거부의 다른 얼굴) | `cat: locked/a.txt: Permission denied` | 파일은 644 로 멀쩡, **상위 디렉토리 x** 없음 | `namei -l` 가 `locked` 다음 단계에서 `Permission denied` | `chmod 755 locked` |

`cat notes.txt` 와 `cat locked/a.txt` 는 문구가 똑같지만 원인이 다르다. 앞의 것은 파일 권한, 뒤의 것은 경로 중간 디렉토리 권한이 막았다.

**권한 검사 흐름.** 커널은 아래 순서로 부류를 하나 고르고, 고른 자리의 비트만 본다.

```mermaid
flowchart TD
    A[접근 시도] --> B{내 UID 가 파일 소유자?}
    B -- 예 --> O[소유자 자리 rwx 만 본다]
    B -- 아니오 --> C{내 그룹 중 하나가 파일 그룹?}
    C -- 예 --> G[그룹 자리 rwx 만 본다]
    C -- 아니오 --> T[기타 자리 rwx 만 본다]
    O --> D{필요한 비트가 있나?}
    G --> D
    T --> D
    D -- 있음 --> OK[허용]
    D -- 없음 --> NO[Permission denied]
```

1번 사례(notes.txt, 044)는 소유자 자리에서 끝나 거부, guestuser 의 shared 접근은 기타 자리(`---`)에서 거부, devuser 는 그룹 자리(`rws`)에서 허용이다.

**점검 절차.**

1. `id -un` / `id` 로 지금 누구로, 어떤 그룹에 속해 실행 중인지 본다.
2. `namei -l <전체 경로>` 로 `/` 부터 대상까지 한 단계씩 권한을 본다. 중간 디렉토리에서 멈추면 그 디렉토리의 x 문제다.
3. 경로가 끝까지 열리면 대상 자체를 `ls -l` / `stat` 으로 보고, 소유자·그룹을 내 계정과 비교해 **내가 어느 부류인지 하나를 고른다.** 소유자면 소유자 자리만, 아니고 그룹 구성원이면 그룹 자리만, 둘 다 아니면 기타 자리만 본다. 검사는 처음 맞는 부류 하나에서 끝나서, 소유자 자리가 `---` 면 그룹·기타 자리에 r 이 있어도 거부된다(1번 사례).
4. 그 자리에서 하려던 동작에 필요한 비트가 있는지 본다. 읽기는 r, 실행은 x, 디렉토리 진입과 그 안의 파일 접근은 디렉토리의 x, 안에서 만들기·지우기는 디렉토리의 w.
5. 필요한 비트만 `chmod` 로 켜고, 같은 명령을 다시 실행해 복구를 확인한다.
