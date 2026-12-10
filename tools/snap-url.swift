import AppKit
import WebKit

// Proof photos of the served site (adapted from design/.strumenti-sito-animato/snap-scroll.swift, which only opens files).
// usage: swift snap-url.swift url width height theme out-prefix y1 [y2 ...]
// theme = dark | light (real prefers-color-scheme). y = pixels, "p0.5" = 50% of the scroll, "@id" or "@id+120".
// Prints: JS errors, every resource the page loaded (to prove nothing comes from another host), fonts in use.
let args = CommandLine.arguments
if args.count < 7 || URL(string: args[1]) == nil {
  print("usage: swift snap-url.swift url width height dark|light out-prefix y1 [y2 ...]")
  exit(2)
}
let pageURL = URL(string: args[1])!
let W = CGFloat(Double(args[2]) ?? 1440), H = CGFloat(Double(args[3]) ?? 900)
let theme = args[4], outPrefix = args[5]
let ys = Array(args[6...])

class Snapper: NSObject, WKNavigationDelegate {
  let web: WKWebView
  let win = NSWindow(contentRect: NSRect(x: 0, y: 0, width: W, height: H), styleMask: [.borderless], backing: .buffered, defer: false)
  var i = 0
  override init() {
    let cfg = WKWebViewConfiguration()
    cfg.websiteDataStore = .nonPersistent() // no cache: every file is really requested
    let catcher = "window.__err=[];window.addEventListener('error',function(e){window.__err.push(String(e.message||e.target&&(e.target.src||e.target.href)))},true);"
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
    DispatchQueue.main.asyncAfter(deadline: .now() + 1.2) { self.next() }
  }
  func webView(_ v: WKWebView, didFailProvisionalNavigation n: WKNavigation!, withError error: Error) {
    print("load failed:", error.localizedDescription); exit(1)
  }
  func report() {
    let js = """
    JSON.stringify({
      errors: window.__err,
      resources: performance.getEntriesByType('resource').map(function(e){ return e.name; }),
      external: performance.getEntriesByType('resource').map(function(e){ return e.name; }).filter(function(u){ return new URL(u).host !== location.host; }),
      fontsLoaded: Array.from(document.fonts).filter(function(f){ return f.status === 'loaded'; }).map(function(f){ return f.family; }),
      brandFont: getComputedStyle(document.querySelector('.brand')).fontFamily.split(',')[0],
      headerSolid: document.getElementById('top').classList.contains('solid')
    })
    """
    web.evaluateJavaScript(js) { r, e in print("report:", r as? String ?? String(describing: e)); NSApp.terminate(nil) }
  }
  func next() {
    if i >= ys.count { report(); return }
    let y = ys[i]
    let at = y.hasPrefix("@") ? y.dropFirst().split(separator: "+", maxSplits: 1).map(String.init) : []
    let js = !at.isEmpty
      ? "window.scrollTo(0,document.getElementById('\(at[0])').getBoundingClientRect().top+scrollY+\(at.count > 1 ? at[1] : "0"));window.dispatchEvent(new Event('scroll'));scrollY"
      : y.hasPrefix("p")
      ? "window.scrollTo(0,(document.documentElement.scrollHeight-innerHeight)*\(y.dropFirst()));window.dispatchEvent(new Event('scroll'));scrollY"
      : "window.scrollTo(0,\(y));window.dispatchEvent(new Event('scroll'));scrollY"
    web.evaluateJavaScript(js) { r, _ in
      DispatchQueue.main.asyncAfter(deadline: .now() + 0.9) {
        let cfg = WKSnapshotConfiguration()
        cfg.rect = NSRect(x: 0, y: 0, width: W, height: H)
        self.web.takeSnapshot(with: cfg) { img, err in
          let out = "\(outPrefix)-\(y).png"
          if let img = img, let tiff = img.tiffRepresentation, let rep = NSBitmapImageRep(data: tiff),
             let png = rep.representation(using: .png, properties: [:]) {
            try? png.write(to: URL(fileURLWithPath: out)); print("ok", out, "scrollY", r ?? "?")
          } else { print("snapshot failed", err as Any) }
          self.i += 1; self.next()
        }
      }
    }
  }
}
let app = NSApplication.shared
app.setActivationPolicy(.accessory)
let s = Snapper()
app.run()
