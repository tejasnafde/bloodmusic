"""Compares lib/winapi and lib/sound with the real Windows headers, using a C++ compiler on any machine.

Blood trusts what we declare about C. A wrong field offset or parameter size would compile here and
corrupt memory on Windows. This turns the declarations into `static_assert`s against mingw-w64's
headers and compiles them for Windows.

    python3 tools/check-win32.py [path to mingw-w64-headers] [clang++]
"""
import pathlib
import re
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
HEADERS = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "reference/mingw-w64/mingw-w64-headers")
CLANG = sys.argv[2] if len(sys.argv) > 2 else "/opt/homebrew/opt/llvm/bin/clang++"

SIZES = {"u8": 1, "i8": 1, "u16": 2, "i16": 2, "u32": 4, "i32": 4, "f32": 4, "u64": 8, "i64": 8, "f64": 8}

# Blood struct -> (Windows struct, its fields in the same order)
STRUCTS = {
    "Point": ("POINT", "x y"),
    "Rect": ("RECT", "left top right bottom"),
    "Msg": ("MSG", "hwnd message wParam lParam time pt.x pt.y pt.y+4"),
    "WndClass": ("WNDCLASSEXW", "cbSize style lpfnWndProc cbClsExtra cbWndExtra hInstance hIcon hCursor hbrBackground lpszMenuName lpszClassName hIconSm"),
    "NotifyIcon": ("NOTIFYICONDATAW", "cbSize hWnd uID uFlags uCallbackMessage hIcon szTip dwState dwStateMask szInfo uVersion szInfoTitle dwInfoFlags guidItem hBalloonIcon"),
    "IconInfo": ("ICONINFO", "fIcon xHotspot yHotspot hbmMask hbmColor"),
}

COM_STRUCTS = {
    "Guid": ("GUID", "Data1 Data2 Data3 Data4"),
    "OutputBuffer": ("MFT_OUTPUT_DATA_BUFFER", "dwStreamID pSample dwStatus pEvents"),
    "OutputInfo": ("MFT_OUTPUT_STREAM_INFO", "dwFlags cbSize cbAlignment"),
}

WAVE_STRUCTS = {
    "WaveHeader": ("WAVEHDR", "lpData dwBufferLength dwBytesRecorded dwUser dwFlags dwLoops lpNext reserved"),
    "WaveTime": ("MMTIME", "wType u.sample u.sample+4"),
}

VAULT_STRUCTS = {"Blob": ("DATA_BLOB", "cbData pbData")}

# Method slot in com.blood -> (interface, method, the `Call` functions it is called through)
METHODS = {
    "RELEASE": ("IUnknown", "Release", "plain"),
    "GET_NUMBER": ("IMFMediaType", "GetUINT32", "get_number"),
    "SET_NUMBER": ("IMFMediaType", "SetUINT32", "set_number"),
    "SET_GUID": ("IMFMediaType", "SetGUID", "set_guid"),
    "SET_BLOB": ("IMFMediaType", "SetBlob", "set_blob"),
    "TO_ONE_BUFFER": ("IMFSample", "ConvertToContiguousBuffer", "object_out"),
    "ADD_BUFFER": ("IMFSample", "AddBuffer", "object"),
    "LOCK": ("IMFMediaBuffer", "Lock", "lock"),
    "UNLOCK": ("IMFMediaBuffer", "Unlock", "plain"),
    "SET_LENGTH": ("IMFMediaBuffer", "SetCurrentLength", "number"),
    "OUTPUT_INFO": ("IMFTransform", "GetOutputStreamInfo", "output_info"),
    "OUTPUT_TYPE": ("IMFTransform", "GetOutputAvailableType", "available_type"),
    "SET_INPUT_TYPE": ("IMFTransform", "SetInputType", "give"),
    "SET_OUTPUT_TYPE": ("IMFTransform", "SetOutputType", "give"),
    "INPUT": ("IMFTransform", "ProcessInput", "give"),
    "OUTPUT": ("IMFTransform", "ProcessOutput", "output"),
}

GUIDS = {
    "AAC_DECODER": "CLSID_CMSAACDecMFT", "TRANSFORM": "IID_IMFTransform", "MAJOR_TYPE": "MF_MT_MAJOR_TYPE",
    "SUBTYPE": "MF_MT_SUBTYPE", "CHANNELS": "MF_MT_AUDIO_NUM_CHANNELS", "RATE": "MF_MT_AUDIO_SAMPLES_PER_SECOND",
    "BITS": "MF_MT_AUDIO_BITS_PER_SAMPLE", "AAC_FRAMING": "MF_MT_AAC_PAYLOAD_TYPE", "USER_DATA": "MF_MT_USER_DATA",
}

# Expression in the headers -> the number the Blood code uses for it. Blood constants are read by name.
CONSTANTS = {
    **{name: name for name in ("WM_CLOSE WM_ACTIVATE WM_PAINT WM_SETTINGCHANGE WM_DISPLAYCHANGE WM_CONTEXTMENU "
                               "WM_KEYDOWN WM_CHAR WM_MOUSEMOVE WM_LBUTTONDOWN WM_MOUSEWHEEL WM_HOTKEY WM_TIMER WM_LBUTTONUP WM_RBUTTONUP WM_DPICHANGED NIM_ADD NIM_MODIFY NIM_DELETE").split()},
    "NIF_MESSAGE | NIF_ICON | NIF_TIP": "NIF_ALL",
    "CRYPTPROTECT_UI_FORBIDDEN": 1,
    "VK_MEDIA_PLAY_PAUSE": 0xB3,
    "VK_MEDIA_NEXT_TRACK": 0xB0,
    "VK_MEDIA_PREV_TRACK": 0xB1,
    "MOD_NOREPEAT": 0x4000,
    "WHDR_DONE": "WHDR_DONE",
    "TIME_SAMPLES": 2,
    "WAVE_MAPPER": 0xFFFFFFFF,
    "WAVE_FORMAT_PCM": 1,
    "WINHTTP_ACCESS_TYPE_AUTOMATIC_PROXY": 4,
    "WINHTTP_FLAG_SECURE": 0x00800000,
    "WINHTTP_OPTION_DISABLE_FEATURE": 63,
    "WINHTTP_DISABLE_COOKIES": 1,
    "WINHTTP_DISABLE_COOKIES | WINHTTP_DISABLE_REDIRECTS": 3,
    "WINHTTP_OPTION_DECOMPRESSION": 118,
    "WINHTTP_DECOMPRESSION_FLAG_ALL": 3,
    "WINHTTP_QUERY_STATUS_CODE | WINHTTP_QUERY_FLAG_NUMBER": 0x20000013,
    "MF_VERSION": 0x00020070,
    "MFSTARTUP_LITE": 1,
    "COINIT_MULTITHREADED": 0,
    "CLSCTX_INPROC_SERVER": 1,
    "WAVE_FORMAT_MPEG_HEAAC": 0x1610,
    "(unsigned)MF_E_TRANSFORM_NEED_MORE_INPUT": "NEED_MORE",
    "(unsigned)MF_E_TRANSFORM_STREAM_CHANGE": "FORMAT_CHANGED",
    "SRCCOPY": 0x00CC0020,
    "DC_BRUSH": 18,
    "ETO_CLIPPED": 4,
    "TA_RIGHT": 2,
    "ANTIALIASED_QUALITY": 4,
    "TPM_RIGHTBUTTON | TPM_NONOTIFY | TPM_RETURNCMD": 0x0182,
    "WS_POPUP": "STYLE_BARE",
    "WS_EX_TOOLWINDOW | WS_EX_TOPMOST": "EX_PANEL",
    "WS_EX_TOOLWINDOW | WS_EX_TOPMOST | WS_EX_LAYERED | WS_EX_NOACTIVATE": "EX_OVERLAY",
    "SWP_NOACTIVATE | SWP_SHOWWINDOW": "SHOW_QUIETLY",
    "LWA_COLORKEY": 1,
    "MF_CHECKED": 8,
    "RRF_RT_REG_DWORD": 0x10,
    "RRF_RT_REG_SZ": 2,
    "QUNS_BUSY": 2,
    "QUNS_RUNNING_D3D_FULL_SCREEN": 3,
    "QUNS_PRESENTATION_MODE": 4,
}


def layout(fields):
    """The offset of each field and the struct's size, by the C rules that `@repr(C)` follows."""
    at, widest, offsets = 0, 1, []
    for kind in fields:
        array = re.fullmatch(r"\[(\w+); (\d+)\]", kind)
        align = SIZES[array[1] if array else kind]
        at = -(-at // align) * align
        offsets.append(at)
        at += align * (int(array[2]) if array else 1)
        widest = max(widest, align)
    return offsets, -(-at // widest) * widest


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def struct_checks(path, structs):
    found = dict(re.findall(r"pub struct (\w+) \{(.*?)\}", read(path), flags=re.S))
    assert found.keys() == structs.keys(), f"structs without a check: {found.keys() ^ structs.keys()}"
    for name, (win, win_fields) in structs.items():
        kinds = re.findall(r"pub \w+: (\[\w+; \d+\]|\w+)", found[name])
        offsets, size = layout(kinds)
        names = win_fields.split()
        assert len(names) == len(offsets), f"{name}: {len(offsets)} fields, expected {len(names)}"
        yield f'static_assert(sizeof({win}) == {size}, "{name} size");'
        for field, offset in zip(names, offsets):
            field, _, extra = field.partition("+")
            yield f'static_assert(offsetof({win}, {field}) + {extra or 0} == {offset}, "{name}.{field}");'


def constant_checks():
    source = "".join(p.read_text(encoding="utf-8") for lib in ("winapi", "sound", "net") for p in (ROOT / "lib" / lib).glob("*.blood"))
    named = {k: int(v.replace("_", ""), 0) for k, v in re.findall(r"const (\w+): u\d+ = (\w+)", source)}
    for expression, value in CONSTANTS.items():
        value = named[value] if isinstance(value, str) else value
        yield f'static_assert((unsigned long long)({expression}) == {value}ULL, "{expression}");'


def widths(params, result):
    """The bytes a C function's result and parameters take, as Blood will pass them."""
    sizes = [SIZES[result] if result else 0]
    for param in filter(None, re.split(r", (?=@ptr|mut |\w+:)", params)):
        by_address = param.startswith(("@ptr", "mut ")) or param.split(": ")[1] not in SIZES
        sizes.append(8 if by_address else SIZES[param.split(": ")[1]])
    return "{" + ", ".join(map(str, sizes)) + "}"


def function_checks(path):
    for params, result, symbol in re.findall(r"^    fn \w+\((.*?)\)(?: -> (\w+))? = \"(\w+)\";", read(path), flags=re.M):
        yield f'static_assert(same(&{symbol}, {widths(params, result)}), "{symbol} parameters");'


def method_checks():
    source = read("lib/sound/com.blood")
    slots = dict(re.findall(r"pub const (\w+): u64 = (\d+)", source))
    assert slots.keys() == METHODS.keys(), f"methods without a check: {slots.keys() ^ METHODS.keys()}"
    calls = {name: widths(params, result)
             for name, params, result in re.findall(r"@indirect fn (\w+)\(f: u64, (.*?)\) -> (\w+);", source)}
    assert calls.keys() == {call for _, _, call in METHODS.values()}, "a Call function without a check"
    for slot, (interface, name, call) in METHODS.items():
        table = interface + "Vtbl"
        yield f'static_assert(offsetof({table}, {name}) == {slots[slot]} * 8, "{slot}");'
        yield f'static_assert(same(({table}{{}}).{name}, {calls[call]}), "{name} parameters");'


def check_guids():
    """The headers define these with a macro, so they are compared as text. Returns how many."""
    def numbers(text):
        return [int(n, 16) for n in re.findall(r"0x[0-9a-fA-F]+", text)]
    ours = {k: numbers(v) for k, v in re.findall(r"pub const (\w+): Guid = Guid \{(.*?)\}", read("lib/sound/com.blood"))}
    assert ours.keys() == GUIDS.keys(), f"GUIDs without a check: {ours.keys() ^ GUIDS.keys()}"
    headers = "".join((HEADERS / "include" / h).read_text(encoding="utf-8") for h in ("mfapi.h", "mftransform.h", "wmcodecdsp.h"))
    for name, win in GUIDS.items():
        theirs = re.search(rf"DEFINE_GUID ?\({win},(.*?)\)", headers.replace("GUID (", "GUID("), flags=re.S)
        assert theirs, f"{win} is not in the headers"
        assert numbers(theirs[1]) == ours[name], f"{name} differs from {win}"
    return len(GUIDS)


PRELUDE = """
#define CINTERFACE
#define WINVER 0x0A00
#define _WIN32_WINNT 0x0A00
#define NTDDI_VERSION 0x0A000006
#include <winsock2.h>
#include <windows.h>
#include <cstddef>
#include <initializer_list>
#include <shellapi.h>
#include <dwmapi.h>
#include <mmsystem.h>
#include <winhttp.h>
#include <dpapi.h>
#include <mmreg.h>
#include <mfidl.h>
#include <mftransform.h>
#include <mferror.h>
// Its C++ helpers do not compile next to CINTERFACE.
#pragma push_macro("__cplusplus")
#undef __cplusplus
#include <mfapi.h>
#pragma pop_macro("__cplusplus")
template <class T> constexpr int width() { if constexpr (__is_same(T, void)) return 0; else if constexpr (__is_reference(T)) return 8; else return sizeof(T); }
template <class R, class... A> constexpr bool same(R (*)(A...), std::initializer_list<int> want) {
    int have[] = {width<R>(), width<A>()...};
    if (want.size() != sizeof...(A) + 1) return false;
    int i = 0;
    for (int w : want) if (have[i++] != w) return false;
    return true;
}
"""


def main():
    checks = [*struct_checks("lib/winapi/types.blood", STRUCTS), *struct_checks("lib/sound/com.blood", COM_STRUCTS), *struct_checks("lib/sound/wave.blood", WAVE_STRUCTS), *struct_checks("lib/vault/sys.blood", VAULT_STRUCTS), *constant_checks(),
              *function_checks("lib/winapi/sys.blood"), *function_checks("lib/sound/com.blood"),
              *function_checks("lib/sound/wave.blood"), *function_checks("lib/net/sys.blood"), *function_checks("lib/vault/sys.blood"), *method_checks()]
    guids = check_guids()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        # The only generated headers. The C runtime version is the one Windows 10 and 11 ship (UCRT).
        for template in [HEADERS / "crt/_mingw.h.in", *(HEADERS / "include").glob("*.in"), *(HEADERS / "crt/sdks").glob("*.in")]:
            text = template.read_text(encoding="utf-8").replace("@DEFAULT_MSVCRT_VERSION@", "0xE00")
            text = re.sub(r"@\w+@", "", text)
            (tmp / template.name.removesuffix(".in")).write_text(text, encoding="utf-8")
        # Two C++ library headers, so no C++ library is needed.
        (tmp / "cstddef").write_text("#include <stddef.h>\n")
        (tmp / "initializer_list").write_text(
            "#pragma once\nnamespace std { template <class E> class initializer_list { const E *b; size_t n;"
            " constexpr initializer_list(const E *p, size_t c) : b(p), n(c) {} public:"
            " constexpr size_t size() const { return n; } constexpr const E *begin() const { return b; }"
            " constexpr const E *end() const { return b + n; } }; }\n")
        (tmp / "check.cpp").write_text(PRELUDE + "\n".join(checks) + "\n")
        result = subprocess.run([CLANG, "--target=x86_64-w64-windows-gnu", "-std=c++17", "-fsyntax-only", "-w", "-ferror-limit=0",
                                 "-nostdinc++", "-I", tmp, "-isystem", HEADERS / "crt", "-isystem", HEADERS / "include", tmp / "check.cpp"])
    if result.returncode:
        sys.exit("check-win32: the declarations above do not match the Windows headers")
    print(f"ok: {len(checks) + guids} layouts, constants and signatures match the Windows headers")


main()
