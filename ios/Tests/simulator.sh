#!/bin/bash
# Disposable iPhone simulator, app installed with STOCK_ROUTE_TEST defined.
set -euo pipefail
device=${1:?Pass the simulator UDID}
bundle=org.stocksimulator.phone
data=$(xcrun simctl get_app_container "$device" "$bundle" data)
report="$data/tmp/stock-route.txt"
cold=""
open_screen() {
  local url=$1 expected=$2 pid area strategy symbol
  rm -f "$report"
  echo "Opening $url"
  xcrun simctl openurl "$device" "stocksimulator://$url"
  for ((n=0; n<90; n++)); do
    if [[ -s "$report" ]]; then
      read -r pid area strategy symbol <<< "$(cat "$report")"
      echo "Received $area $strategy $symbol (pid $pid)"
      [[ "$pid" =~ ^[0-9]+$ && "$area $strategy${symbol:+ $symbol}" == "$expected" ]]
      if [[ -z "$cold" ]]; then cold=$pid; fi
      [[ "$pid" == "$cold" ]]
      return
    fi
    sleep 1
  done
  echo "Missing route acknowledgement for $url" >&2
  xcrun simctl spawn "$device" launchctl list | grep -i stocksimulator || true
  exit 1
}
xcrun simctl terminate "$device" "$bundle" >/dev/null 2>&1 || true
open_screen 'simulation?strategy=base' 'simulation base'
open_screen 'search?symbol=MDGL' 'search adaptive30 MDGL'
open_screen 'targets?symbol=BRK.B' 'targets adaptive30 BRK.B'
for area in calculator backtest decision; do
  open_screen "$area" "$area adaptive30"
done
open_screen unknown 'results adaptive30'
open_screen 'results?strategy=fixed30' 'results fixed30'
rm -f "$report"
