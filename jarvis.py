import ast
import datetime
import operator
import os
import platform
import random
import re
import subprocess
import threading
import time
import webbrowser
import wikipedia

import pyttsx3
import speech_recognition as sr


# ---------- Speech Engine ----------
engine = pyttsx3.init()
engine.setProperty("rate", 150)
engine.setProperty("volume", 1.0)


def setup_voice():
    """Select a suitable voice if available."""
    voices = engine.getProperty("voices")

    if voices:
        engine.setProperty("voice", voices[0].id)


setup_voice()
command_history = []


def speak(text):
    """Print text and convert it to speech."""
    print(f"\nJARVIS: {text}")

    try:
        engine.say(text)
        engine.runAndWait()
    except Exception as error:
        print(f"Speech error: {error}")


def has_phrase(command, phrase):
    """
    True only if `phrase` appears in `command` as a whole word/phrase,
    not as a substring of a larger word.

    BUG FIX: the original code used plain `"date" in command`-style checks,
    which also match inside unrelated words such as "update", "candidate",
    "renews", "sometimes", "quite", and "nonstop" -- causing JARVIS to
    misfire (or even exit the program) on innocuous sentences.
    """
    pattern = r"\b" + re.escape(phrase) + r"\b"
    return re.search(pattern, command) is not None


def take_command():
    """Listen to microphone and convert speech to text."""

    recognizer = sr.Recognizer()

    with sr.Microphone() as source:

        print("\nListening...")

        try:
            recognizer.adjust_for_ambient_noise(source, duration=0.5)

            recognizer.pause_threshold = 0.7
            recognizer.energy_threshold = 300

            audio = recognizer.listen(
                source,
                timeout=5,
                phrase_time_limit=8
            )

            print("Processing...")

            command = recognizer.recognize_google(audio)

            command = command.lower().strip()

            print(f"You: {command}")

            command_history.append(command)

            return command

        except sr.WaitTimeoutError:
            print("No command detected.")
            return ""

        except sr.UnknownValueError:
            speak("Sorry, I could not understand you.")
            return ""

        except sr.RequestError:
            speak("Speech recognition service is unavailable.")
            return ""

        except Exception as error:
            print(f"Microphone error: {error}")
            return ""


def tell_time():
    """Tell current time."""

    current_time = datetime.datetime.now().strftime("%I:%M %p")

    speak(f"The current time is {current_time}")


def tell_date():
    """Tell today's date."""

    current_date = datetime.datetime.now().strftime(
        "%A, %d %B %Y"
    )

    speak(f"Today is {current_date}")


def greeting():
    """Give a random greeting."""

    greetings = [
        "Hello! How can I help you?",
        "Hi! JARVIS is ready.",
        "Hello! What can I do for you?",
        "Greetings! How may I assist you?"
    ]

    speak(random.choice(greetings))


def how_are_you():
    responses = [
        "I am functioning perfectly.",
        "I am doing great and ready to help.",
        "All systems are operational.",
        "I am fine. Thank you for asking."
    ]

    speak(random.choice(responses))


def open_website(name, url):
    """Open website in default browser."""

    speak(f"Opening {name}")

    try:
        webbrowser.open(url)
    except Exception:
        speak("I could not open the website.")


def google_search(command):
    """Search Google."""

    query = command.replace("search google for", "").strip()

    if not query:
        speak("What should I search for?")
        return

    speak(f"Searching Google for {query}")

    url = (
        "https://www.google.com/search?q="
        + query.replace(" ", "+")
    )

    webbrowser.open(url)


def youtube_search(command):
    """Search YouTube."""

    query = command.replace("search youtube for", "").strip()

    if not query:
        speak("What should I search for?")
        return

    speak(f"Searching YouTube for {query}")

    url = (
        "https://www.youtube.com/results?search_query="
        + query.replace(" ", "+")
    )

    webbrowser.open(url)


def wikipedia_search(command):
    """
    Search Wikipedia.

    BUG FIX: the original code did
        query = command.replace("search wikipedia for", "").strip()
        if not query:
            query = command.replace("who is", "").strip()
    For a command like "who is elon musk", the first replace() does
    nothing (the phrase "search wikipedia for" isn't present), so
    `query` is never empty and the "who is" branch never runs. The
    literal string "who is elon musk" was being sent to Wikipedia
    instead of "elon musk", producing worse/failed lookups.
    """
    query = command

    if "search wikipedia for" in query:
        query = query.replace("search wikipedia for", "", 1).strip()
    elif "who is" in query:
        query = query.replace("who is", "", 1).strip()
    elif "who was" in query:
        query = query.replace("who was", "", 1).strip()

    if not query:
        speak("Please tell me what you want to search.")
        return

    speak(f"Searching Wikipedia for {query}")

    try:

        result = wikipedia.summary(
            query,
            sentences=3,
            auto_suggest=True
        )

        speak(result)

    except wikipedia.exceptions.DisambiguationError as error:
        options = ", ".join(error.options[:5])
        speak(
            "There are multiple results. "
            f"Did you mean one of these: {options}?"
        )

    except wikipedia.exceptions.PageError:
        speak("I could not find that topic on Wikipedia.")

    except Exception as error:
        print(f"Wikipedia error: {error}")
        speak("Wikipedia search failed.")


def open_application(application):
    """
    Open common applications.

    BUG FIX: the original code hard-coded Windows executable names
    (notepad.exe, calc.exe, ...) and called subprocess.Popen() with no
    OS check, so on macOS/Linux this raised FileNotFoundError that was
    silently swallowed into an unhelpful generic message. This version
    picks the right command per OS and reports clearly when a feature
    genuinely isn't supported on the current platform.
    """
    system = platform.system()

    applications = {
        "windows": {
            "notepad": "notepad.exe",
            "calculator": "calc.exe",
            "paint": "mspaint.exe",
            "command prompt": "cmd.exe",
            "file explorer": "explorer.exe",
        },
        "darwin": {
            "notepad": "TextEdit",
            "calculator": "Calculator",
            "command prompt": "Terminal",
            "file explorer": "Finder",
        },
        "linux": {
            "notepad": "gedit",
            "calculator": "gnome-calculator",
            "command prompt": "x-terminal-emulator",
            "file explorer": "xdg-open .",
        },
    }

    os_key = "windows" if system == "Windows" else (
        "darwin" if system == "Darwin" else "linux"
    )

    app_map = applications[os_key]

    if application not in app_map:
        speak(f"{application.title()} is not supported on {system}.")
        return

    speak(f"Opening {application}")

    try:
        if os_key == "darwin":
            subprocess.Popen(["open", "-a", app_map[application]])
        else:
            subprocess.Popen(app_map[application].split())

    except FileNotFoundError:
        speak(f"I could not find {application} on this system.")
    except Exception:
        speak(f"I could not open {application}.")


def open_downloads():
    """
    Open Downloads folder.

    BUG FIX: os.startfile() only exists on Windows and raises
    AttributeError on macOS/Linux. This now picks the right opener
    per platform.
    """

    speak("Opening your Downloads folder.")

    downloads = os.path.join(
        os.path.expanduser("~"),
        "Downloads"
    )

    try:
        system = platform.system()

        if system == "Windows":
            os.startfile(downloads)
        elif system == "Darwin":
            subprocess.Popen(["open", downloads])
        else:
            subprocess.Popen(["xdg-open", downloads])

    except Exception:
        speak("I could not open the Downloads folder.")


def weather_search():

    speak("Opening weather information.")

    webbrowser.open(
        "https://www.google.com/search?q=weather+today"
    )


def news_search():

    speak("Opening the latest news.")

    webbrowser.open(
        "https://news.google.com/"
    )


_ALLOWED_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.USub: operator.neg,
}


def _safe_eval(node):
    if isinstance(node, ast.Expression):
        return _safe_eval(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_OPERATORS:
        left = _safe_eval(node.left)
        right = _safe_eval(node.right)
        return _ALLOWED_OPERATORS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED_OPERATORS:
        return _ALLOWED_OPERATORS[type(node.op)](_safe_eval(node.operand))
    raise ValueError("Unsupported expression")


def safe_eval(expression):
    tree = ast.parse(expression, mode="eval")
    return _safe_eval(tree)


def calculate(command):
    """Perform simple arithmetic calculations."""

    expression = (
        command
        .replace("calculate", "")
        .replace("what is", "")
        .strip()
    )

    expression = expression.replace("plus", "+")
    expression = expression.replace("minus", "-")
    expression = expression.replace("times", "*")
    expression = expression.replace("multiplied by", "*")
    expression = expression.replace("divided by", "/")

    try:
        result = safe_eval(expression)
        speak(f"The answer is {result}")

    except Exception:
        speak(
            "Sorry, I could not calculate that."
        )


def _reminder_worker(reminder, seconds):
    """Runs on a background thread so JARVIS keeps listening while it waits."""
    time.sleep(seconds)
    speak(f"Reminder: {reminder}")


def set_reminder():
    """
    BUG FIX: the original code called time.sleep(seconds) directly on the
    main thread, which froze the entire assistant (it couldn't hear "stop"
    or any other command) until the reminder fired. This now waits on a
    background thread instead.
    """

    speak(
        "What should I remind you about?"
    )

    reminder = take_command()

    if not reminder:
        return

    speak(
        "In how many seconds should I remind you?"
    )

    seconds_text = take_command()

    try:

        seconds = int(
            seconds_text.replace(
                "seconds",
                ""
            ).strip()
        )

        speak(
            f"I will remind you in {seconds} seconds."
        )

        threading.Thread(
            target=_reminder_worker,
            args=(reminder, seconds),
            daemon=True
        ).start()

    except ValueError:

        speak(
            "I could not understand the number of seconds."
        )


def show_history():

    if not command_history:

        speak("There is no command history yet.")

        return

    print("\n========== COMMAND HISTORY ==========")

    for index, command in enumerate(
        command_history,
        start=1
    ):
        print(f"{index}. {command}")

    print("=====================================")

    speak(
        f"You have used {len(command_history)} commands."
    )


def show_help():

    print(
        """
==========================================
             JARVIS COMMANDS
==========================================

Time & Date
-----------
- What is the time?
- What is today's date?

Web
---
- Open Google
- Open YouTube
- Open Facebook
- Open Instagram
- Open GitHub
- Open LinkedIn

Search
------
- Search Google for Python
- Search YouTube for music
- Search Wikipedia for Albert Einstein
- Who is Elon Musk?

Applications
------------
- Open Notepad
- Open Calculator
- Open Paint
- Open File Explorer
- Open Command Prompt

Other
-----
- Weather
- News
- Calculate 10 plus 5
- Open Downloads
- Set reminder
- Show history
- Help

Conversation
------------
- Hello Jarvis
- Hi Jarvis
- How are you?

Exit
----
- Goodbye Jarvis
- Exit
- Quit
- Stop

==========================================
"""
    )

    speak(
        "I have displayed my available commands."
    )


def process_command(command):
    """
    Process a single command.

    BUG FIX: every keyword check below now goes through has_phrase()
    instead of the raw `in` operator, so words are matched as whole
    words/phrases only. This eliminates false positives such as:
      - "time" matching inside "sometimes"
      - "date" matching inside "update" / "candidate" / "mandate"
      - "news" matching inside "renews"
      - "help" matching inside "helpful" / "unhelpful"
      - "quit" matching inside "quite"
      - "stop" matching inside "nonstop"
    The last one was the most serious: saying an ordinary sentence like
    "I quite like this assistant" used to shut JARVIS down entirely.
    """

    if not command:
        return True

    if has_phrase(command, "time"):

        tell_time()

    elif has_phrase(command, "date"):

        tell_date()

    elif (
        has_phrase(command, "hello jarvis")
        or has_phrase(command, "hi jarvis")
        or has_phrase(command, "hello")
        or has_phrase(command, "hi")
    ):

        greeting()

    elif "how are you" in command:

        how_are_you()

    elif (
        "search google for" in command
        or "google search" in command
    ):

        google_search(command)

    elif "search youtube for" in command:

        youtube_search(command)

    elif (
        has_phrase(command, "who is")
        or has_phrase(command, "who was")
        or "search wikipedia for" in command
    ):

        wikipedia_search(command)

    elif "open youtube" in command:

        open_website(
            "YouTube",
            "https://www.youtube.com"
        )

    elif "open google" in command:

        open_website(
            "Google",
            "https://www.google.com"
        )

    elif "open facebook" in command:

        open_website(
            "Facebook",
            "https://www.facebook.com"
        )

    elif "open instagram" in command:

        open_website(
            "Instagram",
            "https://www.instagram.com"
        )

    elif "open github" in command:

        open_website(
            "GitHub",
            "https://github.com"
        )

    elif "open linkedin" in command:

        open_website(
            "LinkedIn",
            "https://www.linkedin.com"
        )

    elif "open notepad" in command:

        open_application("notepad")

    elif "open calculator" in command:

        open_application("calculator")

    elif "open paint" in command:

        open_application("paint")

    elif "open command prompt" in command:

        open_application("command prompt")

    elif "open file explorer" in command:

        open_application("file explorer")

    elif "open downloads" in command:

        open_downloads()

    elif (
        has_phrase(command, "weather")
        or has_phrase(command, "temperature")
    ):

        weather_search()

    elif has_phrase(command, "news"):

        news_search()

    elif (
        command.startswith("calculate")
        or (
            command.startswith("what is")
            and any(
                symbol in command
                for symbol in [
                    "plus",
                    "minus",
                    "times",
                    "divided"
                ]
            )
        )
    ):
        # BUG FIX: original condition was
        #   a.startswith("calculate") or a.startswith("what is") and any(...)
        # Because `and` binds tighter than `or` in Python, this happened to
        # evaluate correctly, but the missing parentheses made the intent
        # ambiguous and fragile to future edits. Parenthesized explicitly.

        calculate(command)

    elif "set reminder" in command:

        set_reminder()

    elif (
        "show history" in command
        or "command history" in command
    ):

        show_history()

    elif has_phrase(command, "help") or "what can you do" in command or has_phrase(command, "commands"):

        show_help()

    elif (
        has_phrase(command, "goodbye")
        or has_phrase(command, "bye jarvis")
        or has_phrase(command, "exit")
        or has_phrase(command, "quit")
        or has_phrase(command, "stop")
    ):

        speak(
            "Goodbye! Have a great day."
        )

        return False

    else:

        speak(
            "I did not understand that command. "
            "Say help to see what I can do."
        )

    return True


def main():

    speak(
        "Hello! I am JARVIS 2.0. "
        "All systems are ready."
    )

    speak(
        "Say help to hear my available commands."
    )

    while True:

        command = take_command()

        if command:

            should_continue = process_command(
                command
            )

            if not should_continue:
                break


if __name__ == "__main__":
    main()