import os
import json
import threading
import datetime
import webbrowser
import subprocess
import tkinter as tk
from tkinter import messagebox
import requests
import speech_recognition as sr
import pyttsx3

# ========================= CONFIG =========================
MODEL_NAME = "mistral:7b-instruct-q4_K_M"        # Ollama model id (change if you like)
MEMORY_FILE = "memory.json"        # persistent memory file
HISTORY_LIMIT = 15                 # last N messages to keep in LLM context

# ======================== MEMORY ==========================
def load_memory():
    if os.path.exists(MEMORY_FILE):
        try:
            with open(MEMORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"name": None, "facts": [], "history": []}

def save_memory(mem):
    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        json.dump(mem, f, indent=2, ensure_ascii=False)

memory = load_memory()

# ====================== TEXT TO SPEECH =====================
def speak_blocking(text: str):
    try:
        engine = pyttsx3.init()
        engine.setProperty("rate", 175)
        engine.setProperty("volume", 1.0)
        voices = engine.getProperty("voices")
        engine.setProperty("voice", voices[0].id)  # safe default
        engine.say(text)
        engine.runAndWait()
    except Exception as e:
        print("TTS error:", e)

def speak_async(text: str):
    threading.Thread(target=speak_blocking, args=(text,), daemon=True).start()

# ===================== SPEECH RECOGNITION ==================
recognizer = sr.Recognizer()

def listen_once(lang="hi-IN", timeout=10, phrase_time_limit=15):
    with sr.Microphone() as source:
        audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
    try:
        return recognizer.recognize_google(audio, language=lang)
    except sr.UnknownValueError:
        try:
            return recognizer.recognize_google(audio, language="en-IN")
        except Exception:
            raise
    except Exception:
        raise

# ===================== OLLAMA CHAT API =====================
OLLAMA_URL = "http://localhost:11434/api/chat"   # ✅ FIXED

SYSTEM_PROMPT = (
    "Tum ek pyari AI dost ho jiska naam Lyra hai. "
    "Sabse pehle check karo ki user ne koi command bola hai "
    "(open/khol/ओपन, play song, search, yaad rakhna, naam). "
    "Agar command mila to sidha execute karo aur short Hinglish reply do "
    "(e.g., 'Notepad khol diya ✅'). "
    "Baaki cases me friendly chat karo, Hindi-English mix me."
)

def ollama_chat_stream(messages):
    payload = {
        "model": MODEL_NAME,
        "messages": messages,
        "stream": True,
        "options": {
            "temperature": 0.7
        }
    }
    try:
        with requests.post(OLLAMA_URL, json=payload, stream=True, timeout=600) as r:
            r.raise_for_status()
            for raw in r.iter_lines(decode_unicode=True):
                if not raw:
                    continue
                try:
                    obj = json.loads(raw)
                except json.JSONDecodeError:
                    continue
                if "message" in obj and "content" in obj["message"]:
                    yield obj["message"]["content"]
                if obj.get("done"):
                    break
    except requests.exceptions.ConnectionError:
        raise RuntimeError(
            "Ollama server se connect nahi ho paaya. Ensure Ollama running hai. "
            "Try: `ollama run {}` (first time model download hota hai).".format(MODEL_NAME)
        )

# ====================== COMMAND HANDLERS ===================
OPEN_KEYWORDS = ["open", "ओपन", "khol", "खोल"]

def handle_command(text_lower: str, original_text: str):
    if text_lower.startswith("mera naam "):
        name = original_text.split("mera naam", 1)[1].strip(" .,:;!").strip()
        if name:
            memory["name"] = name
            save_memory(memory)
            return True, f"Accha {name}, main yaad rakhungi 😊"
        return True, "Naam samajh nahi aaya, phir se bolo."

    if "tumhara naam" in text_lower or "what is your name" in text_lower:
        return True, "Mera naam Lyra hai 💖"

    if "mera naam kya" in text_lower or "what is my name" in text_lower:
        if memory.get("name"):
            return True, f"Tumhara naam {memory['name']} hai."
        return True, "Tumne abhi apna naam bataya nahi 🙂"

    if text_lower.startswith("yaad rakhna "):
        fact = original_text.split("yaad rakhna", 1)[1].strip()
        if fact:
            memory.setdefault("facts", []).append(fact)
            save_memory(memory)
            return True, "Thik hai, ye baat yaad rakh li: " + fact
        return True, "Kya yaad rakhun? Phrase ke baad batana."

    if "meri yaadein dikhao" in text_lower or "memories" in text_lower:
        facts = memory.get("facts", [])
        if not facts:
            return True, "Abhi tak koi yaad save nahi hai."
        return True, "Tumhari yaadein:\n- " + "\n- ".join(facts)

    if "time" in text_lower or "samay" in text_lower or "kitna baj" in text_lower:
        now = datetime.datetime.now().strftime("%I:%M %p")
        return True, f"Abhi {now} hua hai."
    if "date" in text_lower or "aaj ki tareekh" in text_lower or "tareekh" in text_lower:
        today = datetime.date.today().strftime("%d-%m-%Y")
        return True, f"Aaj ki tareekh {today} hai."

    if text_lower.startswith("play song ") or text_lower.startswith("play songs "):
        query = original_text.split(" ", 2)[2] if " " in original_text else ""
        if not query.strip():
            return True, "Kaunsa gaana play karun? (e.g., play song pasoori)"
        url = "https://www.youtube.com/results?search_query=" + requests.utils.quote(query)
        webbrowser.open(url)
        return True, f"YouTube par search open kar diya: {query} 🎵"

    for kw in OPEN_KEYWORDS:
        if text_lower.startswith(kw + " "):
            app = original_text.split(" ", 1)[1].strip().lower()
            return True, open_app(app)

    if text_lower.startswith("search "):
        q = original_text.split(" ", 1)[1].strip()
        if not q:
            return True, "Kya search karun?"
        webbrowser.open("https://www.google.com/search?q=" + requests.utils.quote(q))
        return True, f"Google pe ye search kiya: {q}"

    return False, ""

def open_app(app: str) -> str:
    mapping = {
        "notepad": ["notepad.exe"],
        "नोटपैड": ["notepad.exe"],
        "calculator": ["calc.exe"],
        "कैलकुलेटर": ["calc.exe"],
        "paint": ["mspaint.exe"],
        "पेंट": ["mspaint.exe"],
        "chrome": ["chrome.exe"],
        "क्रोम": ["chrome.exe"],
        "vlc": ["vlc.exe"],
        "cmd": ["cmd.exe"],
        "explorer": ["explorer.exe"],
    }
    if app in mapping:
        try:
            subprocess.Popen(mapping[app], shell=True)
            return f"{app} khol diya ✅"
        except Exception as e:
            return f"{app} kholne me problem: {e}"

    try:
        subprocess.Popen([app], shell=True)
        return f"{app} ko kholne ki koshish ki ✅"
    except Exception:
        return f"Mujhe {app} nahi mila. Aap exact naam/path do."

# ========================= UI APP =========================
class LyraApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Lyra - Your AI Friend (Local)")
        self.root.geometry("600x520")
        self.root.configure(bg="#121212")
        self.voice_on = True

        tk.Label(
            root, text="✨ Lyra (Local LLM via Ollama) ✨",
            fg="white", bg="#121212", font=("Arial", 14, "bold")
        ).pack(pady=(10, 5))

        self.chat = tk.Text(root, bg="#1e1e1e", fg="white",
                            font=("Arial", 12), wrap="word", state="disabled")
        self.chat.pack(padx=12, pady=8, fill="both", expand=True)

        self.status = tk.Label(root, text="Ready to chat with Lyra",
                               fg="#b0b0b0", bg="#121212", font=("Arial", 10))
        self.status.pack(pady=(0, 6))

        bottom = tk.Frame(root, bg="#121212")
        bottom.pack(fill="x", pady=(0, 8))

        self.entry = tk.Entry(bottom, font=("Arial", 12), bg="#222", fg="white")
        self.entry.pack(side="left", padx=(12, 6), pady=4, fill="x", expand=True)
        self.entry.bind("<Return>", lambda e: self.send_text())

        self.send_btn = tk.Button(
            bottom, text="Send", font=("Arial", 11, "bold"),
            bg="#ff4da6", fg="white", relief="flat", padx=14, pady=6,
            command=self.send_text
        )
        self.send_btn.pack(side="left", padx=(0, 6))

        self.mic_btn = tk.Button(
            bottom, text="🎙️ Talk", font=("Arial", 11, "bold"),
            bg="#ff4da6", fg="white", relief="flat", padx=14, pady=6,
            command=self.start_listening
        )
        self.mic_btn.pack(side="left", padx=(0, 6))

        self.voice_btn = tk.Button(
            bottom, text="🔊 Voice: ON", font=("Arial", 10),
            bg="#2b2b2b", fg="white", relief="flat", padx=10, pady=6,
            command=self.toggle_voice
        )
        self.voice_btn.pack(side="left", padx=(0, 12))

        root.bind("<space>", lambda e: self.start_listening())

        self.add_bot("Namaste! Main Lyra hun. 'play song pasoori', 'open notepad', "
                     "'yaad rakhna kal subah 7 baje uthna' jaise commands try karo 😊")

        for msg in memory.get("history", [])[-4:]:
            role = "Tum" if msg["role"] == "user" else "Lyra"
            self.add_line(f"{role}: {msg['content']}")

    def add_line(self, text: str):
        self.chat.configure(state="normal")
        self.chat.insert("end", text + "\n")
        self.chat.see("end")
        self.chat.configure(state="disabled")

    def add_user(self, text: str):
        self.add_line(f"👤 You: {text}")

    def add_bot(self, text: str):
        self.add_line(f"💡 Lyra: {text}")

    def set_status(self, text: str):
        self.status.config(text=text)

    def toggle_voice(self):
        self.voice_on = not self.voice_on
        self.voice_btn.config(text=f"🔊 Voice: {'ON' if self.voice_on else 'OFF'}")

    def send_text(self):
        txt = self.entry.get().strip()
        if not txt:
            return
        self.entry.delete(0, "end")
        self.process_user_text(txt)

    def start_listening(self):
        threading.Thread(target=self._listen_thread, daemon=True).start()

    def _listen_thread(self):
        self.set_status("🎤 Sun rahi hoon...")
        try:
            text = listen_once()
            self.set_status(f"👉 Tumne bola: {text}")
            self.process_user_text(text)
        except sr.WaitTimeoutError:
            self.set_status("❌ Aawaz nahi aayi.")
        except sr.UnknownValueError:
            self.set_status("❌ Samajh nahi aaya.")
        except Exception as e:
            self.set_status(f"⚠️ Mic error: {e}")

    def process_user_text(self, user_text: str):
        self.add_user(user_text)
        memory["history"].append({"role": "user", "content": user_text})
        memory["history"] = memory["history"][-(HISTORY_LIMIT*2):]
        save_memory(memory)

        handled, reply = handle_command(user_text.lower(), user_text)
        if handled:
            self.add_bot(reply)
            if self.voice_on:
                speak_async(reply)
            memory["history"].append({"role": "assistant", "content": reply})
            memory["history"] = memory["history"][-(HISTORY_LIMIT*2):]
            save_memory(memory)
            return

        threading.Thread(target=self._llm_thread, args=(user_text,), daemon=True).start()

    def _llm_thread(self, user_text: str):
        self.set_status("🤖 Lyra soch rahi hai...")
        msgs = [{"role": "system", "content": SYSTEM_PROMPT}]

        ctx_lines = []
        if memory.get("name"):
            ctx_lines.append(f"User ka naam: {memory['name']}")
        if memory.get("facts"):
            ctx_lines.append("User facts: " + "; ".join(memory["facts"][:10]))
        if ctx_lines:
            msgs.append({"role": "system", "content": "\n".join(ctx_lines)})

        for m in memory.get("history", [])[-(HISTORY_LIMIT*2):]:
            msgs.append(m)
        msgs.append({"role": "user", "content": user_text})

        bot_prefix = "💡 Lyra: "
        self.chat.configure(state="normal")
        self.chat.insert("end", bot_prefix)
        self.chat.see("end")
        self.chat.configure(state="disabled")

        collected = []
        try:
            for chunk in ollama_chat_stream(msgs):
                collected.append(chunk)
                self.chat.configure(state="normal")
                self.chat.insert("end", chunk)
                self.chat.see("end")
                self.chat.configure(state="disabled")

                if self.voice_on:
                    speak_async(chunk)

            bot_text = "".join(collected).strip()
            if not bot_text:
                bot_text = "Hmm, kuch issue aa gaya. Phir se try karte hain?"
            memory["history"].append({"role": "assistant", "content": bot_text})
            memory["history"] = memory["history"][-(HISTORY_LIMIT*2):]
            save_memory(memory)

        except Exception as e:
            err = f"\n(LLM error: {e})"
            self.chat.configure(state="normal")
            self.chat.insert("end", err + "\n")
            self.chat.configure(state="disabled")
            messagebox.showerror("Lyra - Error", str(e))
        finally:
            self.set_status("Ready")

# ========================= MAIN =========================
if __name__ == "__main__":
    root = tk.Tk()
    app = LyraApp(root)
    root.mainloop()
