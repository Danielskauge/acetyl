import Foundation

enum DurationSetting: String, CaseIterable {
    case fixation = "seconds", work = "minutes"
    var range: ClosedRange<Int> { self == .fixation ? 1...120 : 1...240 }
    func acceptsSavedValue(_ value: Int) -> Bool {
        range.contains(value) || (self == .fixation && value == 0)
    }
    func parse(_ text: String) -> Int? {
        guard let n = Int(text), range.contains(n) else { return nil }
        return n
    }
}

struct Session {
    enum Phase { case ready, gaze, work, paused, done }
    private(set) var phase = Phase.ready
    private var deadline: Date = .distantPast
    private var held: TimeInterval = 0
    private(set) var duration: TimeInterval = 0

    mutating func begin(seconds: Int, minutes: Int, now: Date) {
        duration = Double(minutes * 60)
        if seconds == 0 { work(now: now); return }
        phase = .gaze
        deadline = now.addingTimeInterval(Double(seconds))
    }

    mutating func work(now: Date) {
        phase = .work
        deadline = now.addingTimeInterval(duration)
    }

    mutating func tick(now: Date) {
        if phase == .gaze && now >= deadline { work(now: deadline) }
        if phase == .work && now >= deadline { phase = .done }
    }

    func remaining(now: Date) -> TimeInterval {
        phase == .paused ? held : max(0, deadline.timeIntervalSince(now))
    }

    mutating func togglePause(now: Date) {
        tick(now: now)
        if phase == .work {
            held = remaining(now: now)
            phase = .paused
        } else if phase == .paused {
            deadline = now.addingTimeInterval(held)
            phase = .work
        }
    }
}

func clockText(_ seconds: TimeInterval) -> String {
    let s = Int(ceil(seconds))
    return String(format: "%02d:%02d", s / 60, s % 60)
}
