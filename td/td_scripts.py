"""
CEING Experiment — TouchDesigner Helper Functions (td_scripts.py)
================================================================
Python functions to paste into TD Script CHOPs / Script TOPs.
Import this module in TD or copy individual functions into nodes.

In TD's Script CHOP, add to the module search path:
    import sys
    sys.path.append('C:/Users/pweer/ghq/github.com/wvweeratouch/Bri-yarni/ψ/lab/ceing-experiment/td')
    import td_scripts
"""

import math

# ─── CONSTANTS ───────────────────────────────────────────────────────

# Pentatonic scale (C3 to A4) — used by Scene 4 Mandala
PENTATONIC_FREQS = [130.81, 146.83, 164.81, 196.0, 220.0, 261.63, 293.66, 329.63, 392.0, 440.0]
PENTATONIC_NAMES = ["C3", "D3", "E3", "G3", "A3", "C4", "D4", "E4", "G4", "A4"]

# Bell parameters per joint — Scene 3 Ghost
# Joint indices matching MediaPipe pose landmarks
BELL_PARAMS = {
    0:  {"name": "Temple",  "freq": 120, "ratio": 2.76, "mod_idx": 6,  "decay": 2.5, "vol": 0.3},
    15: {"name": "Bowl L",  "freq": 180, "ratio": 3.5,  "mod_idx": 4,  "decay": 3.0, "vol": 0.2},
    16: {"name": "Bowl R",  "freq": 220, "ratio": 3.5,  "mod_idx": 4,  "decay": 3.0, "vol": 0.2},
    23: {"name": "Gong L",  "freq": 65,  "ratio": 1.41, "mod_idx": 10, "decay": 4.0, "vol": 0.25},
    24: {"name": "Gong R",  "freq": 80,  "ratio": 1.41, "mod_idx": 10, "decay": 4.0, "vol": 0.25},
    27: {"name": "Chime L", "freq": 800, "ratio": 5.43, "mod_idx": 3,  "decay": 1.2, "vol": 0.15},
    28: {"name": "Chime R", "freq": 900, "ratio": 5.43, "mod_idx": 3,  "decay": 1.2, "vol": 0.15},
}

# Bell joint indices (for iteration)
BELL_JOINTS = [0, 15, 16, 23, 24, 27, 28]

# Key body joints for tracking (head, shoulders, elbows, wrists, hips, knees, ankles)
BODY_JOINTS = [0, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28]

# Fingertip indices (for hand landmarks)
FINGERTIPS = [4, 8, 12, 16, 20]


# ─── VELOCITY ────────────────────────────────────────────────────────

def velocity(curr_x, curr_y, curr_z, prev_x, prev_y, prev_z):
    """
    Joint velocity from position delta between frames.
    Use in Script CHOP to compute per-joint speed.

    Returns: float (Euclidean distance)
    """
    dx = curr_x - prev_x
    dy = curr_y - prev_y
    dz = curr_z - prev_z
    return math.sqrt(dx * dx + dy * dy + dz * dz)


def velocity_2d(curr_x, curr_y, prev_x, prev_y):
    """2D velocity (ignoring depth)."""
    dx = curr_x - prev_x
    dy = curr_y - prev_y
    return math.sqrt(dx * dx + dy * dy)


# ─── FINGER SPREAD (Scene 2 — Plexus) ───────────────────────────────

def finger_spread(hand_landmarks):
    """
    Measure finger spread from hand landmarks.
    Used in Scene 2 to select drum type:
      spread < 0.15 → Kick
      spread > 0.40 → HiHat
      else          → Snare

    Args:
        hand_landmarks: list of 21 dicts with 'x', 'y', 'z' keys,
                        or list of 21 tuples (x, y, z)

    Returns: float (average pairwise distance between fingertips)
    """
    tips = []
    for i in FINGERTIPS:
        lm = hand_landmarks[i]
        if isinstance(lm, dict):
            tips.append((lm["x"], lm["y"], lm["z"]))
        else:
            tips.append((lm[0], lm[1], lm[2]))

    total = 0.0
    count = 0
    for i in range(5):
        for j in range(i + 1, 5):
            dx = tips[i][0] - tips[j][0]
            dy = tips[i][1] - tips[j][1]
            dz = tips[i][2] - tips[j][2]
            total += math.sqrt(dx * dx + dy * dy + dz * dz)
            count += 1

    return total / count if count > 0 else 0.0


def drum_type(spread_value):
    """
    Pick drum sound from finger spread value.
    Returns: 'kick', 'snare', or 'hihat'
    """
    if spread_value < 0.15:
        return "kick"
    elif spread_value > 0.40:
        return "hihat"
    else:
        return "snare"


# ─── ENERGY SMOOTHING (Scene 3 — Ghost) ─────────────────────────────

class EnergyTracker:
    """
    Smooth energy accumulator for Scene 3 Ghost.
    Matches the web version's exponential smoothing.

    Usage in TD Script CHOP:
        tracker = td_scripts.EnergyTracker(smooth=0.92)
        # each frame:
        energy = tracker.update(avg_velocity)
    """

    def __init__(self, smooth=0.92, scale=12.0, max_val=1.0):
        self.smooth = smooth
        self.scale = scale
        self.max_val = max_val
        self.energy = 0.0

    def update(self, avg_velocity):
        """Feed new velocity, get smoothed energy back."""
        raw = min(avg_velocity * self.scale, self.max_val)
        self.energy = self.energy * self.smooth + raw * (1.0 - self.smooth)
        return self.energy

    def reset(self):
        self.energy = 0.0


def energy_smooth(current_energy, avg_velocity, smooth=0.92, scale=12.0):
    """
    Stateless energy smoothing (one-liner version).
    current_energy * smooth + min(avg_velocity * scale, 1.0) * (1 - smooth)
    """
    raw = min(avg_velocity * scale, 1.0)
    return current_energy * smooth + raw * (1.0 - smooth)


# ─── NOTE PICKING (Scene 4 — Mandala) ───────────────────────────────

_last_note_idx = 0


def pick_note(joint_index):
    """
    Pick next pentatonic note with random walk, biased by joint.
    Matches the web version's melodic note selection.

    Args:
        joint_index: which body joint triggered the note

    Returns: (frequency, note_name, index)
    """
    global _last_note_idx
    import random

    direction = 1 if random.random() > 0.5 else -1
    step = 1 if random.random() > 0.3 else 2
    ni = _last_note_idx + direction * step

    # Wrap around
    if ni < 0:
        ni = len(PENTATONIC_FREQS) - 1
    if ni >= len(PENTATONIC_FREQS):
        ni = 0

    # Occasionally jump to joint-based note
    if random.random() > 0.7:
        ni = joint_index % len(PENTATONIC_FREQS)

    _last_note_idx = ni
    return PENTATONIC_FREQS[ni], PENTATONIC_NAMES[ni], ni


def pick_note_deterministic(joint_index):
    """
    Deterministic note selection (no randomness).
    Maps joint index directly to pentatonic scale.
    Useful if you want repeatable results in TD.
    """
    ni = joint_index % len(PENTATONIC_FREQS)
    return PENTATONIC_FREQS[ni], PENTATONIC_NAMES[ni], ni


# ─── COLOR MAPPING ──────────────────────────────────────────────────

def energy_to_rgb(energy):
    """
    Map energy (0.0 → 1.0) to color.
    Matches the web version's energyColor() function:
      Low  (0.0–0.33): Blue    → Purple-blue
      Mid  (0.33–0.66): Purple → Magenta
      High (0.66–1.0):  Orange → Warm gold

    Returns: (r, g, b) each 0–255
    """
    e = max(0.0, min(1.0, energy))

    if e < 0.33:
        t = e / 0.33
        r = int(30 + t * 80)
        g = int(100 + t * 60)
        b = int(200 + t * 55)
    elif e < 0.66:
        t = (e - 0.33) / 0.33
        r = int(110 + t * 120)
        g = int(60 - t * 30)
        b = int(220 - t * 40)
    else:
        t = (e - 0.66) / 0.34
        r = int(230 + t * 25)
        g = int(80 + t * 120)
        b = int(30 + t * 80)

    return (min(r, 255), min(g, 255), min(b, 255))


def energy_to_rgb_normalized(energy):
    """Same as energy_to_rgb but returns 0.0–1.0 range (for TD color parameters)."""
    r, g, b = energy_to_rgb(energy)
    return (r / 255.0, g / 255.0, b / 255.0)


# ─── TD CONVENIENCE ─────────────────────────────────────────────────

def osc_channel_name(prefix, index, axis):
    """
    Build the channel name that TD's OSC In CHOP creates.
    e.g. osc_channel_name('pose', 0, 'x') → 'pose/0:x'

    Use this to look up channels in Script CHOP:
        op('oscin1')[td_scripts.osc_channel_name('pose', 11, 'x')]
    """
    return f"{prefix}/{index}:{axis}"


def get_pose_xyz(osc_chop, joint_index):
    """
    Read pose joint from OSC In CHOP.
    Args:
        osc_chop: reference to the OSC In CHOP operator (op('oscin1'))
        joint_index: 0–32 (MediaPipe pose landmark index)
    Returns: (x, y, z, visibility) or None if channel missing
    """
    try:
        x = osc_chop[f"pose/{joint_index}:0"].eval()
        y = osc_chop[f"pose/{joint_index}:1"].eval()
        z = osc_chop[f"pose/{joint_index}:2"].eval()
        v = osc_chop[f"pose/{joint_index}:3"].eval()
        return (x, y, z, v)
    except Exception:
        return None


def get_hand_xyz(osc_chop, side, finger_index):
    """
    Read hand landmark from OSC In CHOP.
    Args:
        osc_chop: reference to the OSC In CHOP operator
        side: 'left' or 'right'
        finger_index: 0–20 (MediaPipe hand landmark index)
    Returns: (x, y, z) or None
    """
    try:
        x = osc_chop[f"hand/{side}/{finger_index}:0"].eval()
        y = osc_chop[f"hand/{side}/{finger_index}:1"].eval()
        z = osc_chop[f"hand/{side}/{finger_index}:2"].eval()
        return (x, y, z)
    except Exception:
        return None
