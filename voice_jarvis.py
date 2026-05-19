import subprocess, time, os
import speech_recognition as sr
import ollama

JARVIS_VOICE = os.getenv("JARVIS_VOICE", "en-gb+m3")
JARVIS_VOICE_SPEED = os.getenv("JARVIS_VOICE_SPEED", "160")
JARVIS_VOICE_PITCH = os.getenv("JARVIS_VOICE_PITCH", "0")

SYSTEM = """You are Jarvis. Loyal, efficient, dry-witted British AI assistant.
Be concise. No markdown, no bullet points. Speak naturally."""

history = []
WAKE_WORD = "jarvis"

def speak(text):
    print(f"\nJarvis> {text}\n")
    subprocess.run(
        ["espeak-ng", "-v", JARVIS_VOICE, "-s", JARVIS_VOICE_SPEED, "-p", JARVIS_VOICE_PITCH, text],
        stderr=subprocess.DEVNULL
    )

def chat(user_input):
    history.append({"role": "user", "content": user_input})
    response = ollama.chat(
        model="llama3:latest",
        messages=[{"role": "system", "content": SYSTEM}] + history
    )
    reply = response["message"]["content"]
    history.append({"role": "assistant", "content": reply})
    return reply

def record_and_recognize(duration=5):
    """Record via arecord then recognize — uses the working method."""
    tmp = "/tmp/jarvis_listen.wav"
    subprocess.run(
        ["arecord", "-f", "S16_LE", "-r", "16000", "-c", "1", "-d", str(duration), tmp],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    if not os.path.exists(tmp):
        return None
    r = sr.Recognizer()
    with sr.AudioFile(tmp) as source:
        audio = r.record(source)
    try:
        return r.recognize_google(audio).lower()
    except sr.UnknownValueError:
        return None
    except sr.RequestError as e:
        print(f"[STT error: {e}]")
        return None

print("\n" + "="*40)
print("  JARVIS - Say 'Jarvis' to wake me up")
print("="*40 + "\n")

speak("Systems online. Say Jarvis to wake me.")

STATE = "sleeping"

while True:
    try:
        if STATE == "sleeping":
            print("[ Waiting for wake word: 'Jarvis'... ]")
            text = record_and_recognize(duration=3)
            if text:
                print(f"[ Heard: '{text}' ]")
                if WAKE_WORD in text:
                    STATE = "listening"
                    speak("Yes? How can I help?")
            else:
                print("[ Nothing heard ]")

        elif STATE == "listening":
            print("[ Listening for your command... ]")
            text = record_and_recognize(duration=5)
            if text:
                print(f"\nYou> {text}")
                if any(w in text for w in ["goodbye", "go to sleep", "sleep", "dismissed"]):
                    speak("Very well. Standing by, sir.")
                    STATE = "sleeping"
                    continue
                reply = chat(text)
                speak(reply)
            else:
                speak("I'll be standing by.")
                STATE = "sleeping"

    except KeyboardInterrupt:
        speak("Goodbye, sir.")
        break
    except Exception as e:
        print(f"[Error: {e}]")
        time.sleep(1)
