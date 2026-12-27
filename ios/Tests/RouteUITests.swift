import XCTest

#if targetEnvironment(simulator)
final class RouteUITests: XCTestCase {
    @MainActor
    func testColdAndWarmRoutes() throws {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.terminate()
        XCTAssertTrue(app.wait(for: .notRunning, timeout: 15))
        var firstProcess: String?
        let cases = [
            ("simulation?strategy=base", "Szimuláció", "simulation.base."),
            ("search?symbol=MDGL", "Részvénykereső", "search.adaptive30.MDGL"),
            ("targets?symbol=BRK.B", "5–10%-os célárak", "targets.adaptive30.BRK.B"),
            ("calculator", "Célárszámítás", "calculator.adaptive30."),
            ("backtest", "Új visszateszt", "backtest.adaptive30."),
            ("decision", "Napi döntés", "decision.adaptive30."),
            ("unknown", "Eredménytár", "results.adaptive30."),
            ("results?strategy=fixed30", "Eredménytár", "results.fixed30.")
        ]
        for (path, title, route) in cases {
            let url = try XCTUnwrap(URL(string: "stocksimulator://" + path))
            if firstProcess == nil {
                app.open(url)
            } else {
                // XCUIApplication.open launches a new process. Deliver the remaining
                // links through the OS as a widget would, keeping the app alive.
                XCUIDevice.shared.system.open(url)
                let springboard = XCUIApplication(bundleIdentifier: "com.apple.springboard")
                let prompt = springboard.alerts.firstMatch
                if prompt.waitForExistence(timeout: 3) {
                    let appName = NSPredicate(format: "label CONTAINS[c] %@", "StockSimulator")
                    XCTAssertTrue(prompt.staticTexts.matching(appName).firstMatch.exists ||
                                  prompt.label.localizedCaseInsensitiveContains("StockSimulator"))
                    let confirm = prompt.buttons.matching(NSPredicate(format: "label IN %@", ["Open", "Megnyitás"] as NSArray)).firstMatch
                    XCTAssertTrue(confirm.exists)
                    confirm.tap()
                }
            }
            XCTAssertTrue(app.wait(for: .runningForeground, timeout: 90), path)
            XCTAssertTrue(app.navigationBars[title].waitForExistence(timeout: 45), title)
            let prefix = "stock-route." + route + ":"
            let selector = app.descendants(matching: .any)
                .matching(NSPredicate(format: "identifier BEGINSWITH %@", prefix)).firstMatch
            XCTAssertTrue(selector.waitForExistence(timeout: 20), route)
            let process = String(selector.identifier.dropFirst(prefix.count))
            XCTAssertGreaterThan(Int(process) ?? 0, 0)
            if let firstProcess { XCTAssertEqual(process, firstProcess, path) }
            else { firstProcess = process }
            print("Route OK: \(path) -> \(title), pid \(process)")
        }
    }
}
#endif
