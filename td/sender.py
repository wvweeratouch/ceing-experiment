"""
CEING Experiment — MediaPipe to OSC Bridge (sender.py)
=====================================================
Captures webcam, runs MediaPipe Holistic (pose + hands),
sends landmark data as OSC messages to TouchDesigner.

Usage:
    python sender.py                    # defaults: port 7000, camera 0
    python sender.py --port 8000        # custom OSC port
    python sender.py --camera 1         # different webcam
    python sender.py --no-preview       # headless (no OpenCV window)

Dependencies:
    pip install mediapipe opencv-python python-osc
"""

import argparse
import time
import cv2
import mediapipe as mp
from pythonosc import udp_client

# ── MediaPipe setup ──────────────────────────────────────────────────
mp_holistic = mp.solutions.holistic
mp_drawing = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles

# Landmark counts
NUM_POSE = 33
NUM_HAND = 21


def build_parser():
    p = argparse.ArgumentParser(description="CEING: MediaPipe → OSC bridge")
    p.add_argument("--port", type=int, default=7000, help="OSC destination port (default 7000)")
    p.add_argument("--host", type=str, default="127.0.0.1", help="OSC destination host")
    p.add_argument("--camera", type=int, default=0, help="Camera index (default 0)")
    p.add_argument("--width", type=int, default=640, help="Capture width")
    p.add_argument("--height", type=int, default=480, help="Capture height")
    p.add_argument("--no-preview", action="store_true", help="Disable preview window")
    return p


def send_landmarks(client, results):
    """Pack and send all landmark data as OSC messages."""

    pose_ok = 0
    hand_l = 0
    hand_r = 0

    # ── Pose (33 landmarks) ──
    if results.pose_landmarks:
        pose_ok = 1
        for i, lm in enumerate(results.pose_landmarks.landmark):
            client.send_message(f"/pose/{i}", [lm.x, lm.y, lm.z, lm.visibility])

    # ── Left hand (21 landmarks) ──
    if results.left_hand_landmarks:
        hand_l = 1
        for i, lm in enumerate(results.left_hand_landmarks.landmark):
            client.send_message(f"/hand/left/{i}", [lm.x, lm.y, lm.z])

    # ── Right hand (21 landmarks) ──
    if results.right_hand_landmarks:
        hand_r = 1
        for i, lm in enumerate(results.right_hand_landmarks.landmark):
            client.send_message(f"/hand/right/{i}", [lm.x, lm.y, lm.z])

    return pose_ok, hand_l, hand_r


def draw_preview(frame, results):
    """Draw skeleton overlay on the frame for debugging."""

    # Pose
    if results.pose_landmarks:
        mp_drawing.draw_landmarks(
            frame,
            results.pose_landmarks,
            mp_holistic.POSE_CONNECTIONS,
            landmark_drawing_spec=mp_drawing_styles.get_default_pose_landmarks_style(),
        )

    # Left hand
    if results.left_hand_landmarks:
        mp_drawing.draw_landmarks(
            frame,
            results.left_hand_landmarks,
            mp_holistic.HAND_CONNECTIONS,
            landmark_drawing_spec=mp_drawing.DrawingSpec(color=(0, 255, 128), thickness=1, circle_radius=2),
            connection_drawing_spec=mp_drawing.DrawingSpec(color=(0, 200, 100), thickness=1),
        )

    # Right hand
    if results.right_hand_landmarks:
        mp_drawing.draw_landmarks(
            frame,
            results.right_hand_landmarks,
            mp_holistic.HAND_CONNECTIONS,
            landmark_drawing_spec=mp_drawing.DrawingSpec(color=(255, 128, 0), thickness=1, circle_radius=2),
            connection_drawing_spec=mp_drawing.DrawingSpec(color=(200, 100, 0), thickness=1),
        )


def main():
    args = build_parser().parse_args()

    # OSC client
    client = udp_client.SimpleUDPClient(args.host, args.port)
    print(f"[CEING] OSC → {args.host}:{args.port}")

    # Webcam
    cap = cv2.VideoCapture(args.camera)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, args.width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, args.height)
    if not cap.isOpened():
        print(f"[CEING] ERROR: Cannot open camera {args.camera}")
        return

    print(f"[CEING] Camera {args.camera} opened ({args.width}x{args.height})")
    print("[CEING] Press 'q' to quit" if not args.no_preview else "[CEING] Ctrl+C to quit")

    # FPS tracking
    frame_count = 0
    fps = 0.0
    fps_time = time.time()

    with mp_holistic.Holistic(
        static_image_mode=False,
        model_complexity=1,
        smooth_landmarks=True,
        enable_segmentation=False,
        min_detection_confidence=0.5,
        min_tracking_confidence=0.5,
    ) as holistic:

        while True:
            ret, frame = cap.read()
            if not ret:
                print("[CEING] Lost camera feed")
                break

            # Flip horizontally for mirror view
            frame = cv2.flip(frame, 1)

            # MediaPipe needs RGB
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            rgb.flags.writeable = False
            results = holistic.process(rgb)
            rgb.flags.writeable = True

            # Send OSC
            pose_ok, hand_l, hand_r = send_landmarks(client, results)

            # FPS calculation
            frame_count += 1
            now = time.time()
            elapsed = now - fps_time
            if elapsed >= 1.0:
                fps = frame_count / elapsed
                frame_count = 0
                fps_time = now

            # Send meta
            client.send_message("/meta", [fps, pose_ok, hand_l, hand_r])

            # Preview window
            if not args.no_preview:
                draw_preview(frame, results)

                # HUD overlay
                status = f"FPS: {fps:.0f} | Pose: {'OK' if pose_ok else '--'} | L: {'OK' if hand_l else '--'} | R: {'OK' if hand_r else '--'}"
                cv2.putText(frame, status, (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 200, 200), 1)
                cv2.putText(frame, f"OSC -> :{args.port}", (10, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (100, 100, 100), 1)

                cv2.imshow("CEING Sender", frame)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break

    cap.release()
    if not args.no_preview:
        cv2.destroyAllWindows()
    print("[CEING] Stopped")


if __name__ == "__main__":
    main()
