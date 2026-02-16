# CEING

**Where body becomes instrument — movement generates light and sound.**

[**Try it live**](https://wvweeratouch.github.io/ceing-experiment/) — open in browser, allow camera, move.

---

## Concept

CEING explores the body as a generative instrument. No controllers, no buttons — just you and a camera. Your movement drives both visuals and sound in real time, creating a feedback loop between dancer and digital space.

The work draws from **Khwan Dance** and Pichet Klunchun's **No.60** methodology — a system that decodes Thai classical dance into generative movement principles. No.60 treats the body not as a shape to be copied, but as a field of forces: focal points that anchor awareness, energies that circulate rather than accumulate, lines that transform into curves, and a sustained consciousness threading through all motion.

These four principles become four digital scenes. Each translates a different quality of movement into light and sound — asking what happens when centuries-old embodied knowledge meets real-time computation. The body already knows how to generate. The screen just makes it visible.

---

## The Four Scenes

### 1. Celestial

Gradient sky shifting between deep purple and gold, with floating particles drifting across the field. An ambient space — no tracking, no sound. A place to arrive before you begin.

### 2. Plexus

Your hands become a luminous web. Every landmark connects to every other — a cyan constellation that stretches and contracts as you move. Hand velocity triggers percussion: closed fist makes a kick, open hand a hi-hat, somewhere between a snare. Your hands become a drum machine.

### 3. Ghost

Trailing pose silhouettes that accumulate and decay — your movement leaves traces on a dark canvas. Colors shift from cool blue (stillness) through violet to warm amber (high energy). Each body joint carries its own bell: the head rings a temple bell, wrists are singing bowls, hips are gongs, ankles are chimes. Move fast enough and the bells ring themselves.

### 4. Mandala

Your body mirrors into an eight-fold kaleidoscope — every gesture reflected and rotated into a symmetric pattern that slowly accumulates. Joint movement triggers pentatonic melodies (C3–A4), creating an evolving musical texture that follows the speed and rhythm of your dance.

---

## Try It

1. Open the [live demo](https://wvweeratouch.github.io/ceing-experiment/)
2. Click to begin (enables audio)
3. Allow camera access
4. Move your body

Works best with your full body visible. Step back from the camera.

---

## Controls

| Key | Action |
|-----|--------|
| `1` `2` `3` `4` | Switch scene |
| `F` | Toggle fullscreen |
| `M` | Mirror / flip camera |

You can also click scene buttons in the top bar or scene previews at the bottom.

---

## Technical

- **MediaPipe Pose** — 33 body landmarks (scenes 3, 4)
- **MediaPipe Hands** — 21 landmarks per hand, up to 2 hands (scene 2)
- **Web Audio API** — FM synthesis (bells), noise-based percussion (kick/snare/hihat), oscillator pairs (pentatonic melody)
- **Canvas 2D** — all rendering on a 960×540 canvas
- **Single file** — everything in one `index.html`, no build step, no server, no dependencies to install

Models switch automatically per scene. Scene 1 uses no tracking.

---

## TouchDesigner Version

The `td/` directory contains an alternative approach for running CEING inside TouchDesigner:

- **OSC bridge** (`sender.py`) — Python script that captures webcam, runs MediaPipe, and sends landmark data via OSC to TouchDesigner
- **TD helper scripts** (`td_scripts.py`) — ready-made functions for reading landmarks, computing velocity, triggering bells
- **Better alternative**: [mediapipe-touchdesigner](https://github.com/torinmb/mediapipe-touchdesigner) plugin runs MediaPipe natively in TD via embedded Chromium — no Python needed

See [`td/README.md`](td/README.md) for setup details.

---

## Credits

**Wave Pongruengkiat** — [@wvweeratouch](https://github.com/wvweeratouch)

Built on movement principles from **Khwan Dance** and **Pichet Klunchun Dance Company**'s No.60 methodology.

Made with [MediaPipe](https://mediapipe.dev/) and [Web Audio API](https://developer.mozilla.org/en-US/docs/Web/API/Web_Audio_API).
