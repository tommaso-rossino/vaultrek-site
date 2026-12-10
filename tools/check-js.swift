import AppKit
import WebKit

// Check WITHOUT photos (adapted from design/.strumenti-sito-animato/check-js.swift, which only opens files).
// usage: swift check-js.swift url[#hash] width height
// Opens the served page, scrolls to the bottom in 10 steps, then prints one JSON line:
// JS errors, reduced-motion class, running CSS animations/transitions, what GSAP animates, ScrollTriggers and pins,
// whether Lenis is on, requests to other hosts, and whether the scroll changed any inline style.
let args = CommandLine.arguments
if args.count < 4 || URL(string: args[1]) == nil {
  print("usage: swift check-js.swift url[#hash] width height")
  exit(2)
}
let pageURL = URL(string: args[1])!
let W = CGFloat(Double(args[2]) ?? 1440), H = CGFloat(Double(args[3]) ?? 900)

class Checker: NSObject, WKNavigationDelegate {
  let web: WKWebView
  let win = NSWindow(contentRect: NSRect(x: 0, y: 0, width: W, height: H), styleMask: [.borderless], backing: .buffered, defer: false)
  override init() {
    let cfg = WKWebViewConfiguration()
    cfg.websiteDataStore = .nonPersistent()
    let catcher = "window.__err=[];window.addEventListener('error',function(e){window.__err.push(String(e.message||e.target&&(e.target.src||e.target.href)))},true);" +
      "window.addEventListener('unhandledrejection',function(e){window.__err.push('promise: '+String(e.reason))});"
    cfg.userContentController.addUserScript(WKUserScript(source: catcher, injectionTime: .atDocumentStart, forMainFrameOnly: true))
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
  let styles = "[...document.querySelectorAll('[style]')].map(function(e){return e.getAttribute('style')}).join('|')"
  func step(_ k: Int) {
    if k == 0 { web.evaluateJavaScript("window.__st0=\(styles);1") { _, _ in self.step(1) }; return }
    if k <= 10 {
      web.evaluateJavaScript("window.scrollTo(0,(document.documentElement.scrollHeight-innerHeight)*\(Double(k) / 10));window.dispatchEvent(new Event('scroll'));1") { _, _ in
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.3) { self.step(k + 1) }
      }
      return
    }
    let js = """
    (function(){
      var skip = /^(duration|ease|delay|overwrite|onComplete|onUpdate|onStart|immediateRender|runBackwards|startAt|stagger|lazy|data|id|paused|repeat|yoyo|callbackScope|parent|defaults|scrollTrigger|inherit|onCompleteParams|onStartParams|onUpdateParams|onReverseComplete|onReverseCompleteParams|keyframes|totalProgress)$/;
      var props = {}, tweens = 0;
      if (window.gsap) gsap.globalTimeline.getChildren(true, true, false).forEach(function(t){
        var own = Object.keys(t.vars).filter(function(k){ return !skip.test(k); });
        if (own.length) tweens++; // delayed calls (ScrollTrigger refresh) animate nothing
        own.forEach(function(k){ props[k] = 1; });
        if (t.vars.startAt) Object.keys(t.vars.startAt).forEach(function(k){ props[k] = 1; });
      });
      var triggers = window.ScrollTrigger ? ScrollTrigger.getAll() : [];
      var res = performance.getEntriesByType('resource').map(function(e){ return e.name; });
      return JSON.stringify({
        js: window.__err,
        rm: document.documentElement.classList.contains('rm'),
        cssRunning: document.getAnimations().filter(function(a){ return a.playState === 'running'; }).map(function(a){ return a.animationName || a.transitionProperty; }),
        gsapTweens: tweens,
        gsapProps: Object.keys(props).sort(),
        scrollTriggers: triggers.length,
        pins: triggers.filter(function(t){ return t.pin; }).length,
        scrollSmoother: !!window.ScrollSmoother,
        lenis: document.documentElement.classList.contains('lenis'),
        customCursor: document.documentElement.classList.contains('cc'),
        vendor: res.filter(function(u){ return u.indexOf('/js/') > 0; }).map(function(u){ return u.split('/js/')[1]; }),
        external: res.filter(function(u){ return new URL(u).host !== location.host; }),
        stylesChangedByScroll: \(styles) !== window.__st0
      });
    })()
    """
    web.evaluateJavaScript(js) { r, e in print("check:", r as? String ?? "error \(String(describing: e))"); NSApp.terminate(nil) }
  }
}
let app = NSApplication.shared
app.setActivationPolicy(.accessory)
let c = Checker()
app.run()
