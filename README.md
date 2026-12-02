# Vim OHOS Patch

English | [简体中文](README.zh-CN.md)

Reusable patches, build scripts, self-contained wrappers, and validation evidence for running **Vim 9.2.1448** (`+huge`, static `ncursesw`) out of the box on OpenHarmony (`arm64`, `armv7a`, and `x86_64`). Upstream Vim commit, `ncurses 6.5` dependency checksum, and OpenHarmony SDK pins are recorded in [manifest.json](manifest.json).

## What this repository adds

- **Default OpenHarmony shell (`src/optiondefs.h`)**: Sets default `'shell'` to `/system/bin/sh` when built with `__OHOS__`, fixing `:!cmd` and `system()` calls in HarmonyOS environments without standard `/bin/sh`.
- **OHOS temp directories (`src/os_unix.h`)**: Prepends `/data/local/tmp` right after `$TMPDIR` in `TEMPDIRNAMES` so `tempname()` and `:!`/`system()` temp files work when `/tmp` is missing.
- **Empty `passwd` home guard (`src/misc1.c`)**: Guards against empty `pw_dir` strings in `getpwnam()` expansion.
- **Terminal copy/paste friendly defaults (`runtime/defaults.vim`)**: Defaults `set mouse=` so OpenHarmony terminal text selection works smoothly unless explicitly enabled by user config.
- **Huge feature set with static `ncursesw 6.5` & relocatable runtime**: Compiled with `--with-features=huge`, `--enable-multibyte`, `--enable-terminal`, and bundled `terminfo`, wrapped by `/system/bin/sh` entry scripts (`bin/vim`, `bin/vimdiff`) using `readlink -f` that automatically set `VIM`, `VIMRUNTIME`, `TERMINFO`, `TERM`, `TMPDIR`, and a writable `HOME` fallback.

| Target | Toolchain triple | OCP ABI | OHOS dynamic linker |
| --- | --- | --- | --- |
| `arm64` | `aarch64-linux-ohos` | `arm64-v8a` | `/lib/ld-musl-aarch64.so.1` |
| `armv7a` | `arm-linux-ohos` | `armeabi-v7a` | `/lib/ld-musl-arm.so.1` |
| `x86_64` | `x86_64-linux-ohos` | `x86_64` | `/lib/ld-musl-x86_64.so.1` |

The patch ([patches/vim-ohos-9.2.1448.patch](patches/vim-ohos-9.2.1448.patch)) applies cleanly to Vim tag `v9.2.1448` (`f8e303cad58a7d3ff81e578456a4754852546315`). Generated `.work/` and `dist/` outputs are excluded from Git.

## Quick start on OpenHarmony

### With OCP

```sh
eval "$(/data/service/hnp/bin/ocp shellenv)"
ocp install core/vim
vim
vimdiff a.txt b.txt
```

### Standalone archive

Extract `vim-9.2.1448-openharmony-<arch>.tar.gz` and launch via `install-ohos.sh` (which self-signs `libexec/vim.bin` when `BINARY_SIGN_TOOL` / `binary-sign-tool` is in `PATH`):

```sh
sh vim-9.2.1448-openharmony-arm64/install-ohos.sh --version
```

## Build, documentation, and provenance

- **Build & packaging guide**: [docs/BUILD.md](docs/BUILD.md)
- **Validation report**: [docs/VALIDATION.md](docs/VALIDATION.md) and [docs/test-results/verification.json](docs/test-results/verification.json)
- **Contributing**: [CONTRIBUTING.md](CONTRIBUTING.md)
- **Third-party notices**: [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md)
