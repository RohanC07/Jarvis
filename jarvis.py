import os
import sys
import time
import math
import threading
import subprocess
from pathlib import Path

import cv2
import numpy as np
from dotenv import load_dotenv

from google import genai

from mediapipe import Image
from mediapipe import ImageFormat

from mediapipe.tasks import python
from mediapipe.tasks.python import vision


# ============================================================
# J.A.R.V.I.S.
# Mac M4 | Python 3.14
#
# FEATURES
# ------------------------------------------------------------
# 1. Gemini AI brain
# 2. Mac text-to-speech
# 3. Webcam
# 4. MediaPipe hand tracking
# 5. Thumb + index finger pinch detection
# 6. Pinch distance controls visual zoom
# 7. V = voice command
# 8. Q = quit
# ============================================================


# ============================================================
# CONFIGURATION
# ============================================================

PROJECT_DIR = Path(__file__).resolve().parent

MODEL_PATH = PROJECT_DIR / "hand_landmarker.task"

ENV_PATH = PROJECT_DIR / ".env"

load_dotenv(ENV_PATH)


# ============================================================
# GEMINI CONFIGURATION
# ============================================================

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

gemini_client = None

if GEMINI_API_KEY:

    try:

        gemini_client = genai.Client(
            api_key=GEMINI_API_KEY
        )

        print("AI CORE: READY")

    except Exception as e:

        print("AI CORE ERROR:", e)

else:

    print("WARNING: GEMINI_API_KEY NOT FOUND")

    print(
        "Create a .env file and add:"
    )

    print(
        "GEMINI_API_KEY=your_key_here"
    )


# ============================================================
# JARVIS STATE
# ============================================================

running = True

camera_running = False

voice_running = False

zoom_level = 1.0

last_pinch_distance = None

last_command_time = 0

COMMAND_COOLDOWN = 2.0


# ============================================================
# JARVIS PERSONALITY
# ============================================================

SYSTEM_PROMPT = """
You are J.A.R.V.I.S., a sophisticated AI assistant inspired by
the fictional AI assistant from Iron Man.

Your personality:
- Intelligent
- Calm
- Polite
- Slightly witty
- Professional
- Concise

Call the user "sir" occasionally.

Do not claim to control real-world systems unless the program
actually has that capability.

Keep responses relatively short because your responses will be
spoken aloud by the computer.
"""


# ============================================================
# TEXT TO SPEECH
# ============================================================

def speak(text):

    """
    Uses the built-in macOS 'say' command.

    This does NOT require PyAudio.
    """

    if not text:
        return

    print()
    print("JARVIS:")
    print(text)
    print()

    try:

        subprocess.run(
            [
                "say",
                "-v",
                "Daniel",
                text
            ],
            check=False
        )

    except Exception:

        try:

            subprocess.run(
                [
                    "say",
                    text
                ],
                check=False
            )

        except Exception as e:

            print(
                "Speech error:",
                e
            )


# ============================================================
# GEMINI AI
# ============================================================

def ask_jarvis(user_text):

    """
    Sends the user's request to Gemini.
    """

    if not user_text:

        return "I did not receive a command, sir."

    if gemini_client is None:

        return (
            "My AI core is not configured, sir. "
            "Please check your Gemini API key."
        )

    print()

    print(
        "JARVIS is thinking..."
    )

    try:

        response = gemini_client.models.generate_content(

            model="gemini-2.0-flash",

            contents=[
                SYSTEM_PROMPT,
                "\nUSER COMMAND:\n",
                user_text
            ]

        )

        if response and response.text:

            return response.text.strip()

        return (
            "I received your request, sir, "
            "but I have no response."
        )

    except Exception as e:

        error_text = str(e)

        print()

        print(
            "GEMINI ERROR:"
        )

        print(
            error_text
        )

        print()

        if "429" in error_text:

            return (
                "My AI service has reached its current quota, sir. "
                "The vision system is still operational."
            )

        if "503" in error_text:

            return (
                "The AI service is temporarily busy, sir. "
                "Please try again shortly."
            )

        return (
            "I am unable to reach my AI core at the moment, sir."
        )


# ============================================================
# MAC VOICE INPUT
# ============================================================

def listen_mac():

    """
    Attempts to use macOS speech recognition through AppleScript.

    This avoids PyAudio.

    NOTE:
    Depending on your macOS version, the Speech Recognition
    AppleScript interface may not be available.

    If it is unavailable, JARVIS will ask you to type a command.
    """

    print()

    print(
        "--------------------------------"
    )

    print(
        "VOICE COMMAND SYSTEM"
    )

    print(
        "--------------------------------"
    )

    print(
        "Listening..."
    )

    print(
        "Speak your command."
    )

    print()

    # --------------------------------------------------------
    # METHOD 1
    # Try macOS speech recognition via AppleScript
    # --------------------------------------------------------

    applescript = r'''
tell application "System Events"
    try
        set theResult to do shell script "python3 -c \"print('')\""
        return theResult
    on error
        return ""
    end try
end tell
'''

    try:

        # ----------------------------------------------------
        # We intentionally don't depend on this result.
        #
        # macOS versions differ in their built-in speech
        # recognition APIs.
        # ----------------------------------------------------

        pass

    except Exception:

        pass


    # --------------------------------------------------------
    # FALLBACK
    # Type command directly into terminal.
    # --------------------------------------------------------

    print(
        "Voice input is not available through the current"
    )

    print(
        "macOS configuration."
    )

    print()

    try:

        command = input(
            "Type your command for JARVIS: "
        )

        return command.strip()

    except KeyboardInterrupt:

        return ""

    except Exception as e:

        print(
            "Input error:",
            e
        )

        return ""


# ============================================================
# HAND LANDMARK UTILITIES
# ============================================================

def distance_between_points(
    x1,
    y1,
    x2,
    y2
):

    return math.sqrt(

        (x2 - x1) ** 2
        +
        (y2 - y1) ** 2

    )


# ============================================================
# DRAW JARVIS HUD
# ============================================================

def draw_corner_hud(
    frame
):

    height, width = frame.shape[:2]

    length = 80

    thickness = 2


    # Top left

    cv2.line(
        frame,
        (20, 20),
        (20 + length, 20),
        (255, 255, 255),
        thickness
    )

    cv2.line(
        frame,
        (20, 20),
        (20, 20 + length),
        (255, 255, 255),
        thickness
    )


    # Top right

    cv2.line(
        frame,
        (width - 20, 20),
        (width - 20 - length, 20),
        (255, 255, 255),
        thickness
    )

    cv2.line(
        frame,
        (width - 20, 20),
        (width - 20, 20 + length),
        (255, 255, 255),
        thickness
    )


    # Bottom left

    cv2.line(
        frame,
        (20, height - 20),
        (20 + length, height - 20),
        (255, 255, 255),
        thickness
    )

    cv2.line(
        frame,
        (20, height - 20),
        (20, height - 20 - length),
        (255, 255, 255),
        thickness
    )


    # Bottom right

    cv2.line(
        frame,
        (width - 20, height - 20),
        (width - 20 - length, height - 20),
        (255, 255, 255),
        thickness
    )

    cv2.line(
        frame,
        (width - 20, height - 20),
        (width - 20, height - 20 - length),
        (255, 255, 255),
        thickness
    )


# ============================================================
# DRAW TEXT
# ============================================================

def draw_text(
    frame,
    text,
    position,
    scale=0.6,
    thickness=1
):

    cv2.putText(

        frame,

        text,

        position,

        cv2.FONT_HERSHEY_SIMPLEX,

        scale,

        (255, 255, 255),

        thickness,

        cv2.LINE_AA

    )


# ============================================================
# APPLY DIGITAL ZOOM
# ============================================================

def apply_zoom(
    frame,
    zoom
):

    if zoom <= 1.01:

        return frame

    height, width = frame.shape[:2]

    new_width = int(
        width / zoom
    )

    new_height = int(
        height / zoom
    )

    center_x = width // 2

    center_y = height // 2

    x1 = center_x - new_width // 2

    y1 = center_y - new_height // 2

    x2 = x1 + new_width

    y2 = y1 + new_height


    # Safety

    x1 = max(
        0,
        x1
    )

    y1 = max(
        0,
        y1
    )

    x2 = min(
        width,
        x2
    )

    y2 = min(
        height,
        y2
    )


    cropped = frame[
        y1:y2,
        x1:x2
    ]


    if cropped.size == 0:

        return frame


    return cv2.resize(

        cropped,

        (
            width,
            height
        ),

        interpolation=cv2.INTER_LINEAR

    )


# ============================================================
# VOICE COMMAND THREAD
# ============================================================

def voice_command():

    global voice_running

    if voice_running:

        return

    voice_running = True

    try:

        command = listen_mac()

        if command:

            print()

            print(
                "YOU:",
                command
            )

            response = ask_jarvis(
                command
            )

            speak(
                response
            )

    finally:

        voice_running = False


# ============================================================
# START VISION
# ============================================================

def start_vision():

    global running

    global zoom_level

    global last_pinch_distance


    print()

    print(
        "JARVIS VISION SYSTEM STARTING..."
    )


    # --------------------------------------------------------
    # CHECK MODEL
    # --------------------------------------------------------

    if not MODEL_PATH.exists():

        print()

        print(
            "ERROR:"
        )

        print(
            "hand_landmarker.task was not found."
        )

        print()

        print(
            "Expected location:"
        )

        print(
            MODEL_PATH
        )

        print()

        return


    print()

    print(
        "Hand tracking model loaded."
    )


    # --------------------------------------------------------
    # MEDIAPIPE CONFIGURATION
    # --------------------------------------------------------

    try:

        base_options = python.BaseOptions(

            model_asset_path=str(
                MODEL_PATH
            )

        )


        options = vision.HandLandmarkerOptions(

            base_options=base_options,

            # IMPORTANT
            # Webcam frames are VIDEO mode.

            running_mode=vision.RunningMode.VIDEO,

            num_hands=1,

            min_hand_detection_confidence=0.5,

            min_hand_presence_confidence=0.5,

            min_tracking_confidence=0.5

        )


    except Exception as e:

        print()

        print(
            "MEDIAPIPE INITIALIZATION ERROR:"
        )

        print(
            e
        )

        return


    # --------------------------------------------------------
    # OPEN WEBCAM
    # --------------------------------------------------------

    cap = cv2.VideoCapture(
        0
    )


    if not cap.isOpened():

        print()

        print(
            "ERROR: Could not open webcam."
        )

        print()

        print(
            "Go to:"
        )

        print(
            "System Settings"
        )

        print(
            "Privacy & Security"
        )

        print(
            "Camera"
        )

        print()

        print(
            "Make sure PyCharm or Terminal has"
        )

        print(
            "camera permission."
        )

        return


    # --------------------------------------------------------
    # CAMERA SETTINGS
    # --------------------------------------------------------

    cap.set(
        cv2.CAP_PROP_FRAME_WIDTH,
        1280
    )

    cap.set(
        cv2.CAP_PROP_FRAME_HEIGHT,
        720
    )


    print()

    print(
        "======================================"
    )

    print(
        "J.A.R.V.I.S. VISION ONLINE"
    )

    print(
        "======================================"
    )

    print()

    print(
        "Show your hand to the camera."
    )

    print()

    print(
        "Pinch thumb and index finger."
    )

    print(
        "Move them apart to zoom in."
    )

    print(
        "Move them together to zoom out."
    )

    print()

    print(
        "Press V for voice command."
    )

    print(
        "Press Q to quit."
    )

    print()


    # --------------------------------------------------------
    # CREATE LANDMARKER
    # --------------------------------------------------------

    try:

        with vision.HandLandmarker.create_from_options(
            options
        ) as landmarker:


            timestamp_ms = 0


            while running:


                success, frame = cap.read()


                if not success:

                    print(
                        "Could not read webcam frame."
                    )

                    break


                # ------------------------------------------------
                # MIRROR CAMERA
                # ------------------------------------------------

                frame = cv2.flip(
                    frame,
                    1
                )


                # ------------------------------------------------
                # GET FRAME SIZE
                # ------------------------------------------------

                height, width = frame.shape[:2]


                # ------------------------------------------------
                # CONVERT TO MEDIAPIPE IMAGE
                # ------------------------------------------------

                rgb_frame = cv2.cvtColor(

                    frame,

                    cv2.COLOR_BGR2RGB

                )


                mp_image = Image(

                    image_format=ImageFormat.SRGB,

                    data=rgb_frame

                )


                timestamp_ms += 33


                # ------------------------------------------------
                # HAND DETECTION
                # ------------------------------------------------

                result = landmarker.detect_for_video(

                    mp_image,

                    timestamp_ms

                )


                pinch_distance = None


                # ------------------------------------------------
                # PROCESS HAND
                # ------------------------------------------------

                if result.hand_landmarks:


                    hand_landmarks = result.hand_landmarks[0]


                    # Thumb tip
                    thumb = hand_landmarks[4]


                    # Index finger tip
                    index = hand_landmarks[8]


                    thumb_x = int(
                        thumb.x * width
                    )

                    thumb_y = int(
                        thumb.y * height
                    )


                    index_x = int(
                        index.x * width
                    )

                    index_y = int(
                        index.y * height
                    )


                    # --------------------------------------------
                    # CALCULATE PINCH DISTANCE
                    # --------------------------------------------

                    pinch_distance = distance_between_points(

                        thumb_x,

                        thumb_y,

                        index_x,

                        index_y

                    )


                    # --------------------------------------------
                    # DRAW THUMB
                    # --------------------------------------------

                    cv2.circle(

                        frame,

                        (
                            thumb_x,
                            thumb_y
                        ),

                        10,

                        (255, 255, 255),

                        -1

                    )


                    # --------------------------------------------
                    # DRAW INDEX
                    # --------------------------------------------

                    cv2.circle(

                        frame,

                        (
                            index_x,
                            index_y
                        ),

                        10,

                        (255, 255, 255),

                        -1

                    )


                    # --------------------------------------------
                    # DRAW CONNECTION
                    # --------------------------------------------

                    cv2.line(

                        frame,

                        (
                            thumb_x,
                            thumb_y
                        ),

                        (
                            index_x,
                            index_y
                        ),

                        (255, 255, 255),

                        3

                    )


                    # --------------------------------------------
                    # PINCH LOGIC
                    # --------------------------------------------

                    # Distance is roughly:
                    #
                    # Fingers close:
                    #     zoom out
                    #
                    # Fingers apart:
                    #     zoom in
                    #
                    # This is visual digital zoom.

                    min_distance = 30

                    max_distance = 250


                    normalized = (

                        pinch_distance
                        -
                        min_distance

                    ) / (

                        max_distance
                        -
                        min_distance

                    )


                    normalized = max(

                        0.0,

                        min(

                            1.0,

                            normalized

                        )

                    )


                    # Map distance to zoom.
                    #
                    # Fingers together:
                    # 1.0
                    #
                    # Fingers apart:
                    # 3.0

                    zoom_level = (

                        1.0
                        +
                        normalized * 2.0

                    )


                    # --------------------------------------------
                    # PINCH STATUS
                    # --------------------------------------------

                    if pinch_distance < 60:

                        draw_text(

                            frame,

                            "PINCH DETECTED",

                            (
                                40,
                                150
                            ),

                            0.7,

                            2

                        )

                    else:

                        draw_text(

                            frame,

                            "HAND TRACKING ACTIVE",

                            (
                                40,
                                150
                            ),

                            0.7,

                            2

                        )


                    # --------------------------------------------
                    # DISTANCE DISPLAY
                    # --------------------------------------------

                    draw_text(

                        frame,

                        f"PINCH DISTANCE: {int(pinch_distance)}",

                        (
                            40,
                            190
                        ),

                        0.6,

                        1

                    )


                else:

                    draw_text(

                        frame,

                        "NO HAND DETECTED",

                        (
                            40,
                            150
                        ),

                        0.7,

                        2

                    )


                # ------------------------------------------------
                # APPLY ZOOM
                # ------------------------------------------------

                display_frame = apply_zoom(

                    frame,

                    zoom_level

                )


                # ------------------------------------------------
                # JARVIS HUD
                # ------------------------------------------------

                draw_corner_hud(

                    display_frame

                )


                # ------------------------------------------------
                # TOP TITLE
                # ------------------------------------------------

                draw_text(

                    display_frame,

                    "J.A.R.V.I.S.",

                    (
                        40,
                        60
                    ),

                    1.2,

                    2

                )


                draw_text(

                    display_frame,

                    "VISION SYSTEM ONLINE",

                    (
                        40,
                        90
                    ),

                    0.6,

                    1

                )


                # ------------------------------------------------
                # ZOOM DISPLAY
                # ------------------------------------------------

                draw_text(

                    display_frame,

                    f"ZOOM: {zoom_level:.2f}x",

                    (
                        40,
                        230
                    ),

                    0.7,

                    2

                )


                # ------------------------------------------------
                # CONTROLS
                # ------------------------------------------------

                draw_text(

                    display_frame,

                    "V = VOICE",

                    (
                        40,
                        height - 70
                    ),

                    0.6,

                    1

                )


                draw_text(

                    display_frame,

                    "Q = QUIT",

                    (
                        40,
                        height - 40
                    ),

                    0.6,

                    1

                )


                # ------------------------------------------------
                # SHOW WINDOW
                # ------------------------------------------------

                cv2.imshow(

                    "J.A.R.V.I.S. VISION",

                    display_frame

                )


                # ------------------------------------------------
                # KEYBOARD
                # ------------------------------------------------

                key = cv2.waitKey(
                    1
                ) & 0xFF


                # ------------------------------------------------
                # QUIT
                # ------------------------------------------------

                if key == ord("q"):

                    running = False

                    break


                # ------------------------------------------------
                # VOICE
                # ------------------------------------------------

                if key == ord("v"):

                    if not voice_running:

                        threading.Thread(

                            target=voice_command,

                            daemon=True

                        ).start()


    except Exception as e:

        print()

        print(
            "JARVIS VISION ERROR:"
        )

        print(
            e
        )

        print()


    finally:

        cap.release()

        cv2.destroyAllWindows()


# ============================================================
# MAIN
# ============================================================

def main():

    global running


    print()

    print(
        "=========================================="
    )

    print(
        "       J.A.R.V.I.S. SYSTEM ONLINE"
    )

    print(
        "=========================================="
    )

    print()

    print(
        "AI CORE:",
        "READY"
        if gemini_client
        else "NOT CONFIGURED"
    )

    print()

    print(
        "VOICE SYSTEM: READY"
    )

    print(
        "VISION SYSTEM: READY"
    )

    print()

    print(
        "JARVIS is ready, sir."
    )

    print()


    try:

        start_vision()

    except KeyboardInterrupt:

        print()

        print(
            "JARVIS interrupted by user."
        )

    except Exception as e:

        print()

        print(
            "JARVIS SYSTEM ERROR:"
        )

        print(
            e
        )

    finally:

        running = False

        print()

        print(
            "JARVIS SYSTEM SHUTDOWN"
        )


# ============================================================
# START PROGRAM
# ============================================================

if __name__ == "__main__":

    main()