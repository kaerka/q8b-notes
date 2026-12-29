#!/usr/bin/env bash
# Usage: ./q8b-watch.sh [seconds] [logfile]   Ctrl+C prints a summary.
# max_C is the hottest live sensor (named in hot_zone); cpu_C is the hottest CPU sensor.
# pmc8280c has no ADC channel, so it only reports coarse alarm steps (it can sit at 88 C while cool).
# It is left out of max_C and logged as pmc_C.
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
                 if(n==1||$3<v)v=$3; if($6>c){c=$6;z=$10}; if($9>u)u=$9}
    END {if(!n)exit
      for(i=n;i>0&&t[i]>t[n]-60;i--){r+=w[i];k++}
      printf "samples %d | W min %.2f avg %.2f peak %.2f last-60s %.2f | lowest system V %.3f | max C %.1f (%s) | CPU max C %.1f\n",n,l,s/n,m,r/k,v,c,z,u}' "$LOG"
  echo "saved: $LOG"; exit 0
}
trap summary INT TERM
echo "epoch,time,sys_V,sys_A,sys_W,max_C,adapter_V,MHz,cpu_C,hot_zone,pmc_C" > "$LOG"
printf '%-8s %8s %8s %8s %6s %6s %8s  %-10s %s\n' TIME SYS_V SYS_A SYS_W MAX_C CPU_C ADAPT_V MHZ HOT_ZONE
while :; do
  mhz=$(cat "$S"/devices/system/cpu/cpufreq/policy*/scaling_cur_freq 2>/dev/null | awk '{printf "%s%d",(NR>1?" ":""),$1/1000}')
  read -r tc cpu pmc zone < <(for z in "$S"/class/thermal/thermal_zone*; do
      echo "$(cat "$z/temp" 2>/dev/null || echo 0) $(cat "$z/type" 2>/dev/null)"
    done | awk '$2=="pmc8280c-thermal" {p=$1; next} $1>m {m=$1; z=$2} $2~/^cpu/ && $1>c {c=$1} END {print m+0, c+0, p+0, z}')
  line=$(echo "$(rd "$P/in0_input") $(rd "$P/curr1_input") $(rd "$P/power1_input") ${tc:-0} $(rd "$A/in1_input")" |
    awk -v e="$(date +%s)" -v t="$(date +%T)" -v f="$mhz" -v c="${cpu:-0}" -v z="$zone" -v p="${pmc:-0}" '{printf "%s,%s,%.3f,%.3f,%.3f,%.1f,%.3f,%s,%.1f,%s,%.1f",e,t,$1/1e3,$2/1e3,$3/1e6,$4/1e3,$5/1e3,f,c/1e3,z,p/1e3}')
  echo "$line" >> "$LOG"
  echo "$line" | awk -F, '{printf "%-8s %8s %8s %8s %6s %6s %8s  %-10s %s\n",$2,$3,$4,$5,$6,$9,$7,$8,$10}'
  sleep "$INT"
done
