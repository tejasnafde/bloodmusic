# Contributing

Small fixes are welcome. For a bigger change, open an issue first.

## What you need

- Windows 11, to build and run the player
- [Blood](https://blood-lang.org) 0.0.23
- Clang, the Visual Studio C++ build tools and a Windows 11 SDK
- Python 3 and Git for Windows, only for the header check below

## Check, test and build

Run these in PowerShell, in the root of the repo:

    blood check
    blood test
    New-Item -ItemType Directory -Force out
    blood build player.main -o out\bloodmusic.exe
    blood build decode_probe.main -o out\decode-probe.exe
    blood build live_probe.main -o out\live-probe.exe

`blood check` and `blood test` also run on a Mac.

If you change a Windows declaration, compare it with the mingw-w64 headers. In Git Bash:

    tools/fetch-reference.sh
    python tools/check-win32.py reference/mingw-w64/mingw-w64-headers clang++

Then try the programs:

    out\decode-probe.exe
    out\live-probe.exe
    tools\smoke.ps1 -Exe out\bloodmusic.exe -Pictures out

`live-probe` and `smoke.ps1` use the internet, without an account. Quit Bloodmusic before you run
`smoke.ps1`. It opens the window by itself, and may play a song out loud.

## What CI proves

[The workflow](.github/workflows/windows.yml) runs all of the above on Windows Server 2025. A green
run means:

- the checks and tests pass, and the Windows declarations match the headers
- the three programs build
- Windows decodes a test tone
- the encrypted store works, and YouTube answers a search
- the player starts, searches, picks a song and quits, within limits for memory and processor use

It does not prove that a song plays: YouTube often refuses the sound to a cloud computer, and
CI does not fail when that happens. It does not try signing in either.

## Pull requests

- Say what you ran, and on which Windows version.
- Never include a sign-in, a token or `sign-in.bin`.
