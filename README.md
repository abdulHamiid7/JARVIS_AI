# J.A.R.V.I.S - Python Voice Assistant

A simple desktop assistant written in Python, with an animated Iron Man style
window. It works **offline** and uses **no APIs**.

## Features

- Greets you when it starts: "Hello sir Abdulhamiid. Good morning. How can I help you?"
- Tells you the time and today's date
- Opens apps and websites (YouTube, Notepad, VS Code, Firefox, Chrome and more)
  and says "Opening youtube, sir."
- Closes apps and says "Closing notepad, sir."
- Talks back using an offline voice
- Listens to your voice (offline) or you can type commands
- Animated window with rotating cyan rings that pulse while JARVIS speaks

## Requirements

- Python 3.9 or newer (3.10 - 3.12 recommended)
- A microphone (only needed for voice commands)
- Windows is the main target. Mac and Linux have basic support.

## Installation

1. Put all the files in one folder.
2. Install the packages:

   ```
   pip install -r requirements.txt
   ```

   If `PyAudio` fails to install on Windows, try:

   ```
   pip install pipwin
   pipwin install pyaudio
   ```

3. Download the offline speech model:
   - Go to https://alphacephei.com/vosk/models
   - Download `vosk-model-small-en-us-0.15` (about 40 MB)
   - Unzip it and put the folder **next to `jarvis.py`**.
     Any folder whose name starts with `vosk-model` (or is named `model`) is found automatically.

   Your folder should look like this:

   ```
   jarvis/
   |-- jarvis.py
   |-- requirements.txt
   |-- commands.txt
   |-- README.md
   `-- vosk-model-small-en-us-0.15/
   ```

## Run

```
python jarvis.py
```

The microphone starts automatically. Use the **MIC** button to turn it on or off,
or type in the box and press Enter.

## Commands

See `commands.txt` for the full list. A few examples:

| You say                  | JARVIS does                        |
|--------------------------|------------------------------------|
| what time is it          | tells the time                     |
| tell me today's date     | tells the date                     |
| open youtube             | opens YouTube, "Opening youtube, sir." |
| open notepad             | opens Notepad                      |
| close notepad            | closes Notepad, "Closing notepad, sir." |
| goodbye                  | says goodbye and closes            |

## Customize

Edit the top of `jarvis.py`:

- `USER_NAME = "Abdulhamiid"` - the name JARVIS uses
- `ENGINE = "vosk"` - speech engine: `"vosk"` (offline, best), `"sphinx"`
  (offline, less accurate, `pip install pocketsphinx`) or `"google"` (online)
- `AUTO_LISTEN = True` - set to `False` to start with the mic off
- `APPS` - add your own apps: `"name": ("launch command", "process.exe")`
- `WEBSITES` - add your own websites

## Troubleshooting

| Problem                          | Fix |
|----------------------------------|-----|
| "Vosk model folder not found"    | Download the model and put the folder next to `jarvis.py` |
| "Microphone problem"             | Check the default mic and allow microphone access for desktop apps in Windows settings |
| No voice from JARVIS             | Run `pip install pyttsx3` and check your speaker volume |
| JARVIS hears nothing             | Speak closer to the mic, or reduce background noise |
| `close youtube` closes everything| A website is a browser tab, so JARVIS closes the whole browser |

## Notes

- Everything runs on your computer. No audio or text is sent anywhere
  (unless you change `ENGINE` to `"google"`).
- JARVIS only understands the commands listed in `commands.txt`.
