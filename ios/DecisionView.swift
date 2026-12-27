import SwiftUI

struct DecisionView: View {
    @State private var connection = Connection.saved()
    @State private var feed = Feed()
    @State private var address = "https://"
    @State private var code = ""
    @State private var problem: String?
    @State private var now = Date()
    private let clock = Timer.publish(every: 30, on: .main, in: .common).autoconnect()

    var body: some View {
        Group {
            if let connection {
                if let answer = feed.answer { result(answer) }
                Section {
                    if let fault = feed.fault { Text(fault.text).foregroundStyle(.orange) }
                    if feed.answer == nil && feed.fault == nil { ProgressView() }
                    Button("Frissítés") { Task { await refresh() } }
                    Button("Kijelentkezés", role: .destructive) { signOut(connection) }
                }
            } else {
                signIn
            }
        }
        .task(id: connection) { await refresh() }
        .onReceive(clock) {
            now = $0
            endIfExpired()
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
                feed.signOut()
                connection = new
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

    private func refresh() async {
        guard let used = connection else { return }
        let request = feed.start()
        let reply = await used.decision()
        feed.finish(request, reply)
        now = Date()
        if connection == used { endIfExpired() }
    }

    private func endIfExpired() {
        feed.expire(at: now)
        guard connection != nil, feed.fault?.endsSession == true else { return }
        Connection.forget()
        connection = nil
    }

    private func signOut(_ old: Connection) {
        Connection.forget()
        feed.signOut()
        connection = nil
        Task { await old.end() }  // without a network the code stays valid on the computer until it expires
    }
}
