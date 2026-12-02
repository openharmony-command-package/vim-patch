# Build and Package Vim for OpenHarmony

English | [简体中文](BUILD.zh-CN.md) | [Usage](../README.md)

## Prerequisites

- **OpenHarmony Native SDK (`26.0.0.105` / API 26)**: Verified against `sdk.metadata_sha256` (`3dbc4a06ffd3b1be6b45c3c346a7900ca42f8a81a5b0454dc7f5cc1e5a9509a8`) in [manifest.json](../manifest.json). Set `OHOS_NDK_HOME` if DevEco Studio is installed elsewhere.
- **Host LLVM & POSIX tools**: LLVM (`llvm-ar`, `llvm-ranlib`, `llvm-readelf`, defaulting to `/opt/homebrew/opt/llvm`), Python 3.11+, Git, `make`, and `/usr/bin/diff`.
- **Network access**: Needed on the first run to clone `vim` and fetch `ncurses-6.5.tar.gz`.

## Build and packaging steps

```sh
python3 scripts/manage.py prepare
python3 scripts/manage.py build --arch all
python3 scripts/manage.py package --arch all
```

To refresh only the ABI-keyed directories consumed by sibling `ocp-repo` (`../vim-patch/.work/ocp-stage/{arm64-v8a,armeabi-v7a,x86_64}`):

```sh
python3 scripts/manage.py stage-ocp --arch all
```

`package` also populates `.work/ocp-stage/<abi>` automatically after dereferencing all symlinks and generating `dist/vim-9.2.1448-openharmony-<arch>.tar.gz`.

## Cross-compilation design notes

- **Standard host `PATH` before DevEco toolchains**: `clean_host_path()` places `/opt/homebrew/bin:/usr/bin:/bin` ahead of DevEco Studio's `toolchains/diff` so Autotools config headers generate reliably.
- **Isolating host `pkg-config`**: Passes `PKG_CONFIG=false`, `PKG_CONFIG_PATH=""`, and `PKG_CONFIG_LIBDIR=""` so Vim's configure never pulls host Homebrew headers or libraries (such as `pixman-1`) during cross-compilation.
- **Static `ncursesw 6.5` & feature configuration**: Links statically against `libncursesw.a` and `libtinfow.a` (`--with-tlib=ncursesw`, `--with-features=huge`, `--enable-multibyte`, `--enable-terminal`, GUI/X11/scripting interps disabled) and bundles compiled `share/terminfo` entries and `share/vim/vim92`.
- **Autotools host triples**: Maps `--host=` to `aarch64-unknown-linux-musl`, `armv7a-unknown-linux-musleabi`, and `x86_64-unknown-linux-musl` with `CC=scripts/cc-<arch>` targeting `*-linux-ohos`.

## Verification commands

```sh
python3 scripts/manage.py check
python3 scripts/check-patch.py
python3 scripts/test-device.py --target 127.0.0.1:5555 --arch arm64
python3 scripts/verify-release.py --require-tests
```
