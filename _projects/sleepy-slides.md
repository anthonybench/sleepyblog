---
name: Sleepy Slides
tagline: A slideshow player for when your hands are busy.
status: active
year: 2026
order: 10
featured: false
tech: [typescript, react, fastify, zod, docker]
install: docker pull sleepyboy/sleepy-slides
links:
    - display_text: GitHub
      url: https://github.com/anthonybench/sleepy-slides
    - display_text: Docker Hub
      url: https://hub.docker.com/r/sleepyboy/sleepy-slides
media:
    [
        "https://raw.githubusercontent.com/anthonybench/sleepy-slides/main/docs/assets/gallery.png",
        "https://raw.githubusercontent.com/anthonybench/sleepy-slides/main/docs/assets/player-exercise.png",
        "https://raw.githubusercontent.com/anthonybench/sleepy-slides/main/docs/assets/teleprompter.png",
    ]
---

## Motivation

A stretch routine, a workout, a toast, or the steps for switching the house over to the
generator all have the same problem: your hands are busy, and you still need to know what's
next. Sleepy Slides is a self-hosted deck player for exactly that. Press play and it walks you
through with big timers, 3-2-1 beeps, spoken "next up" cues, and the screen kept awake. No
accounts, no database: every deck is a folder on disk.

## What it does

- **Hands-free playback**: timed cards advance on their own, with a get-ready countdown,
  rests, rounds, and loops. Or mark a card _wait for me_ and it pauses until you tap next.
- **Cues you can hear**: beeps and spoken announcements, so you never have to look at the
  screen.
- **Both sides**: mark a stretch as two-sided and it plays left, a switch-sides pause, then
  right.
- **Four kinds of card**:
    - **Exercise**: figure, name, big timer, and form cues
    - **Text**: teleprompter text for speeches, with your private notes underneath
    - **Title**: intros, section breaks, and disclaimers
    - **Image**: a photo or diagram with a caption, for step-by-step how-tos
- **Built-in editor**: reorder, duplicate, and edit cards with live landscape and phone
  previews, and upload your own pictures.
- **Phone friendly**: swipe to skip, keyboard shortcuts on desktop, and dark and light themes.
- **Plain files**: each deck is a `deck.json` plus an `assets/` folder, easy to back up,
  hand-edit, or keep in git.

## Quick start

```sh
docker run -d --name sleepy-slides \
  -p 7171:7171 \
  -v "$HOME/sleepy-slides/data":/data \
  sleepyboy/sleepy-slides:latest
```

Open <http://localhost:7171>. The first run adds example decks to get you started: a 7-minute
workout, a sciatica stretch, box breathing, jump-starting a car, pour-over coffee, a wedding
toast, and an Ignite talk template.

> Browsers only let a page keep the screen awake over HTTPS (or on `localhost`). Over plain
> HTTP it falls back to a trick that works in most mobile browsers but not all, so for phones,
> put it behind a reverse proxy with a certificate (Caddy, Traefik, `tailscale cert`). The
> data folder must be writable by uid 1000.
