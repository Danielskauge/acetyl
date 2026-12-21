import AppKit
import SwiftUI

final class GazeWindow: NSWindow {
    override var canBecomeKey: Bool { true }
    override func keyDown(with event: NSEvent) {
        if event.keyCode == 53 { controller.reset() }
        else if event.keyCode == 49 && !event.isARepeat { controller.skip() }
        else { super.keyDown(with: event) }
    }
}

final class Shade: NSPanel {
    override var canBecomeKey: Bool { true }
    override func cancelOperation(_ sender: Any?) { controller.dismissCompletion() }
}

final class Controller: NSObject, NSApplicationDelegate, ObservableObject {
    let ambience = Ambience()
    @Published var session = Session() {
        didSet {
            if oldValue.phase != session.phase { ambience.sync(session.phase) }
        }
    }
    @Published var left = 0.0
    var window: NSWindow!
    var gaze: GazeWindow?
    var shades: [Shade] = []
    var status: NSStatusItem?
    var activity: NSObjectProtocol?
    var sound: Bool { UserDefaults.standard.bool(forKey: "sound") }

    func applicationDidFinishLaunching(_ notification: Notification) {
        let defaults = UserDefaults.standard
        defaults.register(defaults: ["sound": true, "seconds": 60, "minutes": 60])
        for setting in DurationSetting.allCases where !setting.acceptsSavedValue(defaults.integer(forKey: setting.rawValue)) {
            defaults.set(60, forKey: setting.rawValue)
        }
        let menu = NSMenu()
        let main = NSMenu()
        menu.addItem(withTitle: "Acetyl", action: nil, keyEquivalent: "").submenu = main
        main.addItem(withTitle: "Hide Acetyl", action: #selector(NSApplication.hide(_:)), keyEquivalent: "h")
        main.addItem(withTitle: "Close Window", action: #selector(NSWindow.performClose(_:)), keyEquivalent: "w")
        main.addItem(withTitle: "Quit Acetyl", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
        NSApp.mainMenu = menu
        window = NSWindow(contentRect: NSRect(x: 0,y: 0,width: 360,height: 330),
                          styleMask: [.titled,.closable,.miniaturizable], backing: .buffered, defer: false)
        NotificationCenter.default.addObserver(forName: NSWindow.willCloseNotification, object: window, queue: .main) { [weak self] _ in
            if self?.ambience.previewing == true { self?.ambience.stop() }
        }
        window.isReleasedWhenClosed = false
        window.titlebarAppearsTransparent = true
        window.backgroundColor = NSColor(paper)
        let home = NSHostingView(rootView: Home(app: self))
        home.sizingOptions = []
        window.contentView = home
        window.center()
        show()
        let timer = Timer(timeInterval: 0.25, repeats: true) { [weak self] _ in self?.update() }
        RunLoop.main.add(timer, forMode: .common)
    }

    @objc func show() {
        NSApp.activate(ignoringOtherApps: true)
        if let shade = shades.first { shade.makeKeyAndOrderFront(nil); return }
        if let gaze { gaze.makeKeyAndOrderFront(nil); return }
        resizeHome()
        window.makeKeyAndOrderFront(nil)
    }

    func resizeHome() {
        let active = session.phase == .work || session.phase == .paused
        window.setContentSize(Home.size(active: active))
    }

    func applicationShouldHandleReopen(_ sender: NSApplication, hasVisibleWindows flag: Bool) -> Bool {
        show()
        return false
    }

    func applicationDidResignActive(_ notification: Notification) {
        if gaze != nil { reset(activate: false) }
    }

    func begin(_ seconds: Int, _ minutes: Int) {
        session.begin(seconds: seconds, minutes: minutes, now: Date())
        if session.phase == .work {
            update()
            return
        }
        let screen = window.screen ?? NSScreen.main!
        let overlay = GazeWindow(contentRect: screen.frame, styleMask: .borderless, backing: .buffered, defer: false, screen: nil)
        overlay.setFrame(screen.frame, display: true)
        overlay.backgroundColor = NSColor(charcoal)
        overlay.level = .screenSaver
        overlay.contentView = NSHostingView(rootView: Target().frame(maxWidth: .infinity, maxHeight: .infinity).background(charcoal))
        gaze = overlay
        activity = ProcessInfo.processInfo.beginActivity(options: .idleDisplaySleepDisabled, reason: "Visual fixation")
        overlay.makeKeyAndOrderFront(nil)
        window.orderOut(nil)
        NSCursor.setHiddenUntilMouseMoves(true)
    }

    func dismissGaze() {
        let overlay = gaze
        gaze = nil
        overlay?.orderOut(nil)
        NSCursor.setHiddenUntilMouseMoves(false)
        if let activity { ProcessInfo.processInfo.endActivity(activity); self.activity = nil }
    }

    func skip() {
        session.work(now: Date())
        update()
    }

    func pause() {
        session.togglePause(now: Date())
        update()
    }

    func update() {
        guard session.phase != .ready else { return }
        let now = Date()
        if session.phase == .work || session.phase == .gaze {
            var next = session
            next.tick(now: now)
            if next.phase != session.phase { session = next }
        }
        if session.phase == .gaze { return }
        if session.phase == .done && gaze != nil { dismissGaze() }
        if session.phase == .work && status == nil {
            let fromFixation = gaze != nil
            if fromFixation { dismissGaze() }
            status = NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength)
            status?.button?.target = self
            status?.button?.action = #selector(show)
            status?.button?.font = .monospacedDigitSystemFont(ofSize: 13, weight: .medium)
            NSApp.hide(nil)
            if sound && fromFixation { NSSound(named: "Tink")?.play() }
        }
        let seconds = ceil(session.remaining(now: now))
        if left != seconds { left = seconds }
        if session.phase == .done {
            if shades.isEmpty {
                removeStatus()
                window.orderOut(nil)
                presentCompletion()
                if sound { NSSound(named: "Glass")?.play() }
            }
        } else {
            status?.button?.title = (session.phase == .paused ? "Ⅱ " : "") + clockText(left)
        }
    }

    func applicationDidChangeScreenParameters(_ notification: Notification) {
        if session.phase == .done { presentCompletion() }
    }

    func presentCompletion() {
        shades.forEach { $0.orderOut(nil) }
        shades = NSScreen.screens.map { screen in
            let panel = Shade(contentRect: screen.frame, styleMask: [.borderless, .nonactivatingPanel],
                              backing: .buffered, defer: false)
            panel.setFrame(screen.frame, display: true)
            panel.isOpaque = false
            panel.backgroundColor = NSColor(charcoal).withAlphaComponent(0.91)
            panel.hasShadow = false
            panel.hidesOnDeactivate = false
            panel.level = .screenSaver
            panel.collectionBehavior = [.canJoinAllSpaces, .fullScreenAuxiliary, .stationary]
            panel.contentView = NSHostingView(rootView: Completion(minutes: Int(session.duration / 60)) {
                self.dismissCompletion()
            })
            panel.orderFrontRegardless()
            return panel
        }
        NSApp.unhideWithoutActivation()
        shades.first?.makeKeyAndOrderFront(nil)
    }

    func dismissCompletion() {
        session = Session()
        shades.forEach { $0.orderOut(nil) }
        shades.removeAll()
        NSApp.hide(nil)
    }

    func removeStatus() {
        if let status { NSStatusBar.system.removeStatusItem(status); self.status = nil }
    }

    func reset(activate: Bool = true) {
        session = Session()
        dismissGaze()
        removeStatus()
        if activate { show() }
        else { window.orderFront(nil) }
    }
}

let controller = Controller()
if CommandLine.arguments.contains("--icon") {
    try icon()
} else {
    let application = NSApplication.shared
    application.delegate = controller
    application.setActivationPolicy(.regular)
    application.run()
}
