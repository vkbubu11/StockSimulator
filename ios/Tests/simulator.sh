#!/bin/bash
# Use a dedicated simulator. The test target opens real URLs and checks the resulting UI.
set -euo pipefail
device=${1:?Pass the simulator UDID}
xcodebuild test -project StockSimulator.xcodeproj -scheme StockRoutes \
  -configuration Debug -destination "platform=iOS Simulator,id=$device" \
  -parallel-testing-enabled NO -only-testing:StockRoutes/RouteUITests \
  SWIFT_ACTIVE_COMPILATION_CONDITIONS=STOCK_ROUTE_TEST \
  "${@:2}"
