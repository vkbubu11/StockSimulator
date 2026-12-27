import Foundation

enum Area: String, CaseIterable, Sendable {
    case results, simulation, calculator, search, targets, backtest, decision
    var title: String {
        switch self {
        case .results: return "Eredménytár"
        case .simulation: return "Szimuláció"
        case .calculator: return "Célárszámítás"
        case .search: return "Részvénykereső"
        case .targets: return "5–10%-os célárak"
        case .backtest: return "Új visszateszt"
        case .decision: return "Napi döntés"
        }
    }
}

enum Strategy: String, CaseIterable, Sendable {
    case adaptive30, base, adaptive, fixed30
    var name: String {
        switch self {
        case .adaptive30: return "Adaptive 30"
        case .base: return "Shield 60"
        case .adaptive: return "Adaptive 20"
        case .fixed30: return "Fix 30"
        }
    }
}

struct Route: Equatable {
    var area: Area = .results
    var strategy: Strategy = .adaptive30
    var symbol = ""

    var url: URL {
        var c = URLComponents()
        c.scheme = "stocksimulator"
        c.host = area.rawValue
        c.queryItems = [URLQueryItem(name: "strategy", value: strategy.rawValue),
                        URLQueryItem(name: "symbol", value: symbol)]
        return c.url!
    }

    static func parse(_ url: URL) -> Route {
        guard let c = URLComponents(url: url, resolvingAgainstBaseURL: false),
              c.scheme == "stocksimulator", c.user == nil, c.password == nil,
              c.port == nil, c.path.isEmpty, c.fragment == nil,
              let area = Area(rawValue: c.host ?? "") else { return Route() }
        var result = Route(area: area)
        var seen = Set<String>()
        for item in c.queryItems ?? [] {
            guard seen.insert(item.name).inserted, let value = item.value else { return Route() }
            switch item.name {
            case "strategy":
                guard let strategy = Strategy(rawValue: value) else { return Route() }
                result.strategy = strategy
            case "symbol":
                guard value.count <= 12, value.allSatisfy({
                    $0.isASCII && ($0.isLetter || $0.isNumber || ".-".contains($0))
                }) else { return Route() }
                result.symbol = value.uppercased()
            default: return Route()
            }
        }
        return result
    }
}

struct Day: Decodable {
    let date: String
    let equity: Double
    let positions: Int
}

struct Trade: Decodable {
    let symbol, entry: String
    let price: Double
    let exit: String
    let gross: Double
    let target: Bool
}

struct History: Decodable {
    let days: [Day]
    let trades: [Trade]

    static func load(_ file: URL) throws -> [String: History] {
        try JSONDecoder().decode([String: History].self, from: Data(contentsOf: file))
    }

    // Equal nominal position size. No compounding or partial exits.
    func trial(from: String, through: String, fee: Double) -> (Int, Double)? {
        let closed = trades.filter { $0.entry >= from && $0.exit <= through }
        guard !closed.isEmpty else { return nil }
        let sum = closed.reduce(0.0) { $0 + (1 + $1.gross) * (1 - fee) / (1 + fee) - 1 }
        return (closed.count, sum / Double(closed.count))
    }
}

// No account identifiers, symbols, messages, credentials or trading actions cross the app boundary.
struct DecisionStamp: Codable, Equatable {
    enum Status: String, Codable { case fresh, partial, stale, missing }
    // Only local warning codes may be shared. Never persist free text from the server.
    enum Notice: String, Codable {
        case incomplete, unverified
        init(message: String) {
            self = message == Notice.incomplete.text ? .incomplete : .unverified
        }
        var text: String {
            switch self {
            case .incomplete: return "Hiányos lista; a rangsor nem teljes."
            case .unverified: return "Az előszűrés lefedettsége nem igazolható."
            }
        }
    }
    let status: Status
    let updated: Date?
    let until: Date
    let signedInUntil: Date
    var notice: Notice? = nil

    func warning(at date: Date) -> String? {
        guard status(at: date) != .missing else { return nil }
        return notice?.text ?? (status == .partial ? Notice.unverified.text : nil)
    }

    func status(at date: Date) -> Status {
        if date >= signedInUntil { return .missing }
        if status == .missing || status == .stale { return status }
        return date < until ? status : .stale
    }

    func changes(after date: Date) -> [Date] {
        let times = [until, signedInUntil].filter { $0 > date && $0 <= signedInUntil }
        return Set(times).sorted()
    }

    #if os(iOS)
    static var location: URL? {
        guard let id = Bundle.main.bundleIdentifier else { return nil }
        let app = Bundle.main.bundleURL.pathExtension == "appex" ? String(id.dropLast(".summary".count)) : id
        return FileManager.default.containerURL(forSecurityApplicationGroupIdentifier: "group." + app)?
            .appendingPathComponent("decision-status-v1.json")
    }
    #endif

    static func read(from file: URL) -> DecisionStamp? {
        guard let data = try? Data(contentsOf: file) else { return nil }
        return try? JSONDecoder().decode(Self.self, from: data)
    }

    static func store(_ value: DecisionStamp?, at file: URL) throws {
        if let value {
            try JSONEncoder().encode(value).write(to: file, options: .atomic)
        } else if FileManager.default.fileExists(atPath: file.path) {
            try FileManager.default.removeItem(at: file)
        }
    }
}
