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

func fixture(_ name: String, status: Int = 200) -> Result<Answer<Decision>, Fault> {
    interpret(status: status, body: try! Data(contentsOf: URL(fileURLWithPath: "../api/fixtures/" + name + ".json")))
}
let evening = ISO8601DateFormatter().date(from: "2027-01-05T00:30:00Z")!
let opening = ISO8601DateFormatter().date(from: "2027-01-05T14:30:00Z")!
let buy = try fixture("decision_buy").get()
assert(buy.data?.ticker == "AAA" && buy.isCurrent(at: evening) && !buy.isCurrent(at: opening))
let partial = try fixture("decision_partial").get()
assert(partial.isCurrent(at: evening) && partial.warning != nil && buy.warning == nil)
for name in ["decision_expired", "decision_stale", "decision_missing"] {
    let old = try fixture(name).get()
    assert(!old.isCurrent(at: evening) && old.data?.ticker == nil)
}
func fault(_ result: Result<Answer<Decision>, Fault>) -> Fault? {
    if case .failure(let f) = result { return f }
    return nil
}
assert(fault(fixture("error_expired", status: 401)) == .expired)
assert(fault(fixture("error_unauthorized", status: 401)) == .unauthorized)
assert(fault(fixture("decision_buy", status: 500)) == .server)

var feed = Feed()
let slow = feed.start(), quick = feed.start()
feed.finish(quick, fixture("decision_none"))
feed.finish(slow, fixture("decision_buy"))
assert(feed.answer?.data?.action == "none")  // the late, older reply is dropped
feed.finish(feed.start(), .failure(.offline))
assert(feed.answer != nil && feed.fault == .offline)
let pending = feed.start()
feed.signOut()
feed.finish(pending, fixture("decision_buy"))
assert(feed.answer == nil && feed.fault == nil)  // nothing of the previous account comes back
feed.finish(feed.start(), fixture("decision_buy"))
feed.finish(feed.start(), .failure(.expired))
assert(feed.answer == nil && feed.fault == .expired)

let served = try Data(contentsOf: URL(fileURLWithPath: "../api/fixtures/decision_buy.json"))
var body = try JSONSerialization.jsonObject(with: served) as! [String: Any]
body["session_expires"] = "2027-01-05T14:30:00Z"
let limited = interpret(status: 200, body: try JSONSerialization.data(withJSONObject: body))
feed.finish(feed.start(), limited)
feed.expire(at: evening)
assert(feed.answer != nil)
feed.finish(feed.start(), .failure(.offline))
let late = feed.start()
feed.expire(at: opening)
feed.finish(late, limited)
assert(feed.answer == nil && feed.fault == .expired)  // the sign-in ran out without a network

assert(serverAddress("https://pc.example.ts.net/") != nil && serverAddress("http://127.0.0.1:8520") != nil)
for bad in ["http://192.168.1.2:8520", "https://a:b@pc.example", "https://pc.example/?token=x", "ftp://pc.example", "pc.example", ""] {
    assert(serverAddress(bad) == nil)
}
print("API answers, late replies, sign-out and addresses OK")
