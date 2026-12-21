# Acetyl

[Website](https://danielskauge.github.io/acetyl/) · [Download for macOS](https://github.com/Danielskauge/acetyl/releases/latest/download/Acetyl.zip) · [Download for Ubuntu](https://github.com/Danielskauge/acetyl/releases/latest/download/Acetyl.deb)

**One quiet minute before work. A clear signal to stop.**

Acetyl is a small focus timer for macOS and Ubuntu. Start a session with fixation enabled and your desktop gives way to a single, stationary point. When the point disappears, your work timer starts. When time is up, a full-screen message stays until you dismiss it, even with sound off.

<p align="center">
  <img src="docs/home.png" width="29%" alt="Setup with one minute of fixation and 60 minutes of work">
  <img src="docs/gaze.png" width="32%" alt="A small crosshair and bull’s-eye centered on a dark screen">
  <img src="docs/done.png" width="32%" alt="Full-screen Session complete message with a Dismiss button">
</p>

There are no automatic cycles, streaks, or accounts. Acetyl saves your settings locally. It never uses a camera or tracks your gaze.

## Try it

Open the task you want to work on first. Start Acetyl, choose your durations, and click **Start session**. Choose **Fixation → Off** to start work immediately. Acetyl remembers this choice and still shows the full-screen ending.

During fixation, rest your eyes on the center of the target and blink naturally. **Space** skips straight to work. **Esc** cancels fixation.

The defaults are **60 seconds** and **60 minutes**. Both menus offer 30, 45, 60, and 90 in their respective units. Choose **Custom…** to drag a slider or type a value from 1–120 seconds or 1–240 minutes.

**Ambience** is off by default. Choose **Brown noise**, **Light rain**, **Soft wind**, or **Orbit** (slow synth chords and a sparse melody) and press play for a ten-second preview. Use your computer’s volume controls for ambience. The speaker button controls timer chimes separately. Your selection carries over to the next session.

The sound starts when work begins, pauses with the work timer, and stops when the session ends. You can change it mid-session. All four stereo loops are synthesized and bundled with the app, so playback works offline.

During work, click the Mac menu bar countdown or restore the Ubuntu window from the dock to pause, resume, or end early. On Ubuntu, a tray menu is also available on supported desktops. Closing the controls keeps the timer running. Quitting the app ends the session.

## Install

Visit the [download page](https://danielskauge.github.io/acetyl/) for the latest version and first-launch help. Acetyl follows the system light or dark setting on macOS and Ubuntu GNOME. The full-screen target and closing shade stay dark.

**macOS 14 or newer** · Unzip Acetyl.zip and drag Acetyl into Applications. The universal build supports Apple Silicon and Intel. It is locally signed and has not been notarized by Apple. See [Apple’s guidance](https://support.apple.com/en-us/102445) if macOS cannot verify it.

**Ubuntu 24.04 LTS** · Open Acetyl.deb with App Center or run `sudo apt install ./Acetyl.deb` from the download directory. If you previously installed from source, remove your old per-user Acetyl launcher so the system copy appears in Applications.

## Build from source

Download the [source ZIP](https://github.com/Danielskauge/acetyl/archive/refs/heads/main.zip) and extract it, or clone the repository. Run the commands below from the project directory.

### Ubuntu

Use the system Python and Qt packages. The installer adds Acetyl to your Applications menu for your user only.

```sh
sudo apt update
sudo apt install python3-pyqt5 python3-pyqt5.qtmultimedia libqt5multimedia5-plugins qtwayland5 libqt5svg5 libnotify-bin pulseaudio-utils sound-theme-freedesktop
./ubuntu/install.sh
```

You can also launch directly with `/usr/bin/python3 ubuntu/acetyl.py`. To update the installed copy, run the installer again from the updated source.

Acetyl requests a full-screen window on each display. During fixation, only the display where you started the session shows the target. At the end, each display shows **Session complete**. [GNOME’s focus rules](https://blogs.gnome.org/shell-dev/2024/09/20/understanding-gnome-shells-focus-stealing-prevention/) can keep a background window behind another app, especially on Wayland. Acetyl also sends a desktop notification. Try a one-minute work session on your desktop to check its behavior.

### macOS

With Xcode Command Line Tools installed, build and open the locally signed app.

```sh
./build.sh
open Acetyl.app
```

You can move Acetyl.app to Applications. Fixation fills the display where you started. The closing shade covers all connected displays.

## Why a point?

The idea came from a simple habit of picking a spot on a timer and looking at it before starting work. Acetyl gives that spot a screen of its own. There are no moving digits or progress indicators competing for your gaze.

**The shape has evidence behind it.** [Thaler and colleagues (2013)](https://pubmed.ncbi.nlm.nih.gov/23099046/) compared seven fixation targets in 17-second trials. The combined bull’s-eye and crosshair was the only design that scored low on both gaze dispersion and the rate of tiny eye movements called microsaccades. Acetyl borrows that shape to give the eye a steady reference.

**The name comes from acetylcholine.** [Parikh and colleagues (2007)](https://pubmed.ncbi.nlm.nih.gov/17920021/) recorded brief increases in prefrontal acetylcholine when rats detected cues. That finding raises an interesting question about how attention shifts at the start of a task. It leaves open whether looking at a point before work changes acetylcholine in humans or improves performance afterward.

The one-minute default is a design choice. The practical question is whether the ritual makes it easier for you to start the task you intended and notice when it’s time to stop.

## Development

The original audio files are included. To regenerate them, run `python3 Audio/generate.py` and `python3 Audio/orbit.py` with NumPy and SciPy installed.

The Mac app uses SwiftUI and AppKit. The Ubuntu app uses Python and Qt 5. The two implementations run locally and have separate timer tests.

`./build.sh` runs the Swift tests before building. On Ubuntu, run `/usr/bin/python3 -m unittest discover -s ubuntu -v` from a desktop session. [Desktop tests](https://github.com/Danielskauge/acetyl/actions/workflows/desktop.yml) exercise the Ubuntu interface on virtual X11 (Openbox) and Wayland (Weston) desktops and build the Mac app.
