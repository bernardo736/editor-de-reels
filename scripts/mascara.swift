// mascara <video> <saida.mov> : mascara da pessoa (Vision) como video cinza HEVC, quadro a quadro
import AVFoundation
import Vision
import CoreImage
let a = CommandLine.arguments
let asset = AVURLAsset(url: URL(fileURLWithPath: a[1])); let tr = asset.tracks(withMediaType: .video)[0]
let rd = try! AVAssetReader(asset: asset)
let ro = AVAssetReaderTrackOutput(track: tr, outputSettings: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA]); rd.add(ro); rd.startReading()
let W = Int(tr.naturalSize.width), H = Int(tr.naturalSize.height)
try? FileManager.default.removeItem(atPath: a[2])
let wr = try! AVAssetWriter(outputURL: URL(fileURLWithPath: a[2]), fileType: .mov)
let wi = AVAssetWriterInput(mediaType: .video, outputSettings: [AVVideoCodecKey: AVVideoCodecType.hevc, AVVideoWidthKey: W, AVVideoHeightKey: H, AVVideoCompressionPropertiesKey: [AVVideoAverageBitRateKey: 8_000_000]])
let ad = AVAssetWriterInputPixelBufferAdaptor(assetWriterInput: wi, sourcePixelBufferAttributes: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA, kCVPixelBufferWidthKey as String: W, kCVPixelBufferHeightKey as String: H])
wr.add(wi); wr.startWriting(); wr.startSession(atSourceTime: .zero)
let req = VNGeneratePersonSegmentationRequest(); req.qualityLevel = .accurate; req.outputPixelFormat = kCVPixelFormatType_OneComponent8
let h = VNSequenceRequestHandler(); let ctx = CIContext(options: [.workingColorSpace: NSNull(), .outputColorSpace: NSNull()])
var n = 0
while let sb = ro.copyNextSampleBuffer(), let pb = CMSampleBufferGetImageBuffer(sb) {
  autoreleasepool {
    try! h.perform([req], on: pb)
    let m = CIImage(cvPixelBuffer: req.results!.first!.pixelBuffer)
    if n == 0 { print("mascara nativa", m.extent.size) }
    let big = m.transformed(by: CGAffineTransform(scaleX: CGFloat(W)/m.extent.width, y: CGFloat(H)/m.extent.height)).applyingFilter("CIColorMatrix", parameters: ["inputGVector": CIVector(x:1,y:0,z:0,w:0), "inputBVector": CIVector(x:1,y:0,z:0,w:0)])
    var o: CVPixelBuffer?; CVPixelBufferPoolCreatePixelBuffer(nil, ad.pixelBufferPool!, &o)
    ctx.render(big, to: o!); while !wi.isReadyForMoreMediaData { usleep(1000) }
    ad.append(o!, withPresentationTime: CMTime(value: CMTimeValue(n), timescale: 30)); n += 1
  }
}
wi.markAsFinished(); let s = DispatchSemaphore(value: 0); wr.finishWriting { s.signal() }; s.wait(); print("quadros", n, wr.status.rawValue)
