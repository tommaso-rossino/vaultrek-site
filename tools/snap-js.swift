import AppKit
import WebKit

// Proof photos of the served site after a JS expression (T1573; snap-url.swift only scrolls to a y).
// usage: swift snap-js.swift url width height dark|light out1.png "js1" [out2.png "js2" ...]
// theme = the real prefers-color-scheme. Each js runs, then gsap.ticker.tick() a few times (an off-screen web view never
// fires requestAnimationFrame), then the photo. Prints: "ok <file> <value of js>" per photo and "report: {...}" at the end.
let args = CommandLine.arguments
if args.count < 7 || (args.count - 5) % 2 != 0 || URL(string: args[1]) == nil {
  print("usage: swift snap-js.swift url width height dark|light out1.png js1 [out2.png js2 ...]")
  exit(2)
}
let pageURL = URL(string: args[1])!
let W = CGFloat(Double(args[2]) ?? 1440), H = CGFloat(Double(args[3]) ?? 900)
let theme = args[4]
let shots = stride(from: 5, to: args.count, by: 2).map { (args[$0], args[$0 + 1]) }
let tick = "if(window.gsap){for(var i=0;i<6;i++)gsap.ticker.tick()}"

class Snapper: NSObject, WKNavigationDelegate {
  let web: WKWebView
  let win = NSWindow(contentRect: NSRect(x: 0, y: 0, width: W, height: H), styleMask: [.borderless], backing: .buffered, defer: false)
  var i = 0
  override init() {
    let cfg = WKWebViewConfiguration()
    cfg.websiteDataStore = .nonPersistent()
    let catcher = "window.__err=[];window.addEventListener('error',function(e){window.__err.push(String(e.message||e.target&&(e.target.src||e.target.href)))},true);" +
      "window.addEventListener('unhandledrejection',function(e){window.__err.push('promise: '+String(e.reason))});"
    cfg.userContentController.addUserScript(WKUserScript(source: catcher, injectionTime: .atDocumentStart, forMainFrameOnly: true))
    web = WKWebView(frame: NSRect(x: 0, y: 0, width: W, height: H), configuration: cfg)
    super.init()
    let look = NSAppearance(named: theme == "light" ? .aqua : .darkAqua)
    win.appearance = look; web.appearance = look
    win.contentView = web; web.navigationDelegate = self
    win.setFrameOrigin(NSPoint(x: -6000, y: 0)); win.orderBack(nil)
    web.load(URLRequest(url: pageURL))
  }
  func webView(_ v: WKWebView, didFinish n: WKNavigation!) {
    DispatchQueue.main.asyncAfter(deadline: .now() + 1.5) { self.next() }
  }
  func webView(_ v: WKWebView, didFailProvisionalNavigation n: WKNavigation!, withError error: Error) {
    print("load failed:", error.localizedDescription); exit(1)
  }
  func next() {
    if i >= shots.count {
      web.evaluateJavaScript("JSON.stringify({errors:window.__err,external:performance.getEntriesByType('resource').map(function(e){return e.name}).filter(function(u){return new URL(u).host!==location.host})})") { r, _ in
        print("report:", r as? String ?? "?"); NSApp.terminate(nil)
      }
      return
    }
    let (out, js) = shots[i]
    web.evaluateJavaScript("JSON.stringify((function(){ return (\(js)); })())") { r, _ in
      // second pass after the photos had time to decode
      DispatchQueue.main.asyncAfter(deadline: .now() + 1.0) {
        self.web.evaluateJavaScript("(function(){\(tick);return 1})()") { _, _ in
          DispatchQueue.main.asyncAfter(deadline: .now() + 0.3) {
            let cfg = WKSnapshotConfiguration()
            cfg.rect = NSRect(x: 0, y: 0, width: W, height: H)
            self.web.takeSnapshot(with: cfg) { img, err in
              if let img = img, let tiff = img.tiffRepresentation, let rep = NSBitmapImageRep(data: tiff),
                 let png = rep.representation(using: .png, properties: [:]) {
                try? png.write(to: URL(fileURLWithPath: out)); print("ok", out, r as? String ?? "?")
              } else { print("snapshot failed", out, err as Any) }
              self.i += 1; self.next()
            }
          }
        }
      }
    }
  }
}
let app = NSApplication.shared
app.setActivationPolicy(.accessory)
let s = Snapper()
app.run()
