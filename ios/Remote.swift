import Foundation

// Version 1 of the phone API, see api/README.md. Only in the app target: the widget must not see the sign-in code.
struct Answer<Body: Decodable>: Decodable {
    let version: Int
    let state, strategyId, source: String
    let updated, validUntil, sessionExpires: Date?
    let message, warning: String?
    let data: Body?

    func isCurrent(at now: Date) -> Bool {
        guard ["fresh", "partial"].contains(state), let validUntil else { return false }
        return now < validUntil
    }
}

struct Decision: Decodable {
    let day, action, coverage: String
    let ticker, entry, deadline: String?
    let indicativeTarget: Double?
}

enum Fault: Error, Equatable {
    case unauthorized, expired, offline, server
    var text: String {
        switch self {
        case .unauthorized: return "A belépési kód nem érvényes."
        case .expired: return "A belépési kód lejárt. Kérj újat a számítógépen."
        case .offline: return "Nincs kapcsolat a számítógéppel."
        case .server: return "A számítógép válasza nem értelmezhető."
        }
    }
    var endsSession: Bool { self == .unauthorized || self == .expired }
}

func interpret(status: Int, body: Data) -> Result<Answer<Decision>, Fault> {
    struct Refusal: Decodable { let error: String }
    let decoder = JSONDecoder()
    decoder.keyDecodingStrategy = .convertFromSnakeCase
    decoder.dateDecodingStrategy = .iso8601
    if status == 401 {
        let expired = (try? decoder.decode(Refusal.self, from: body))?.error == "expired"
        return .failure(expired ? .expired : .unauthorized)
    }
    guard status == 200, let answer = try? decoder.decode(Answer<Decision>.self, from: body), answer.version == 1 else {
        return .failure(.server)
    }
    return .success(answer)
}

/// What the screen shows. A reply counts only if no newer request or sign-out came after its request.
struct Feed {
    private(set) var answer: Answer<Decision>?
    private(set) var fault: Fault?
    private var latest = 0

    mutating func start() -> Int {
        latest += 1
        return latest
    }

    mutating func finish(_ request: Int, _ result: Result<Answer<Decision>, Fault>) {
        guard request == latest else { return }
        switch result {
        case .success(let new):
            answer = new
            fault = nil
        case .failure(let new):
            fault = new
            if new.endsSession { answer = nil }
        }
    }

    /// The sign-in can run out while the computer is out of reach: its data must go then too.
    mutating func expire(at now: Date) {
        guard let end = answer?.sessionExpires, now >= end else { return }
        latest += 1
        answer = nil
        fault = .expired
    }

    mutating func signOut() {
        latest += 1
        answer = nil
        fault = nil
    }
}

/// HTTPS only, except for the simulator on the same computer.
func serverAddress(_ text: String) -> URL? {
    guard let c = URLComponents(string: text.trimmingCharacters(in: .whitespacesAndNewlines)),
          let host = c.host, !host.isEmpty, c.user == nil, c.password == nil, c.query == nil, c.fragment == nil,
          c.path.isEmpty || c.path == "/",
          c.scheme == "https" || (c.scheme == "http" && ["localhost", "127.0.0.1"].contains(host)) else { return nil }
    return c.url
}

#if canImport(Security)
import Security

private final class NoRedirect: NSObject, URLSessionTaskDelegate {
    func urlSession(_ session: URLSession, task: URLSessionTask, willPerformHTTPRedirection response: HTTPURLResponse,
                    newRequest request: URLRequest, completionHandler: @escaping (URLRequest?) -> Void) {
        completionHandler(nil)  // the code must not follow a redirect to another server
    }
}

struct Connection: Codable, Equatable {
    let address: URL
    let code: String

    private static let item: [String: Any] = [kSecClass as String: kSecClassGenericPassword,
                                              kSecAttrService as String: "org.stocksimulator.api"]

    static func saved() -> Connection? {
        var found: CFTypeRef?
        guard SecItemCopyMatching(item.merging([kSecReturnData as String: true]) { $1 } as CFDictionary, &found) == errSecSuccess,
              let data = found as? Data else { return nil }
        return try? JSONDecoder().decode(Connection.self, from: data)
    }

    func save() -> Bool {
        Connection.forget()
        guard let data = try? JSONEncoder().encode(self) else { return false }
        let new: [String: Any] = [kSecValueData as String: data,
                                  kSecAttrAccessible as String: kSecAttrAccessibleWhenUnlockedThisDeviceOnly]
        return SecItemAdd(Connection.item.merging(new) { $1 } as CFDictionary, nil) == errSecSuccess
    }

    static func forget() { SecItemDelete(item as CFDictionary) }

    private func send(_ path: String, method: String) async throws -> (Data, URLResponse) {
        var request = URLRequest(url: address.appendingPathComponent(path), timeoutInterval: 15)
        request.httpMethod = method
        request.setValue("Bearer " + code, forHTTPHeaderField: "Authorization")
        let session = URLSession(configuration: .ephemeral, delegate: NoRedirect(), delegateQueue: nil)  // nothing is cached on disk
        defer { session.finishTasksAndInvalidate() }
        return try await session.data(for: request)
    }

    func decision() async -> Result<Answer<Decision>, Fault> {
        guard let (body, response) = try? await send("v1/decision", method: "GET") else { return .failure(.offline) }
        return interpret(status: (response as? HTTPURLResponse)?.statusCode ?? 0, body: body)
    }

    func end() async { _ = try? await send("v1/session", method: "DELETE") }
}
#endif
