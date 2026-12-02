# OpenHarmony 版 Vim 构建与打包指南

[English](BUILD.md) | 简体中文 | [使用说明](../README.zh-CN.md)

## 环境准备

- **OpenHarmony Native SDK（`26.0.0.105` / API 26）**：按 [manifest.json](../manifest.json) 中 `sdk.metadata_sha256`（`3dbc4a06ffd3b1be6b45c3c346a7900ca42f8a81a5b0454dc7f5cc1e5a9509a8`）校验，可通过 `OHOS_NDK_HOME` 覆盖路径。
- **宿主机 LLVM 与 POSIX 工具**：Homebrew LLVM（默认 `/opt/homebrew/opt/llvm`）、Python 3.11+、Git、`make` 与 `/usr/bin/diff`。
- **网络访问**：首次 `prepare` 与 `build` 需克隆 `vim` 仓库并下载 `ncurses-6.5.tar.gz`。

## 构建与打包步骤

```sh
python3 scripts/manage.py prepare
python3 scripts/manage.py build --arch all
python3 scripts/manage.py package --arch all
```

若仅需刷新供同级 `ocp-repo` 配方读取的 ABI 暂存目录（`.work/ocp-stage/{arm64-v8a,armeabi-v7a,x86_64}`）：

```sh
python3 scripts/manage.py stage-ocp --arch all
```

`package` 会自动校验零符号链接、刷新 `.work/ocp-stage/<abi>`，并输出 `dist/vim-9.2.1448-openharmony-<arch>.tar.gz` 与 `.sha256`。

## 交叉编译关键实现说明

- **宿主机 `PATH` 隔离**：`clean_host_path()` 将 `/opt/homebrew/bin:/usr/bin:/bin` 置于 DevEco 工具链之前，避免 `toolchains/diff` 影响 Autotools 配置检测。
- **禁用宿主机 `pkg-config`**：构建时显式设置 `PKG_CONFIG=false`、`PKG_CONFIG_PATH=""`、`PKG_CONFIG_LIBDIR=""`，防止配置脚本误引入宿主机 Homebrew 库（如 `pixman-1`）导致跨架构链接失败。
- **静态 `ncursesw 6.5` 与功能配置**：静态链接 `libncursesw.a` / `libtinfow.a`，启用 `--with-features=huge`、`--enable-multibyte`、`--enable-terminal`，关闭 GUI/X11 与外部脚本语言解释器，并内置 `share/terminfo` 与 `share/vim/vim92`。
- **Autotools `--host` 映射**：`--host=` 使用 `aarch64-unknown-linux-musl`、`armv7a-unknown-linux-musleabi` 和 `x86_64-unknown-linux-musl`，编译器使用指向 `*-linux-ohos` 的 `scripts/cc-<arch>`。

## 校验与测试命令

```sh
python3 scripts/manage.py check
python3 scripts/check-patch.py
python3 scripts/test-device.py --target 127.0.0.1:5555 --arch arm64
python3 scripts/verify-release.py --require-tests
```
