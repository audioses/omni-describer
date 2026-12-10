# audio_describer/utils/layout_cleanup.py
"""Remove what the old flat PyInstaller 5 release (v2.1.2) left next to the exe once
the app runs from a PyInstaller 6 build (libraries and data in _internal/).

The updater only extracts over the old files, so the old DLLs, .pyd and bin/vlc stay
at the top, where Windows looks first. Stdlib only: updater.exe imports this too.

Only names the v2.1.2 zip actually shipped are removed, and only when the folder
really held that flat Omni release (base_library.zip and notifs/ next to the exe).
The release zip has no top-level folder, so "Extract here" in Downloads or on the
Desktop is common: any rule broader than this exact list would delete the user's own
files there. For the same reason, in doc/, locale/, notifs/ and bin/ only the files
v2.1.2 shipped are removed, and the folder itself only if that leaves it empty: the
zip may have merged into a folder of the user's own.
"""
import os
import shutil

# Marker every flat PyInstaller 5 release had at the top. Removed last, so that if
# anything else is locked, the next start still sees a flat install and retries.
FLAT_MARKER = "base_library.zip"
# Only flat Omni shipped this at the top (it is in _internal/ now). Together with
# FLAT_MARKER it tells Omni's flat layout from another PyInstaller 5 app's in the same
# folder. Cleaned just before FLAT_MARKER, so it is still there for a retry.
OMNI_MARKER = "notifs"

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

# Folders the zip may have merged into a user's folder of the same name: only the files
# below are removed from them. Generated with
# git ls-tree -r --name-only v2.1.2 audio_describer/doc audio_describer/locale audio_describer/notifs
# plus the three exes CI fetched into bin/. bin/vlc is entirely VLC's runtime.
MERGED_DIRS = ("doc", "locale", "notifs", "bin")
V212_DIR_FILES = (
    "doc/en/changes.txt",
    "doc/en/contributors.txt",
    "doc/en/help.html",
    "doc/en/license.txt",
    "doc/es/help.html",
    "doc/es/license.txt",
    "doc/fr/changes.txt",
    "doc/fr/contributors.txt",
    "doc/fr/help.html",
    "doc/fr/license.txt",
    "doc/it/help.htm",
    "doc/it/license.txt",
    "doc/pt/help.html",
    "doc/ru/help.html",
    "doc/ru/license.txt",
    "doc/tr/changes.txt",
    "doc/tr/contributors.txt",
    "doc/tr/help.html",
    "doc/tr/license.txt",
    "doc/uk/help.html",
    "doc/uk/license.txt",
    "doc/vi/help.html",
    "doc/vi/license.txt",
    "locale/ar/LC_MESSAGES/omni_describer.mo",
    "locale/ar/LC_MESSAGES/omni_describer.po",
    "locale/es/LC_MESSAGES/omni_describer.mo",
    "locale/es/LC_MESSAGES/omni_describer.po",
    "locale/es/LC_MESSAGES/wxstd.mo",
    "locale/fr/LC_MESSAGES/omni_describer.mo",
    "locale/fr/LC_MESSAGES/omni_describer.po",
    "locale/fr/LC_MESSAGES/proj.itp",
    "locale/it/LC_MESSAGES/omni_describer.mo",
    "locale/it/LC_MESSAGES/omni_describer.po",
    "locale/pt/LC_MESSAGES/omni_describer.mo",
    "locale/pt/LC_MESSAGES/omni_describer.po",
    "locale/ru/LC_MESSAGES/omni_describer.mo",
    "locale/ru/LC_MESSAGES/omni_describer.po",
    "locale/ru/LC_MESSAGES/wxstd.mo",
    "locale/tr/LC_MESSAGES/omni_describer.mo",
    "locale/tr/LC_MESSAGES/omni_describer.po",
    "locale/tr/LC_MESSAGES/wxstd.mo",
    "locale/uk/LC_MESSAGES/omni_describer.mo",
    "locale/uk/LC_MESSAGES/omni_describer.po",
    "locale/uk/LC_MESSAGES/wxstd.mo",
    "locale/vi/LC_MESSAGES/omni_describer.mo",
    "locale/vi/LC_MESSAGES/omni_describer.po",
    "notifs/aistart.mp3",
    "notifs/aistop.mp3",
    "notifs/error.mp3",
    "notifs/finish.mp3",
    "notifs/going.mp3",
    "notifs/processing.mp3",
    "notifs/shutdown.mp3",
    "notifs/start.mp3",
    "notifs/update.mp3",
    "bin/yt-dlp.exe",
    "bin/ffmpeg.exe",
    "bin/ffprobe.exe",
)


def stale_flat_layout_entries(top_level):
    """Names in the app folder (top_level) that the flat v2.1.2 release shipped, with
    OMNI_MARKER then FLAT_MARKER last. Nothing unless top_level has _internal/ and both
    markers."""
    lower = {n.lower() for n in top_level}
    if not {"_internal", FLAT_MARKER, OMNI_MARKER} <= lower:
        return []
    last = (OMNI_MARKER, FLAT_MARKER)
    names = sorted(n for n in top_level if n.lower() in V212_TOP_LEVEL and n.lower() not in last)
    return names + [n for m in last for n in top_level if n.lower() == m]


def _is_link(path):
    """A symlink or a junction (os.path.islink is false for a junction before 3.12)."""
    try:
        st = os.lstat(path)
    except OSError:
        return False
    return os.path.islink(path) or bool(getattr(st, "st_file_attributes", 0) & 0x400)  # REPARSE_POINT


def _clean_merged_dir(app_dir, name, log):
    """Delete only what v2.1.2 shipped inside app_dir/name, then the folders that
    leaves empty. Returns False if something v2.1.2 shipped is still there."""
    top = os.path.join(app_dir, name)
    prefix = name.lower() + "/"
    shipped = [os.path.join(top, *rel.split("/")[1:]) for rel in V212_DIR_FILES if rel.startswith(prefix)]
    for path in shipped:
        if os.path.isfile(path) and not _is_link(path):
            try:
                os.remove(path)
            except OSError as e:
                log.warning(f"Could not remove old layout leftover {path}: {e}")
    if name.lower() == "bin":
        vlc = os.path.join(top, "vlc")
        shipped.append(vlc)
        if os.path.isdir(vlc) and not _is_link(vlc):
            shutil.rmtree(vlc, onerror=lambda f, p, e: log.warning(f"Could not remove {p}: {e[1]}"))
    # Remove the folders left empty, deepest first. rmdir refuses a non-empty folder,
    # and links/junctions are neither entered nor removed.
    folders = []
    for root, dirs, _files in os.walk(top):
        dirs[:] = [d for d in dirs if not _is_link(os.path.join(root, d))]
        folders.append(root)
    for folder in reversed(folders):
        try:
            os.rmdir(folder)
        except OSError:
            pass
    return not any(os.path.lexists(p) for p in shipped)


def remove_stale_flat_layout(app_dir, log):
    """Delete stale_flat_layout_entries() from app_dir. Never raises: a locked or
    undeletable entry is logged and skipped, and the markers are then kept so the next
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
        if name.lower() in (OMNI_MARKER, FLAT_MARKER) and failed:
            log.warning("Keeping the old layout markers so the next start retries the cleanup")
            break
        if _is_link(path):
            # The zip never had links, so this is the user's; leave it, and don't count it
            # as a failure (that would rerun the cleanup on every start).
            log.info(f"Skipping link/junction in the old layout cleanup: {path}")
            continue
        try:
            if name.lower() in MERGED_DIRS and os.path.isdir(path):
                if not _clean_merged_dir(app_dir, name, log):
                    failed = True
                elif os.path.lexists(path):
                    log.info(f"Removed old layout files from {path}, kept the user's own files")
                else:
                    log.info(f"Removed old layout leftover: {path}")
                continue
            if os.path.isdir(path):
                shutil.rmtree(path, onerror=lambda f, p, e: log.warning(f"Could not remove {p}: {e[1]}"))
            else:
                os.remove(path)
        except OSError as e:
            log.warning(f"Could not remove old layout leftover {path}: {e}")
        if os.path.lexists(path):
            failed = True
        else:
            log.info(f"Removed old layout leftover: {path}")
