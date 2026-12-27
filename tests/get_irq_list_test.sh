#!/bin/bash
# Regression test for get_irq_list() in sbin/common_irq_affinity.sh.
#
# An interface which ethtool cannot resolve (unknown name, or a device with
# no PCI bus-info) must not resolve to any IRQ: get_irq_list has to fail
# instead of returning every line of /proc/interrupts.
#
# The test is hermetic: ethtool and /proc/interrupts are replaced by a
# function and a fixture file, so it runs on any host with bash. On Linux
# it additionally runs get_irq_list against the real ethtool and
# /proc/interrupts.
#
# Run: tests/get_irq_list_test.sh        Exit status: 0 pass, 1 fail.

here=$(cd "$(dirname "$0")" && pwd)
common=$here/../sbin/common_irq_affinity.sh
fixture=$(mktemp)
trap 'rm -f "$fixture"' EXIT

cat > "$fixture" <<'EOT'
           CPU0       CPU1
  9:          1          0   GICv3  nvme0q1
 10:          2          0   GICv3  0000:02:00.0 nvme0q2
 20:          3          0   GICv3  eth7-TxRx-0
 21:          4          0   GICv3  eth7-TxRx-1
 30:          5          0   GICv3  0000:03:00.0 comp0
 31:          6          0   GICv3  0000:03:00.0 async
EOT

# ethtool -i: eth7 and eth9 are known; every other name has no bus-info.
ethtool()
{
	case $2 in
	eth7) echo "bus-info: 0000:01:00.0" ;;
	eth9) echo "bus-info: 0000:03:00.0" ;;
	*) echo "Cannot get driver information: No such device" >&2; return 71 ;;
	esac
}

# Read the fixture instead of /proc/interrupts; BSD grep has no -P.
grep()
{
	local a args=()
	for a in "$@"; do
		case $a in
		-P) a=-E ;;
		/proc/interrupts) a=$fixture ;;
		esac
		args+=("$a")
	done
	command grep "${args[@]}"
}

# shellcheck source=../sbin/common_irq_affinity.sh
source "$common"

fail=0

# expect <interface> <expected IRQ list, "" for failure>
expect()
{
	local name=$1 want=$2 out rc

	out=$(get_irq_list "$name" 2>/dev/null)
	rc=$?
	out=$(echo $out)	# normalize whitespace
	if [ "$out" != "$want" ] || { [ -z "$want" ] && [ "$rc" -eq 0 ]; }; then
		echo "FAIL: get_irq_list $name: rc=$rc irqs='$out', expected irqs='$want'"
		fail=1
	else
		echo "PASS: get_irq_list $name: rc=$rc irqs='$out'"
	fi
}

expect no-such-if0 ""		# no bus-info: must not match every line
expect eth7 "20 21"		# found by interface name in /proc/interrupts
expect eth9 "30"		# found by PCI address, "async" vector excluded

# The same against the real ethtool and /proc/interrupts.
if [ -r /proc/interrupts ] && [ "$(uname -s)" = Linux ]; then
	real=$(bash -c "source '$common'; get_irq_list no-such-if0" 2>/dev/null)
	rc=$?
	if [ -n "$real" ] || [ "$rc" -eq 0 ]; then
		echo "FAIL: real get_irq_list no-such-if0: rc=$rc, $(echo $real | wc -w) IRQ(s) returned"
		fail=1
	else
		echo "PASS: real get_irq_list no-such-if0: rc=$rc, no IRQs"
	fi
fi

exit $fail
