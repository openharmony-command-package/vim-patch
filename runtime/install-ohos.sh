#!/system/bin/sh
set -eu
prefix=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
signer=${BINARY_SIGN_TOOL:-binary-sign-tool}
chmod 755 "$prefix/libexec/vim.bin" "$prefix/bin/vim" "$prefix/bin/vimdiff"
if command -v "$signer" >/dev/null 2>&1; then
    "$signer" sign -inFile "$prefix/libexec/vim.bin" -outFile "$prefix/libexec/vim.bin" -selfSign 1
fi
exec "$prefix/bin/vim" "$@"
