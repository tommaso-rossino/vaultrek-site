// Stamps "N / TOTAL" in large type on every PNG of a folder, in place (T1524, test frames of prove/7-sequence/).
// ffmpeg here has no drawtext, so the frame number is drawn with Core Graphics.
// Usage: swift sito-web/tools/stamp-frames.swift FOLDER TOTAL
// Files must be named f001.png ... (the number in the name is the number stamped).
import AppKit
import CoreGraphics
import Foundation
import ImageIO
import UniformTypeIdentifiers

let args = CommandLine.arguments
guard args.count == 3, let total = Int(args[2]) else {
    FileHandle.standardError.write("usage: swift stamp-frames.swift FOLDER TOTAL\n".data(using: .utf8)!)
    exit(2)
}
let folder = URL(fileURLWithPath: args[1])
let names = try FileManager.default.contentsOfDirectory(atPath: folder.path).filter { $0.hasSuffix(".png") }.sorted()

func stamp(_ url: URL, number: Int) throws {
    guard let src = CGImageSourceCreateWithURL(url as CFURL, nil),
          let image = CGImageSourceCreateImageAtIndex(src, 0, nil) else { throw NSError(domain: "read", code: 1) }
    let w = image.width, h = image.height
    guard let ctx = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: 0,
                              space: CGColorSpaceCreateDeviceRGB(),
                              bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else { throw NSError(domain: "ctx", code: 2) }
    ctx.draw(image, in: CGRect(x: 0, y: 0, width: w, height: h))
    let graphics = NSGraphicsContext(cgContext: ctx, flipped: false)
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = graphics
    // dark band in the middle so the number reads on any part of the pattern
    let band = CGRect(x: 0, y: CGFloat(h) * 0.40, width: CGFloat(w), height: CGFloat(h) * 0.20)
    NSColor(white: 0, alpha: 0.72).setFill()
    band.fill()
    let style = NSMutableParagraphStyle()
    style.alignment = .center
    let big: [NSAttributedString.Key: Any] = [
        .font: NSFont.monospacedDigitSystemFont(ofSize: CGFloat(w) * 0.26, weight: .heavy),
        .foregroundColor: NSColor.white, .paragraphStyle: style
    ]
    let small: [NSAttributedString.Key: Any] = [
        .font: NSFont.monospacedDigitSystemFont(ofSize: CGFloat(w) * 0.06, weight: .bold),
        .foregroundColor: NSColor.white, .paragraphStyle: style
    ]
    let main = NSAttributedString(string: String(format: "%03d", number), attributes: big)
    let sub = NSAttributedString(string: "frame \(number) / \(total)", attributes: small)
    let mainSize = main.size(), subSize = sub.size()
    main.draw(in: CGRect(x: 0, y: band.midY - mainSize.height * 0.42, width: CGFloat(w), height: mainSize.height))
    sub.draw(in: CGRect(x: 0, y: band.minY + subSize.height * 0.3, width: CGFloat(w), height: subSize.height))
    NSGraphicsContext.restoreGraphicsState()
    guard let out = ctx.makeImage(),
          let dst = CGImageDestinationCreateWithURL(url as CFURL, UTType.png.identifier as CFString, 1, nil) else { throw NSError(domain: "write", code: 3) }
    CGImageDestinationAddImage(dst, out, nil)
    if !CGImageDestinationFinalize(dst) { throw NSError(domain: "write", code: 4) }
}

for name in names {
    let digits = name.filter { $0.isNumber }
    guard let number = Int(digits) else { continue }
    try stamp(folder.appendingPathComponent(name), number: number)
}
print("stamped \(names.count) frames")
