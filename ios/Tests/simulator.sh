#!/bin/bash
# Run only on a disposable, freshly booted iPhone simulator with the app installed.
set -euo pipefail
device=${1:?Pass the simulator UDID}
bundle=org.stocksimulator.phone
app_pid() {
  xcrun simctl spawn "$device" launchctl list | awk -v app="UIKitApplication:$bundle[" 'index($3,app)==1 && $1+0>0 {print $1}'
}
open_screen() {
  xcrun simctl openurl "$device" "stocksimulator://$1"
  sleep 4
  pid=$(app_pid)
  if [[ -z "$pid" ]]; then
    echo "No live app after opening $1" >&2
    exit 1
  fi
  echo "Opened $1 (pid $pid)"
}
# The first URL must launch the app. Later URLs must reuse the live process.
test -z "$(app_pid)"
open_screen 'simulation?strategy=base'
cold=$pid
for screen in 'search?symbol=MDGL' 'targets?symbol=BRK.B' calculator backtest decision unknown results; do
  open_screen "$screen"
  test "$pid" = "$cold"
done
