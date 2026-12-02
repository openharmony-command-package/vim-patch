# 验证报告

[English](VALIDATION.md) | 简体中文

## 固定基线信息

- **Vim**：`9.2.1448`（标签 `v9.2.1448`，提交 `f8e303cad58a7d3ff81e578456a4754852546315`）
- **ncurses**：`6.5`（`136d91bc269a9a5785e5f9e980bc76ab57428f604ce3e5a5a90cebc767971cc6`）
- **补丁文件**：[patches/vim-ohos-9.2.1448.patch](../patches/vim-ohos-9.2.1448.patch)（`sha256: e2a28ee2e98e3eb4847f36aeaad40966247bdfd33a8ff268efda6ee50bd90528`）
- **OpenHarmony Native SDK**：`26.0.0.105` / API 26（`metadata_sha256: 3dbc4a06ffd3b1be6b45c3c346a7900ca42f8a81a5b0454dc7f5cc1e5a9509a8`）

## 验证矩阵

| 目标架构 | 干净补丁重放 | 静态 ELF 与归档校验 | 独立包模拟器实测（`127.0.0.1:5555`，API 26） | OCP Cellar 端到端测试（`core/vim`） |
| --- | --- | --- | --- | --- |
| `arm64`（`arm64-v8a`） | [通过](test-results/patch-application.json) | [通过](test-results/verification.json) | [通过](test-results/arm64-emulator.json)（[日志](test-results/arm64-emulator.log)） | 通过 |
| `armv7a`（`armeabi-v7a`） | [通过](test-results/patch-application.json) | [通过](test-results/verification.json) | 未上机执行（仅验证 ELF 与归档） | Bottle 已构建校验（未上机执行） |
| `x86_64`（`x86_64`） | [通过](test-results/patch-application.json) | [通过](test-results/verification.json) | 未上机执行（仅验证 ELF 与归档） | Bottle 已构建校验（未上机执行） |

## 产物校验值

详见 [verification.json](test-results/verification.json)：

| 架构 | `libexec/vim.bin` SHA-256 | 发布归档 SHA-256 |
| --- | --- | --- |
| `arm64` | `8796b4d9b322e582a7ea94253892226189f1ea68262c5783de237e7dbe981a7c` | `7095bdd3708e8560a8f7b217a3103b9f3c8c5325b99a90ff80aa65a6e75e3246` |
| `armv7a` | `a433fd99626a28e4b2e5cf90fa16641fa0d64a5b53ce41cdcd52c0cf68a92fc2` | `eca00e9ec126abffdbc143d134cc04bb10137e6785cf5f39090bb128c85a618f` |
| `x86_64` | `50aacc481badfd66d7b8e9a27e2a66f77d354ad22f0365794a5de2a85002c0b1` | `1f8bdcc6d2dc4872b931b57e24e4a119ad8898b36f9a034d73c1be935d142f07` |

## 运行覆盖与真机边界说明

- **DevEco ARM64 API 26 模拟器（`127.0.0.1:5555`）**：
  - **独立包验证（`arm64-emulator.log`）**：在不可写 `HOME=/root` 与未设置 `SHELL` 的环境下验证了 `VIM 9.2`（`1-1448`，`Huge version without GUI`）、`mouse=""`、`shell="/system/bin/sh"`、`tempname()` 落在 `/data/local/tmp`、语法高亮（`SYN=1`）、终端识别（`TERM=1`）、UTF-8 中文编辑保存（`鸿蒙OHOS`）、`system("echo SHELL_OK")` 以及 `vimdiff`（`DIFF=1`）。
  - **OCP Cellar 端到端验证（`core/vim`）**：验证了 `ocp install core/vim`、`ocp-sign --check`、仅通过 `eval "$(ocp shellenv)"` 运行 `vim` 与 `vimdiff`（完整加载 `share/vim/vim92`）、UTF-8 写入（`鸿蒙OCP`）及干净 `ocp uninstall core/vim`。
- **商用 2in1 真机（`3QC0124B25000500`、`HAD-W32`、HarmonyOS `7.0.0.130` / API 26）**：
  - 真机 `hdc shell` 运行于 `u:r:sh:s0` 域，阻止直接执行 `/data/local/tmp` 下的自签名 ELF64（`Permission denied`，`rc=126`）。本次未在 `HAD-W32` 真机直接运行该产物，真机运行需置于已授权的 OCP 或终端宿主应用域内。
