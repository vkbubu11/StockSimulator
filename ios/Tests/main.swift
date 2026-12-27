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

func page<T: Decodable>(_ name: String, _ view: String, _ type: T.Type) -> Result<Answer<T>, Fault> {
    let url = URL(fileURLWithPath: "../api/fixtures/" + name + ".json")
    return decodeReply(status: 200, body: try! Data(contentsOf: url), view: view)
}
let picks = try page("candidates", "candidates", Candidates.self).get()
assert(picks.data?.items.map(\.ticker) == ["AAA", "BBB"])
let candidatesURL = URL(fileURLWithPath: "../api/fixtures/candidates.json")
var envelope = try JSONSerialization.jsonObject(with: Data(contentsOf: candidatesURL)) as! [String: Any]
var candidateData = envelope["data"] as! [String: Any]
let days: [(Any, String)] = [(true, "Jelzésnap."), (false, "Ezen a napon a szabály nem vesz."), (NSNull(), "Nem igazolható")]
for (value, label) in days {
    candidateData["signal_day"] = value
    envelope["data"] = candidateData
    let response: Answer<Candidates> = try decodeReply(status: 200, body: JSONSerialization.data(withJSONObject: envelope), view: "candidates").get()
    assert(response.data?.signalDescription.hasPrefix(label) == true)
    assert(response.data?.items.map(\.ticker) == ["AAA", "BBB"])
}
let planned = try page("portfolio_partial", "portfolio", PaperPortfolio.self).get()
assert(planned.warning != nil && planned.visiblePosition(at: evening)?.status == .planned)
assert(planned.visiblePosition(at: opening) == nil)
let held = try page("portfolio_held", "portfolio", PaperPortfolio.self).get()
assert(held.data?.position?.status == .held && held.data?.position?.target == 22.3)
let pendingBuy = try page("portfolio_unconfirmed", "portfolio", PaperPortfolio.self).get()
assert(!pendingBuy.isCurrent(at: opening) && pendingBuy.data?.position?.status == .unconfirmed)
if case .success = page("decision_missing", "portfolio", PaperPortfolio.self) { fatalError("Wrong screen") }
var account = ScreenFeed<PaperPortfolio>()
let request = account.start()
account.signOut()
account.finish(request, .success(held))
assert(account.answer == nil)
let stamp = try limited.get().widgetStamp!
assert(stamp.status(at: evening) == .fresh && stamp.status(at: opening) == .missing)
let end = opening.addingTimeInterval(600)
let short = DecisionStamp(status: .partial, updated: evening, until: opening, signedInUntil: end)
assert(short.changes(after: evening) == [opening, end])
assert(short.status(at: evening) == .partial && short.status(at: opening) == .stale && short.status(at: end) == .missing)
let file = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
try DecisionStamp.store(short, at: file)
assert(DecisionStamp.read(from: file) == short)
let fields = try JSONSerialization.jsonObject(with: Data(contentsOf: file)) as! [String: Any]
assert(Set(fields.keys) == Set(["status", "updated", "until", "signedInUntil"]))
try Data("bad".utf8).write(to: file)
assert(DecisionStamp.read(from: file) == nil)
try DecisionStamp.store(nil, at: file)
assert(!FileManager.default.fileExists(atPath: file.path))
print("Candidates, paper positions, expiry and widget cache checks OK")

var marked = short
marked.notice = DecisionStamp.Notice(message: partial.warning!)
assert(marked.warning(at: evening) == partial.warning)
assert(marked.warning(at: opening) == partial.warning && marked.warning(at: end) == nil)
marked.notice = DecisionStamp.Notice(message: "unexpected private field")
let safeData = try JSONEncoder().encode(marked)
assert(marked.notice == .unverified && !String(decoding: safeData, as: UTF8.self).contains("private"))
print("Three signal_day states, original candidate order and widget warning checks OK")
