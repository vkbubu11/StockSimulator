import AppIntents
import WidgetKit
import SwiftUI

extension Area: AppEnum {
    static var typeDisplayRepresentation: TypeDisplayRepresentation = "Munkaterület"
    static var caseDisplayRepresentations: [Area: DisplayRepresentation] = [
        .results: "Eredménytár", .simulation: "Szimuláció", .calculator: "Célárszámítás",
        .search: "Részvénykereső", .targets: "5–10%-os célárak",
        .backtest: "Új visszateszt", .decision: "Napi döntés"
    ]
}

extension Strategy: AppEnum {
    static var typeDisplayRepresentation: TypeDisplayRepresentation = "Stratégia"
    static var caseDisplayRepresentations: [Strategy: DisplayRepresentation] = [
        .adaptive30: "Adaptive 30", .adaptive: "Adaptive 20",
        .base: "Shield 60", .fixed30: "Fix 30"
    ]
}

struct SettingsIntent: WidgetConfigurationIntent {
    static var title: LocalizedStringResource = "StockSimulator"
    @Parameter(title: "Munkaterület", default: Area.results) var area: Area
    @Parameter(title: "Stratégia", default: Strategy.adaptive30) var strategy: Strategy
    @Parameter(title: "Részvénykód") var symbol: String?
}

struct ArchiveSummary: Decodable {
    let date: String
    let equity: Double
    let count: Int
}

struct Snapshot: TimelineEntry {
    let date: Date
    let route: Route
    let summary: ArchiveSummary?
    var stamp: DecisionStamp? = nil

    var detail: String {
        switch route.area {
        case .decision:
            switch stamp?.status(at: date) ?? .missing {
            case .fresh: return "Friss napló"
            case .partial: return "Hiányos adatok"
            case .stale: return "Elavult adat"
            case .missing: return "Nincs adat"
            }
        case .calculator: return "Bruttó célár"
        case .search, .targets: return route.symbol.isEmpty ? "Mentett belépések" : route.symbol
        case .simulation, .results, .backtest:
            guard let s = summary else { return "Nincs adat" }
            return route.area == .results ? (s.equity - 1).formatted(.percent) : "\(s.count) kötés"
        }
    }
}

struct Provider: AppIntentTimelineProvider {
    func placeholder(in context: Context) -> Snapshot {
        Snapshot(date: Date(), route: Route(), summary: nil)
    }

    func snapshot(for configuration: SettingsIntent, in context: Context) async -> Snapshot {
        let symbol = (configuration.symbol ?? "").trimmingCharacters(in: .whitespacesAndNewlines)
        var route = Route(area: configuration.area, strategy: configuration.strategy)
        if [.search, .targets].contains(route.area) {
            var candidate = route
            candidate.symbol = symbol
            route.symbol = Route.parse(candidate.url).symbol
        }
        if route.area == .decision {
            let stamp = context.isPreview ? nil : DecisionStamp.location.flatMap { DecisionStamp.read(from: $0) }
            return Snapshot(date: Date(), route: route, summary: nil, stamp: stamp)
        }
        let summary = Bundle.main.url(forResource: "Summary", withExtension: "json")
            .flatMap { try? Data(contentsOf: $0) }
            .flatMap { try? JSONDecoder().decode([String: ArchiveSummary].self, from: $0) }
        return Snapshot(date: Date(), route: route, summary: summary?[route.strategy.rawValue])
    }

    func timeline(for configuration: SettingsIntent, in context: Context) async -> Timeline<Snapshot> {
        let entry = await snapshot(for: configuration, in: context)
        let changes = entry.stamp?.changes(after: entry.date) ?? []
        let later = changes.map { Snapshot(date: $0, route: entry.route, summary: nil, stamp: entry.stamp) }
        return Timeline(entries: [entry] + later, policy: .never)
    }
}

struct SummaryView: View {
    @Environment(\.widgetFamily) private var family
    let entry: Snapshot

    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(entry.route.area.title).font(.headline).minimumScaleFactor(0.7)
            if entry.route.area == .decision {
                if let warning = entry.stamp?.warning(at: entry.date) {
                    if entry.stamp?.status(at: entry.date) == .stale {
                        Text("Elavult adat").font(.caption.bold())
                    }
                    Text(warning).font(.caption.bold()).foregroundStyle(.orange)
                        .minimumScaleFactor(0.75).layoutPriority(1)
                } else {
                    Text("Próbakereskedés").font(.caption)
                    Text(entry.detail).font(.subheadline.bold())
                        .foregroundStyle(entry.stamp?.status(at: entry.date) == .fresh ? Color.teal : Color.orange)
                }
                if let stamp = entry.stamp, stamp.status(at: entry.date) != .missing, let updated = stamp.updated {
                    Text(updated.formatted(date: .numeric, time: .shortened)).font(.caption2).minimumScaleFactor(0.75)
                } else {
                    Text("Nyisd meg az appot").font(.caption2)
                }
            } else if entry.route.area == .calculator {
                Text(entry.detail).font(.subheadline.bold())
            } else {
                Text(entry.route.strategy.name).font(.caption)
                Text(entry.detail).font(.subheadline.bold()).foregroundStyle(.teal)
                Text("Archív · " + (entry.summary?.date ?? "hiányzik")).font(.caption2)
            }
            if family != .systemSmall {
                let others = Area.allCases.filter { $0 != entry.route.area }
                let columns = [GridItem(.flexible()), GridItem(.flexible())]
                LazyVGrid(columns: columns, spacing: 6) {
                    ForEach(Array(others.prefix(family == .systemLarge ? 6 : 2)), id: \.self) { area in
                        Link(destination: Route(area: area, strategy: entry.route.strategy,
                                                symbol: entry.route.symbol).url) {
                            Text(area.title).font(.caption.bold()).lineLimit(2)
                                .frame(maxWidth: .infinity, minHeight: 34)
                                .background(.teal.opacity(0.15), in: RoundedRectangle(cornerRadius: 9))
                        }
                    }
                }
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .widgetURL(entry.route.url)
        .containerBackground(for: .widget) { Color(.secondarySystemBackground) }
    }
}

@main
struct StockSummary: Widget {
    var body: some WidgetConfiguration {
        AppIntentConfiguration(kind: "StockSummary", intent: SettingsIntent.self, provider: Provider()) {
            SummaryView(entry: $0)
        }
        .configurationDisplayName("StockSimulator")
        .description("Mentett eredmények és gyors elérés")
        .supportedFamilies([.systemSmall, .systemMedium, .systemLarge])
    }
}
