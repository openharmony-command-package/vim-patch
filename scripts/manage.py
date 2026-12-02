#!/usr/bin/env python3
"""Manage upstream preparation, cross-compilation, and packaging for vim-patch."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import urllib.request

ROOT = Path(__file__).resolve().parent.parent
LOCK = json.loads((ROOT / "manifest.json").read_text())
VERSION = LOCK["upstream"]["version"]
SOURCE = ROOT / ".work/upstream/vim"
PATCH = ROOT / f"patches/vim-ohos-{VERSION}.patch"
TARGETS = {x["name"]: x["triple"] for x in LOCK["targets"]}
ABIS = {x["name"]: x["abi"] for x in LOCK["targets"]}
AUTOTOOLS_HOSTS = {
    "arm64": "aarch64-unknown-linux-musl",
    "armv7a": "armv7a-unknown-linux-musleabi",
    "x86_64": "x86_64-unknown-linux-musl",
}
UNAME_M = {
    "arm64": "aarch64",
    "armv7a": "armv7l",
    "x86_64": "x86_64",
}

TERMINFO_NAMES = (
    "ansi",
    "dumb",
    "linux",
    "rxvt",
    "rxvt-unicode",
    "rxvt-unicode-256color",
    "screen",
    "screen-256color",
    "tmux",
    "tmux-256color",
    "vt100",
    "vt102",
    "vt220",
    "xterm",
    "xterm-color",
    "xterm-256color",
    "alacritty",
    "xterm-kitty",
)


def digest(path):
    """Compute SHA-256 hex digest of a file."""
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def clean_host_path(extra_front=()):
    """Ensure standard POSIX tools (/usr/bin/diff, etc.) precede DevEco toolchains."""
    parts = [str(p) for p in extra_front] + ["/opt/homebrew/bin", "/usr/bin", "/bin", "/usr/sbin", "/sbin"]
    for entry in os.environ.get("PATH", "").split(os.pathsep):
        if entry and entry not in parts:
            parts.append(entry)
    return os.pathsep.join(parts)


def ensure_clean_checkout(repo, url, commit, tag=None):
    """Clone or verify a pinned git checkout."""
    if not (repo / ".git").exists():
        repo.parent.mkdir(parents=True, exist_ok=True)
        cmd = ["git", "clone", "--depth", "1"]
        if tag:
            cmd += ["--branch", tag]
        cmd += [url, str(repo)]
        subprocess.run(cmd, check=True)
    head = subprocess.check_output(
        ["git", "-C", repo, "rev-parse", "HEAD"], text=True
    ).strip()
    if head != commit:
        subprocess.run(["git", "-C", repo, "fetch", "--depth", "1", "origin", commit], check=True)
        subprocess.run(["git", "-C", repo, "checkout", "--force", commit], check=True)


def source_check():
    """Assert upstream checkout and applied patch match manifest.json."""
    commit = subprocess.check_output(
        ["git", "-C", SOURCE, "rev-parse", "HEAD"], text=True
    ).strip()
    if commit != LOCK["upstream"]["commit"]:
        raise SystemExit(f"upstream vim commit mismatch: {commit}")
    diff = subprocess.check_output(["git", "-C", SOURCE, "diff", "--binary"])
    if diff != PATCH.read_bytes():
        raise SystemExit("vim source differs from the pinned patch")
    if subprocess.check_output(["git", "-C", SOURCE, "diff", "--cached", "--binary"]):
        raise SystemExit("vim source has staged changes")
    if subprocess.check_output(
        ["git", "-C", SOURCE, "ls-files", "--others", "--exclude-standard"]
    ):
        raise SystemExit("vim source has untracked files")


def sdk_root():
    """Locate and verify the pinned OpenHarmony NDK root."""
    sdk = Path(
        os.environ.get(
            "OHOS_NDK_HOME",
            "/Applications/DevEco-Studio.app/Contents/sdk/default/openharmony/native",
        )
    )
    if (sdk / "native").is_dir():
        sdk /= "native"
    if digest(sdk / "oh-uni-package.json") != LOCK["sdk"]["metadata_sha256"]:
        raise SystemExit("SDK metadata checksum mismatch")
    return sdk


def download_deps():
    """Ensure third-party dependency tarballs exist and match SHA-256."""
    downloads = ROOT / ".work/downloads"
    downloads.mkdir(parents=True, exist_ok=True)
    dep = LOCK["dependencies"]["ncurses"]
    tarball = downloads / f"ncurses-{dep['version']}.tar.gz"
    if not tarball.exists():
        urllib.request.urlretrieve(dep["url"], tarball)
    if digest(tarball) != dep["sha256"]:
        raise SystemExit(f"ncurses checksum mismatch: {digest(tarball)}")
    return tarball


def prepare():
    """Prepare upstream checkout, download deps, apply patch, and verify state."""
    ensure_clean_checkout(
        SOURCE,
        LOCK["upstream"]["repository"],
        LOCK["upstream"]["commit"],
        LOCK["upstream"].get("tag"),
    )
    download_deps()
    if PATCH.exists() and not subprocess.check_output(["git", "-C", SOURCE, "diff", "--binary"]):
        subprocess.run(["git", "-C", SOURCE, "apply", "--check", PATCH], check=True)
        subprocess.run(["git", "-C", SOURCE, "apply", PATCH], check=True)
    source_check()
    print("prepare: ok")


def ensure_host_tic(tarball, log_file):
    """Build native tic/infocmp from ncurses-6.5 for consistent terminfo compilation."""
    host_prefix = ROOT / ".work/host-tools"
    tic_bin = host_prefix / "bin/tic"
    infocmp_bin = host_prefix / "bin/infocmp"
    if tic_bin.is_file() and infocmp_bin.is_file():
        return tic_bin
    src = ROOT / ".work/build/host-ncurses-src"
    bld = ROOT / ".work/build/host-ncurses-bld"
    shutil.rmtree(src, ignore_errors=True)
    shutil.rmtree(bld, ignore_errors=True)
    src.mkdir(parents=True, exist_ok=True)
    bld.mkdir(parents=True, exist_ok=True)
    with tarfile.open(tarball, "r:gz") as tf:
        tf.extractall(src, filter="tar")
    inner = src / f"ncurses-{LOCK['dependencies']['ncurses']['version']}"
    env = dict(os.environ)
    env["PATH"] = clean_host_path()
    env["CC"] = "/usr/bin/clang"
    env["CXX"] = "/usr/bin/clang++"
    env["CPPFLAGS"] = "-P"
    cmd_cfg = [
        str(inner / "configure"),
        f"--prefix={host_prefix}",
        "--without-shared",
        "--with-normal",
        "--without-debug",
        "--without-ada",
        "--without-cxx-binding",
        "--without-manpages",
        "--without-tests",
        "--enable-widec",
    ]
    subprocess.run(cmd_cfg, cwd=bld, env=env, stdout=log_file, stderr=subprocess.STDOUT, check=True)
    subprocess.run(["make", "-j4", "-C", "include"], cwd=bld, env=env, stdout=log_file, stderr=subprocess.STDOUT, check=True)
    subprocess.run(["make", "-j4", "-C", "ncurses"], cwd=bld, env=env, stdout=log_file, stderr=subprocess.STDOUT, check=True)
    subprocess.run(["make", "-j4", "-C", "progs", "tic", "infocmp"], cwd=bld, env=env, stdout=log_file, stderr=subprocess.STDOUT, check=True)
    (host_prefix / "bin").mkdir(parents=True, exist_ok=True)
    shutil.copy2(bld / "progs/tic", tic_bin)
    shutil.copy2(bld / "progs/infocmp", infocmp_bin)
    return tic_bin


def build_ncurses(arch, sdk, jobs, log_file):
    """Cross-compile static ncursesw 6.5 and extract portable terminfo database."""
    dep_prefix = ROOT / ".work/deps" / arch
    lib_check = dep_prefix / "usr/lib/libncursesw.a"
    terminfo_dir = dep_prefix / "terminfo"
    if lib_check.is_file() and (terminfo_dir / "x/xterm-256color").is_file():
        return dep_prefix

    tarball = download_deps()
    tic_bin = ensure_host_tic(tarball, log_file)
    host_llvm = Path(os.environ.get("OHOS_HOST_LLVM", "/opt/homebrew/opt/llvm"))
    src = ROOT / ".work/build" / arch / "ncurses-src"
    bld = ROOT / ".work/build" / arch / "ncurses-bld"
    shutil.rmtree(src, ignore_errors=True)
    shutil.rmtree(bld, ignore_errors=True)
    shutil.rmtree(dep_prefix, ignore_errors=True)
    src.mkdir(parents=True, exist_ok=True)
    bld.mkdir(parents=True, exist_ok=True)
    dep_prefix.mkdir(parents=True, exist_ok=True)

    with tarfile.open(tarball, "r:gz") as tf:
        tf.extractall(src, filter="tar")
    inner = src / f"ncurses-{LOCK['dependencies']['ncurses']['version']}"

    env = dict(os.environ)
    env["PATH"] = clean_host_path([tic_bin.parent])
    env.update(
        {
            "CC": str(ROOT / f"scripts/cc-{arch}"),
            "AR": str(host_llvm / "bin/llvm-ar"),
            "RANLIB": str(host_llvm / "bin/llvm-ranlib"),
            "STRIP": str(sdk / "llvm/bin/llvm-strip"),
            "BUILD_CC": "/usr/bin/clang",
            "CPPFLAGS": "-P",
            "CFLAGS": "-O2",
            "TIC_PATH": str(tic_bin),
        }
    )
    cfg = [
        str(inner / "configure"),
        f"--host={AUTOTOOLS_HOSTS[arch]}",
        "--prefix=/usr",
        "--without-shared",
        "--with-normal",
        "--without-debug",
        "--without-ada",
        "--without-cxx-binding",
        "--without-manpages",
        "--without-tests",
        "--enable-widec",
        "--with-termlib",
        "--disable-stripping",
        "--with-build-cc=/usr/bin/clang",
        "--with-fallbacks=xterm-256color,xterm,vt100,ansi,linux,screen-256color,tmux-256color",
    ]
    subprocess.run(cfg, cwd=bld, env=env, stdout=log_file, stderr=subprocess.STDOUT, check=True)
    subprocess.run(["make", f"-j{jobs}"], cwd=bld, env=env, stdout=log_file, stderr=subprocess.STDOUT, check=True)
    subprocess.run(
        ["make", f"DESTDIR={dep_prefix}", "install.libs", "install.includes"],
        cwd=bld,
        env=env,
        stdout=log_file,
        stderr=subprocess.STDOUT,
        check=True,
    )

    raw_ti = ROOT / ".work/build" / arch / "terminfo-all"
    shutil.rmtree(raw_ti, ignore_errors=True)
    raw_ti.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [str(tic_bin), "-x", "-o", str(raw_ti), str(inner / "misc/terminfo.src")],
        stdout=log_file,
        stderr=subprocess.STDOUT,
        check=True,
    )
    terminfo_dir.mkdir(parents=True, exist_ok=True)
    for term_name in TERMINFO_NAMES:
        bucket = term_name[0]
        src_entry = raw_ti / bucket / term_name
        if not src_entry.exists():
            hex_bucket = f"{ord(bucket):02x}"
            src_entry = raw_ti / hex_bucket / term_name
        if src_entry.exists():
            dst_entry = terminfo_dir / bucket / term_name
            dst_entry.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src_entry, dst_entry)
    return dep_prefix


def copy_tree_no_symlinks(src, dst, exclude=()):
    """Copy a directory tree, dereferencing symlinks into regular files."""
    src = Path(src)
    dst = Path(dst)
    for root_str, dirs, files in os.walk(src, followlinks=False):
        rel = Path(root_str).relative_to(src)
        dirs[:] = sorted(d for d in dirs if d not in exclude)
        out_dir = dst / rel
        out_dir.mkdir(parents=True, exist_ok=True)
        for d in list(dirs):
            p = Path(root_str) / d
            if p.is_symlink():
                target = p.resolve()
                if target.is_dir():
                    copy_tree_no_symlinks(target, out_dir / d, exclude=exclude)
                dirs.remove(d)
        for f in sorted(files):
            if f in exclude:
                continue
            p = Path(root_str) / f
            if p.is_symlink():
                target = p.resolve()
                if not target.is_file():
                    continue
                shutil.copy2(target, out_dir / f)
            else:
                shutil.copy2(p, out_dir / f)


def build(arch, jobs):
    """Cross-compile Vim and stage build outputs for one architecture."""
    source_check()
    patch_hash = digest(PATCH)
    triple = TARGETS[arch]
    sdk = sdk_root()
    host_llvm = Path(os.environ.get("OHOS_HOST_LLVM", "/opt/homebrew/opt/llvm"))
    log = ROOT / f".work/build-{arch}.log"
    with log.open("w") as output:
        dep_prefix = build_ncurses(arch, sdk, jobs, output)

        work_src = ROOT / ".work/build" / arch / "vim-src"
        stage_dir = ROOT / ".work/build" / arch / "vim-install"
        out_dir = ROOT / ".work/build" / arch / "out"
        shutil.rmtree(work_src, ignore_errors=True)
        shutil.rmtree(stage_dir, ignore_errors=True)
        shutil.rmtree(out_dir, ignore_errors=True)
        shutil.copytree(
            SOURCE,
            work_src,
            symlinks=True,
            ignore=shutil.ignore_patterns(".git"),
        )

        env = dict(os.environ)
        env["PATH"] = clean_host_path()
        env.update(
            {
                "CC": str(ROOT / f"scripts/cc-{arch}"),
                "CPP": f"{ROOT / 'scripts' / ('cc-' + arch)} -E",
                "AR": str(host_llvm / "bin/llvm-ar"),
                "RANLIB": str(host_llvm / "bin/llvm-ranlib"),
                "STRIP": str(sdk / "llvm/bin/llvm-strip"),
                "CPPFLAGS": f"-I{dep_prefix}/usr/include -I{dep_prefix}/usr/include/ncursesw",
                "CFLAGS": "-O2",
                "LDFLAGS": f"-L{dep_prefix}/usr/lib",
                "LIBS": "-lncursesw -ltinfow",
                "PKG_CONFIG": "false",
                "PKG_CONFIG_PATH": "",
                "PKG_CONFIG_LIBDIR": "",
                "vim_cv_uname_output": "Linux",
                "vim_cv_uname_r_output": "5.10.0",
                "vim_cv_uname_m_output": UNAME_M[arch],
                "vim_cv_toupper_broken": "no",
                "vim_cv_terminfo": "yes",
                "vim_cv_tgetent": "zero",
                "vim_cv_getcwd_broken": "no",
                "vim_cv_timer_create_works": "yes",
                "vim_cv_stat_ignores_slash": "no",
                "vim_cv_memmove_handles_overlap": "yes",
                "ac_cv_small_wchar_t": "no",
                "ac_cv_sizeof_int": "4",
            }
        )
        cfg_cmd = [
            "./configure",
            f"--host={AUTOTOOLS_HOSTS[arch]}",
            "--prefix=/opt/ocp/vim",
            "--with-features=huge",
            "--enable-multibyte",
            "--enable-terminal",
            "--with-tlib=ncursesw",
            "--disable-gui",
            "--without-x",
            "--disable-gpm",
            "--disable-sysmouse",
            "--disable-nls",
            "--disable-selinux",
            "--disable-canberra",
            "--disable-libsodium",
            "--disable-smack",
            "--disable-acl",
            "--disable-perlinterp",
            "--disable-python3interp",
            "--disable-rubyinterp",
            "--disable-luainterp",
            "--disable-tclinterp",
            "--with-compiledby=ocp-openharmony",
        ]
        subprocess.run(cfg_cmd, cwd=work_src, env=env, stdout=output, stderr=subprocess.STDOUT, check=True)
        subprocess.run(
            ["make", f"-j{jobs}", "STRIP=/usr/bin/true"],
            cwd=work_src / "src",
            env=env,
            stdout=output,
            stderr=subprocess.STDOUT,
            check=True,
        )
        subprocess.run(
            [
                "make",
                f"DESTDIR={stage_dir}",
                "STRIP=/usr/bin/true",
                "installvimbin",
                "installruntime",
                "installtutor",
            ],
            cwd=work_src / "src",
            env=env,
            stdout=output,
            stderr=subprocess.STDOUT,
            check=True,
        )

        (out_dir / "libexec").mkdir(parents=True, exist_ok=True)
        raw_bin = stage_dir / "opt/ocp/vim/bin/vim"
        stripped_bin = out_dir / "libexec/vim.bin"
        shutil.copy2(raw_bin, stripped_bin)
        subprocess.run(
            [str(sdk / "llvm/bin/llvm-strip"), "--strip-unneeded", str(stripped_bin)],
            stdout=output,
            stderr=subprocess.STDOUT,
            check=True,
        )
        stripped_bin.chmod(0o755)

        rt_src = stage_dir / "opt/ocp/vim/share/vim"
        rt_dst = out_dir / "share/vim"
        copy_tree_no_symlinks(rt_src, rt_dst)

    source_check()
    if digest(PATCH) != patch_hash:
        raise SystemExit("patch changed during the build")

    clang_ver = subprocess.check_output(
        [str(ROOT / f"scripts/cc-{arch}"), "--version"], text=True
    ).strip()
    record = dict(
        arch=arch,
        triple=triple,
        abi=ABIS[arch],
        upstream=LOCK["upstream"],
        dependencies=LOCK["dependencies"],
        patch_sha256=digest(PATCH),
        binary_sha256=digest(stripped_bin),
        command=cfg_cmd,
        sdk=LOCK["sdk"],
        compiler=clang_ver,
        built_at=datetime.now(timezone.utc).isoformat(),
        build_log_sha256=digest(log),
    )
    (ROOT / f".work/build-{arch}.json").write_text(json.dumps(record, indent=2) + "\n")
    print(f'{arch}: built {record["binary_sha256"]}', flush=True)


def assert_no_symlinks(path):
    """Fail if any symlink exists under path."""
    for p in Path(path).rglob("*"):
        if p.is_symlink():
            raise SystemExit(f"forbidden symlink in staged package: {p}")


def package(arch):
    """Assemble relocatable, symlink-free tarball for one architecture."""
    source_check()
    record = json.loads((ROOT / f".work/build-{arch}.json").read_text())
    out_dir = ROOT / ".work/build" / arch / "out"
    binary = out_dir / "libexec/vim.bin"
    if record["binary_sha256"] != digest(binary) or record["patch_sha256"] != digest(PATCH):
        raise SystemExit("stale build")

    name = f"vim-{VERSION}-openharmony-{arch}"
    prefix = ROOT / ".work/products" / name
    shutil.rmtree(prefix, ignore_errors=True)
    (prefix / "bin").mkdir(parents=True, exist_ok=True)
    (prefix / "libexec").mkdir(parents=True, exist_ok=True)

    shutil.copy2(binary, prefix / "libexec/vim.bin")
    (prefix / "libexec/vim.bin").chmod(0o755)

    for script_name in ("vim", "vimdiff"):
        dst = prefix / "bin" / script_name
        shutil.copy2(ROOT / "runtime" / script_name, dst)
        dst.chmod(0o755)

    copy_tree_no_symlinks(out_dir / "share/vim", prefix / "share/vim")
    copy_tree_no_symlinks(ROOT / ".work/deps" / arch / "terminfo", prefix / "share/terminfo")

    shutil.copy2(SOURCE / "LICENSE", prefix / "LICENSE-VIM")
    install_sh = prefix / "install-ohos.sh"
    shutil.copy2(ROOT / "runtime/install-ohos.sh", install_sh)
    install_sh.chmod(0o755)
    (prefix / "BUILD-INFO.json").write_text(json.dumps(record, indent=2) + "\n")

    assert_no_symlinks(prefix)
    stage_ocp(arch, prefix)

    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    archive = dist / f"{name}.tar.gz"
    with tarfile.open(archive, "w:gz", compresslevel=6) as tf:
        tf.add(prefix, arcname=name)
    (dist / (archive.name + ".sha256")).write_text(
        digest(archive) + "  " + archive.name + "\n"
    )
    print(archive)


def stage_ocp(arch, prefix=None):
    """Mirror staged product into ABI-keyed directory for OCP source_dir assembly."""
    if prefix is None:
        prefix = ROOT / ".work/products" / f"vim-{VERSION}-openharmony-{arch}"
    if not prefix.is_dir():
        raise SystemExit(f"missing staged product directory: {prefix}")
    ocp_stage = ROOT / ".work/ocp-stage" / ABIS[arch]
    shutil.rmtree(ocp_stage, ignore_errors=True)
    copy_tree_no_symlinks(prefix, ocp_stage)
    assert_no_symlinks(ocp_stage)
    print(ocp_stage)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=["prepare", "build", "package", "stage-ocp", "check"])
    p.add_argument("--arch", choices=[*TARGETS, "all"], default="all")
    p.add_argument("-j", "--jobs", type=int, default=os.cpu_count() or 4)
    args = p.parse_args()

    arches = list(TARGETS) if args.arch == "all" else [args.arch]
    if args.command == "prepare":
        prepare()
    elif args.command == "check":
        source_check()
        print("check: ok")
    elif args.command == "build":
        for arch in arches:
            build(arch, args.jobs)
    elif args.command == "package":
        for arch in arches:
            package(arch)
    elif args.command == "stage-ocp":
        for arch in arches:
            stage_ocp(arch)


if __name__ == "__main__":
    main()
