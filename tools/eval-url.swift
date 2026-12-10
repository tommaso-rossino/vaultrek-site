import AppKit
import WebKit

// Opens the served page off screen and evaluates JS expressions one after the other (T1450).
// usage: swift eval-url.swift url[#hash] width height [--pre "js run before the page scripts"] expr1 [expr2 ...]
// Waits 0.7 s between expressions. Prints one line: "eval: [json of expr1, json of expr2, ...]" and the JS errors.
// An off-screen web view never fires requestAnimationFrame: an expression that needs GSAP to move calls gsap.ticker.tick().
var args = Array(CommandLine.arguments.dropFirst())
if args.count < 4 || URL(string: args[0]) == nil {
  print("usage: swift eval-url.swift url width height [--pre js] expr1 [expr2 ...]")
  exit(2)
}
let pageURL = URL(string: args[0])!
let W = CGFloat(Double(args[1]) ?? 1440), H = CGFloat(Double(args[2]) ?? 900)
var pre = ""
var exprs = Array(args[3...])
if exprs.first == "--pre", exprs.count >= 3 { pre = exprs[1]; exprs = Array(exprs[2...]) }

class Runner: NSObject, WKNavigationDelegate {
  let web: WKWebView
  let win = NSWindow(contentRect: NSRect(x: 0, y: 0, width: W, height: H), styleMask: [.borderless], backing: .buffered, defer: false)
  var results: [String] = []
  override init() {
    let cfg = WKWebViewConfiguration()
    cfg.websiteDataStore = .nonPersistent()
    let catcher = "window.__err=[];window.addEventListener('error',function(e){window.__err.push(String(e.message||e.target&&(e.target.src||e.target.href)))},true);" +
      "window.addEventListener('unhandledrejection',function(e){window.__err.push('promise: '+String(e.reason))});"
    cfg.userContentController.addUserScript(WKUserScript(source: catcher + pre, injectionTime: .atDocumentStart, forMainFrameOnly: true))
    web = WKWebView(frame: NSRect(x: 0, y: 0, width: W, height: H), configuration: cfg)
    super.init()
    win.contentView = web; web.navigationDelegate = self
    win.setFrameOrigin(NSPoint(x: -6000, y: 0)); win.orderBack(nil)
    web.load(URLRequest(url: pageURL))
  }
  func webView(_ v: WKWebView, didFinish n: WKNavigation!) {
    DispatchQueue.main.asyncAfter(deadline: .now() + 2.0) { self.step(0) }
  }
  func webView(_ v: WKWebView, didFailProvisionalNavigation n: WKNavigation!, withError error: Error) {
    print("load failed:", error.localizedDescription); exit(1)
  }
  func step(_ k: Int) {
    if k >= exprs.count {
      web.evaluateJavaScript("JSON.stringify(window.__err)") { r, _ in
        print("eval: [" + self.results.joined(separator: ",") + "]")
        print("errors:", r as? String ?? "?")
        NSApp.terminate(nil)
      }
      return
    }
    let js = "(function(){var v=(function(){ return (\(exprs[k])); })();return JSON.stringify(v===undefined?null:v);})()"
    web.evaluateJavaScript(js) { r, e in
      self.results.append(r as? String ?? "\"error: \(String(describing: e).replacingOccurrences(of: "\"", with: "'"))\"")
      DispatchQueue.main.asyncAfter(deadline: .now() + 0.7) { self.step(k + 1) }
    }
  }
}
let app = NSApplication.shared
app.setActivationPolicy(.accessory)
let r = Runner()
app.run()
