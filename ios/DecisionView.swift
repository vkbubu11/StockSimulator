import SwiftUI
import WidgetKit

struct DecisionView: View {
    @State private var connection = Connection.saved()
    @State private var feed = Feed()
    @State private var candidates = ScreenFeed<Candidates>()
    @State private var portfolio = ScreenFeed<PaperPortfolio>()
    @State private var page = Page.decision
    @State private var refreshID = UUID()
    @Environment(\.scenePhase) private var phase
    private enum Page: String, CaseIterable {
        case decision = "Döntés", candidates = "Jelöltek", portfolio = "Próbaszámla"
    }
    @State private var address = "https://"
    @State private var code = ""
    @State private var problem: String?
    @State private var now = Date()
    private let clock = Timer.publish(every: 30, on: .main, in: .common).autoconnect()

    var body: some View {
        Group {
            if let connection {
                Picker("Nézet", selection: $page) {
                    ForEach(Page.allCases, id: \.self) { Text($0.rawValue).tag($0) }
                }
                .task(id: refreshID) { await refresh() }
                .onChange(of: phase) { _, state in
                    guard state == .active else { return }
                    now = Date()
                    endIfExpired()
                    if self.connection != nil { refreshID = UUID() }
                }
                .onReceive(clock) {
                    now = $0
                    endIfExpired()
                }
                switch page {
                case .decision:
                    if let answer = feed.answer { result(answer) }
                case .candidates:
                    if let answer = candidates.answer { list(answer) }
                case .portfolio:
                    if let answer = portfolio.answer { account(answer) }
                }
                Section {
                    if let fault = currentFault { Text(fault.text).foregroundStyle(.orange) }
                    if feed.answer == nil && feed.fault == nil { ProgressView() }
                    Button("Frissítés") { refreshID = UUID() }
                    Button("Kijelentkezés", role: .destructive) { signOut(connection) }
                }
            } else {
                signIn
            }
        }
    }

    private var signIn: some View {
        Section("Kapcsolódás a számítógéphez") {
            if let fault = feed.fault { Text(fault.text).foregroundStyle(.orange) }
            TextField("Cím", text: $address)
                .keyboardType(.URL).textInputAutocapitalization(.never).autocorrectionDisabled()
            SecureField("Belépési kód", text: $code)
            if let problem { Text(problem).foregroundStyle(.red) }
            Button("Belépés") {
                guard let url = serverAddress(address) else { problem = "Https címet adj meg."; return }
                let new = Connection(address: url, code: code.trimmingCharacters(in: .whitespacesAndNewlines))
                guard new.save() else { problem = "A kód nem menthető a kulcstartóba."; return }
                code = ""
                problem = nil
                clearScreens()
                connection = new
                refreshID = UUID()
            }.disabled(code.isEmpty)
        }
    }

    @ViewBuilder private func result(_ answer: Answer<Decision>) -> some View {
        let current = answer.isCurrent(at: now)
        Section("Próbakereskedés · " + (answer.data?.day ?? "nincs döntés")) {
            if !current { Label("Elavult vagy hiányzó adat. Vételi jelzés nem adható.", systemImage: "clock.badge.exclamationmark") }
            if current, let d = answer.data, d.action == "buy", let ticker = d.ticker {
                Text("Új próbavétel · " + ticker).font(.title2.bold())
                if let entry = d.entry { LabeledContent("Tervezett nyitás", value: entry) }
                if let target = d.indicativeTarget {
                    LabeledContent("Indikatív célár · nettó +10%", value: target.formatted(.number.precision(.fractionLength(2))) + " USD")
                }
                if let deadline = d.deadline { LabeledContent("Lejárat", value: deadline) }
            }
            if let warning = answer.warning { Label(warning, systemImage: "exclamationmark.triangle").foregroundStyle(.orange) }
            // The explanation of an expired purchase would still read like a signal.
            if let message = answer.message, current || answer.data?.action != "buy" { Text(message) }
            if let updated = answer.updated { LabeledContent("Utolsó frissítés", value: updated.formatted(date: .abbreviated, time: .shortened)) }
            if let until = answer.validUntil { LabeledContent("Érvényes", value: until.formatted(date: .abbreviated, time: .shortened)) }
            Text("Forrás: \(answer.source) · Stratégia: \(answer.strategyId.prefix(12))").font(.caption)
            Text("A 90%-os találati arány nem igazolt. Ez a nézet nem küld megbízást.").font(.caption)
        }
    }

    private var currentFault: Fault? {
        switch page {
        case .decision: return feed.fault
        case .candidates: return candidates.fault
        case .portfolio: return portfolio.fault
        }
    }

    @ViewBuilder private func details<T: Decodable>(_ answer: Answer<T>) -> some View {
        if !answer.isCurrent(at: now) {
            Label("Elavult vagy hiányzó adat", systemImage: "clock.badge.exclamationmark")
        }
        if let warning = answer.warning { Label(warning, systemImage: "exclamationmark.triangle").foregroundStyle(.orange) }
        if let message = answer.message { Text(message) }
        if let updated = answer.updated { LabeledContent("Frissítve", value: updated.formatted(date: .abbreviated, time: .shortened)) }
        if let until = answer.validUntil { LabeledContent("Érvényes", value: until.formatted(date: .abbreviated, time: .shortened)) }
        Text("Forrás: \(answer.source) · Stratégia: \(answer.strategyId.prefix(12))").font(.caption)
    }

    @ViewBuilder private func list(_ answer: Answer<Candidates>) -> some View {
        Section("Előszűrés · " + (answer.data?.day ?? "nincs adat")) {
            details(answer)
            if let data = answer.data {
                if answer.isCurrent(at: now) {
                    Text(data.signalDescription).font(.subheadline.bold())
                }
                if data.items.isEmpty { Text("Egyetlen részvény sem felelt meg a szűrőknek.") }
                ForEach(data.items, id: \.ticker) { item in
                    VStack(alignment: .leading) {
                        Text(item.ticker).bold()
                        if let close = item.close { Text("Záróár: " + close.formatted(.currency(code: "USD"))) }
                        if let rank = item.rank { Text("Pontszám: " + rank.formatted(.number.precision(.fractionLength(3)))) }
                    }
                }
            }
        }
    }

    @ViewBuilder private func account(_ answer: Answer<PaperPortfolio>) -> some View {
        Section("Próbaszámla · " + (answer.data?.day ?? "nincs adat")) {
            details(answer)
            if let data = answer.data {
                if let p = answer.visiblePosition(at: now) {
                    switch p.status {
                    case .planned: Text("Tervezett próbavétel · " + p.ticker).bold()
                    case .unconfirmed: Text("Nem igazolt teljesülés · " + p.ticker).bold()
                    case .held: Text("Naplózott pozíció · " + p.ticker).bold()
                    }
                    LabeledContent(p.status == .held ? "Nyitás" : "Tervezett nyitás", value: p.entry)
                    LabeledContent("Lejárat", value: p.deadline)
                    if let target = p.target { LabeledContent("Célár", value: target.formatted(.currency(code: "USD"))) }
                } else if data.position == nil && answer.isCurrent(at: now) {
                    Text("Nincs nyitott próbapozíció.")
                }
                LabeledContent("Lezárt ügyletek", value: String(data.closed))
                LabeledContent("Célárat elért", value: String(data.reached))
                LabeledContent("Ismeretlen kimenet", value: String(data.unknown))
            }
        }
    }

    private func refresh() async {
        guard let used = connection else { return }
        let id = refreshID
        let d = feed.start(), c = candidates.start(), p = portfolio.start()
        async let decisionReply = used.fetch("decision", as: Decision.self)
        async let candidateReply = used.fetch("candidates", as: Candidates.self)
        async let accountReply = used.fetch("portfolio", as: PaperPortfolio.self)
        let replies = await (decisionReply, candidateReply, accountReply)
        guard !Task.isCancelled, refreshID == id, connection == used else { return }
        feed.finish(d, replies.0)
        candidates.finish(c, replies.1)
        portfolio.finish(p, replies.2)
        now = Date()
        endIfExpired()
        if connection != nil { publish(feed.answer?.widgetStamp) }
    }

    private func publish(_ stamp: DecisionStamp?) {
        guard let file = DecisionStamp.location else { return }
        do {
            try DecisionStamp.store(stamp, at: file)
        } catch {
            try? DecisionStamp.store(nil, at: file)
        }
        WidgetCenter.shared.reloadTimelines(ofKind: "StockSummary")
    }

    private func clearScreens() {
        feed.signOut()
        candidates.signOut()
        portfolio.signOut()
        page = .decision
        publish(nil)
    }

    private func endIfExpired() {
        feed.expire(at: now)
        candidates.expire(at: now)
        portfolio.expire(at: now)
        guard connection != nil, let fault = [feed.fault, candidates.fault, portfolio.fault]
            .compactMap({ $0 }).first(where: { $0.endsSession }) else { return }
        Connection.forget()
        clearScreens()
        let request = feed.start()
        feed.finish(request, .failure(fault))
        connection = nil
    }

    private func signOut(_ old: Connection) {
        Connection.forget()
        clearScreens()
        connection = nil
        Task { await old.end() }
    }
}
