import AppKit
func icon() throws {
    let folder = ".build/Acetyl.iconset"
    try FileManager.default.createDirectory(atPath: folder, withIntermediateDirectories: true)
    for side in [16,32,128,256,512] {
        for scale in [1,2] {
            let n = side * scale
            let bitmap = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: n, pixelsHigh: n, bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
            NSGraphicsContext.saveGraphicsState()
            NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: bitmap)
            let t = NSAffineTransform()
            t.scale(by: CGFloat(n)/100)
            t.concat()
            NSColor(charcoal).setFill()
            NSBezierPath(roundedRect: NSRect(x: 8,y: 8,width: 84,height: 84), xRadius: 19,yRadius: 19).fill()
            func disk(_ radius: CGFloat, _ color: NSColor) {
                color.setFill()
                NSBezierPath(ovalIn: NSRect(x: 50-radius,y: 50-radius,width: radius*2,height: radius*2)).fill()
            }
            disk(27, NSColor(cream))
            disk(22, NSColor(charcoal))
            NSRect(x: 48,y: 20,width: 4,height: 60).fill()
            NSRect(x: 20,y: 48,width: 60,height: 4).fill()
            disk(10, NSColor(accent))
            NSGraphicsContext.restoreGraphicsState()
            let suffix = scale == 2 ? "@2x" : ""
            try bitmap.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: "\(folder)/icon_\(side)x\(side)\(suffix).png"))
        }
    }
}
