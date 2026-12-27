#!/usr/bin/env bash
# Codyssey 4-1 보충 실험: 그룹 소속만 바꿔 접근을 열고 닫기 (디렉토리 권한은 건드리지 않음)
#   사용: bash lab_group.sh <기록 폴더>   (lab.sh 를 실행한 뒤, 같은 일반 계정으로)
OUT="${1:-$HOME/lab-out}"; mkdir -p "$OUT"
ME="$(id -un)"; HOSTN="$(hostname)"; CWD=/srv/practice; LOG="$OUT/08_group.log"
[ -d /srv/practice/shared ] || { echo "[!] lab.sh 를 먼저 실행하세요"; exit 1; }
[ "$ME" = root ] && { echo "[!] 일반 계정으로 실행하세요"; exit 1; }
touch "$OUT/lab_full.log"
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

sec 08_group "8. 그룹 소속만 바꿔 접근 열고 닫기"
note "sudo 암호를 한 번 확인합니다 (화면에 직접 입력)"
sudo true || { say "[!] sudo 확인 실패"; exit 1; }
note "[전] guestuser 는 devteam 밖"
r "id guestuser"
r "stat -c '%A %a owner=%U group=%G %n' /srv/practice/shared"
ra guestuser "ls /srv/practice/shared"
note "[추가] 디렉토리는 그대로 두고 그룹에 한 줄 추가"
rs "sudo usermod -aG devteam guestuser"
r "id guestuser"
r "getent group devteam"
ra guestuser "ls /srv/practice/shared"
ra guestuser "cat /srv/practice/shared/memo.txt"
r "stat -c '%A %a owner=%U group=%G %n' /srv/practice/shared"
note "[제거] 그룹에서 빼면 같은 권한 그대로 다시 거부"
rs "sudo gpasswd -d guestuser devteam"
r "id guestuser"
r "getent group devteam"
ra guestuser "ls /srv/practice/shared"
r "stat -c '%A %a owner=%U group=%G %n' /srv/practice/shared"
say ""; say "[완료] $LOG"
