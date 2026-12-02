# Third-Party Notices

This repository contains patches, build and packaging scripts, runtime wrappers, documentation, and validation evidence for running **Vim 9.2.1448** on OpenHarmony.

## Repository additions

- **Original adaptation scripts, wrappers, and documentation**: Maintained under the MIT License ([LICENSE-MIT](LICENSE-MIT)). OpenHarmony source modifications to Vim are maintained cleanly in [patches/vim-ohos-9.2.1448.patch](patches/vim-ohos-9.2.1448.patch).

## Bundled upstream components

- **Vim (`9.2.1448`)**: Upstream repository <https://github.com/vim/vim.git>, pinned at tag `v9.2.1448` (commit `f8e303cad58a7d3ff81e578456a4754852546315`) in [manifest.json](manifest.json). Licensed under the Vim License (charityware license). In compliance with Vim License section II(2)(b) for modified binary distributions, redistributed packages include the unmodified `LICENSE-VIM` text and point to this repository and [patches/vim-ohos-9.2.1448.patch](patches/vim-ohos-9.2.1448.patch) where all source changes are published.
- **GNU ncurses (`6.5`)**: Pinned tarball `https://ftp.gnu.org/gnu/ncurses/ncurses-6.5.tar.gz` (`sha256: 136d91bc269a9a5785e5f9e980bc76ab57428f604ce3e5a5a90cebc767971cc6`). Statically linked as `libncursesw.a` / `libtinfow.a` and used to compile the bundled `share/terminfo` subset under the MIT/X11-style ncurses license.

## External build and validation tools (not redistributed)

- **OpenHarmony Native SDK (`26.0.0.105` / API 26)**: External cross-compilation SDK referenced via `OHOS_NDK_HOME` and pinned by `sdk.metadata_sha256` in [manifest.json](manifest.json). Not redistributed.
- **`binary-sign-tool` / `ocp-sign`**: OpenHarmony ELF64 self-signing tools used on-device (during standalone install or OCP Cellar install) and during emulator testing; not bundled inside `vim` archives.

Local validation results do not imply endorsement by any upstream or third-party project listed above.
