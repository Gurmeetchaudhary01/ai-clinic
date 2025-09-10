import openai
import speech_recognition as sr
import pyttsx3

# -----------------
# SETUP
# -----------------
openai.api_key = "YOUR_OPENAI_API_KEY"

engine = pyttsx3.init()
voices = engine.getProperty('voices')
engine.setProperty('voice', voices[0].id)

def speak(text):
    engine.say(text)
    engine.runAndWait()

def listen():
    r = sr.Recognizer()
    with sr.Microphone() as source:
        print("Listening...")
        audio = r.listen(source)
        try:
            text = r.recognize_google(audio)
            print(f"You said: {text}")
            return text
        except:
            print("Sorry, didn't catch that.")
            return ""

def chat_with_openai(prompt):
    response = openai.ChatCompletion.create(
        model="gpt-3.5-turbo",
        messages=[{"role": "user", "content": prompt}]
    )
    return response['choices'][0]['message']['content']

# -----------------
# MAIN LOOP
# -----------------
print("Say 'exit' to quit.")
while True:
    user_input = listen()
    if user_input.lower() in ["exit", "quit"]:
        speak("Goodbye!")
        break
    response = chat_with_openai(user_input)
    print("Bot:", response)
    speak(response)
