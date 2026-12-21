import SwiftUI

let charcoal = Color(red: 0.12, green: 0.125, blue: 0.12)
let cream = Color(red: 0.968, green: 0.962, blue: 0.94)
func adaptive(_ light: Color, _ dark: Color) -> Color {
    let day = NSColor(light)
    let night = NSColor(dark)
    return Color(nsColor: NSColor(name: nil) { appearance in
        appearance.bestMatch(from: [.aqua, .darkAqua]) == .darkAqua ? night : day
    })
}

let ink = adaptive(charcoal, cream)
let paper = adaptive(cream, charcoal)
let accent = Color(red: 0.98, green: 0.32, blue: 0.12)
let muted = ink.opacity(0.65)

struct Target: View {
    var body: some View {
        ZStack {
            Circle()
            Rectangle().frame(width: 2, height: 24).foregroundStyle(charcoal)
            Rectangle().frame(width: 24, height: 2).foregroundStyle(charcoal)
            Circle().frame(width: 12).foregroundStyle(charcoal)
            Circle().frame(width: 6)
        }.frame(width: 24, height: 24).foregroundStyle(cream)
    }
}

struct Dial: View {
    let phase: Session.Phase
    let remaining: Double
    let duration: Double
    var body: some View {
        ZStack {
            ForEach(0..<120, id: \.self) { i in
                let major = i % 10 == 0
                let filled = Double(i) / 120 < 1 - remaining / max(1, duration)
                Rectangle()
                    .fill(filled ? accent : ink.opacity(major ? 0.72 : 0.25))
                    .frame(width: major ? 1.6 : 1, height: major ? 14 : 6)
                    .offset(y: major ? -101 : -105)
                    .rotationEffect(.degrees(Double(i) * 3))
            }
            Text(clockText(remaining)).font(.system(size: 46, weight: .medium)).monospacedDigit()
            Text(phase == .paused ? "PAUSED" : "WORK").font(.caption.bold()).tracking(2).offset(y: 42)
        }.frame(width: 220, height: 220)
    }
}

struct Completion: View {
    let minutes: Int
    let dismiss: () -> Void

    var body: some View {
        VStack(spacing: 16) {
            Image(systemName: "checkmark.circle").font(.system(size: 38)).foregroundStyle(accent)
            Text("Time’s up").font(.system(size: 52, weight: .semibold)).tracking(-1.5)
            Text("Your \(minutes)-minute work session is complete.")
                .font(.system(size: 18)).foregroundStyle(cream.opacity(0.85))
            Button(action: dismiss) {
                Text("Dismiss").font(.system(size: 16, weight: .semibold))
                    .padding(.horizontal, 36).padding(.vertical, 13)
                    .foregroundStyle(charcoal).background(cream, in: Capsule())
            }.buttonStyle(.plain).padding(.top, 18)
        }.foregroundStyle(cream).frame(maxWidth: .infinity, maxHeight: .infinity)
    }
}

struct DurationRow: View {
    let label: String
    let setting: DurationSetting
    let choices = [30, 45, 60, 90]
    @State private var editing = false
    @State private var draft = ""
    @Binding var value: Int

    func title(_ n: Int) -> String {
        if setting == .work { return "\(n) min" }
        return n % 60 == 0 ? "\(n / 60) min" : "\(n) sec"
    }

    var body: some View {
        HStack {
            Text(label).font(.system(size: 16, weight: .medium))
            Spacer()
            Menu {
                Picker(label, selection: $value) {
                    ForEach(choices, id: \.self) { n in Text(title(n)).tag(n) }
                    if !choices.contains(value) { Text(title(value)).tag(value) }
                }.pickerStyle(.inline).labelsHidden()
                Divider()
                Button("Custom…") {
                    draft = String(value)
                    editing = true
                }
            } label: {
                HStack(spacing: 10) {
                    Text(title(value)).monospacedDigit()
                    Image(systemName: "chevron.up.chevron.down").font(.caption.bold()).foregroundStyle(muted)
                }.font(.system(size: 15, weight: .medium))
                    .padding(.horizontal, 14).frame(height: 34)
                    .background(ink.opacity(0.055), in: Capsule())
            }.menuStyle(.borderlessButton).menuIndicator(.hidden).fixedSize()
                .accessibilityLabel(label)
                .popover(isPresented: $editing) {
                    let range = setting.range
                    let parsed = setting.parse(draft)
                    VStack(spacing: 14) {
                        HStack {
                            Text(label).font(.headline)
                            Spacer()
                            TextField("", text: $draft).textFieldStyle(.roundedBorder)
                                .frame(width: 54).accessibilityLabel(setting.rawValue)
                            Text(setting.rawValue)
                        }
                        Slider(value: Binding(
                            get: { Double(parsed ?? value) },
                            set: { draft = String(Int($0.rounded())) }
                        ), in: Double(range.lowerBound)...Double(range.upperBound), step: 1)
                        .accessibilityLabel(label)
                        HStack {
                            Text("1–\(range.upperBound) \(setting.rawValue)").font(.caption)
                                .foregroundStyle(parsed == nil ? Color.red : muted)
                            Spacer()
                            Button("Cancel") { editing = false }.keyboardShortcut(.cancelAction)
                            Button("Set") {
                                guard let n = setting.parse(draft) else { return }
                                value = n
                                editing = false
                            }.keyboardShortcut(.defaultAction).disabled(parsed == nil)
                        }
                    }.buttonStyle(.bordered).padding(16).frame(width: 274)
                }
        }.frame(height: 56)
    }
}

struct Home: View {
    @ObservedObject var app: Controller
    @ObservedObject var audio: Ambience

    init(app: Controller) {
        self.app = app
        audio = app.ambience
    }

    static func size(active: Bool, enabled: Bool) -> CGSize {
        CGSize(width: 360, height: (active ? 492 : 356) + (enabled ? 40 : 0))
    }
    @AppStorage("seconds") var seconds = 60
    @AppStorage("minutes") var minutes = 60
    @AppStorage("sound") var sound = true
    var body: some View {
        let active = app.session.phase == .work || app.session.phase == .paused
        let size = Self.size(active: active, enabled: audio.selection != "Off")
        VStack(spacing: 0) {
            HStack {
                Circle().fill(accent).frame(width: 10)
                Text("Acetyl").font(.system(size: 21, weight: .semibold)).tracking(-0.7)
                Spacer()
                Button { sound.toggle() } label: {
                    Image(systemName: sound ? "speaker.wave.2" : "speaker.slash")
                        .font(.system(size: 16)).frame(width: 32, height: 32)
                }.help(sound ? "Mute timer chimes" : "Enable timer chimes")
            }
            Spacer()
            if active {
                Dial(phase: app.session.phase, remaining: app.left, duration: app.session.duration)
                Spacer()
                Button("End session") { app.reset() }.foregroundStyle(muted)
                Spacer()
            } else {
                Divider()
                DurationRow(label: "Fixation", setting: .fixation, value: $seconds)
                Divider()
                DurationRow(label: "Work", setting: .work, value: $minutes)
                Divider()
            }
            AmbienceRow(audio: audio, ready: !active)
            Divider()
            Spacer()
            Button {
                if active { app.pause() }
                else { app.begin(seconds, minutes) }
            } label: {
                HStack {
                    Text(!active ? "Start session" : app.session.phase == .paused ? "Resume" : "Pause")
                    if !active { Image(systemName: "arrow.right").foregroundStyle(accent) }
                }.font(.system(size: 16, weight: .semibold))
                    .frame(maxWidth: .infinity).frame(height: 50)
                    .foregroundStyle(paper).background(ink, in: RoundedRectangle(cornerRadius: 14))
            }
            if !active {
                Text("Esc to cancel fixation  ·  Space to skip").font(.caption).foregroundStyle(muted).padding(.top, 12)
            }
        }.buttonStyle(.plain).foregroundStyle(ink).padding(.horizontal, 32).padding(.bottom, 22)
            .padding(.top, 8).frame(width: size.width, height: size.height)
            .onChange(of: audio.selection) { app.resizeHome() }.background(paper)
    }
}
