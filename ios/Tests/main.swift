import Foundation

let archive = try History.load(URL(fileURLWithPath: "History.json"))
assert(archive.count == 8)
for strategy in Strategy.allCases {
    for period in ["early", "main"] {
        let series = archive[period + "-" + strategy.rawValue]!
        assert(zip(series.days, series.days.dropFirst()).allSatisfy { $0.date < $1.date })
        let first = series.days.first!.date
        assert(series.trial(from: first, through: first, fee: 0) == nil)
        let end = series.days.last!.date
        let full = series.trial(from: first, through: end, fee: 0)!
        assert(full.0 == series.trades.count)
        assert(series.trial(from: first, through: end, fee: 0.001)!.1 < full.1)
    }
    for area in Area.allCases {
        let route = Route(area: area, strategy: strategy, symbol: "BRK.B")
        assert(Route.parse(route.url) == route)
    }
}
for path in ["unknown", "decision?strategy=foo", "search?symbol=X&symbol=Y", "backtest/foo", "search?symbol=%2F"] {
    assert(Route.parse(URL(string: "stocksimulator://" + path)!) == Route())
}
print("8 histories, 28 routes, invalid links and fee checks OK")
