import requests
import pyttsx3
import json
import os
import speech_recognition as sr
import webbrowser
from youtubesearchpython import VideosSearch

# -------------------- CONFIG --------------------
OLLAMA_API = "http://localhost:11434/api/generate"
MODEL_NAME = "llama3"
MEMORY_FILE = "memory.json"

# -------------------- MEMORY --------------------
def load_memory():
    if os.path.exists(MEMORY_FILE):
        with open(MEMORY_FILE, "r") as f:
            return json.load(f)
    return {"name": "Gurmeet", "facts": []}

def save_memory(memory):
    with open(MEMORY_FILE, "w") as f:
        json.dump(memory, f, indent=4)

memory = load_memory()

# -------------------- VOICE --------------------
engine = pyttsx3.init()
voices = engine.getProperty('voices')
for v in voices:
    if "female" in v.name.lower():
        engine.setProperty('voice', v.id)
        break
engine.setProperty('rate', 175)
engine.setProperty('volume', 1)

def speak(text):
    print(f"💡 Lyra: {text}")
    engine.say(text)
    engine.runAndWait()

# -------------------- VOICE INPUT --------------------
recognizer = sr.Recognizer()
mic = sr.Microphone()
recognizer.energy_threshold = 300

def listen():
    with mic as source:
        print("🎙️ Listening…")
        recognizer.adjust_for_ambient_noise(source, duration=0.5)
        try:
            audio = recognizer.listen(source, timeout=5, phrase_time_limit=8)
            text = recognizer.recognize_google(audio, language="en-IN")
            print(f"👉 Tum: {text}")
            return text
        except sr.WaitTimeoutError:
            return ""
        except sr.UnknownValueError:
            return ""
        except Exception as e:
            print("ASR error:", e)
            return ""

# -------------------- AI CHAT --------------------
def chat_with_ai(prompt):
    payload = {"model": MODEL_NAME, "prompt": prompt}
    try:
        response = requests.post(OLLAMA_API, json=payload, stream=False, timeout=15)
        if response.status_code == 200:
            data = response.json()
            return data.get("response", "Mujhe samajh nahi aaya 😅")
        else:
            return f"⚠️ Error: {response.status_code}"
    except Exception as e:
        return f"⚠️ Error connecting to Ollama: {e}"

# -------------------- YOUTUBE SEARCH --------------------
def youtube_search_play(query):
    try:
        videosSearch = VideosSearch(query, limit=1)
        result = videosSearch.result()
        url = result['result'][0]['link']
        speak(f"Ye raha video: {result['result'][0]['title']}. Ab mai play kar raha hoon.")
        webbrowser.open(url)
    except Exception as e:
        speak("YouTube play me error aaya 😅")

# -------------------- MAIN LOOP --------------------
speak(f"Hello {memory.get('name','Gurmeet')}! Main Lyra ready hoon. Bol ke baat karo, ya 'exit' bolke band karo.")

while True:
    user_input = listen()
    if not user_input:
        continue

    user_input_lower = user_input.lower()

    if user_input_lower in ["exit", "quit", "bye"]:
        speak("Bye Gurmeet! Jaldi milte hain 💖")
        break

    # Memory commands
    if user_input_lower.startswith("yaad rakh"):
        fact = user_input_lower.replace("yaad rakh", "").strip()
        memory["facts"].append(fact)
        save_memory(memory)
        speak("Thik hai, maine yaad rakh liya 💾")
        continue

    if "mera naam" in user_input_lower:
        memory["name"] = user_input.split()[-1]
        save_memory(memory)
        speak(f"Thik hai, ab se main tumhe {memory['name']} bulaungi 💖")
        continue

    # YouTube commands
    if "youtube" in user_input_lower or "play" in user_input_lower:
        query = user_input_lower.replace("play", "").replace("youtube", "").strip()
        if query:
            youtube_search_play(query)
            continue
        else:
            speak("Kya play karna hai YouTube pe?")
            continue

    # Normal AI chat
    context = f"User ka naam {memory['name']} hai. Uske facts: {memory['facts']}. Sawal: {user_input}"
    answer = chat_with_ai(context)
    speak(answer)
import requests
import pyttsx3
import json
import os
import speech_recognition as sr
import webbrowser
from youtubesearchpython import VideosSearch

# -------------------- CONFIG --------------------
OLLAMA_API = "http://localhost:11434/api/generate"
MODEL_NAME = "llama3"
MEMORY_FILE = "memory.json"

# -------------------- MEMORY --------------------
def load_memory():
    if os.path.exists(MEMORY_FILE):
        with open(MEMORY_FILE, "r") as f:
            return json.load(f)
    return {"name": "Gurmeet", "facts": []}

def save_memory(memory):
    with open(MEMORY_FILE, "w") as f:
        json.dump(memory, f, indent=4)

memory = load_memory()

# -------------------- VOICE --------------------
engine = pyttsx3.init()
voices = engine.getProperty('voices')
for v in voices:
    if "female" in v.name.lower():
        engine.setProperty('voice', v.id)
        break
engine.setProperty('rate', 175)
engine.setProperty('volume', 1)

def speak(text):
    print(f"💡 Lyra: {text}")
    engine.say(text)
    engine.runAndWait()

# -------------------- VOICE INPUT --------------------
recognizer = sr.Recognizer()
mic = sr.Microphone()
recognizer.energy_threshold = 300

def listen():
    with mic as source:
        print("🎙️ Listening…")
        recognizer.adjust_for_ambient_noise(source, duration=0.5)
        try:
            audio = recognizer.listen(source, timeout=5, phrase_time_limit=8)
            text = recognizer.recognize_google(audio, language="en-IN")
            print(f"👉 Tum: {text}")
            return text
        except sr.WaitTimeoutError:
            return ""
        except sr.UnknownValueError:
            return ""
        except Exception as e:
            print("ASR error:", e)
            return ""

# -------------------- AI CHAT --------------------
def chat_with_ai(prompt):
    payload = {"model": MODEL_NAME, "prompt": prompt}
    try:
        response = requests.post(OLLAMA_API, json=payload, stream=False, timeout=15)
        if response.status_code == 200:
            data = response.json()
            return data.get("response", "Mujhe samajh nahi aaya 😅")
        else:
            return f"⚠️ Error: {response.status_code}"
    except Exception as e:
        return f"⚠️ Error connecting to Ollama: {e}"

# -------------------- YOUTUBE SEARCH --------------------
def youtube_search_play(query):
    try:
        videosSearch = VideosSearch(query, limit=1)
        result = videosSearch.result()
        url = result['result'][0]['link']
        speak(f"Ye raha video: {result['result'][0]['title']}. Ab mai play kar raha hoon.")
        webbrowser.open(url)
    except Exception as e:
        speak("YouTube play me error aaya 😅")

# -------------------- MAIN LOOP --------------------
speak(f"Hello {memory.get('name','Gurmeet')}! Main Lyra ready hoon. Bol ke baat karo, ya 'exit' bolke band karo.")

while True:
    user_input = listen()
    if not user_input:
        continue

    user_input_lower = user_input.lower()

    if user_input_lower in ["exit", "quit", "bye"]:
        speak("Bye Gurmeet! Jaldi milte hain 💖")
        break

    # Memory commands
    if user_input_lower.startswith("yaad rakh"):
        fact = user_input_lower.replace("yaad rakh", "").strip()
        memory["facts"].append(fact)
        save_memory(memory)
        speak("Thik hai, maine yaad rakh liya 💾")
        continue

    if "mera naam" in user_input_lower:
        memory["name"] = user_input.split()[-1]
        save_memory(memory)
        speak(f"Thik hai, ab se main tumhe {memory['name']} bulaungi 💖")
        continue

    # YouTube commands
    if "youtube" in user_input_lower or "play" in user_input_lower:
        query = user_input_lower.replace("play", "").replace("youtube", "").strip()
        if query:
            youtube_search_play(query)
            continue
        else:
            speak("Kya play karna hai YouTube pe?")
            continue

    # Normal AI chat
    context = f"User ka naam {memory['name']} hai. Uske facts: {memory['facts']}. Sawal: {user_input}"
    answer = chat_with_ai(context)
    speak(answer)
