# Vim OpenHarmony 适配仓库

[English](README.md) | 简体中文

用于将 **Vim 9.2.1448**（`+huge` 特性集、静态链接 `ncursesw`）开箱即用移植到 OpenHarmony（`arm64`、`armv7a`、`x86_64`）的补丁、跨平台构建脚本、包装入口与验证证据仓库。上游 Vim 提交、`ncurses 6.5` 校验值与 OpenHarmony SDK 基线均固定在 [manifest.json](manifest.json)。

## 适配内容概览

- **默认 Shell 路径（`src/optiondefs.h`）**：在 `__OHOS__` 宏下将 `'shell'` 默认设为 `/system/bin/sh`，修复系统无标准 `/bin/sh` 时 `:!` 和 `system()` 的执行问题。
- **OHOS 临时目录回退（`src/os_unix.h`）**：在 `TEMPDIRNAMES` 中紧随 `$TMPDIR` 加入 `/data/local/tmp`，确保无 `/tmp` 目录下 `tempname()` 与外部命令临时文件可用。
- **空 `passwd` 家目录防护（`src/misc1.c`）**：展开 `~user` 时拦截空字符串 `pw_dir`。
- **兼容终端复制粘贴的默认鼠标设置（`runtime/defaults.vim`）**：默认设为 `set mouse=`，避免在鸿蒙终端中拦截鼠标文本选择（用户可在自定义 `.vimrc` 中覆盖）。
- **完整运行时与零配置入口**：启用 `--with-features=huge`、`--enable-multibyte`、`--enable-terminal`，内置 `terminfo` 与全部运行时文件；`bin/vim`、`bin/vimdiff` 通过 `/system/bin/sh` 与 `readlink -f` 自动注入 `VIM`、`VIMRUNTIME`、`TERMINFO`、`TERM`、`TMPDIR` 与可写 `HOME`。

| 目标架构 | 编译器三元组 | OCP ABI | OpenHarmony 动态链接器 |
| --- | --- | --- | --- |
| `arm64` | `aarch64-linux-ohos` | `arm64-v8a` | `/lib/ld-musl-aarch64.so.1` |
| `armv7a` | `arm-linux-ohos` | `armeabi-v7a` | `/lib/ld-musl-arm.so.1` |
| `x86_64` | `x86_64-linux-ohos` | `x86_64` | `/lib/ld-musl-x86_64.so.1` |

补丁 [patches/vim-ohos-9.2.1448.patch](patches/vim-ohos-9.2.1448.patch) 干净应用于上游标签 `v9.2.1448`（`f8e303cad58a7d3ff81e578456a4754852546315`）。本地构建缓存 `.work/` 与输出包 `dist/` 由 `.gitignore` 忽略。

## 在 OpenHarmony 上快速使用

### 通过 OCP 安装

```sh
eval "$(/data/service/hnp/bin/ocp shellenv)"
ocp install core/vim
vim
vimdiff a.txt b.txt
```

### 独立解压运行

解压 `vim-9.2.1448-openharmony-<arch>.tar.gz` 后通过 `install-ohos.sh` 启动（当 `PATH` 中有 `BINARY_SIGN_TOOL` 或 `binary-sign-tool` 时会自动对 `libexec/vim.bin` 自签名）：

```sh
sh vim-9.2.1448-openharmony-arm64/install-ohos.sh --version
```

## 构建、验证与说明文档

- **构建与打包指南**：[docs/BUILD.zh-CN.md](docs/BUILD.zh-CN.md)
- **验证报告**：[docs/VALIDATION.zh-CN.md](docs/VALIDATION.zh-CN.md) 及 [docs/test-results/verification.json](docs/test-results/verification.json)
- **维护与贡献**：[CONTRIBUTING.zh-CN.md](CONTRIBUTING.zh-CN.md)
- **第三方许可说明**：[THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md)
