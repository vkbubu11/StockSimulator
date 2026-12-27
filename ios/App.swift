import SwiftUI
import Charts

@main
struct StockSimulatorApp: App {
    @State private var route = Route()
    private let archive = Bundle.main.url(forResource: "History", withExtension: "json")
        .flatMap { try? History.load($0) }

    var body: some Scene {
        WindowGroup {
            NavigationStack {
                Form {
                    Picker("Munkaterület", selection: $route.area) {
                        ForEach(Area.allCases, id: \.self) { Text($0.title).tag($0) }
                    }
                    if route.area == .calculator {
                        Calculator()
                    } else if route.area == .decision {
                        DecisionView()
                    } else if let archive {
                        ArchiveView(route: $route, archive: archive)
                    } else {
                        Text("A mentett adatok nem olvashatók.")
                    }
                }
                .navigationTitle(route.area.title)
                .navigationBarTitleDisplayMode(.inline)
            }
            .onOpenURL { url in
                route = Route.parse(url)
                #if STOCK_ROUTE_TEST && targetEnvironment(simulator)
                // Report only parsed, allowlisted values to the disposable simulator test.
                let file = FileManager.default.temporaryDirectory.appendingPathComponent("stock-route.txt")
                let line = "\(ProcessInfo.processInfo.processIdentifier) \(route.area.rawValue) \(route.strategy.rawValue) \(route.symbol)"
                try? line.write(to: file, atomically: true, encoding: .utf8)
                #endif
            }
        }
    }
}

struct Calculator: View {
    @State private var price = 100.0
    @State private var percent = 10.0
    var body: some View {
        Section("Bruttó célár") {
            LabeledContent("Belépési ár") {
                TextField("Ár", value: $price, format: .number).keyboardType(.decimalPad)
            }
            Stepper("Cél +\(Int(percent))%", value: $percent, in: 1...100)
            if price > 0 && (price * 2).isFinite {
                Text((price * (1 + percent / 100)).formatted(.number.precision(.fractionLength(2))))
                    .font(.title.monospacedDigit())
            }
        }
    }
}

struct ArchiveView: View {
    @Binding var route: Route
    let archive: [String: History]
    @State private var period = "main"
    var key: String { period + "-" + route.strategy.rawValue }

    var body: some View {
        Section("Mentett adatok · StockSimulator.html") {
            Picker("Stratégia", selection: $route.strategy) {
                ForEach(Strategy.allCases, id: \.self) { Text($0.name).tag($0) }
            }
            Picker("Időszak", selection: $period) {
                Text("2016–2026").tag("main")
                Text("Korábbi").tag("early")
            }
        }
        if let h = archive[key], let last = h.days.last {
            switch route.area {
            case .results:
                Section("Zárás · " + last.date) {
                    LabeledContent("Hozam", value: (last.equity - 1).formatted(.percent))
                    LabeledContent("Ügyletek", value: String(h.trades.count))
                    LabeledContent("Célárat elért", value: String(h.trades.filter(\.target).count))
                    Chart(h.days, id: \.date) { day in
                        LineMark(x: .value("Nap", day.date), y: .value("Tőke", day.equity))
                    }.chartXAxis(.hidden).frame(height: 180)
                    Text("Kezdőtőke 1 · " + h.days[0].date + " – " + last.date)
                }
            case .search, .targets:
                Section("Történeti belépések · nincs élő ár") {
                    TextField("Részvénykód", text: $route.symbol)
                        .textInputAutocapitalization(.characters).autocorrectionDisabled()
                    let rows = h.trades.reversed().filter {
                        route.symbol.isEmpty || $0.symbol.hasPrefix(route.symbol.uppercased())
                    }
                    if rows.isEmpty { Text("Nincs találat a mentett ügyletek között.") }
                    ForEach(Array(rows.prefix(50).enumerated()), id: \.offset) { _, t in
                        VStack(alignment: .leading) {
                            Text(t.symbol + " · " + t.entry).bold()
                            Text("Belépés \(t.price, specifier: "%.2f")")
                            if route.area == .targets {
                                Text("+5%  \(t.price * 1.05, specifier: "%.2f")  ·  +10%  \(t.price * 1.1, specifier: "%.2f")")
                            } else {
                                Text("Zárás " + t.exit + " · " + t.gross.formatted(.percent))
                            }
                        }
                    }
                    if rows.count > 50 { Text("A legutóbbi 50 találat látható.") }
                }
            case .simulation, .backtest:
                Experiment(history: h, replay: route.area == .simulation)
                    .id(key + route.area.rawValue)
            default: EmptyView()
            }
        } else { Text("Hiányzó idősor") }
    }
}

struct Experiment: View {
    let history: History
    let replay: Bool
    @State private var start = 0
    @State private var end: Int
    @State private var index = 0
    @State private var playing = false
    @State private var speed = 1
    @State private var fee = 10
    @Environment(\.scenePhase) private var phase

    init(history: History, replay: Bool) {
        self.history = history
        self.replay = replay
        _end = State(initialValue: history.days.count - 1)
    }

    var body: some View {
        let days = history.days
        Section("Tőzsdenapok") {
            Picker("Kezdés", selection: $start) {
                ForEach(0...end, id: \.self) { Text(days[$0].date) }
            }.pickerStyle(.navigationLink)
            Picker("Vége", selection: $end) {
                ForEach(start..<days.count, id: \.self) { Text(days[$0].date) }
            }.pickerStyle(.navigationLink)
        }
        .onChange(of: [start, end]) { playing = false; index = start }
        if replay {
            Section(days[index].date) {
                LabeledContent("Tőkeindex", value: days[index].equity.formatted())
                LabeledContent("Nyitott pozíciók", value: String(days[index].positions))
                Picker("Sebesség", selection: $speed) {
                    ForEach([1, 2, 5, 10], id: \.self) { Text("\($0)×") }
                }.pickerStyle(.segmented)
                Button(playing ? "Szünet" : index == end ? "Újra" : "Lejátszás") {
                    if index == end { index = start }
                    playing.toggle()
                }.disabled(start == end)
            }
            .onChange(of: phase) { if phase != .active { playing = false } }
            .task(id: playing ? speed : 0) {
                while playing && index < end {
                    do { try await Task.sleep(for: .milliseconds(1000 / speed)) }
                    catch { return }
                    guard !Task.isCancelled, playing, index < end else { return }
                    index += 1
                    if index == end { playing = false }
                }
            }
        } else {
            Section("Azonos összegű kötések próbája") {
                Stepper("Díj oldalanként \(fee) bázispont", value: $fee, in: 0...100)
                if let (count, mean) = history.trial(from: days[start].date,
                    through: days[end].date, fee: Double(fee) / 10000) {
                    LabeledContent("Lezárt kötések", value: String(count))
                    LabeledContent("Átlagos nettó hozam", value: mean.formatted(.percent))
                } else { Text("Nincs teljes ügylet az időszakban.") }
                Text("Csak az időszakon belül nyitott és lezárt mentett kötések. Új jelzések és portfóliókorlátok nélkül.")
            }
        }
    }
}
