import AVFoundation
import SwiftUI

final class Ambience: ObservableObject {
    static let choices = ["Off", "Brown noise", "Light rain", "Soft wind", "Orbit"]
    @Published var selection = UserDefaults.standard.string(forKey: "ambience") ?? "Off" {
        didSet {
            UserDefaults.standard.set(selection, forKey: "ambience")
            stop()
            if working { play() }
        }
    }
    @Published private(set) var previewing = false
    @Published private(set) var failed = false
    private var player: AVAudioPlayer?
    private var timeout: Timer?
    private var working = false

    func sync(_ phase: Session.Phase) {
        if previewing { stop() }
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
        audio.setVolume(1, fadeDuration: 0.8)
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
        HStack {
            Text("Ambience").font(.system(size: 16, weight: .medium))
            Spacer()
            if audio.failed {
                Image(systemName: "exclamationmark.triangle").help("Audio unavailable")
            }
            if ready && audio.selection != "Off" {
                Button(action: audio.preview) {
                    Image(systemName: audio.previewing ? "stop.circle.fill" : "play.circle")
                        .font(.system(size: 19))
                }.help(audio.previewing ? "Stop preview" : "Preview for 10 seconds")
            }
            Picker("Ambience", selection: $audio.selection) {
                ForEach(Ambience.choices, id: \.self) { Text($0).tag($0) }
            }.labelsHidden().pickerStyle(.menu).menuStyle(.borderlessButton).fixedSize()
        }.frame(height: 56)
    }
}
