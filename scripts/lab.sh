#!/usr/bin/env bash
# Codyssey 4-1 리눅스 권한 실습 - 일반 계정(sudo 가능)으로 실행한다.
#   사용: bash lab.sh <기록 폴더>
# 모든 명령을 실제로 실행하고, 화면과 기록 파일에 '프롬프트$ 명령' + 출력 원문을 그대로 남긴다.
# - 일반 명령은 script 로 가상 터미널을 붙여 'bash -i -c' 로 실행 (사람이 친 것과 같은 오류 문구)
# - sudo 가 들어간 명령은 현재 터미널에서 바로 실행 (sudo 암호는 처음 한 번만 직접 입력)
# - 다른 계정의 명령은 'sudo -u 계정' 으로 그 계정의 셸을 띄워 실행

OUT="${1:-$HOME/lab-out}"; mkdir -p "$OUT"
ME="$(id -un)"; HOSTN="$(hostname)"; CWD="$HOME"; LOG="$OUT/00_env.log"
[ -e /srv/practice ] && { echo "[!] /srv/practice 가 이미 있습니다. 실습은 처음 상태에서 한 번만 실행합니다."; exit 1; }
[ "$ME" = root ] && { echo "[!] root 로 실행하면 권한 거부를 볼 수 없습니다. 일반 계정으로 실행하세요."; exit 1; }
: > "$OUT/lab_full.log"

say()  { printf '%s\n' "$*" | tee -a "$LOG" "$OUT/lab_full.log"; }
sec()  { LOG="$OUT/$1.log"; : > "$LOG"; say ""; say "########## $2 ##########"; }
note() { say "# $*"; }
disp() { local d="$1"; [ "$d" = "$2" ] && d="~"; [[ "$d" == "$2/"* ]] && d="~${d#"$2"}"; printf '%s' "$d"; }
prompt() { local home; home="$(getent passwd "$1" | cut -d: -f6)"; printf '%s@%s:%s$ %s\n' "$1" "$HOSTN" "$(disp "$CWD" "$home")" "$2"; }
emit() { tr -d '\r' | tee -a "$LOG" "$OUT/lab_full.log"; }
_pty() {   # $1 계정, $2 명령 - 가상 터미널 + 대화형 bash 로 실행, 종료 코드 반환
  local inner scr; inner="cd $(printf %q "$CWD") 2>/dev/null; $2"
  scr="bash --norc --noprofile -i -c $(printf %q "$inner")"
  if [ "$1" = "$ME" ]; then script -qec "$scr" /dev/null; else sudo -u "$1" -H script -qec "$scr" /dev/null; fi
}
r()  { prompt "$ME" "$1" | emit; _pty "$ME" "$1" 2>&1 < /dev/null | emit; return "${PIPESTATUS[0]}"; }
ra() { prompt "$1" "$2" | emit; _pty "$1" "$2" 2>&1 < /dev/null | emit; return "${PIPESTATUS[0]}"; }
rs() { prompt "$ME" "$1" | emit; ( cd "$CWD" 2>/dev/null; bash --norc --noprofile -c "$1" ) 2>&1 | emit; return "${PIPESTATUS[0]}"; }

# ---------------------------------------------------------------- 0. 환경
sec 00_env "0. 환경"
r "cat /etc/os-release | head -4"
r "uname -r"
r "whoami"
r "id"
note "sudo 암호를 한 번 확인합니다 (화면에 직접 입력)"
sudo true || { say "[!] sudo 확인 실패"; exit 1; }
rs "sudo -l -U $ME | tail -3"

# ---------------------------------------------------------------- 1. 실습 디렉토리 + 계정/그룹
sec 01_accounts "1. 실습 디렉토리, 사용자 2개와 그룹 1개"
r "ls -ld /srv"
r "mkdir /srv/practice"
rs "sudo mkdir /srv/practice"
rs "sudo chown $ME:$ME /srv/practice"
r "ls -ld /srv/practice"
rs "sudo groupadd devteam"
rs "sudo useradd -m -s /bin/bash devuser"
rs "sudo useradd -m -s /bin/bash guestuser"
rs "sudo usermod -aG devteam devuser"
r "id $ME"
r "id devuser"
r "id guestuser"
r "getent group devteam"
rs "sudo passwd -S devuser guestuser 2>/dev/null || { sudo passwd -S devuser; sudo passwd -S guestuser; }"
CWD=/tmp
note "--- devuser 로 전환 (sudo -u devuser 로 그 계정의 셸을 띄움) ---"
ra devuser "whoami"
ra devuser "id"
note "--- guestuser 로 전환 ---"
ra guestuser "whoami"
ra guestuser "id"
note "--- su 로 전환해도 같은지 확인 (root 가 su 를 실행하므로 대상 계정 암호 불필요) ---"
rs "sudo su - devuser -c whoami"
rs "sudo su - guestuser -c whoami"
CWD="$HOME"
note "--- 다시 내 계정 ---"
r "whoami"

# ---------------------------------------------------------------- 2. 읽기 전용 파일 삭제 실험
sec 02_delete "2. 읽기 전용 파일(444) 삭제 실험"
CWD=/srv/practice
note "[시도 1] 디렉토리 쓰기 권한이 있는 상태에서 444 파일 삭제"
r "echo 'read only memo' > readonly.txt"
r "chmod 444 readonly.txt"
r "ls -l readonly.txt"
r "ls -ld /srv/practice"
r "cat readonly.txt"
r "echo 'more' >> readonly.txt"
r "rm -f readonly.txt; echo \$?"
r "ls -l readonly.txt"
note "[시도 2] 같은 이름·같은 권한으로 다시 만들고, 상위 디렉토리 쓰기 권한을 뺀 뒤 삭제"
r "echo 'read only memo' > readonly.txt"
r "chmod 444 readonly.txt"
r "ls -l readonly.txt"
r "chmod 555 /srv/practice"
r "ls -ld /srv/practice"
r "rm -f readonly.txt; echo \$?"
r "ls -l readonly.txt"
note "디렉토리 555 에서 r, w, x 가 각각 무엇을 허용하는지"
r "ls /srv/practice"
r "touch /srv/practice/new.txt"
r "cd /srv/practice && pwd"
note "상위 디렉토리 쓰기 권한 되돌리기"
r "chmod 755 /srv/practice"
r "ls -ld /srv/practice"
r "rm -f readonly.txt; echo \$?"
r "ls /srv/practice"

# ---------------------------------------------------------------- 3. 공유 디렉토리 그룹 경계
sec 03_shared "3. 공유 디렉토리 /srv/practice/shared (devteam 만 읽기·쓰기)"
rs "sudo mkdir /srv/practice/shared"
rs "sudo chown devuser:devteam /srv/practice/shared"
rs "sudo chmod 2770 /srv/practice/shared"
r "ls -ld /srv/practice/shared"
note "--- devuser 로 전환 (devteam 소속) ---"
ra devuser "whoami"
ra devuser "cd /srv/practice/shared && pwd"
ra devuser "echo 'team memo' > /srv/practice/shared/memo.txt"
ra devuser "cat /srv/practice/shared/memo.txt"
ra devuser "ls -l /srv/practice/shared"
note "--- guestuser 로 전환 (devteam 비소속) ---"
ra guestuser "whoami"
ra guestuser "id"
ra guestuser "ls /srv/practice/shared"
ra guestuser "cat /srv/practice/shared/memo.txt"
ra guestuser "touch /srv/practice/shared/memo2.txt"
ra guestuser "cd /srv/practice/shared"
note "--- 거부 뒤 파일이 정말 안 생겼는지 devuser 로 확인 ---"
ra devuser "ls -l /srv/practice/shared"
note "--- 어느 자리가 거부를 만드는지: 소유자/그룹/기타 ---"
r "stat -c '%A %a owner=%U group=%G %n' /srv/practice/shared"

# ---------------------------------------------------------------- 4. 권한 거부 3종 재현과 복구
sec 04_failures "4. 권한 거부 3종 (읽기 / 실행 / 디렉토리 진입)"
note "[4-1 읽기 거부] 소유자 칸에서 r 을 뺀 파일"
r "echo 'secret plan' > notes.txt"
r "chmod 044 notes.txt"
r "ls -l notes.txt"
r "cat notes.txt"
note "원인 확인: 누가, 어느 부류(소유자/그룹/기타)로 검사받는지"
r "id -un"
r "stat -c '%A %a owner=%U group=%G %n' notes.txt"
ra devuser "cat /srv/practice/notes.txt"
note "복구"
r "chmod 644 notes.txt"
r "ls -l notes.txt"
r "cat notes.txt"

note "[4-2 실행 거부] run.sh 에 실행 권한을 주고 뺀 뒤 실행"
r "printf '#!/bin/bash\nwhoami\n' > run.sh"
r "cat run.sh"
r "chmod 755 run.sh"
r "ls -l run.sh"
r "./run.sh; echo \$?"
r "chmod a-x run.sh"
r "ls -l run.sh"
r "./run.sh; echo \$?"
rs "sudo -u $ME ./run.sh; echo \$?"
rs "sudo /srv/practice/run.sh; echo \$?"
note "원인 확인: 파일에 x 가 없는지, 읽기는 되는지"
r "stat -c '%A %a owner=%U group=%G %n' run.sh"
r "bash run.sh; echo \$?"
note "복구"
r "chmod u+x run.sh"
r "ls -l run.sh"
r "./run.sh; echo \$?"

note "[4-3 디렉토리 진입 거부] x 를 뺀 디렉토리"
r "mkdir locked"
r "echo 'inside' > locked/a.txt"
r "ls -l locked/a.txt"
r "chmod 644 locked"
r "ls -ld locked"
r "cd locked"
r "cat locked/a.txt"
r "ls -l locked"
note "원인 확인: 경로의 어느 단계에서 막히는지"
r "namei -l /srv/practice/locked/a.txt"
r "stat -c '%A %a owner=%U group=%G %n' locked"
note "복구"
r "chmod 755 locked"
r "ls -ld locked"
r "cd locked && pwd"
r "cat locked/a.txt"
r "namei -l /srv/practice/locked/a.txt"

# ---------------------------------------------------------------- 5. 프로세스 실행 계정
sec 05_process "5. 프로세스 실행 계정과 sudo 범위"
rs "sleep 300 > /dev/null 2>&1 &"
rs "sudo sleep 300 > /dev/null 2>&1 &"
sleep 2
r "ps -eo user:20,pid,ppid,comm | grep -E 'sleep|sudo'"
MYPID="$(pgrep -u "$ME" -x sleep | head -1)"; ROOTPID="$(pgrep -u root -x sleep | head -1)"
r "kill $ROOTPID"
r "ps -o user,pid,comm -p $ROOTPID"
note "정리"
r "kill $MYPID; echo \$?"
rs "sudo kill $ROOTPID; echo \$?"
sleep 2
r "ps -eo user:20,pid,stat,comm | grep sleep; echo \$?"

# ---------------------------------------------------------------- 6. 보너스: 계정별 접근 범위
sec 06_bonus "6. 보너스 - 계정별 접근 범위"
TSV="$OUT/bonus.tsv"; printf 'account\tdir\tlist\tcreate\tenter\n' > "$TSV"
cell() { # $1 종료코드 $2 출력파일
  if [ "$1" -eq 0 ]; then printf '됨'; else grep -m1 -i 'denied\|not permitted\|cannot' "$2" | tr -d '\r\t'; fi; }
for acct in "$ME" devuser guestuser; do
  for d in /srv/practice /srv/practice/shared; do
    CWD=/srv/practice
    note "--- $acct : $d ---"
    t1="$(mktemp)"; t2="$(mktemp)"; t3="$(mktemp)"
    ra "$acct" "ls $d" > "$t1"; c1=$?
    ra "$acct" "touch $d/bonus_$acct.txt" > "$t2"; c2=$?
    ra "$acct" "cd $d && pwd" > "$t3"; c3=$?
    printf '%s\t%s\t%s\t%s\t%s\n' "$acct" "$d" "$(cell $c1 "$t1")" "$(cell $c2 "$t2")" "$(cell $c3 "$t3")" >> "$TSV"
    rm -f "$t1" "$t2" "$t3"
  done
done
say ""; cat "$TSV" | emit

# ---------------------------------------------------------------- 7. 최종 상태
sec 07_final "7. 최종 상태"
CWD=/srv/practice
r "ls -la /srv/practice"
ra devuser "ls -la /srv/practice/shared"
r "getent group devteam"
say ""; say "[완료] 기록 폴더: $OUT"
