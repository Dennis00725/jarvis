import subprocess, time, os
import speech_recognition as sr
import ollama

# Suppress ALSA/JACK stderr noise
import ctypes
ERROR_HANDLER_FUNC = ctypes.CFUNCTYPE(None, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p)
def py_error_handler(filename, line, function, err, fmt): pass
c_error_handler = ERROR_HANDLER_FUNC(py_error_handler)
try:
    asound = ctypes.cdll.LoadLibrary('libasound.so.2')
    asound.snd_lib_error_set_handler(c_error_handler)
except:
    pass

SYSTEM = """You are Jarvis. Loyal, efficient, dry-witted British AI assistant.
Be concise — 1 to 2 sentences max. No markdown, no bullet points. Speak naturally.
Always address the user as Dennis. Never say sir or madam."""

history = []
WAKE_WORD = "jarvis"

def speak(text):
    print(f"\nJarvis> {text}\n")
    subprocess.Popen(
        ["espeak-ng", "-v", "en-gb+m3", "-s", "150", "-p", "40", text],
        stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL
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

recognizer = sr.Recognizer()
recognizer.energy_threshold = 300        # fixed low threshold — ignores calibration
recognizer.dynamic_energy_threshold = False  # don't let it auto-raise
recognizer.pause_threshold = 0.7        # wait 0.7s silence = done talking
recognizer.phrase_threshold = 0.2
recognizer.non_speaking_duration = 0.4

mic = sr.Microphone()

# Calibrate but cap the threshold
print("Calibrating mic (2s)...")
with mic as source:
    recognizer.adjust_for_ambient_noise(source, duration=2)
    # Cap it — never go above 800
    if recognizer.energy_threshold > 800:
        recognizer.energy_threshold = 300
    print(f"Energy threshold: {recognizer.energy_threshold:.0f}")

def listen(timeout=8, phrase_limit=25):
    try:
        with mic as source:
            print("[ Listening... ]")
            audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_limit)
        print("[ Recognizing... ]")
        return recognizer.recognize_google(audio).lower()
    except sr.WaitTimeoutError:
        return None
    except sr.UnknownValueError:
        return None
    except sr.RequestError as e:
        print(f"[STT error: {e}]")
        return None

print("\n" + "="*40)
print("  JARVIS — Say 'Jarvis' to wake up")
print("="*40 + "\n")

speak("Systems online, Dennis. Say Jarvis to wake me.")

STATE = "sleeping"

while True:
    try:
        if STATE == "sleeping":
            print("[ Sleeping — say 'Jarvis' to wake ]")
            text = listen(timeout=10, phrase_limit=5)
            if text:
                print(f"[ Heard: '{text}' ]")
                if WAKE_WORD in text:
                    STATE = "listening"
                    speak("Yes Dennis, how can I help?")

        elif STATE == "listening":
            text = listen(timeout=8, phrase_limit=25)
            if text:
                print(f"\nYou> {text}")
                if any(w in text for w in ["goodbye", "sleep", "dismissed", "stand by"]):
                    speak("Standing by, Dennis.")
                    STATE = "sleeping"
                    continue
                reply = chat(text)
                speak(reply)
            else:
                speak("I'll be standing by, Dennis.")
                STATE = "sleeping"

    except KeyboardInterrupt:
        speak("Goodbye, Dennis.")
        break
    except Exception as e:
        print(f"[Error: {e}]")
        time.sleep(0.5)
