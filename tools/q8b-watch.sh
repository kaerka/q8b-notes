#!/usr/bin/env bash
# Usage: ./q8b-watch.sh [seconds] [logfile]   Ctrl+C prints a summary.
S=${SYSROOT:-}/sys
INT=${1:-2}; LOG=${2:-q8b-$(date +%H%M%S).csv}
for d in "$S"/class/hwmon/hwmon*; do
  case "$(cat "$d/name" 2>/dev/null)" in
    system_power) P=$d ;;
    adp12v_hwmon) A=$d ;;
  esac
done
[ -n "$P" ] || { echo "system_power sensor not found" >&2; exit 1; }
rd() { cat "$1" 2>/dev/null || echo 0; }
summary() {
  echo
  awk -F, 'NR>1 {n++; w[n]=$5; t[n]=$1; s+=$5; if($5>m)m=$5; if(n==1||$5<l)l=$5
                 if(n==1||$3<v)v=$3; if($6>c)c=$6}
    END {if(!n)exit
      for(i=n;i>0&&t[i]>t[n]-60;i--){r+=w[i];k++}
      printf "samples %d | W min %.2f avg %.2f peak %.2f last-60s %.2f | lowest system V %.3f | max C %.1f\n",n,l,s/n,m,r/k,v,c}' "$LOG"
  echo "saved: $LOG"; exit 0
}
trap summary INT TERM
echo "epoch,time,sys_V,sys_A,sys_W,max_C,adapter_V,MHz" > "$LOG"
printf '%-8s %8s %8s %8s %6s %8s  %s\n' TIME SYS_V SYS_A SYS_W MAX_C ADAPT_V MHZ
while :; do
  mhz=$(cat "$S"/devices/system/cpu/cpufreq/policy*/scaling_cur_freq 2>/dev/null | awk '{printf "%s%d",(NR>1?" ":""),$1/1000}')
  tc=$(cat "$S"/class/thermal/thermal_zone*/temp 2>/dev/null | sort -n | tail -1)
  line=$(echo "$(rd "$P/in0_input") $(rd "$P/curr1_input") $(rd "$P/power1_input") ${tc:-0} $(rd "$A/in1_input")" |
    awk -v e="$(date +%s)" -v t="$(date +%T)" -v f="$mhz" '{printf "%s,%s,%.3f,%.3f,%.3f,%.1f,%.3f,%s",e,t,$1/1e3,$2/1e3,$3/1e6,$4/1e3,$5/1e3,f}')
  echo "$line" >> "$LOG"
  echo "$line" | awk -F, '{printf "%-8s %8s %8s %8s %6s %8s  %s\n",$2,$3,$4,$5,$6,$7,$8}'
  sleep "$INT"
done
