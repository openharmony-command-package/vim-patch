#!/usr/bin/env python3
"""Deploy and run end-to-end validation of packaged Vim on an OHOS target."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import manage


def selfsign_local(binary_path):
    """Self-sign an ELF64 binary on host using OHOS SDK binary-sign-tool or selfsign.py."""
    sdk = manage.sdk_root()
    jar = sdk.parent / "toolchains/lib/binary-sign-tool.jar"
    if not jar.is_file():
        jar = Path(
            "/Applications/DevEco-Studio.app/Contents/sdk/default/openharmony/toolchains/lib/binary-sign-tool.jar"
        )
    if jar.is_file() and shutil.which("java"):
        subprocess.run(
            [
                "java",
                "-jar",
                str(jar),
                "sign",
                "-inFile",
                str(binary_path),
                "-outFile",
                str(binary_path),
                "-selfSign",
                "1",
            ],
            check=True,
        )
        return "binary-sign-tool.jar"
    selfsign_py = Path(
        os.environ.get("OCP_SELFSIGN_PY", str(manage.ROOT.parent / "ocp/scripts/selfsign.py"))
    )
    if selfsign_py.is_file():
        subprocess.run(["python3", str(selfsign_py), "--force", str(binary_path)], check=True)
        return "selfsign.py"
    raise SystemExit("No OHOS ELF self-signing tool found")


def hdc(target, *args, check=True):
    """Run hdc against target and return CompletedProcess."""
    return subprocess.run(
        ["hdc", "-t", target, *args],
        text=True,
        capture_output=True,
        check=check,
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--target", default="127.0.0.1:5555")
    p.add_argument("--arch", default="arm64")
    p.add_argument("--device-dir", default="/data/local/tmp/ocp-vim-test")
    args = p.parse_args()

    name = f"vim-{manage.VERSION}-openharmony-{args.arch}"
    product_dir = manage.ROOT / ".work/products" / name
    archive = manage.ROOT / "dist" / f"{name}.tar.gz"
    binary = product_dir / "libexec/vim.bin"
    if not archive.is_file() or not binary.is_file():
        raise SystemExit(f"Missing packaged output for {args.arch}")

    device_root = args.device_dir
    remote_tar = f"/data/local/tmp/{name}-test.tar.gz"

    with tempfile.TemporaryDirectory(prefix="vim-devtest-", dir=manage.ROOT / ".work") as tmp:
        tmp_path = Path(tmp)
        staged = tmp_path / name
        shutil.copytree(product_dir, staged)
        signer_used = selfsign_local(staged / "libexec/vim.bin")
        signed_tar = tmp_path / f"{name}.tar.gz"
        subprocess.run(
            ["tar", "-czf", str(signed_tar), "-C", str(tmp_path), name],
            check=True,
        )

        hdc(args.target, "shell", f"rm -rf {device_root} {remote_tar}")
        hdc(args.target, "file", "send", str(signed_tar), remote_tar)

        test_script = f"""
set -eu
rm -rf {device_root}
mkdir -p {device_root}
tar -xzf {remote_tar} -C {device_root}
P="{device_root}/{name}"
export OCP_STATE_DIR="{device_root}/state"
export HOME=/root
unset SHELL

echo "=== 1. version ==="
"$P/bin/vim" --version | head -n 5

echo "=== 2. defaults, shell, mouse, tempname, runtime ==="
"$P/bin/vim" -es -c 'redir => out | silent echo "MOUSE=" . &mouse . " SH=" . &shell . " RT=" . $VIMRUNTIME . " TMP=" . tempname() . " SYN=" . has("syntax") . " TERM=" . has("terminal") | redir END | call writefile(split(out, "\\n"), "{device_root}/info.txt") | qall!'
cat "{device_root}/info.txt"
grep -q "MOUSE= SH=/system/bin/sh" "{device_root}/info.txt"
grep -q "SYN=1 TERM=1" "{device_root}/info.txt"

echo "=== 3. edit, syntax, utf8, shell command, save ==="
printf 'hello\\nworld\\n' > "{device_root}/sample.c"
"$P/bin/vim" --clean -es -c 'source $VIMRUNTIME/defaults.vim' -c 'syntax on' -c '%s/world/鸿蒙OHOS/g' -c 'call append(line("$"), system("echo SHELL_OK")->trim())' -c 'wq' "{device_root}/sample.c"
cat "{device_root}/sample.c"
grep -q "鸿蒙OHOS" "{device_root}/sample.c"
grep -q "SHELL_OK" "{device_root}/sample.c"

echo "=== 4. vimdiff headless test ==="
printf 'line1\\nline2\\n' > "{device_root}/a.txt"
printf 'line1\\nline3\\n' > "{device_root}/b.txt"
"$P/bin/vimdiff" -es -c 'call writefile(["DIFF=" . &diff], "{device_root}/diff.txt") | qall!' "{device_root}/a.txt" "{device_root}/b.txt"
cat "{device_root}/diff.txt"
grep -q "DIFF=1" "{device_root}/diff.txt"
echo "ALL_VIM_TESTS_PASSED"
"""
        try:
            res = hdc(args.target, "shell", test_script, check=False)
            log_text = (
                f"# target: {args.target}\n"
                f"# signer: {signer_used}\n"
                f"# exit_code: {res.returncode}\n"
                f"--- STDOUT ---\n{res.stdout}\n"
                f"--- STDERR ---\n{res.stderr}\n"
            )
            log_path = manage.ROOT / f"docs/test-results/{args.arch}-emulator.log"
            log_path.parent.mkdir(parents=True, exist_ok=True)
            log_path.write_text(log_text)
            if res.returncode != 0 or "ALL_VIM_TESTS_PASSED" not in res.stdout:
                print(log_text)
                raise SystemExit(
                    f"Device tests failed (rc={res.returncode}, sentinel_present={'ALL_VIM_TESTS_PASSED' in res.stdout})"
                )

            sysinfo = hdc(args.target, "shell", "uname -a; param get const.product.model; param get const.ohos.apiversion").stdout.strip()
            report = dict(
                status="passed",
                target=args.target,
                arch=args.arch,
                device_info=sysinfo.splitlines(),
                signer=signer_used,
                upstream=manage.LOCK["upstream"],
                patch_sha256=manage.digest(manage.PATCH),
                binary_sha256=manage.digest(binary),
                archive_sha256=manage.digest(archive),
                log_sha256=manage.digest(log_path),
                tested_at=datetime.now(timezone.utc).isoformat(),
            )
            report_path = manage.ROOT / f"docs/test-results/{args.arch}-emulator.json"
            report_path.write_text(json.dumps(report, indent=2) + "\n")
            print(json.dumps(report, indent=2))
        finally:
            hdc(args.target, "shell", f"rm -rf {device_root} {remote_tar}", check=False)


if __name__ == "__main__":
    main()
