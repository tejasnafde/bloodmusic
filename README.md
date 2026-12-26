# Bloodmusic

A small YouTube Music player for Windows 11, written in [Blood](https://blood-lang.org). It will
live in the tray: search, play, and your own library after you sign in.

**Early work.** The app builds and runs in Windows CI, but nobody has listened to a song with it yet,
or signed in with a real account.

| Part | State |
|---|---|
| Reading YouTube Music's answers (songs, playlists, stream lists) | Tested with made-up answers |
| Splitting a stream into AAC frames | Tested |
| Decoding AAC with the decoder in Windows | Written; Windows CI decodes a test tone |
| Asking YouTube, and signing in the way a TV does | Tested against a pretend YouTube. Never run with a real account |
| HTTPS and the encrypted store for the sign-in | Windows CI runs them |
| Window, search, queue | Windows CI types a search and picks a song |
| Sound output, media keys, playlists | Written, never tried. A cloud computer has no speaker, and YouTube refuses it the sound |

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
