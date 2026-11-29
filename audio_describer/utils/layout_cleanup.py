# audio_describer/utils/layout_cleanup.py
"""Remove what the old flat PyInstaller 5 release (v2.1.2) left next to the exe once
the app runs from a PyInstaller 6 build (libraries and data in _internal/).

The updater only extracts over the old files, so the old DLLs, .pyd and bin/vlc stay
at the top, where Windows looks first. Stdlib only: updater.exe imports this too.

Only names the v2.1.2 zip actually shipped are removed, and only when the folder
really held that flat release (base_library.zip next to the exe). The release zip has
no top-level folder, so "Extract here" in Downloads or on the Desktop is common: any
rule broader than this exact list would delete the user's own files there.
"""
import os
import shutil

# Marker every flat release had at the top. Removed last, so that if anything else is
# locked, the next start still sees a flat install and retries.
FLAT_MARKER = "base_library.zip"

# Top-level entries of the published v2.1.2 omni_describer.zip, read from its central
# directory. omni_describer.exe, updater.exe and sapi32.exe are left out: the new build
# ships them at the top too.
V212_TOP_LEVEL = frozenset(n.lower() for n in (
    "MSVCP140.dll",
    "SDL2.dll",
    "SDL2_image.dll",
    "SDL2_mixer.dll",
    "SDL2_ttf.dll",
    "VCRUNTIME140.dll",
    "VCRUNTIME140_1.dll",
    "_asyncio.pyd",
    "_bz2.pyd",
    "_cffi_backend.cp311-win_amd64.pyd",
    "_ctypes.pyd",
    "_decimal.pyd",
    "_elementtree.pyd",
    "_hashlib.pyd",
    "_lzma.pyd",
    "_multiprocessing.pyd",
    "_overlapped.pyd",
    "_queue.pyd",
    "_socket.pyd",
    "_ssl.pyd",
    "_tkinter.pyd",
    "_uuid.pyd",
    "_zoneinfo.pyd",
    "accessible_output2",
    "ada92cb5d92a588d1b93__mypyc.cp311-win_amd64.pyd",
    "api-ms-win-core-console-l1-1-0.dll",
    "api-ms-win-core-datetime-l1-1-0.dll",
    "api-ms-win-core-debug-l1-1-0.dll",
    "api-ms-win-core-errorhandling-l1-1-0.dll",
    "api-ms-win-core-fibers-l1-1-0.dll",
    "api-ms-win-core-fibers-l1-1-1.dll",
    "api-ms-win-core-file-l1-1-0.dll",
    "api-ms-win-core-file-l1-2-0.dll",
    "api-ms-win-core-file-l2-1-0.dll",
    "api-ms-win-core-handle-l1-1-0.dll",
    "api-ms-win-core-heap-l1-1-0.dll",
    "api-ms-win-core-interlocked-l1-1-0.dll",
    "api-ms-win-core-kernel32-legacy-l1-1-1.dll",
    "api-ms-win-core-libraryloader-l1-1-0.dll",
    "api-ms-win-core-localization-l1-2-0.dll",
    "api-ms-win-core-memory-l1-1-0.dll",
    "api-ms-win-core-namedpipe-l1-1-0.dll",
    "api-ms-win-core-processenvironment-l1-1-0.dll",
    "api-ms-win-core-processthreads-l1-1-0.dll",
    "api-ms-win-core-processthreads-l1-1-1.dll",
    "api-ms-win-core-profile-l1-1-0.dll",
    "api-ms-win-core-rtlsupport-l1-1-0.dll",
    "api-ms-win-core-string-l1-1-0.dll",
    "api-ms-win-core-synch-l1-1-0.dll",
    "api-ms-win-core-synch-l1-2-0.dll",
    "api-ms-win-core-sysinfo-l1-1-0.dll",
    "api-ms-win-core-sysinfo-l1-2-0.dll",
    "api-ms-win-core-timezone-l1-1-0.dll",
    "api-ms-win-core-util-l1-1-0.dll",
    "api-ms-win-crt-conio-l1-1-0.dll",
    "api-ms-win-crt-convert-l1-1-0.dll",
    "api-ms-win-crt-environment-l1-1-0.dll",
    "api-ms-win-crt-filesystem-l1-1-0.dll",
    "api-ms-win-crt-heap-l1-1-0.dll",
    "api-ms-win-crt-locale-l1-1-0.dll",
    "api-ms-win-crt-math-l1-1-0.dll",
    "api-ms-win-crt-multibyte-l1-1-0.dll",
    "api-ms-win-crt-process-l1-1-0.dll",
    "api-ms-win-crt-runtime-l1-1-0.dll",
    "api-ms-win-crt-stdio-l1-1-0.dll",
    "api-ms-win-crt-string-l1-1-0.dll",
    "api-ms-win-crt-time-l1-1-0.dll",
    "api-ms-win-crt-utility-l1-1-0.dll",
    "base_library.zip",
    "bin",
    "certifi",
    "charset_normalizer",
    "cryptography",
    "cryptography-49.0.0.dist-info",
    "doc",
    "freetype.dll",
    "google",
    "google_api_core-2.32.0.dist-info",
    "google_api_python_client-2.198.0.dist-info",
    "google_genai-2.12.1.dist-info",
    "googleapiclient",
    "grpc",
    "httplib2",
    "libcrypto-3.dll",
    "libffi-8.dll",
    "libjpeg-9.dll",
    "libmodplug-1.dll",
    "libogg-0.dll",
    "libopus-0.dll",
    "libopusfile-0.dll",
    "libpng16-16.dll",
    "libssl-3.dll",
    "libtiff-5.dll",
    "libwebp-7.dll",
    "locale",
    "mfc140u.dll",
    "notifs",
    "portmidi.dll",
    "pydantic-2.13.4.dist-info",
    "pydantic_core",
    "pyexpat.pyd",
    "pygame",
    "python3.dll",
    "python311.dll",
    "pythonwin",
    "pywin32_system32",
    "select.pyd",
    "tcl",
    "tcl8",
    "tcl86t.dll",
    "tk",
    "tk86t.dll",
    "tqdm-4.69.0.dist-info",
    "ucrtbase.dll",
    "unicodedata.pyd",
    "websockets",
    "websockets-16.1.1.dist-info",
    "win32",
    "win32com",
    "winsdk",
    "wx",
    "zlib1.dll",
))


def stale_flat_layout_entries(top_level):
    """Names in the app folder (top_level) that the flat v2.1.2 release shipped, with
    the marker last. Nothing unless top_level has _internal/ and the marker."""
    lower = {n.lower() for n in top_level}
    if "_internal" not in lower or FLAT_MARKER not in lower:
        return []
    names = sorted(n for n in top_level if n.lower() in V212_TOP_LEVEL and n.lower() != FLAT_MARKER)
    return names + [n for n in top_level if n.lower() == FLAT_MARKER]


def remove_stale_flat_layout(app_dir, log):
    """Delete stale_flat_layout_entries() from app_dir. Never raises: a locked or
    undeletable entry is logged and skipped, and the marker is then kept so the next
    run tries again."""
    try:
        if not os.path.isdir(os.path.join(app_dir, "_internal")):
            return
        names = stale_flat_layout_entries(os.listdir(app_dir))
    except OSError as e:
        log.warning(f"Old layout cleanup skipped: {e}")
        return
    failed = False
    for name in names:
        path = os.path.join(app_dir, name)  # listdir names: no separators, stays in app_dir
        if name.lower() == FLAT_MARKER and failed:
            log.warning("Keeping base_library.zip so the next start retries the cleanup")
            break
        try:
            # rmtree refuses a top-level link/junction and never follows nested ones.
            if os.path.isdir(path) and not os.path.islink(path):
                shutil.rmtree(path, onerror=lambda f, p, e: log.warning(f"Could not remove {p}: {e[1]}"))
            else:
                os.remove(path)
        except OSError as e:
            log.warning(f"Could not remove old layout leftover {path}: {e}")
        if os.path.lexists(path):
            failed = True
        else:
            log.info(f"Removed old layout leftover: {path}")
