import threading
import time
import math
import webbrowser
import queue
import re
import sys
from datetime import datetime
from urllib.parse import quote_plus

import tkinter as tk
import speech_recognition as sr
import pyttsx3

APP_NAME = "lyra"
VERSION = "1.1"

# -----------------------------
# Text-to-Speech (offline)
# -----------------------------
class Speaker:
    def __init__(self):
        self.engine = pyttsx3.init()
        self.engine.setProperty('rate', 180)
        self.engine.setProperty('volume', 1.0)
        try:
            voices = self.engine.getProperty('voices')
            if voices:
                chosen = None
                for v in voices:
                    name = (v.name or '').lower()
                    if 'female' in name or 'zira' in name or 'aria' in name:
                        chosen = v.id
                        break
                if chosen:
                    self.engine.setProperty('voice', chosen)
        except Exception:
            pass
        self.lock = threading.Lock()

    def say(self, text: str):
        with self.lock:
            self.engine.say(text)
            self.engine.runAndWait()

# -----------------------------
# Intent parser
# -----------------------------
YOUTUBE_BASE = "https://www.youtube.com/results?search_query="
SPOTIFY_SEARCH = "https://open.spotify.com/search/"

class Intent:
    OPEN_YOUTUBE = 'open_youtube'
    PLAY_YT = 'play_youtube'
    OPEN_SPOTIFY = 'open_spotify'
    PLAY_SPOTIFY = 'play_spotify'
    TIME = 'time'
    DATE = 'date'
    EXIT = 'exit'
    CHAT = 'chat'

def parse_intent(text: str):
    t = text.lower().strip()
    if re.search(r"\b(exit|quit|close|shutdown)\b", t):
        return (Intent.EXIT, None)
    if "time" in t:
        return (Intent.TIME, None)
    if any(x in t for x in ["date", "day", "today"]):
        return (Intent.DATE, None)
    if "open youtube" in t:
        return (Intent.OPEN_YOUTUBE, None)
    m = re.search(r"(?:play|search) (.+?) on (?:you ?tube|youtube)", t)
    if m:
        return (Intent.PLAY_YT, m.group(1))
    if "open spotify" in t:
        return (Intent.OPEN_SPOTIFY, None)
    m = re.search(r"(?:play|search) (.+?) on spotify", t)
    if m:
        return (Intent.PLAY_SPOTIFY, m.group(1))
    m = re.search(r"^(?:play|search) (.+)$", t)
    if m:
        return (Intent.PLAY_YT, m.group(1))
    return (Intent.CHAT, t)

# -----------------------------
# Simple chatbot
# -----------------------------
SMALL_TALK = [
    "I'm here, shining bright. What shall we do next?",
    "Feeling iconic today. Want music, video, or a quick task?",
    "Always listening. Say ‘play’ plus your song, or try ‘open YouTube’.",
]

def tiny_chatbot(user_text: str) -> str:
    t = user_text.lower()
    if any(x in t for x in ["how are you", "whats up", "what's up"]):
        return "Magnetic and marvelous. Ready when you are."
    if "who are you" in t or "your name" in t:
        return f"I'm {APP_NAME}, your personal voice companion."
    if "help" in t or "what can you do" in t:
        return "Try: ‘play shape of you on youtube’, ‘open spotify’, ‘what time is it’, or just say ‘exit’."
    idx = abs(hash(t)) % len(SMALL_TALK)
    return SMALL_TALK[idx]

# -----------------------------
# UI
# -----------------------------
class CircleUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"{APP_NAME} {VERSION}")
        self.geometry("420x520")
        self.configure(bg="#0b0f14")
        self.overrideredirect(False)
        self.minsize(360, 420)

        self._drag_data = {"x": 0, "y": 0}

        self.header = tk.Frame(self, bg="#0b0f14")
        self.header.pack(fill=tk.X, pady=(8, 0))
        self.title_lbl = tk.Label(self.header, text=f"{APP_NAME}", fg="#a7b7cc", bg="#0b0f14", font=("Segoe UI", 14, "bold"))
        self.title_lbl.pack(side=tk.LEFT, padx=16)
        self.status_lbl = tk.Label(self.header, text="Idle", fg="#5f748f", bg="#0b0f14", font=("Segoe UI", 11))
        self.status_lbl.pack(side=tk.RIGHT, padx=16)

        self.canvas = tk.Canvas(self, bg="#0b0f14", highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True, padx=18, pady=18)

        self.cmd_var = tk.StringVar(value="Say ‘lyra’ or hold SPACE to speak…")
        self.cmd_lbl = tk.Label(self, textvariable=self.cmd_var, fg="#cfe1ff", bg="#0b0f14", font=("Segoe UI", 12))
        self.cmd_lbl.pack(pady=(0, 10))

        self.bind("<space>", self._start_ptt)
        self.bind("<KeyRelease-space>", self._stop_ptt)
        self.bind("<Escape>", lambda e: self.destroy())

        self.canvas.bind("<ButtonPress-1>", self._on_start)
        self.canvas.bind("<B1-Motion>", self._on_drag)

        self.phase = 0.0
        self.active_state = 'idle'
        self._animate()

    def set_state(self, state: str, subtitle: str = None):
        self.active_state = state
        if subtitle is not None:
            self.status_lbl.config(text=subtitle)

    def _start_ptt(self, _):
        self.set_state('listening', 'Listening… (SPACE held)')
        Controller.request_listen(manual=True)

    def _stop_ptt(self, _):
        Controller.release_listen()

    def _on_start(self, event):
        self._drag_data["x"] = event.x
        self._drag_data["y"] = event.y

    def _on_drag(self, event):
        x = self.winfo_x() + (event.x - self._drag_data["x"])
        y = self.winfo_y() + (event.y - self._drag_data["y"])
        self.geometry(f"+{x}+{y}")

    def _draw_circle(self, r, glow=12):
        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()
        cx, cy = w // 2, h // 2
        self.canvas.create_oval(cx - r - glow, cy - r - glow, cx + r + glow, cy + r + glow,
                                fill="", outline="#1e90ff", width=3)
        self.canvas.create_oval(cx - r, cy - r, cx + r, cy + r,
                                fill="#111a24", outline="#5aa6ff", width=2)
        self.canvas.create_oval(cx - r*0.7, cy - r*0.7, cx + r*0.7, cy + r*0.7,
                                outline="#2f6fa8", width=1)

    def _animate(self):
        self.phase += 0.06
        base = 120
        if self.active_state == 'idle':
            scale = 1.0 + 0.06 * math.sin(self.phase)
        elif self.active_state == 'listening':
            scale = 1.0 + 0.18 * (0.5 + 0.5 * math.sin(self.phase * 1.8))
        elif self.active_state == 'thinking':
            scale = 1.0 + 0.12 * (0.5 + 0.5 * math.sin(self.phase * 3.0))
        else:
            scale = 1.0 + 0.14 * (0.5 + 0.5 * math.sin(self.phase * 2.2))

        r = base * scale
        self.canvas.delete("all")
        self._draw_circle(r)
        self.after(30, self._animate)

# -----------------------------
# Controller
# -----------------------------
class Controller:
    ui: CircleUI = None
    recognizer = sr.Recognizer()
    mic = None
    speaker = Speaker()

    hotword = "lyra"
    listening_flag = False
    manual_ptt = False
    tasks = queue.Queue()

    @classmethod
    def init(cls, ui: CircleUI):
        cls.ui = ui

        # 🔹 Show mic devices
        print("Available microphones:")
        for i, name in enumerate(sr.Microphone.list_microphone_names()):
            print(f"{i}: {name}")

        try:
            # Change device_index if needed
            cls.mic = sr.Microphone(device_index=None)
            cls.recognizer.energy_threshold = 300
            cls.recognizer.dynamic_energy_threshold = True
            with cls.mic as source:
                cls.recognizer.adjust_for_ambient_noise(source, duration=0.6)
        except Exception as e:
            print("Microphone init failed:", e)

        threading.Thread(target=cls._hotword_loop, daemon=True).start()
        threading.Thread(target=cls._task_worker, daemon=True).start()

    @classmethod
    def request_listen(cls, manual=False):
        cls.manual_ptt = manual
        cls.listening_flag = True

    @classmethod
    def release_listen(cls):
        cls.manual_ptt = False
        cls.listening_flag = False
        cls.ui.set_state('idle', 'Idle')

    @classmethod
    def _hotword_loop(cls):
        while True:
            try:
                if cls.manual_ptt:
                    cls._do_listen_once()
                    time.sleep(0.1)
                    continue

                if not cls.listening_flag:
                    with cls.mic as source:
                        audio = cls.recognizer.listen(source, phrase_time_limit=3)
                    text = cls._recognize(audio)
                    if text and cls.hotword in text.lower():
                        cls.ui.set_state('listening', 'Listening… (say a command)')
                        cls.speaker.say("Yes?")
                        cls._do_listen_once()
                        cls.ui.set_state('idle', 'Idle')
                else:
                    cls._do_listen_once()
                    cls.listening_flag = False
            except Exception:
                time.sleep(0.2)

    @classmethod
    def _do_listen_once(cls):
        try:
            cls.ui.set_state('listening', 'Listening…')
            with cls.mic as source:
                audio = cls.recognizer.listen(source, timeout=5, phrase_time_limit=6)

            text = cls._recognize(audio)

            if not text:
                cls.ui.cmd_var.set("…didn’t catch that. Try again.")
                return

            # 🔹 Show spoken text
            print("You said:", text)
            cls.ui.cmd_var.set(f"You: {text}")

            intent, arg = parse_intent(text)
            cls.tasks.put((intent, arg))
        except sr.WaitTimeoutError:
            cls.ui.cmd_var.set("No speech detected.")
        except Exception as e:
            cls.ui.cmd_var.set(f"Error: {e}")

    @classmethod
    def _recognize(cls, audio):
        try:
            cls.ui.set_state('thinking', 'Transcribing…')
            txt = cls.recognizer.recognize_google(audio)
            return txt
        except sr.UnknownValueError:
            return ""
        except Exception as e:
            print("ASR error:", e)
            return ""

    @classmethod
    def _task_worker(cls):
        while True:
            intent, arg = cls.tasks.get()
            try:
                cls._handle_intent(intent, arg)
            except Exception as e:
                cls.ui.set_state('idle', 'Idle')
                cls.ui.cmd_var.set(f"Oops: {e}")

    @classmethod
    def _handle_intent(cls, intent, arg):
        if intent == Intent.OPEN_YOUTUBE:
            cls.ui.set_state('speaking', 'Opening YouTube…')
            webbrowser.open("https://www.youtube.com/")
            cls.speaker.say("Opening YouTube")
        elif intent == Intent.PLAY_YT:
            query = quote_plus(arg)
            url = YOUTUBE_BASE + query
            cls.ui.set_state('speaking', f'YouTube: {arg}')
            webbrowser.open(url)
            cls.speaker.say(f"Searching YouTube for {arg}")
        elif intent == Intent.OPEN_SPOTIFY:
            cls.ui.set_state('speaking', 'Opening Spotify…')
            webbrowser.open("https://open.spotify.com/")
            cls.speaker.say("Opening Spotify")
        elif intent == Intent.PLAY_SPOTIFY:
            query = quote_plus(arg)
            url = SPOTIFY_SEARCH + query
            cls.ui.set_state('speaking', f'Spotify: {arg}')
            webbrowser.open(url)
            cls.speaker.say(f"Searching Spotify for {arg}")
        elif intent == Intent.TIME:
            now = datetime.now().strftime('%I:%M %p')
            cls.ui.set_state('speaking', now)
            cls.speaker.say(f"It's {now}")
        elif intent == Intent.DATE:
            today = datetime.now().strftime('%A, %B %d, %Y')
            cls.ui.set_state('speaking', today)
            cls.speaker.say(f"Today is {today}")
        elif intent == Intent.EXIT:
            cls.ui.set_state('speaking', 'Goodbye…')
            cls.speaker.say("Shutting down. See you soon.")
            cls.ui.after(300, cls.ui.destroy)
        else:
            reply = tiny_chatbot(arg or "")
            cls.ui.set_state('speaking', 'Responding…')
            cls.speaker.say(reply)
            cls.ui.set_state('idle', 'Idle')

# -----------------------------
# Main
# -----------------------------
if __name__ == '__main__':
    ui = CircleUI()
    Controller.init(ui)
    print(f"{APP_NAME} v{VERSION} ready. Wake word: 'lyra'. Hold SPACE for push-to-talk. Press ESC to quit.")
    ui.mainloop()
