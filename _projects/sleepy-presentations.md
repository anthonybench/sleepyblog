---
name: sleepy-presentations
tagline: Talk into a microphone, get back an animated video whose visuals land exactly when you say them.
status: active
year: 2026
order: 3
featured: false
tech: [python, flask, manim, faster-whisper, claude-agent-sdk, docker]
install: docker pull sleepyboy/sleepy-presentations
links:
    - display_text: GitHub
      url: https://github.com/anthonybench/sleepy-presentations
    - display_text: Docker Hub
      url: https://hub.docker.com/r/sleepyboy/sleepy-presentations
media:
    [
        "https://raw.githubusercontent.com/anthonybench/sleepy-presentations/main/docs/assets/demo.gif",
        "https://raw.githubusercontent.com/anthonybench/sleepy-presentations/main/docs/assets/ui.png",
        "https://raw.githubusercontent.com/anthonybench/sleepy-presentations/main/docs/assets/branding.png",
    ]
---

## Motivation

Making a slide deck takes hours, and a deck with animations that keep pace with what you're
saying takes even longer. `sleepy-presentations` skips the deck: press one button, give the
talk, and a few minutes later you have a [Manim](https://www.manim.community/) video (the
animation engine behind 3Blue1Brown) made for _your_ words.

## What it does

- **In sync with your voice**: every word gets a timestamp, and every animation is anchored
  to a spoken phrase. Say "four hours" and the four-hour bar grows.
- **Shows, doesn't subtitle**: numbers become charts and counters, lists become reveals,
  processes become flows. It never invents data you didn't say.
- **Learns as you use it**: every technique it builds is saved to a knowledge library of
  tested, reusable components, so the next talk reuses it instead of inventing it again.
- **Checks its own work**: the AI director renders preview frames and looks at them before
  finishing. Nothing enters the library unless it renders.
- **Wears your brand**: name, logo, fonts, colours, and a video footer all come from one
  folder.

Under the hood, [faster-whisper](https://github.com/SYSTRAN/faster-whisper) transcribes
locally with a time per word, a Claude agent writes and repairs the Manim scene, and a second
agent decides what's worth keeping in the library.

## Quick start

```sh
docker run -d --name sleepy -p 5050:5050 \
  -e SLEEPY_AUTH=api_key -e ANTHROPIC_API_KEY=sk-ant-... \
  -v sleepy-data:/app/data \
  -v sleepy-library:/app/knowledge_library \
  -v sleepy-models:/home/app/.cache/huggingface \
  sleepyboy/sleepy-presentations
```

Open <http://localhost:5050>, press the button, and talk (or upload audio).

> Keep the `sleepy-library` volume: the knowledge library is the part that learns, and
> without a volume it resets with the container. It can also run on your Claude
> subscription instead of an API key, see the GitHub page for details.
