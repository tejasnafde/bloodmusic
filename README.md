# Bloodmusic

[![Windows](https://github.com/tejasnafde/bloodmusic/actions/workflows/windows.yml/badge.svg?branch=main)](https://github.com/tejasnafde/bloodmusic/actions/workflows/windows.yml)

A small YouTube Music player for Windows 11, written in [Blood](https://blood-lang.org). It lives in
the tray: search for a song, pick it, and it goes on with similar songs.

<img src="docs/player.png" width="344" alt="The player: a queue of songs, with the current song, its progress, the volume and the play buttons below">

**Early work.** On 30 December 2026 it played 16 seconds of one song on a Windows 11 laptop, without
an account. A script worked the player and read the Windows sound meter. Nobody has listened to it yet,
or signed in with a real account.

| Part | State |
|---|---|
| Search, picking a song, similar songs in the queue | Works on a Windows 11 laptop. Windows CI does it too |
| Playing a song | Worked for 16 seconds on that laptop. Never played to the end. YouTube refuses the sound to the CI computer |
| Pause, setting the volume, opening the window, quitting | Worked on that laptop, with clicks sent by the script |
| Going on to the next song, seeking, shuffle, repeat | Queue logic tested. Never tried with real sound |
| Media keys, the tray menu, starting with Windows | Written, never tried |
| Signing in the way a TV does | Tested against a pretend YouTube. Never run with a real account |
| Your own playlists | Reading them is tested with made-up answers. Never run with a real account |
| The encrypted store for the sign-in | Windows CI and the laptop ran it with a made-up secret |

There is no installer. Early, unsigned builds are on the [releases page](https://github.com/tejasnafde/bloodmusic/releases).

## Use it

Run `bloodmusic.exe`. It starts hidden: click its icon in the tray to open the window. Type to search,
and press Enter to play the first song, or click another one. Escape closes the window, and the music
goes on. Right-click the tray icon to quit.

## Good to know

- YouTube has no official API for this. The app uses the same private one as YouTube's own apps, so
  it can stop working at any time. It is not made or approved by YouTube or Google.
- YouTube can refuse to play a song without a sign-in. The window then shows YouTube's reason.
- The Windows calls are declared in Blood, with no C. `tools/check-win32.py` compares them with the
  mingw-w64 Windows headers.

## Build

On Windows you need Blood 0.0.23, Clang, the Visual Studio C++ build tools and a Windows 11 SDK. In
PowerShell:

    blood test
    New-Item -ItemType Directory -Force out
    blood build player.main -o out\bloodmusic.exe

[CONTRIBUTING.md](CONTRIBUTING.md) has the other programs, the checks and what CI proves. Report
security problems as [SECURITY.md](SECURITY.md) says.

## Licence

MIT. The way it talks to YouTube Music follows [busic](THIRD-PARTY.md), also MIT.
