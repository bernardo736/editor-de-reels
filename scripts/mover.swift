// mover <entrada> <camera.json> <saida.mov> : aplica zoom, posicao e giro por quadro
// camera.json: [[escala, centroX, centroY, giro_graus], ...] por quadro; centro em px da entrada (origem no topo).
// Usar no video com cor E na mascara, com o mesmo camera.json; os textos ficam parados por cima.
import AVFoundation
import CoreImage
let a = CommandLine.arguments
let cam = try! JSONSerialization.jsonObject(with: Data(contentsOf: URL(fileURLWithPath: a[2]))) as! [[Double]]
let asset = AVURLAsset(url: URL(fileURLWithPath: a[1])); let tr = asset.tracks(withMediaType: .video)[0]
let rd = try! AVAssetReader(asset: asset)
let ro = AVAssetReaderTrackOutput(track: tr, outputSettings: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA]); rd.add(ro); rd.startReading()
let W = CGFloat(tr.naturalSize.width), H = CGFloat(tr.naturalSize.height), R = CGRect(x: 0, y: 0, width: W, height: H)
let ctx = CIContext(options: [.workingColorSpace: NSNull(), .outputColorSpace: NSNull(), .cacheIntermediates: false])
try? FileManager.default.removeItem(atPath: a[3])
let wr = try! AVAssetWriter(outputURL: URL(fileURLWithPath: a[3]), fileType: .mov)
let wi = AVAssetWriterInput(mediaType: .video, outputSettings: [AVVideoCodecKey: AVVideoCodecType.hevc, AVVideoWidthKey: Int(W), AVVideoHeightKey: Int(H),
  AVVideoColorPropertiesKey: [AVVideoColorPrimariesKey: AVVideoColorPrimaries_ITU_R_709_2, AVVideoTransferFunctionKey: AVVideoTransferFunction_ITU_R_709_2, AVVideoYCbCrMatrixKey: AVVideoYCbCrMatrix_ITU_R_709_2],
  AVVideoCompressionPropertiesKey: [AVVideoAverageBitRateKey: 50_000_000]])
let ad = AVAssetWriterInputPixelBufferAdaptor(assetWriterInput: wi, sourcePixelBufferAttributes: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA, kCVPixelBufferWidthKey as String: Int(W), kCVPixelBufferHeightKey as String: Int(H)])
wr.add(wi); wr.startWriting(); wr.startSession(atSourceTime: .zero)
var i = 0, fim = false
while !fim { autoreleasepool {
  guard let sb = ro.copyNextSampleBuffer() else { fim = true; return }
  guard let pb = CMSampleBufferGetImageBuffer(sb) else { return }
  let v = CIImage(cvPixelBuffer: pb)
  let c = cam[min(i, cam.count - 1)], s = CGFloat(c[0]), cx = CGFloat(c[1]), cy = H - CGFloat(c[2]), g = CGFloat(c.count > 3 ? c[3] : 0) * .pi / 180
  let t = CGAffineTransform(translationX: -cx, y: -cy).concatenating(CGAffineTransform(rotationAngle: g)).concatenating(CGAffineTransform(scaleX: s, y: s)).concatenating(CGAffineTransform(translationX: W/2, y: H/2))
  let o = v.clampedToExtent().transformed(by: t, highQualityDownsample: true).cropped(to: R)
  var ob: CVPixelBuffer?; CVPixelBufferPoolCreatePixelBuffer(nil, ad.pixelBufferPool!, &ob)
  CVBufferSetAttachment(ob!, kCVImageBufferColorPrimariesKey, kCVImageBufferColorPrimaries_ITU_R_709_2, .shouldPropagate)
  CVBufferSetAttachment(ob!, kCVImageBufferTransferFunctionKey, kCVImageBufferTransferFunction_ITU_R_709_2, .shouldPropagate)
  CVBufferSetAttachment(ob!, kCVImageBufferYCbCrMatrixKey, kCVImageBufferYCbCrMatrix_ITU_R_709_2, .shouldPropagate)
  ctx.render(o, to: ob!, bounds: R, colorSpace: nil)
  while !wi.isReadyForMoreMediaData { usleep(1000) }
  ad.append(ob!, withPresentationTime: CMTime(value: CMTimeValue(i), timescale: 30)); i += 1
} }
wi.markAsFinished(); let sm = DispatchSemaphore(value: 0); wr.finishWriting { sm.signal() }; sm.wait(); print("quadros", i, "status", wr.status.rawValue)
