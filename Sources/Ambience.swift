import AVFoundation
import SwiftUI

final class Ambience: ObservableObject {
    static let choices = ["Off", "Brown noise", "Light rain", "Soft wind"]
    @Published var selection = UserDefaults.standard.string(forKey: "ambience") ?? "Off" {
        didSet {
            UserDefaults.standard.set(selection, forKey: "ambience")
            stop()
            if working { play() }
        }
    }
    @Published var volume = (UserDefaults.standard.object(forKey: "ambientVolume") as? Double) ?? 0.35 {
        didSet {
            UserDefaults.standard.set(volume, forKey: "ambientVolume")
            player?.setVolume(Float(volume), fadeDuration: 0.08)
        }
    }
    @Published private(set) var previewing = false
    @Published private(set) var failed = false
    private var player: AVAudioPlayer?
    private var timeout: Timer?
    private var working = false

    func sync(_ phase: Session.Phase) {
        working = phase == .work
        if working { play() }
        else { stop() }
    }

    func preview() {
        if previewing { stop(); return }
        play()
        guard player != nil else { return }
        previewing = true
        timeout = Timer.scheduledTimer(withTimeInterval: 10, repeats: false) { [weak self] _ in
            self?.stop()
        }
    }

    private func play() {
        guard selection != "Off", player == nil else { return }
        guard Self.choices.contains(selection),
              let url = Bundle.main.url(forResource: selection, withExtension: "wav"),
              let audio = try? AVAudioPlayer(contentsOf: url) else { failed = true; return }
        audio.numberOfLoops = -1
        audio.volume = 0
        guard audio.play() else { failed = true; return }
        audio.setVolume(Float(volume), fadeDuration: 0.8)
        player = audio
    }

    func stop() {
        timeout?.invalidate()
        timeout = nil
        previewing = false
        failed = false
        guard let old = player else { return }
        player = nil
        old.setVolume(0, fadeDuration: 0.18)
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.2) { old.stop() }
    }
}

struct AmbienceRow: View {
    @ObservedObject var audio: Ambience
    let ready: Bool

    var body: some View {
        VStack(spacing: 0) {
            HStack {
                Text("Ambience").font(.system(size: 16, weight: .medium))
                Spacer()
                Picker("Ambience", selection: $audio.selection) {
                    ForEach(Ambience.choices, id: \.self) { Text($0).tag($0) }
                }.labelsHidden().pickerStyle(.menu).menuStyle(.borderlessButton).fixedSize()
            }.frame(height: 56)
            if audio.selection != "Off" {
                HStack(spacing: 12) {
                    if ready {
                        Button(action: audio.preview) {
                            Image(systemName: audio.previewing ? "stop.circle.fill" : "play.circle")
                                .font(.system(size: 21))
                        }.help(audio.previewing ? "Stop preview" : "Preview for 10 seconds")
                    }
                    if audio.failed {
                        Text("Audio unavailable").font(.caption)
                    } else {
                        Slider(value: $audio.volume, in: 0...1).tint(ink)
                            .accessibilityLabel("Ambience volume")
                        Text("\(Int((audio.volume * 100).rounded()))%").monospacedDigit()
                            .font(.caption).foregroundStyle(muted).frame(width: 36)
                    }
                }.frame(height: 28).padding(.bottom, 12)
            }
        }
    }
}
