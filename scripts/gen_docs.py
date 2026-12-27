#!/usr/bin/env python3
"""4-1 문서 생성: lab.sh 가 남긴 실제 기록(logs/lab/*.log)만 사용해 docs/*.md 를 만든다.
사용: python3 gen_docs.py <기록폴더> <저장소폴더>
기록에 없는 명령을 찾으면 멈춘다 (지어낸 출력이 들어가지 않게)."""
import re, sys, pathlib

LOGDIR, REPO = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
PROMPT = re.compile(r'^([a-z_][a-z0-9_-]*)@([^:]+):([^$]*)\$ (.*)$')

def parse(name):
    entries, cur = [], None
    for line in (LOGDIR / f'{name}.log').read_text(encoding='utf-8').splitlines():
        m = PROMPT.match(line)
        if m:
            cur = {'user': m[1], 'cwd': m[3], 'cmd': m[4], 'line': line, 'out': []}
            entries.append(cur)
        elif line.startswith('# ') or line.startswith('##########') or line.startswith('[완료]'):
            cur = None
        elif cur is not None:
            cur['out'].append(line)
    for e in entries:
        while e['out'] and e['out'][-1] == '':
            e['out'].pop()
    return entries

S = {n: parse(n) for n in ['00_env', '01_accounts', '02_delete', '03_shared', '04_failures', '05_process', '06_bonus', '07_final', '08_group']}
ALL = [e for n in S for e in S[n]]
HOST = ALL[0]['line'].split('@')[1].split(':')[0]
ME = ALL[0]['user']

def find(sec, cmd, user=None, nth=0):
    hits = [e for e in S[sec] if e['cmd'] == cmd and (user is None or e['user'] == user)]
    if len(hits) <= nth:
        sys.exit(f'[!] 기록에 없음: {sec} / {user} / {cmd}')
    return hits[nth]

def out(sec, cmd, user=None, nth=0):
    return '\n'.join(find(sec, cmd, user, nth)['out'])

def block(*items):
    """items: (sec, cmd[, user[, nth]]) -> 프롬프트 줄 + 출력 원문 코드 블록"""
    lines = []
    for it in items:
        e = find(*it)
        lines.append(e['line']); lines += e['out']
    return '```console\n' + '\n'.join(lines) + '\n```'

def raw(sec):
    text = (LOGDIR / f'{sec}.log').read_text(encoding='utf-8').strip('\n')
    return '```console\n' + text + '\n```'

def c(s):  # 표 칸 안의 코드
    s = s.replace('|', '\\|')
    return '<br>'.join(f'`{x}`' for x in s.split('\n') if x != '')

def first_line(s):
    return s.split('\n')[0]

V = lambda sec, cmd, user=None, nth=0: c(out(sec, cmd, user, nth))

osr = out('00_env', 'cat /etc/os-release | head -4')
pretty = re.search(r'PRETTY_NAME="([^"]+)"', osr)[1]
kernel = out('00_env', 'uname -r')

# ---------------------------------------------------------------- checklist.md
ps_line = out('05_process', "ps -eo user:20,pid,ppid,comm | grep -E 'sleep|sudo'")
kill_e = [e for e in S['05_process'] if e['cmd'].startswith('kill ') and ';' not in e['cmd']][0]

checklist = f"""# 계정과 권한 점검 체크리스트

- 환경: {pretty} (WSL 2, 커널 `{kernel}`), 호스트 이름 `{HOST}`
- 실행 계정: `{ME}` (sudo 그룹의 일반 계정). 관리자 권한이 필요한 명령에만 `sudo` 를 붙였다.
- 표의 결과는 모두 [`scripts/lab.sh`](../scripts/lab.sh) 가 실제로 실행해 남긴 표준 출력 원문이다. 전체 기록은 [`logs/`](../logs/) 에 있다.

요구사항의 "화면"은 스크린샷 대신 표준 출력 원문을 코드 블록으로 붙이라는 제출 규칙에 따라 텍스트로 남겼다. 공유 디렉토리 접근 성공(devuser)과 거부(guestuser) 화면은 [5. 원문 기록 > 공유 디렉토리](#공유-디렉토리)에 있다.

## 0. 계정·그룹 생성과 소속 확인

| 계정·그룹 | 만든 명령 | 소속 확인 (`id` / `getent group`) |
|---|---|---|
| devteam (그룹) | `sudo groupadd devteam` | {V('01_accounts', 'getent group devteam')} |
| devuser (그룹 안) | `sudo useradd -m -s /bin/bash devuser`<br>`sudo usermod -aG devteam devuser` | {V('01_accounts', 'id devuser')} |
| guestuser (그룹 밖) | `sudo useradd -m -s /bin/bash guestuser` | {V('01_accounts', 'id guestuser')} |
| {ME} (실습 계정) | 처음부터 있던 sudo 가능 일반 계정 | {V('01_accounts', f'id {ME}')} |

`gid=` 는 계정을 만들 때 자동으로 생긴 같은 이름의 기본 그룹이고, 팀 그룹 devteam 은 `groups=` 에 추가 그룹으로 붙는다.

## 1. 점검표

| 항목 | 확인 명령어 | 결과 |
|---|---|---|
| 실습 디렉토리 소유자 | `mkdir /srv/practice`<br>`sudo mkdir /srv/practice`<br>`sudo chown {ME}:{ME} /srv/practice`<br>`ls -ld /srv/practice` | 일반 계정으로는 {c(first_line(out('01_accounts', 'mkdir /srv/practice')))} → sudo 로 만든 뒤 소유자를 바꿈<br>{V('01_accounts', 'ls -ld /srv/practice')} |
| 그룹 안 사용자 devuser | `id devuser` | {V('01_accounts', 'id devuser')} |
| 그룹 밖 사용자 guestuser | `id guestuser` | {V('01_accounts', 'id guestuser')} |
| 그룹 devteam 구성원 | `getent group devteam` | {V('01_accounts', 'getent group devteam')} |
| 계정 전환 후 실행 주체 | `sudo -u devuser` 셸에서 `whoami`<br>`sudo su - guestuser -c whoami` | {V('01_accounts', 'whoami', 'devuser')} / {V('01_accounts', 'sudo su - guestuser -c whoami')} |
| 새 계정의 암호 상태 | `sudo passwd -S devuser guestuser` | {V('01_accounts', 'sudo passwd -S devuser guestuser 2>/dev/null || { sudo passwd -S devuser; sudo passwd -S guestuser; }')}<br>(L = 잠김. 로그인 암호 없이 sudo 로만 전환) |
| 읽기 전용 파일 444 | `chmod 444 readonly.txt`<br>`ls -l readonly.txt` | {V('02_delete', 'ls -l readonly.txt', None, 0)} |
| 삭제 시도 1 (디렉토리 755) | `rm -f readonly.txt; echo $?`<br>`ls -l readonly.txt` | {V('02_delete', 'rm -f readonly.txt; echo $?', None, 0)} → {V('02_delete', 'ls -l readonly.txt', None, 1)} (삭제됨) |
| 삭제 시도 2 (디렉토리 555) | `chmod 555 /srv/practice`<br>`rm -f readonly.txt; echo $?`<br>`ls -l readonly.txt` | {V('02_delete', 'rm -f readonly.txt; echo $?', None, 1)} → {V('02_delete', 'ls -l readonly.txt', None, 3)} (남아 있음) |
| 디렉토리 쓰기 권한 복구 | `chmod 755 /srv/practice`<br>`ls -ld /srv/practice` | {V('02_delete', 'ls -ld /srv/practice', None, 2)} |
| 공유 디렉토리 권한 | `ls -ld /srv/practice/shared` | {V('03_shared', 'ls -ld /srv/practice/shared')} |
| devuser 읽기·쓰기 (devuser 셸) | `echo 'team memo' > /srv/practice/shared/memo.txt`<br>`cat /srv/practice/shared/memo.txt` | 쓰기 성공, 읽기 {V('03_shared', 'cat /srv/practice/shared/memo.txt', 'devuser')} |
| guestuser 접근 (guestuser 셸) | `ls /srv/practice/shared`<br>`touch /srv/practice/shared/memo2.txt` | {V('03_shared', 'ls /srv/practice/shared', 'guestuser')}<br>{V('03_shared', 'touch /srv/practice/shared/memo2.txt', 'guestuser')} |
| 거부를 만든 자리 | `stat -c '%A %a owner=%U group=%G %n' /srv/practice/shared` | {V('03_shared', "stat -c '%A %a owner=%U group=%G %n' /srv/practice/shared")}<br>guestuser 는 소유자도 그룹도 아니라 **기타 자리(0 = ---)** 로 검사받아 거부 |
| 그룹 소속만 바꿔 접근 열고 닫기 | `sudo usermod -aG devteam guestuser`<br>`sudo gpasswd -d guestuser devteam`<br>(각각 뒤에 guestuser 로 `ls /srv/practice/shared`) | 추가 후 {V('08_group', 'ls /srv/practice/shared', 'guestuser', 1)}, 제거 후 {V('08_group', 'ls /srv/practice/shared', 'guestuser', 2)}. 디렉토리 권한은 내내 {V('08_group', "stat -c '%A %a owner=%U group=%G %n' /srv/practice/shared", None, 0)} |
| 프로세스 실행 계정 | `sleep 300 > /dev/null 2>&1 &`<br>`sudo sleep 300 > /dev/null 2>&1 &`<br>`ps -eo user:20,pid,ppid,comm \\| grep -E 'sleep\\|sudo'` | {c(ps_line)} |
| sudo 로 띄운 프로세스 kill | `{kill_e['cmd']}` | {c(chr(10).join(kill_e['out']))} |

## 2. 읽기 전용 파일 삭제 실험

| 시도 | 결과 |
|---|---|
| 실습 디렉토리(`drwxr-xr-x`)에 읽기 전용 파일(444)을 만들고 삭제해 본다 | `rm -f` 가 메시지 없이 종료 코드 {c(out('02_delete', 'rm -f readonly.txt; echo $?', None, 0))} 로 끝났고, 다시 보니 {c(out('02_delete', 'ls -l readonly.txt', None, 1))} → **삭제됨** |
| 같은 이름의 읽기 전용 파일을 다시 만들고, 디렉토리의 쓰기 권한을 제거(`dr-xr-xr-x`, 555)한 뒤 삭제해 본다 | {c(out('02_delete', 'rm -f readonly.txt; echo $?', None, 1))} → 파일이 {c(out('02_delete', 'ls -l readonly.txt', None, 3))} 그대로 **남아 있음** |

**한 줄 요약: 파일의 444 는 내용을 지키고, 파일이 지워지는지는 디렉토리의 w 가 정한다.**

**두 시도의 결과가 달랐던 이유.** 파일을 지운다는 것은 파일 내용을 고치는 일이 아니라, 그 파일이 들어 있는 디렉토리의 목록에서 이름 한 줄을 빼는 일이다. 그래서 삭제할 수 있는지는 파일 자신의 권한(444)이 아니라 **상위 디렉토리의 w(그리고 들어갈 수 있는 x) 권한**이 정한다. 첫 번째 시도에서는 `/srv/practice` 가 `rwx`(755)라서 444 파일도 지워졌고, 두 번째 시도에서는 같은 444 파일인데도 디렉토리를 `r-x`(555)로 바꾸자 목록을 고칠 수 없어 `Permission denied` 가 나왔다. 파일의 444 는 내용을 고치는 것(`echo 'more' >> readonly.txt` → {c(out('02_delete', "echo 'more' >> readonly.txt"))})만 막는다. 두 시도 모두 일반 계정 `{ME}` 로 했다. root 로 했다면 디렉토리 권한 검사를 건너뛰어 두 번 다 지워졌을 것이다.

## 3. rwx 권한 대응표

| 대상 | r로 할 수 있던 것 | w로 할 수 있던 것 | x로 할 수 있던 것 | 숫자 표기 |
|---|---|---|---|---|
| 파일 | 내용 읽기: `cat readonly.txt` → {V('02_delete', 'cat readonly.txt')} | 내용 고치기. 444 라 꺼져 있어서 `echo 'more' >> readonly.txt` → {V('02_delete', "echo 'more' >> readonly.txt")} | 프로그램으로 실행: `run.sh` 에 x 가 있을 때 `./run.sh` → {V('04_failures', './run.sh; echo $?', None, 0)}, 뺐을 때 {c(first_line(out('04_failures', './run.sh; echo $?', None, 1)))} | 444 (`-r--r--r--`) |
| 디렉토리 | 안의 이름 목록 보기: 555 에서도 `ls /srv/practice` → {V('02_delete', 'ls /srv/practice', None, 0)} | 안에 파일 만들기·지우기·이름 바꾸기. 555 라 꺼져 있어서 `touch` → {V('02_delete', 'touch /srv/practice/new.txt')}, `rm` → {c(first_line(out('02_delete', 'rm -f readonly.txt; echo $?', None, 1)))} | 안으로 들어가기와 안의 파일에 닿기: `cd /srv/practice && pwd` → {V('02_delete', 'cd /srv/practice && pwd')} | 555 (`dr-xr-xr-x`) |

## 4. 그룹으로 권한을 관리하는 이유 (확장성과 운영)

공유 디렉토리 권한을 사람 단위가 아니라 그룹 단위로 준 효과를 직접 확인했다. guestuser 를 devteam 에 잠깐 넣었다가 빼는 동안 `/srv/practice/shared` 의 권한(2770, devuser:devteam)은 한 번도 바꾸지 않았다.

{block(('08_group', 'id guestuser', None, 0), ('08_group', "stat -c '%A %a owner=%U group=%G %n' /srv/practice/shared", None, 0), ('08_group', 'ls /srv/practice/shared', 'guestuser', 0), ('08_group', 'sudo usermod -aG devteam guestuser'), ('08_group', 'id guestuser', None, 1), ('08_group', 'getent group devteam', None, 0), ('08_group', 'ls /srv/practice/shared', 'guestuser', 1), ('08_group', 'cat /srv/practice/shared/memo.txt', 'guestuser'), ('08_group', "stat -c '%A %a owner=%U group=%G %n' /srv/practice/shared", None, 1), ('08_group', 'sudo gpasswd -d guestuser devteam'), ('08_group', 'id guestuser', None, 2), ('08_group', 'ls /srv/practice/shared', 'guestuser', 2), ('08_group', "stat -c '%A %a owner=%U group=%G %n' /srv/practice/shared", None, 2))}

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
{raw('01_accounts')}

### 삭제 실험
{raw('02_delete')}

### 공유 디렉토리
{raw('03_shared')}

### 프로세스 실행 계정
{raw('05_process')}

**ps 결과의 의미.** `USER` 열이 그 프로세스가 무엇을 읽고 쓰고 죽일 수 있는지를 정한다.

**차이.** 같은 `sleep 300` 이라도 내 셸에서 띄운 것은 `{ME}`, `sudo` 로 띄운 것은 `root` 로 돈다. sudo 도 root 프로세스로 남아 그 sleep 의 부모가 된다(Ubuntu 22.04 기본 설정 `use_pty` 때문에 가상 터미널을 관리하는 sudo 가 하나 더 보인다). 프로세스는 실행한 계정의 권한을 그대로 갖기 때문에, root 로 도는 프로세스는 일반 계정이 신호를 보낼 수 없어 `kill` 이 `Operation not permitted` 로 거부되었고 `sudo kill` 로만 끝낼 수 있었다. 그래서 서비스가 파일을 못 읽거나 못 쓸 때는 먼저 `ps` 로 그 프로세스의 계정을 보고, 그 계정 기준으로 권한을 따져야 한다. 반대로 서비스를 필요 이상으로 root 로 띄우면, 그 서비스에 버그나 취약점이 하나만 있어도 공격자가 root 권한으로 `/etc/shadow` 를 읽거나 다른 팀원의 실험 결과를 지울 수 있다. 그래서 웹 서버 같은 서비스는 전용 일반 계정으로 돌리고, root 는 포트 열기처럼 꼭 필요한 순간에만 쓴다.

| 구분 | 이번 실습에서 한 일 | 실행 계정 |
|---|---|---|
| 관리 작업 (sudo 사용) | `/srv/practice`·`shared` 만들기와 소유자 변경, `groupadd`·`useradd`·`usermod`·`gpasswd`, 다른 계정으로 전환(`sudo -u`), root 프로세스 정리(`sudo kill`) | root (sudo) |
| 일반 작업 (sudo 없음) | 실습 디렉토리 안의 파일 만들기·chmod, 삭제 실험, 거부 3종 재현과 복구, 내 프로세스 kill | {ME} |

`sudo` 는 `/srv` 아래 디렉토리 만들기, 계정·그룹 만들기, 남의 소유 디렉토리 권한 바꾸기, root 프로세스 정리처럼 관리자만 할 수 있는 일에만 썼고, 실습 디렉토리 안의 파일 작업과 거부 재현은 모두 일반 계정으로 했다.
"""

# ---------------------------------------------------------------- failure-recovery.md
F = '04_failures'
fr = f"""# 권한 관련 실패 3종 재현과 복구

세 가지 모두 `/srv/practice` 안에서 일반 계정 `{ME}` 로 재현했다. 출력은 [`scripts/lab.sh`](../scripts/lab.sh) 실행 기록 원문이다.

## 1. 읽기 거부

소유자 자리에서만 r 을 빼고(044) 그룹·기타에는 r 을 남겨 두었다.

{block((F, "echo 'secret plan' > notes.txt"), (F, 'chmod 044 notes.txt'), (F, 'ls -l notes.txt', None, 0), (F, 'cat notes.txt', None, 0))}

**원인 확인.** 나는 소유자이므로 소유자 자리(`---`)로만 검사받고, 그룹·기타 자리의 r 은 보지 않는다. 같은 파일을 기타 부류인 devuser 는 읽을 수 있다.

{block((F, 'id -un'), (F, "stat -c '%A %a owner=%U group=%G %n' notes.txt"), (F, 'cat /srv/practice/notes.txt', 'devuser'))}

**복구.**

{block((F, 'chmod 644 notes.txt'), (F, 'ls -l notes.txt', None, 1), (F, 'cat notes.txt', None, 1))}

## 2. 실행 거부

`/srv/practice/run.sh` 는 자기 계정 이름을 출력하는 2줄짜리 셸 파일이다. 실행 권한을 준 상태와 뺀 상태를 비교하고, 실행 직후 `echo $?` 로 종료 코드를 읽었다.

{block((F, "printf '#!/bin/bash\\nwhoami\\n' > run.sh"), (F, 'cat run.sh'), (F, 'chmod 755 run.sh'), (F, 'ls -l run.sh', None, 0), (F, './run.sh; echo $?', None, 0), (F, 'chmod a-x run.sh'), (F, 'ls -l run.sh', None, 1), (F, './run.sh; echo $?', None, 1))}

같은 원인(x 없음)이라도 sudo 를 거치면 문구와 종료 코드가 바뀐다. sudo 는 실행 권한이 없는 파일을 "실행할 수 있는 명령"으로 찾지 못해 `command not found`, 종료 코드 1 을 낸다. x 가 소유자·그룹·기타 누구에게도 없으니 root 로도 직접 실행되지 않는다.

{block((F, f'sudo -u {ME} ./run.sh; echo $?'), (F, 'sudo /srv/practice/run.sh; echo $?'))}

**원인 확인.** 파일에 x 가 없고 r 은 있다. 읽을 수는 있으니 `bash run.sh` 처럼 bash 가 파일을 읽어서 돌리는 방식은 된다. 즉 막힌 것은 "실행"뿐이다.

{block((F, "stat -c '%A %a owner=%U group=%G %n' run.sh"), (F, 'bash run.sh; echo $?'))}

**복구.**

{block((F, 'chmod u+x run.sh'), (F, 'ls -l run.sh', None, 2), (F, './run.sh; echo $?', None, 2))}

## 3. 디렉토리 진입 거부

디렉토리 `locked` 에서 x 만 빼고(644) r, w 는 남겼다. 안의 `a.txt` 자체는 읽기 가능한 파일이다.

{block((F, 'mkdir locked'), (F, "echo 'inside' > locked/a.txt"), (F, 'ls -l locked/a.txt'), (F, 'chmod 644 locked'), (F, 'ls -ld locked', None, 0), (F, 'cd locked'), (F, 'cat locked/a.txt', None, 0), (F, 'ls -l locked'))}

**원인 확인.** `namei -l` 로 경로를 한 단계씩 따라가면 `locked` 다음에서 멈춘다. r 이 있어 이름(`a.txt`)은 보이지만, x 가 없어 그 이름이 가리키는 파일 정보에 닿지 못해 `ls -l` 이 `?` 로 채운다.

{block((F, 'namei -l /srv/practice/locked/a.txt', None, 0), (F, "stat -c '%A %a owner=%U group=%G %n' locked"))}

**복구.**

{block((F, 'chmod 755 locked'), (F, 'ls -ld locked', None, 1), (F, 'cd locked && pwd'), (F, 'cat locked/a.txt', None, 1), (F, 'namei -l /srv/practice/locked/a.txt', None, 1))}

## 4. 같은 `Permission denied` 를 구분한 방법

| 상황 | 화면의 오류 | 실제 원인 | 원인을 가른 확인 명령어 | 복구 명령어 |
|---|---|---|---|---|
| 읽기 거부 | {V(F, 'cat notes.txt', None, 0)} | 파일의 **소유자 자리 r** 없음 (그룹·기타에는 r 있음) | `ls -l notes.txt`, `stat -c '%A %a owner=%U group=%G %n' notes.txt`, `id -un` | `chmod 644 notes.txt` |
| 실행 거부 | {c(first_line(out(F, './run.sh; echo $?', None, 1)))} (종료 코드 126) | 파일의 **x** 없음 | `ls -l run.sh`, `bash run.sh` (읽기는 되는지) | `chmod u+x run.sh` |
| 디렉토리 진입 거부 | {V(F, 'cd locked')} | 디렉토리의 **x** 없음 | `ls -ld locked`, `namei -l /srv/practice/locked/a.txt` | `chmod 755 locked` |
| (진입 거부의 다른 얼굴) | {V(F, 'cat locked/a.txt', None, 0)} | 파일은 644 로 멀쩡, **상위 디렉토리 x** 없음 | `namei -l` 가 `locked` 다음 단계에서 `Permission denied` | `chmod 755 locked` |

`cat notes.txt` 와 `cat locked/a.txt` 는 문구가 똑같지만 원인이 다르다. 앞의 것은 파일 권한, 뒤의 것은 경로 중간 디렉토리 권한이 막았다.

**권한 검사 흐름.** 커널은 아래 순서로 부류를 하나 고르고, 고른 자리의 비트만 본다.

```mermaid
flowchart TD
    A[접근 시도] --> B{{내 UID 가 파일 소유자?}}
    B -- 예 --> O[소유자 자리 rwx 만 본다]
    B -- 아니오 --> C{{내 그룹 중 하나가 파일 그룹?}}
    C -- 예 --> G[그룹 자리 rwx 만 본다]
    C -- 아니오 --> T[기타 자리 rwx 만 본다]
    O --> D{{필요한 비트가 있나?}}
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
"""

# ---------------------------------------------------------------- bonus.md
rows = [l.split('\t') for l in (LOGDIR / 'bonus.tsv').read_text(encoding='utf-8').splitlines()[1:]]
label = {ME: f'자기 계정 ({ME})', 'devuser': 'devuser', 'guestuser': 'guestuser'}
tbl = '\n'.join(f"| {label[a]} | `{d}` | {'됨' if x=='됨' else c(x)} | {'됨' if y=='됨' else c(y)} | {'됨' if z=='됨' else c(z)} |" for a, d, x, y, z in rows)
pr_mode = [l for l in out('07_final', 'ls -la /srv/practice').splitlines() if l.endswith(' .')][0].split()[0]
bonus = f"""# 보너스: 계정별 접근 범위

요구사항 1·3 에서 만든 계정(`{ME}`, devuser, guestuser)과 디렉토리(`/srv/practice`, `/srv/practice/shared`)를 그대로 썼다. 계정마다 `ls <디렉토리>` (목록 읽기), `touch <디렉토리>/bonus_<계정>.txt` (파일 만들기), `cd <디렉토리> && pwd` (진입)를 실행했다. 칸은 성공하면 "됨", 아니면 거부 메시지 원문이다.

| 계정 | 디렉토리 | 목록 읽기 | 파일 만들기 | 진입 |
|---|---|---|---|---|
{tbl}

두 디렉토리의 권한은 `/srv/practice` = `{pr_mode}` (소유자 {ME}), `/srv/practice/shared` = `drwxrws---` (소유자 devuser, 그룹 devteam) 이다.

- `/srv/practice` 는 소유자인 `{ME}` 만 w 가 있어 파일을 만들 수 있고, devuser·guestuser 는 기타 자리(`r-x`)라 목록과 진입만 된다.
- `/srv/practice/shared` 는 기타 자리가 `---` 라 그룹 밖 계정은 셋 다 막힌다. 실습 디렉토리의 주인인 `{ME}` 도 shared 의 소유자나 devteam 구성원이 아니라서 guestuser 와 똑같이 거부되었다. 상위 디렉토리의 주인이라고 하위 디렉토리 권한이 따라오지는 않는다.
- devuser 는 그룹 자리(`rws`)로 검사받아 셋 다 된다. setgid(s) 덕분에 devuser 가 만든 파일의 그룹이 개인 그룹이 아니라 devteam 으로 붙는다(`bonus_devuser.txt` 그룹 열).

## 원문 기록

{raw('06_bonus')}

### 최종 상태
{raw('07_final')}
"""

(REPO / 'docs').mkdir(parents=True, exist_ok=True)
(REPO / 'docs/checklist.md').write_text(checklist, encoding='utf-8')
(REPO / 'docs/failure-recovery.md').write_text(fr, encoding='utf-8')
(REPO / 'docs/bonus.md').write_text(bonus, encoding='utf-8')
print('ok', HOST, ME, pretty)
