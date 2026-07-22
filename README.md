# J.A.R.V.I.S. AI Assistant

A Python-based, J.A.R.V.I.S.-inspired personal AI assistant that combines artificial intelligence, computer vision, gesture recognition, and voice interaction to create a futuristic interactive assistant experience.

The project is designed to explore how modern AI and computer vision technologies can be combined to build an interactive assistant inspired by the fictional J.A.R.V.I.S. from the Iron Man universe.

---

## ✨ Features

- 🤖 **AI Assistant** powered by Google's Gemini API
- 👁️ **Real-time computer vision** using OpenCV
- ✋ **Hand tracking** using MediaPipe
- 🤏 **Pinch gesture detection** using thumb and index finger tracking
- 🔍 **Gesture-controlled digital zoom**
- 🗣️ **Text-to-speech** using macOS built-in speech capabilities
- 🖥️ **J.A.R.V.I.S.-style visual HUD interface**
- 🎤 Voice command framework
- ⌨️ Keyboard controls for interacting with the assistant
- 🍎 Designed and tested for macOS and Apple Silicon

---

## 🧠 How It Works

The project combines multiple technologies into a single interactive system.

### 1. AI Core

The AI component uses the Google Gemini API to process user requests and generate intelligent responses.

The Gemini API key is loaded securely from a `.env` file rather than being directly written into the source code.

### 2. Computer Vision

OpenCV captures live video from the computer's webcam.

MediaPipe Hand Landmarker detects the user's hand and tracks key hand landmarks in real time.

The system specifically tracks:

- Thumb tip
- Index finger tip

The distance between these two points is calculated to detect the user's pinch gesture.

### 3. Gesture Control

The distance between the thumb and index finger controls the digital zoom level of the camera feed.

- 🤏 Fingers close together → Zoom out
- 🖐️ Fingers move apart → Zoom in

This creates a simple gesture-based interaction system inspired by futuristic computer interfaces.

### 4. Voice and Speech

The project uses macOS's built-in `say` command to allow J.A.R.V.I.S. to respond using speech without requiring additional audio hardware libraries such as PyAudio.

The project also includes a voice-command framework that can be extended with local speech recognition technologies in future versions.

---

## 🛠️ Technologies Used

- Python 3
- OpenCV
- MediaPipe
- Google Gemini API
- Google GenAI Python SDK
- Python-dotenv
- macOS `say` command
- Computer Vision
- Hand Landmark Detection
- Gesture Recognition

---

## 📁 Project Structure

```text
jarvis/
│
├── jarvis.py
├── hand_landmarker.task
├── .env
├── .gitignore
└── README.md
