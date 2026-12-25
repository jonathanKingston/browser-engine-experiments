// Loads one page in the system's WebKit, the engine Safari uses, and reports what it holds.
//
//   webview URL SCREENSHOT MEASURE.js [--proxy PORT] [--observe FILE] [--limit SECONDS] [--settle SECONDS]
//           [--act FILE] [--size WIDTHxHEIGHT]
//
// --act runs a script on the loaded page, and waits once more before the page is measured.
//
// Safari can only take a proxy from the system's settings, which would affect every other
// program. A web view takes its own. The window stays behind the others and never gets focus.
import AppKit
import CryptoKit
import Network
import WebKit

var options = ["--limit": "30", "--settle": "3"]
var places: [String] = []
var words = CommandLine.arguments.dropFirst().makeIterator()
while let word = words.next() {
    if word.hasPrefix("--") { options[word] = words.next() } else { places.append(word) }
}
guard places.count == 3, let address = URL(string: places[0]) else {
    FileHandle.standardError.write(Data("usage: webview URL SCREENSHOT MEASURE.js [options]\n".utf8))
    exit(2)
}
let sides = (options["--size"] ?? "1280x800").split(separator: "x").compactMap { Double($0) }
let size = NSSize(width: sides[0], height: sides[1])
// Otherwise macOS may slow down a program whose window is out of sight, and with it any timing.
let activity = ProcessInfo.processInfo.beginActivity(options: [.userInitiated, .latencyCritical], reason: "Loading a page")

final class Loader: NSObject, WKNavigationDelegate, WKUIDelegate {
    var failure: String?
    var finished = false
    var crashed = false

    func webView(_ view: WKWebView, didFinish navigation: WKNavigation!) { finished = true }
    func webView(_ view: WKWebView, didFail navigation: WKNavigation!, withError error: Error) { fail(error) }
    func webView(_ view: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
        fail(error)
    }
    func webViewWebContentProcessDidTerminate(_ view: WKWebView) { crashed = true }
    func fail(_ error: Error) {
        // A page that navigates again while loading cancels the first navigation.
        if (error as NSError).code != NSURLErrorCancelled { failure = error.localizedDescription }
    }
    // The proxy signs its own certificates. Only accept them when there is a proxy.
    func webView(_ view: WKWebView, respondTo challenge: URLAuthenticationChallenge)
        async -> (URLSession.AuthChallengeDisposition, URLCredential?) {
        guard options["--proxy"] != nil, let trust = challenge.protectionSpace.serverTrust else {
            return (.performDefaultHandling, nil)
        }
        return (.useCredential, URLCredential(trust: trust))
    }
    // Without these, a page that uses WebCrypto makes WebKit ask for a key in the user's keychain, which shows a
    // prompt and stops the page. WebKit asks its host first. This key lasts as long as this program.
    let key = SymmetricKey(size: .bits128).withUnsafeBytes { Data($0) }
    @objc(_webCryptoMasterKeyForWebView:) func masterKey(_ view: WKWebView) -> Data { key }
    @objc(_webCryptoMasterKeyForWebView:completionHandler:)
    func masterKey(_ view: WKWebView, _ done: @escaping (Data?) -> Void) { done(key) }
}

@MainActor func pause(_ seconds: Double) async { try? await Task.sleep(nanoseconds: UInt64(seconds * 1e9)) }

@MainActor func load() async -> [String: Any] {
    let configuration = WKWebViewConfiguration()
    configuration.websiteDataStore = .nonPersistent()
    if let port = options["--proxy"].flatMap({ NWEndpoint.Port($0) }) {
        configuration.websiteDataStore.proxyConfigurations = [
            ProxyConfiguration(httpCONNECTProxy: .hostPort(host: "127.0.0.1", port: port))]
    }
    if let path = options["--observe"], let source = try? String(contentsOfFile: path, encoding: .utf8) {
        configuration.userContentController.addUserScript(
            WKUserScript(source: source, injectionTime: .atDocumentStart, forMainFrameOnly: true))
    }
    let view = WKWebView(frame: NSRect(origin: .zero, size: size), configuration: configuration)
    view.customUserAgent = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 "
        + "(KHTML, like Gecko) Version/27.0 Safari/605.1.15"
    // Draw at one pixel per CSS pixel, as headless Servo does, and as if the window were in view.
    let scale = NSSelectorFromString("_setOverrideDeviceScaleFactor:")
    if view.responds(to: scale) {
        typealias Setter = @convention(c) (AnyObject, Selector, CGFloat) -> Void
        unsafeBitCast(view.method(for: scale), to: Setter.self)(view, scale, 1)
    }
    let occlusion = NSSelectorFromString("_setWindowOcclusionDetectionEnabled:")
    if view.responds(to: occlusion) {
        typealias Setter = @convention(c) (AnyObject, Selector, Bool) -> Void
        unsafeBitCast(view.method(for: occlusion), to: Setter.self)(view, occlusion, false)
    }
    let loader = Loader()
    view.navigationDelegate = loader
    view.uiDelegate = loader
    let window = NSWindow(contentRect: NSRect(origin: .zero, size: size), styleMask: .borderless,
                          backing: .buffered, defer: false)
    window.contentView = view
    window.orderBack(nil)

    var record: [String: Any] = ["status": "load"]
    let start = Date()
    let limit = Double(options["--limit"]!)!
    view.load(URLRequest(url: address))
    while !(loader.finished && !view.isLoading) && loader.failure == nil && !loader.crashed {
        if Date().timeIntervalSince(start) > limit { record["status"] = "timeout"; break }
        await pause(0.05)
    }
    record["ms"] = Int(Date().timeIntervalSince(start) * 1000)
    if loader.crashed { return ["status": "crash"] }
    if let failure = loader.failure { return ["status": "error", "error": failure] }
    await pause(Double(options["--settle"]!)!)
    do {
        if let path = options["--act"] {
            let act = try String(contentsOfFile: path, encoding: .utf8)
            record["act"] = try await view.evaluateJavaScript("JSON.stringify((() => {\(act)\n})())") as? String
            await pause(Double(options["--settle"]!)!)
        }
        let measure = try String(contentsOfFile: places[2], encoding: .utf8)
        // As text, since the numbers of some pages have no place in Foundation's JSON.
        record["page"] = try await view.evaluateJavaScript("JSON.stringify((() => {\(measure)\n})())") as? String
        let picture = WKSnapshotConfiguration()
        picture.rect = NSRect(origin: .zero, size: size)
        let image = try await view.takeSnapshot(configuration: picture)
        if let tiff = image.tiffRepresentation, let bitmap = NSBitmapImageRep(data: tiff) {
            try bitmap.representation(using: .png, properties: [:])?.write(to: URL(fileURLWithPath: places[1]))
        }
    } catch { record["measured"] = error.localizedDescription }
    _ = window
    return loader.crashed ? ["status": "crash"] : record
}

NSApplication.shared.setActivationPolicy(.accessory)
// Headless Servo prefers light colors, whatever the Mac is set to.
NSApplication.shared.appearance = NSAppearance(named: .aqua)
Task { @MainActor in
    let record = await load()
    FileHandle.standardOutput.write(try! JSONSerialization.data(withJSONObject: record))
    exit(0)
}
// Give up if WebKit never answers.
DispatchQueue.global().asyncAfter(deadline: .now() + Double(options["--limit"]!)! + 40) { exit(3) }
NSApplication.shared.run()
