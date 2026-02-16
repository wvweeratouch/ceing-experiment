# CEING Experiment — TouchDesigner Version (Webcam)

## Architecture

```
[Webcam] → [Python: sender.py] → [OSC / UDP] → [TouchDesigner]
              MediaPipe Holistic      port 7000     OSC In CHOP
              (runs in terminal)                    → CHOPs → TOPs + Audio
```

Two parts:
1. **sender.py** — Standalone Python script that captures your webcam, runs MediaPipe, and sends body/hand data as OSC
2. **TouchDesigner project** — Receives OSC data and drives visuals + audio

---

## 1. Install Dependencies

Open Git Bash or any terminal:

```bash
pip install mediapipe opencv-python python-osc
```

---

## 2. Run the Sender

```bash
cd "C:/Users/pweer/ghq/github.com/wvweeratouch/Bri-yarni/ψ/lab/ceing-experiment/td"
python sender.py
```

You should see a webcam preview window with skeleton overlay.
The HUD shows: FPS, Pose status, Left/Right hand status.

**Options:**
| Flag | Default | Description |
|------|---------|-------------|
| `--port` | 7000 | OSC port (match TD's OSC In CHOP) |
| `--camera` | 0 | Camera index (try 1 if 0 doesn't work) |
| `--no-preview` | off | Run without preview window |

Press **q** to quit (or Ctrl+C if `--no-preview`).

---

## 3. TouchDesigner Setup

### 3.1 OSC In CHOP — Receive Data

1. Create: **CHOP → OSC In**
2. Settings:
   - **Network Port**: `7000`
   - **Protocol**: UDP
   - **Active**: On
3. Name it: `oscin1`

Once sender.py is running, you should see channels populating:
```
pose/0:0  pose/0:1  pose/0:2  pose/0:3    (x, y, z, visibility)
pose/1:0  pose/1:1  ...
...
hand/left/0:0   hand/left/0:1   hand/left/0:2
...
hand/right/0:0  ...
meta:0  meta:1  meta:2  meta:3             (fps, pose_ok, hand_l, hand_r)
```

### 3.2 Import Helper Scripts

In any **Script CHOP** or **Script TOP**, add at the top:

```python
import sys
sys.path.append('C:/Users/pweer/ghq/github.com/wvweeratouch/Bri-yarni/ψ/lab/ceing-experiment/td')
import td_scripts
```

---

## 4. Scene Recipes

### Scene 1 — Celestial (Background Gradient)

No tracking needed — pure visual.

| Node | Type | Settings |
|------|------|----------|
| `ramp1` | TOP: Ramp | Type: Linear, vertical |
| `lookup1` | TOP: Lookup | Use a color palette: deep purple (#0a0520) → purple (#4a1a7e) → gold (#d4af37) |
| `noise1` | TOP: Noise | Subtle animation (translate Y slowly) |
| `comp1` | TOP: Composite | Layer particles on top |

For animated particles, use **Instancing** with a **Particle SOP** or **Noise CHOP** driving point positions.

---

### Scene 2 — Plexus (Hand Network)

Needs: **Hand landmarks** from OSC

**Node chain:**

| Step | Node | Type | Purpose |
|------|------|------|---------|
| 1 | `oscin1` | CHOP: OSC In | Receives all data |
| 2 | `select_hands` | CHOP: Select | Pattern: `hand/*` — isolate hand channels |
| 3 | `script_plexus` | CHOP: Script | Compute velocity + finger spread |
| 4 | `line1` | SOP: Line/Instancing | Draw connections between landmarks |
| 5 | `render_plexus` | TOP: Render | Cyan on black |

**script_plexus Script CHOP code:**

```python
import td_scripts

def onCook(scriptOp):
    scriptOp.clear()
    osc = op('oscin1')

    # Read all hand landmarks
    hands = []
    for side in ['left', 'right']:
        pts = []
        for i in range(21):
            xyz = td_scripts.get_hand_xyz(osc, side, i)
            if xyz:
                pts.append(xyz)
        if len(pts) == 21:
            hands.append(pts)

    if not hands:
        return

    # Compute finger spread for drum type selection
    for hand in hands:
        spread = td_scripts.finger_spread(hand)
        dtype = td_scripts.drum_type(spread)
        # Output: 'spread' and 'drum_type' channels
        # Use these to trigger Audio File In or Oscillator CHOPs

    scriptOp.appendChan('spread').vals = [spread]
    scriptOp.appendChan('drum_type_kick').vals = [1 if dtype == 'kick' else 0]
    scriptOp.appendChan('drum_type_snare').vals = [1 if dtype == 'snare' else 0]
    scriptOp.appendChan('drum_type_hihat').vals = [1 if dtype == 'hihat' else 0]
```

**Audio trigger:** Use a **CHOP Execute** DAT watching `script_plexus` to trigger sounds.

---

### Scene 3 — Ghost (Feedback Trail) ← Start here!

Needs: **Pose landmarks** from OSC. Quickest visual result with Feedback TOP.

**Node chain:**

| Step | Node | Type | Purpose |
|------|------|------|---------|
| 1 | `oscin1` | CHOP: OSC In | Receives all data |
| 2 | `select_pose` | CHOP: Select | Pattern: `pose/*` — isolate pose channels |
| 3 | `script_ghost` | CHOP: Script | Compute energy + bell triggers |
| 4 | `script_ghost_top` | TOP: Script | Draw body glow on dark canvas |
| 5 | `feedback1` | TOP: Feedback | Create ghost trail effect |
| 6 | `level1` | TOP: Level | Fade: Brightness -0.005 to -0.02 (ghost fade rate) |
| 7 | `comp_ghost` | TOP: Composite | Combine feedback + current frame |

**The feedback loop:**
```
script_ghost_top → comp_ghost → level1 → feedback1 → (back to comp_ghost)
```

**script_ghost Script CHOP code:**

```python
import td_scripts

# Create one tracker instance (persists across frames)
if not hasattr(op, '_energy_tracker'):
    op._energy_tracker = td_scripts.EnergyTracker(smooth=0.92)
if not hasattr(op, '_prev_pose'):
    op._prev_pose = {}

def onCook(scriptOp):
    scriptOp.clear()
    osc = op('oscin1')
    tracker = op._energy_tracker

    # Read current pose
    curr = {}
    for j in td_scripts.BODY_JOINTS:
        data = td_scripts.get_pose_xyz(osc, j)
        if data and data[3] > 0.4:  # visibility threshold
            curr[j] = data

    # Compute average velocity
    prev = op._prev_pose
    total_vel = 0.0
    count = 0
    for j in curr:
        if j in prev:
            v = td_scripts.velocity(curr[j][0], curr[j][1], curr[j][2],
                                     prev[j][0], prev[j][1], prev[j][2])
            total_vel += v
            count += 1
    avg_vel = total_vel / count if count > 0 else 0.0

    # Smooth energy
    energy = tracker.update(avg_vel)

    # Color from energy
    r, g, b = td_scripts.energy_to_rgb_normalized(energy)

    # Output channels
    scriptOp.appendChan('energy').vals = [energy]
    scriptOp.appendChan('avg_velocity').vals = [avg_vel]
    scriptOp.appendChan('color_r').vals = [r]
    scriptOp.appendChan('color_g').vals = [g]
    scriptOp.appendChan('color_b').vals = [b]

    # Bell trigger: find fastest-moving bell joint
    max_vel = 0.0
    max_joint = -1
    for j in td_scripts.BELL_JOINTS:
        if j in curr and j in prev:
            v = td_scripts.velocity(curr[j][0], curr[j][1], curr[j][2],
                                     prev[j][0], prev[j][1], prev[j][2])
            if v > max_vel:
                max_vel = v
                max_joint = j

    scriptOp.appendChan('bell_trigger').vals = [1 if max_vel > 0.02 else 0]
    scriptOp.appendChan('bell_joint').vals = [max_joint]
    scriptOp.appendChan('bell_velocity').vals = [max_vel]

    if max_joint >= 0 and max_joint in td_scripts.BELL_PARAMS:
        bp = td_scripts.BELL_PARAMS[max_joint]
        scriptOp.appendChan('bell_freq').vals = [bp['freq']]
        scriptOp.appendChan('bell_ratio').vals = [bp['ratio']]
        scriptOp.appendChan('bell_decay').vals = [bp['decay']]

    # Save for next frame
    op._prev_pose = curr
```

**script_ghost_top Script TOP code:**

```python
# Script TOP — draws glowing body points on a dark canvas
# Resolution: 960 x 540

def onCook(scriptOp):
    scriptOp.clear()
    osc = op('oscin1')
    ghost_chop = op('script_ghost')

    energy = ghost_chop['energy'].eval() if ghost_chop.numChans > 0 else 0
    r = ghost_chop['color_r'].eval() if 'color_r' in ghost_chop.chans() else 0.3
    g = ghost_chop['color_g'].eval() if 'color_g' in ghost_chop.chans() else 0.4
    b = ghost_chop['color_b'].eval() if 'color_b' in ghost_chop.chans() else 0.8

    # Draw glow at each visible joint
    # (In practice, use a Circle TOP instanced at joint positions
    #  for better performance — this is the concept)
```

**Bell audio:** Wire `bell_trigger`, `bell_freq`, `bell_ratio`, `bell_decay` from `script_ghost` into an **Audio Oscillator CHOP** with FM synthesis. Use a **CHOP Execute** DAT to start/stop oscillators on trigger.

---

### Scene 4 — Mandala (Kaleidoscope)

Needs: **Pose landmarks** from OSC

**Node chain:**

| Step | Node | Type | Purpose |
|------|------|------|---------|
| 1 | `script_mandala` | CHOP: Script | Track velocity, pick notes |
| 2 | `script_mandala_top` | TOP: Script | Draw pose dots |
| 3 | `transform1–8` | TOP: Transform | 8× rotations (0°, 45°, 90°...) + mirror alternating |
| 4 | `comp_mandala` | TOP: Composite | Stack all 8 layers (Add mode) |
| 5 | `feedback2` | TOP: Feedback | Slow trail (very slow fade = 0.03 opacity) |
| 6 | `level2` | TOP: Level | Brightness -0.002 |

**script_mandala CHOP code:**

```python
import td_scripts

if not hasattr(op, '_prev_pose_m'):
    op._prev_pose_m = {}

def onCook(scriptOp):
    scriptOp.clear()
    osc = op('oscin1')

    curr = {}
    for j in td_scripts.BODY_JOINTS:
        data = td_scripts.get_pose_xyz(osc, j)
        if data and data[3] > 0.4:
            curr[j] = data

    prev = op._prev_pose_m
    max_vel = 0.0
    max_idx = 0
    for idx, j in enumerate(td_scripts.BODY_JOINTS):
        if j in curr and j in prev:
            v = td_scripts.velocity(curr[j][0], curr[j][1], curr[j][2],
                                     prev[j][0], prev[j][1], prev[j][2])
            if v > max_vel:
                max_vel = v
                max_idx = idx

    # Note trigger
    note_trigger = 1 if max_vel > 0.015 else 0
    freq, name, ni = td_scripts.pick_note(max_idx)

    scriptOp.appendChan('note_trigger').vals = [note_trigger]
    scriptOp.appendChan('note_freq').vals = [freq]
    scriptOp.appendChan('note_index').vals = [ni]
    scriptOp.appendChan('max_velocity').vals = [max_vel]

    op._prev_pose_m = curr
```

**Colors:** Mandala uses warm palette — `#d4af37` (gold), `#c87533` (copper), `#e8967a` (salmon), `#8b1a1a` (dark red). Set these as point colors cycling by landmark index.

**Audio:** Wire `note_trigger` + `note_freq` into an **Audio Oscillator CHOP** (sine + triangle mix) with ADSR envelope (attack 0.03s, sustain 0.15s, decay 0.6s).

---

## 5. Quick Test Checklist

1. **Sender works?**
   - Run `python sender.py` — see webcam with skeleton? Pose/Hand status shows OK?

2. **OSC arrives in TD?**
   - `oscin1` CHOP shows channels populating? `meta:0` shows FPS > 0?

3. **Ghost scene (Scene 3) as first test:**
   - Feedback TOP shows ghostly trails when you move?
   - Energy channel responds to motion speed?
   - Bell triggers fire when specific joints move fast?

---

## OSC Message Reference

| Address | Args | Description |
|---------|------|-------------|
| `/pose/{0-32}` | x y z visibility | 33 pose landmarks |
| `/hand/left/{0-20}` | x y z | 21 left hand landmarks |
| `/hand/right/{0-20}` | x y z | 21 right hand landmarks |
| `/meta` | fps pose_ok hand_l hand_r | Status info |

All coordinates are **normalized** (0.0 to 1.0). Multiply by resolution in TD.

---

## File Map

```
td/
├── sender.py       ← Run this in terminal (MediaPipe → OSC)
├── td_scripts.py   ← Import in TD Script nodes
└── README.md       ← You are here
```
