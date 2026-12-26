# Bloodmusic

A small YouTube Music player for Windows 11, written in [Blood](https://blood-lang.org). It will
live in the tray: search, play, and your own library after you sign in.

**There is no player to use yet.** These parts exist:

| Part | State |
|---|---|
| Reading YouTube Music's answers (songs, playlists, stream lists) | Tested with made-up answers |
| Splitting a stream into AAC frames | Tested |
| Decoding AAC with the decoder in Windows | Written; Windows CI decodes a test tone |
| Asking YouTube, and signing in the way a TV does | Tested against a pretend YouTube. Never run with a real account |
| HTTPS, the encrypted store for the sign-in, sound output | Written; Windows CI tries them |
| Window, queue, media keys | Not written |

## Good to know

- YouTube has no official API for this. The app will use the same private one as YouTube's own
  apps, so it can stop working at any time. It is not made or approved by YouTube or Google.
- The Windows calls are declared in Blood, with no C. `tools/check-win32.py` compares them with the
  mingw-w64 Windows headers.

## Build

You need Blood 0.0.23, Clang, the Visual Studio C++ build tools and a Windows SDK.

    blood test
    blood build decode_probe.main -o decode-probe.exe

## Licence

MIT. The way it talks to YouTube Music follows [busic](THIRD-PARTY.md), also MIT.
