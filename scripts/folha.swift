import AVFoundation
import AppKit
let a = CommandLine.arguments
let asset = AVURLAsset(url: URL(fileURLWithPath: a[1]))
let out = a[2], step = Double(a[3])!, cols = Int(a[4])!, start = Double(a[5])!, end = min(Double(a[6])!, asset.duration.seconds - 0.05)
let g = AVAssetImageGenerator(asset: asset)
g.appliesPreferredTrackTransform = true
g.requestedTimeToleranceBefore = .zero; g.requestedTimeToleranceAfter = .zero
let w = 216, h = 384
g.maximumSize = CGSize(width: w, height: h)
var ts: [Double] = []; var t = start
while t < end { ts.append(t); t += step }
let rows = (ts.count + cols - 1) / cols
let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: cols*w, pixelsHigh: rows*h, bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
for (i, s) in ts.enumerated() {
  let r = NSRect(x: (i % cols)*w, y: (rows-1-i/cols)*h, width: w, height: h)
  if let c = try? g.copyCGImage(at: CMTime(seconds: s, preferredTimescale: 600), actualTime: nil) { NSImage(cgImage: c, size: .zero).draw(in: r) }
  NSAttributedString(string: String(format: " %.1fs ", s), attributes: [.font: NSFont.boldSystemFont(ofSize: 18), .foregroundColor: NSColor.yellow, .backgroundColor: NSColor.black]).draw(at: NSPoint(x: r.minX+4, y: r.maxY-26))
}
NSGraphicsContext.current?.flushGraphics()
try! rep.representation(using: .jpeg, properties: [.compressionFactor: 0.8])!.write(to: URL(fileURLWithPath: out))
