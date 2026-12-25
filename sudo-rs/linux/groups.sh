#!/bin/bash
# Can a user in an excluded group become root? Run as root inside a throwaway Linux
# machine, from a folder holding the sudo-rs .deb files. Each case gets its own temporary
# copy of /etc, so the machine's own sudo rules and groups don't change.
set -u
here=$(cd "$(dirname "$0")" && pwd)
work=/opt/sudo-rs-test
if [ "${1:-}" != inside ]; then
  mkdir -p $work
  for deb in "$here"/*.deb; do
    [ -e "$deb" ] || continue
    v=$(dpkg-deb -f "$deb" Version); mkdir -p "$work/$v"; dpkg-deb -x "$deb" "$work/$v"
    sudo=$(find "$work/$v" -type f \( -path '*cargo/bin/sudo' -o -name sudo-rs \) -path '*bin*' | head -1)
    install -o root -m 4755 "$sudo" "$work/$v/sudo"
  done
  id mallory >/dev/null 2>&1 || useradd -m mallory
  exec unshare -m "$0" inside
fi
mount --make-rprivate /
setup() {  # members, rule
  umount -l /etc 2>/dev/null; umount -l $work/over 2>/dev/null
  mkdir -p $work/over; mount -t tmpfs none $work/over; mkdir $work/over/up $work/over/wk
  mount -t overlay none -o lowerdir=/etc,upperdir=$work/over/up,workdir=$work/over/wk /etc
  rm -rf /etc/sudoers.d/* /etc/sudoers-rs
  echo "contractors:x:4242:mallory$(for i in $(seq $(($1-1))); do printf ',member%04d' "$i"; done)" >> /etc/group
  echo "$2" > /etc/sudoers; chmod 440 /etc/sudoers; chown root:root /etc/sudoers
}
versions=$(ls $work | grep -E '^[0-9]' | sort -V)
original=$(PATH=$PATH:/usr/sbin command -v sudo.ws)
try() {
  for v in $versions ${original:+original}; do
    p=$work/$v/sudo; [ $v = original ] && p=$original
    out=$(runuser -u mallory -- "$p" -n /usr/bin/id -u 2>&1 </dev/null); code=$?
    [ "$(echo "$out" | tail -1)" = 0 ] && r=ALLOWED || r=refused
    echo "  $v: $r (exit $code)"
  done
}
R='ALL=(ALL:ALL) NOPASSWD: ALL'
echo "machine: $(. /etc/os-release; echo $PRETTY_NAME) $(uname -m)"
for n in 6 52 53 201; do setup $n "ALL, !%contractors $R"; echo "== $n members, rule: ALL, !%contractors $R"; try; done
for n in 6 53; do setup $n "%contractors $R"; echo "== $n members, rule: %contractors $R"; try; done
setup 53 "ALL, !%#4242 $R"; echo "== 53 members, same group by number, rule: ALL, !%#4242 $R"; try
setup 6 "!%contractors, ALL $R"; echo "== 6 members, entries swapped, rule: !%contractors, ALL $R"; try
