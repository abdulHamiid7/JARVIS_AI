import datetime
import glob
import json
import math
import os
import queue
import subprocess
import sys
import threading
import time
import tkinter as tk
import webbrowser

try:
    import pyttsx3
except ImportError:
    pyttsx3 = None


IS_WIN = sys.platform.startswith("win")
IS_MAC = sys.platform == "darwin"

# ---------------------------------------------------------------- apps
# name -> (command to launch, process name used to close it)
if IS_WIN:
    APPS = {
        "notepad": ("notepad", "notepad.exe"),
        "calculator": ("calc", "CalculatorApp.exe"),
        "paint": ("mspaint", "mspaint.exe"),
        "vscode": ("code", "Code.exe"),
        "vs code": ("code", "Code.exe"),
        "visual studio code": ("code", "Code.exe"),
        "firefox": ("firefox", "firefox.exe"),
        "chrome": ("chrome", "chrome.exe"),
        "edge": ("msedge", "msedge.exe"),
        "word": ("winword", "WINWORD.EXE"),
        "excel": ("excel", "EXCEL.EXE"),
        "powerpoint": ("powerpnt", "POWERPNT.EXE"),
        "cmd": ("cmd", "cmd.exe"),
        "command prompt": ("cmd", "cmd.exe"),
        "task manager": ("taskmgr", "Taskmgr.exe"),
        "file explorer": ("explorer", "explorer.exe"),
        "spotify": ("spotify", "Spotify.exe"),
        "discord": ("discord", "Discord.exe"),
    }
elif IS_MAC:
    APPS = {
        "notes": ("open -a Notes", "Notes"),
        "calculator": ("open -a Calculator", "Calculator"),
        "vscode": ("open -a 'Visual Studio Code'", "Visual Studio Code"),
        "firefox": ("open -a Firefox", "Firefox"),
        "chrome": ("open -a 'Google Chrome'", "Google Chrome"),
        "safari": ("open -a Safari", "Safari"),
    }
else:
    APPS = {
        "calculator": ("gnome-calculator", "gnome-calculator"),
        "vscode": ("code", "code"),
        "firefox": ("firefox", "firefox"),
        "chrome": ("google-chrome", "chrome"),
        "text editor": ("gedit", "gedit"),
    }

WEBSITES = {
    "youtube": "https://www.youtube.com",
    "google": "https://www.google.com",
    "gmail": "https://mail.google.com",
    "github": "https://github.com",
    "facebook": "https://www.facebook.com",
    "twitter": "https://twitter.com",
    "x": "https://x.com",
    "instagram": "https://www.instagram.com",
    "whatsapp": "https://web.whatsapp.com",
    "linkedin": "https://www.linkedin.com",
    "stackoverflow": "https://stackoverflow.com",
}

BROWSER_PROCS = ["chrome.exe", "firefox.exe", "msedge.exe", "brave.exe"] if IS_WIN else \
    ["Google Chrome", "Firefox", "Safari"] if IS_MAC else ["chrome", "firefox"]


# ---------------------------------------------------------------- voice
class Voice:
    """Offline text-to-speech running on its own thread."""

    def __init__(self, on_speak):
        self.q = queue.Queue()
        self.on_speak = on_speak
        self.speaking = False
        threading.Thread(target=self._worker, daemon=True).start()

    def say(self, text):
        self.q.put(text)

    def _worker(self):
        engine = None
        if pyttsx3:
            try:
                engine = pyttsx3.init()
                engine.setProperty("rate", 170)
            except Exception:
                engine = None
        while True:
            text = self.q.get()
            self.speaking = True
            self.on_speak(text)
            if engine:
                try:
                    engine.say(text)
                    engine.runAndWait()
                except Exception:
                    pass
            self.speaking = False


# ---------------------------------------------------------------- hearing
# "vosk"   = offline, accurate (needs the model folder)  <- recommended
# "sphinx" = offline, no model download, but less accurate (pip install pocketsphinx)
# "google" = online (uses Google's free web API) - only if you ever allow it
ENGINE = "vosk"
AUTO_LISTEN = True          # start listening as soon as the program starts
HERE = os.path.dirname(os.path.abspath(__file__))


class Listener:
    """Microphone listener built on the speech_recognition library."""

    def __init__(self, on_text, on_status, is_busy):
        self.on_text = on_text
        self.on_status = on_status
        self.is_busy = is_busy
        self.active = False

    def start(self):
        if not self.active:
            self.active = True
            threading.Thread(target=self._loop, daemon=True).start()

    def stop(self):
        self.active = False

    def _build(self, sr, r):
        """Return a function audio -> text for the chosen engine."""
        if ENGINE == "vosk":
            try:
                import vosk
                vosk.SetLogLevel(-1)
                paths = glob.glob(os.path.join(HERE, "vosk-model*")) + [os.path.join(HERE, "model")]
                paths = [p for p in paths if os.path.isdir(p)]
                if not paths:
                    raise FileNotFoundError("Vosk model folder not found")
                model = vosk.Model(paths[0])

                def run(audio):
                    rec = vosk.KaldiRecognizer(model, 16000)
                    rec.AcceptWaveform(audio.get_raw_data(convert_rate=16000, convert_width=2))
                    return json.loads(rec.FinalResult()).get("text", "")
                return run
            except Exception as e:
                self.on_status(f"Vosk unavailable ({e}). Using Sphinx.")
        if ENGINE in ("vosk", "sphinx"):
            try:
                import pocketsphinx  # noqa: F401
                return lambda audio: r.recognize_sphinx(audio)
            except Exception:
                self.on_status("Install a model: see top of jarvis.py")
                return None
        return lambda audio: r.recognize_google(audio)

    def _loop(self):
        try:
            import speech_recognition as sr
        except ImportError:
            self.on_status("pip install SpeechRecognition pyaudio vosk")
            self.active = False
            return
        r = sr.Recognizer()
        r.pause_threshold = 0.8
        r.dynamic_energy_threshold = True
        try:
            mic = sr.Microphone()
            with mic as source:
                self.on_status("Calibrating microphone...")
                r.adjust_for_ambient_noise(source, duration=1)
        except Exception as e:
            self.on_status(f"Microphone problem: {e}")
            self.active = False
            return
        recognize = self._build(sr, r)
        if recognize is None:
            self.active = False
            return

        while self.active:
            if self.is_busy():          # don't listen to JARVIS's own voice
                time.sleep(0.2)
                continue
            try:
                with mic as source:     # reopen each time = no stale audio
                    self.on_status("Listening...")
                    audio = r.listen(source, timeout=3, phrase_time_limit=8)
            except sr.WaitTimeoutError:
                continue
            except Exception as e:
                self.on_status(f"Mic error: {e}")
                time.sleep(1)
                continue
            self.on_status("Recognizing...")
            try:
                text = recognize(audio).strip()
            except sr.UnknownValueError:
                text = ""
            except Exception as e:
                self.on_status(f"Error: {e}")
                continue
            if text:
                self.on_text(text)
        self.on_status("Microphone off")


# ---------------------------------------------------------------- brain
class Brain:
    def __init__(self):
        self.opened = {}  # name -> process name

    @staticmethod
    def greeting():
        h = datetime.datetime.now().hour
        if h < 12:
            part = "Good morning"
        elif h < 17:
            part = "Good afternoon"
        else:
            part = "Good evening"
        return f"Hello sir  {part}. How can I help you?"

    def handle(self, text):
        """Returns (reply, should_quit)."""
        t = text.lower().strip().rstrip("?.!")
        if not t:
            return "I'm listening, sir.", False

        if any(w in t for w in ("goodbye", "bye", "exit", "quit", "shut down jarvis", "shutdown jarvis")) \
                and not t.startswith(("close", "open")):
            return f"Goodbye sir  Have a great day.", True

        if "time" in t:
            now = datetime.datetime.now()
            return f"Sir, the time is {now.strftime('%I:%M %p').lstrip('0')}.", False

        if "date" in t or "day is it" in t or "today" in t:
            now = datetime.datetime.now()
            return f"Sir, today is {now.strftime('%A, %B %d, %Y')}.", False

        if t in ("help", "what can you do"):
            return ("I can tell the time and date, open or close apps and websites "
                    "like youtube, notepad, vscode or firefox."), False

        for verb in ("open", "launch", "start", "run"):
            if t.startswith(verb + " "):
                return self.open_target(t[len(verb) + 1:].strip()), False

        for verb in ("close", "kill", "stop", "terminate"):
            if t.startswith(verb + " "):
                return self.close_target(t[len(verb) + 1:].strip()), False

        if t in ("hello", "hi", "hey", "hello jarvis", "hey jarvis"):
            return f"Hello sir  at your service.", False
        if "your name" in t or "who are you" in t:
            return "I am Jarvis, your personal assistant, sir.", False
        if "how are you" in t:
            return "All systems are running perfectly, sir.", False

        return "Sorry sir, I don't know that command yet.", False

    # ---- open
    def open_target(self, name):
        name = name.replace("the ", "").replace(" app", "").strip()
        try:
            if name in WEBSITES:
                webbrowser.open(WEBSITES[name])
                self.opened[name] = "__browser__"
                return f"Opening {name}, sir."
            if name in APPS:
                cmd, proc = APPS[name]
                self._launch(cmd)
                self.opened[name] = proc
                return f"Opening {name}, sir."
            # unknown: try to launch it by name anyway
            self._launch(name)
            self.opened[name] = name + (".exe" if IS_WIN else "")
            return f"Opening {name}, sir."
        except Exception:
            return f"Sorry sir, I could not open {name}."

    @staticmethod
    def _launch(cmd):
        if IS_WIN:
            subprocess.Popen(f'start "" {cmd}', shell=True)
        else:
            subprocess.Popen(cmd, shell=True)

    # ---- close
    def close_target(self, name):
        name = name.replace("the ", "").replace(" app", "").strip()
        if name in WEBSITES:
            for p in BROWSER_PROCS:
                self._kill(p)
            self.opened.pop(name, None)
            return f"Closing {name}, sir."
        if name in APPS:
            self._kill(APPS[name][1])
            self.opened.pop(name, None)
            return f"Closing {name}, sir."
        self._kill(self.opened.get(name, name + (".exe" if IS_WIN else "")))
        self.opened.pop(name, None)
        return f"Closing {name}, sir."

    @staticmethod
    def _kill(proc):
        if IS_WIN:
            subprocess.run(["taskkill", "/IM", proc, "/F"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        elif IS_MAC:
            subprocess.run(["osascript", "-e", f'quit app "{proc}"'],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            subprocess.run(["pkill", "-f", proc],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# ---------------------------------------------------------------- GUI
BG = "#06202e"
CYAN = "#2fe6f0"
DIM = "#157a8a"
W, H = 520, 610


class JarvisUI:
    def __init__(self, root):
        self.root = root
        root.title("J.A.R.V.I.S")
        root.configure(bg=BG)
        root.geometry(f"{W}x{H}")
        root.resizable(False, False)

        self.canvas = tk.Canvas(root, width=W, height=340, bg=BG, highlightthickness=0)
        self.canvas.pack()
        self.cx, self.cy = W // 2, 170
        self.angle = 0.0
        self.pulse = 0.0
        self.build_rings()

        self.clock = self.canvas.create_text(self.cx, self.cy + 8, text="", fill=CYAN,
                                             font=("Consolas", 10))
        self.canvas.create_text(self.cx, self.cy - 10, text="J.A.R.V.I.S", fill="white",
                                font=("Consolas", 16, "bold"))

        self.log = tk.Text(root, height=7, bg="#04141e", fg=CYAN, bd=0,
                           font=("Consolas", 10), wrap="word", state="disabled",
                           padx=8, pady=6)
        self.log.pack(fill="x", padx=14)

        self.status = tk.Label(root, text="Microphone off", bg=BG, fg=DIM,
                               font=("Consolas", 9), anchor="w")
        self.status.pack(fill="x", padx=16, pady=(6, 0))

        bar = tk.Frame(root, bg=BG)
        bar.pack(fill="x", padx=14, pady=10)
        self.entry = tk.Entry(bar, bg="#04141e", fg="white", insertbackground=CYAN,
                              font=("Consolas", 12), bd=0, highlightthickness=1,
                              highlightbackground=DIM, highlightcolor=CYAN)
        self.entry.pack(side="left", fill="x", expand=True, ipady=7)
        self.entry.bind("<Return>", self.on_submit)
        tk.Button(bar, text="SEND", command=self.on_submit, bg=DIM, fg="white",
                  activebackground=CYAN, bd=0, font=("Consolas", 10, "bold"),
                  padx=14).pack(side="left", padx=(8, 0), ipady=5)
        self.mic_btn = tk.Button(bar, text="MIC: OFF", command=self.toggle_mic, bg="#333",
                                 fg="white", activebackground=CYAN, bd=0,
                                 font=("Consolas", 10, "bold"), padx=10)
        self.mic_btn.pack(side="left", padx=(8, 0), ipady=5)
        self.entry.focus_set()

        self.brain = Brain()
        self.voice = Voice(self.on_speak)
        self.quit_after = False
        self.listener = Listener(
            on_text=lambda t: root.after(0, self.on_voice, t),
            on_status=lambda s: root.after(0, self.set_status, s),
            is_busy=lambda: self.voice.speaking or not self.voice.q.empty(),
        )

        self.animate()
        root.after(600, lambda: self.reply(self.brain.greeting()))
        if AUTO_LISTEN:
            root.after(1000, self.toggle_mic)

    # ---- drawing
    def build_rings(self):
        self.rings = []
        specs = [  # radius, width, extent, color, speed
            (140, 2, 70, DIM, 0.6), (140, 2, 70, DIM, 0.6),
            (122, 5, 40, CYAN, -1.4), (122, 5, 40, CYAN, -1.4),
            (104, 2, 120, DIM, 1.0), (104, 2, 120, DIM, 1.0),
            (86, 6, 25, CYAN, -2.2), (86, 6, 25, CYAN, -2.2),
        ]
        offsets = [0, 180] * 4
        for (r, w, ext, col, sp), off in zip(specs, offsets):
            item = self.canvas.create_arc(self.cx - r, self.cy - r, self.cx + r, self.cy + r,
                                          start=off, extent=ext, style="arc",
                                          outline=col, width=w)
            self.rings.append([item, off, sp])
        self.core = self.canvas.create_oval(self.cx - 66, self.cy - 66, self.cx + 66, self.cy + 66,
                                            outline=CYAN, width=3)

    def animate(self):
        for ring in self.rings:
            ring[1] = (ring[1] + ring[2]) % 360
            self.canvas.itemconfigure(ring[0], start=ring[1])
        self.pulse += 0.12
        amp = 5 if self.voice.speaking else 1.5
        r = 66 + math.sin(self.pulse) * amp
        self.canvas.coords(self.core, self.cx - r, self.cy - r, self.cx + r, self.cy + r)
        self.canvas.itemconfigure(self.clock, text=datetime.datetime.now().strftime("%H:%M:%S"))
        if self.quit_after and not self.voice.speaking and self.voice.q.empty():
            self.root.after(400, self.root.destroy)
            return
        self.root.after(30, self.animate)

    # ---- chat
    def write(self, who, text):
        self.log.configure(state="normal")
        self.log.insert("end", f"{who}> {text}\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def on_speak(self, _text):
        pass

    def reply(self, text):
        self.write("JARVIS", text)
        self.voice.say(text)

    def set_status(self, text):
        self.status.configure(text=text)
        if text == "Microphone off" or text.startswith(("Microphone problem", "pip install")):
            self.mic_btn.configure(text="MIC: OFF", bg="#333")

    def toggle_mic(self):
        if self.listener.active:
            self.listener.stop()
            self.mic_btn.configure(text="MIC: OFF", bg="#333")
        else:
            self.listener.start()
            self.mic_btn.configure(text="MIC: ON", bg="#1a9a4a")

    def on_voice(self, text):
        self.process(text)

    def on_submit(self, _event=None):
        text = self.entry.get().strip()
        if not text:
            return
        self.entry.delete(0, "end")
        self.process(text)

    def process(self, text):
        self.write("YOU", text)
        answer, quit_ = self.brain.handle(text)
        self.reply(answer)
        if quit_:
            self.listener.stop()
            self.quit_after = True


if __name__ == "__main__":
    root = tk.Tk()
    JarvisUI(root)
    root.mainloop()