# Validation Report

English | [简体中文](VALIDATION.zh-CN.md)

## Pinned baseline

- **Vim**: `9.2.1448` (tag `v9.2.1448`, commit `f8e303cad58a7d3ff81e578456a4754852546315`)
- **ncurses**: `6.5` (`136d91bc269a9a5785e5f9e980bc76ab57428f604ce3e5a5a90cebc767971cc6`)
- **Patch**: [patches/vim-ohos-9.2.1448.patch](../patches/vim-ohos-9.2.1448.patch) (`sha256: e2a28ee2e98e3eb4847f36aeaad40966247bdfd33a8ff268efda6ee50bd90528`)
- **OpenHarmony Native SDK**: `26.0.0.105` / API 26 (`metadata_sha256: 3dbc4a06ffd3b1be6b45c3c346a7900ca42f8a81a5b0454dc7f5cc1e5a9509a8`)

## Verification matrix

| Architecture | Patch replay & source check | Static `llvm-readelf` & archive verification | Standalone emulator test (`127.0.0.1:5555`, API 26) | OCP Cellar e2e test (`core/vim`, `127.0.0.1:5555`) |
| --- | --- | --- | --- | --- |
| `arm64` (`arm64-v8a`) | [Passed](test-results/patch-application.json) | [Passed](test-results/verification.json) | [Passed](test-results/arm64-emulator.json) ([log](test-results/arm64-emulator.log)) | Passed |
| `armv7a` (`armeabi-v7a`) | [Passed](test-results/patch-application.json) | [Passed](test-results/verification.json) | Not run on device (binary/archive verified) | Bottle built & verified (not executed on device) |
| `x86_64` (`x86_64`) | [Passed](test-results/patch-application.json) | [Passed](test-results/verification.json) | Not run on device (binary/archive verified) | Bottle built & verified (not executed on device) |

## Verified artifact checksums

Recorded in [verification.json](test-results/verification.json):

| Arch | `libexec/vim.bin` SHA-256 | Release Archive SHA-256 |
| --- | --- | --- |
| `arm64` | `8796b4d9b322e582a7ea94253892226189f1ea68262c5783de237e7dbe981a7c` | `7095bdd3708e8560a8f7b217a3103b9f3c8c5325b99a90ff80aa65a6e75e3246` |
| `armv7a` | `a433fd99626a28e4b2e5cf90fa16641fa0d64a5b53ce41cdcd52c0cf68a92fc2` | `eca00e9ec126abffdbc143d134cc04bb10137e6785cf5f39090bb128c85a618f` |
| `x86_64` | `50aacc481badfd66d7b8e9a27e2a66f77d354ad22f0365794a5de2a85002c0b1` | `1f8bdcc6d2dc4872b931b57e24e4a119ad8898b36f9a034d73c1be935d142f07` |

## Runtime scope and device boundaries

- **DevEco ARM64 API 26 Emulator (`127.0.0.1:5555`)**:
  - **Standalone archive (`arm64-emulator.log`)**: Verified `VIM 9.2` (`1-1448`, `Huge version without GUI`), `mouse=""`, `shell="/system/bin/sh"`, `tempname()` resolving under `/data/local/tmp`, syntax highlighting (`SYN=1`), terminal capability lookup (`TERM=1`), UTF-8 editing and saving (`鸿蒙OHOS`), `system("echo SHELL_OK")`, and `vimdiff` (`DIFF=1`) under unwritable `HOME=/root` and unset `SHELL`.
  - **OCP Cellar e2e (`core/vim`)**: Verified `ocp install core/vim`, automatic `ocp-sign` `.codesign` injection (`ocp-sign --check`), zero-config execution of `vim` and `vimdiff` via `eval "$(ocp shellenv)"` under minimal env, UTF-8 editing (`鸿蒙OCP`), and clean `ocp uninstall core/vim`.
- **Commercial 2in1 real device (`3QC0124B25000500`, `HAD-W32`, HarmonyOS `7.0.0.130` / API 26)**:
  - `hdc shell` runs in `u:r:sh:s0` and blocks executing self-signed ELF64 binaries in `/data/local/tmp` (`Permission denied`, `rc=126`). No `vim` binaries were executed on `HAD-W32`; commercial-device execution requires an authorized OCP or terminal host application domain.
