"""Tests for scripts/secret-store. Run: python3 -m pytest <skill>/tests. Uses SECRET_STORE_DIR under tmp_path."""
import hashlib
import os
import re
import shutil
import stat
import subprocess
import sys

import pytest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts", "secret-store")


def run(tmp_path, *args, stdin=""):
    return subprocess.run([sys.executable, SCRIPT, *args], input=stdin, capture_output=True, text=True,
                          env={**os.environ, "SECRET_STORE_DIR": str(tmp_path / "s")})


def test_stores_privately_and_never_prints_the_value(tmp_path):
    r = run(tmp_path, "api-token", stdin="s3cr3t-value\n")
    assert r.returncode == 0
    assert "s3cr3t-value" not in r.stdout + r.stderr
    assert f"12 characters, sha256 {hashlib.sha256(b's3cr3t-value').hexdigest()[:8]}" in r.stdout
    f = tmp_path / "s" / "api-token"
    assert f.read_text() == "s3cr3t-value"
    assert stat.S_IMODE(f.stat().st_mode) == 0o600
    assert stat.S_IMODE((tmp_path / "s").stat().st_mode) == 0o700
    assert run(tmp_path, "--path", "api-token").stdout.strip() == str(f)
    listing = run(tmp_path, "--list").stdout
    assert "api-token" in listing and "s3cr3t" not in listing
    assert run(tmp_path, "--rm", "api-token").returncode == 0 and not f.exists()


def test_refuses_bad_names_and_empty_secrets(tmp_path):
    assert run(tmp_path, "../x", stdin="v").returncode == 2
    assert run(tmp_path, ".hidden", stdin="v").returncode == 2
    assert run(tmp_path, "ok", stdin="  \n").returncode == 2
    assert not (tmp_path / "s" / "ok").exists()
    assert run(tmp_path, "ok", "extra").returncode == 2
    assert run(tmp_path, "--rm", "missing").returncode == 1


def test_keeps_spaces_and_drops_only_one_line_ending(tmp_path):
    assert run(tmp_path, "p", stdin=" pass word \n").returncode == 0
    assert (tmp_path / "s" / "p").read_text() == " pass word "


def test_clipboard(tmp_path):
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    for tool in ("wl-paste", "xclip", "xsel"):  # fakes for every tool, so a real one is never used
        (bin_ / tool).write_text("#!/bin/sh\nprintf 'from-clip'\n")
        (bin_ / tool).chmod(0o755)
    env = {**os.environ, "SECRET_STORE_DIR": str(tmp_path / "s"), "PATH": f"{bin_}:/usr/bin:/bin"}
    r = subprocess.run([sys.executable, SCRIPT, "c", "--clipboard"], capture_output=True, text=True, env=env)
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "s" / "c").read_text() == "from-clip" and "from-clip" not in r.stdout


# --- the encrypted route (--encrypted, --open, --cancel); needs age ---------------------

needs_age = pytest.mark.skipif(not shutil.which("age"), reason="age is not installed")


def run_in(store, *args, stdin=""):
    return subprocess.run([sys.executable, SCRIPT, *args], input=stdin, capture_output=True, text=True,
                          env={**os.environ, "SECRET_STORE_DIR": str(store)})


def one_liner(out, marker):
    return next(l for l in out.splitlines() if l.startswith("command -v age") and marker in l)


def user_runs(line, stdin="", replace_file=None):
    """What the user's device does: run the one-liner in bash and print the encrypted block."""
    if replace_file:
        line = line.replace("< FILE", f"< {replace_file}")
    return subprocess.run(["bash", "-c", line], input=stdin, capture_output=True, text=True, check=True).stdout


@pytest.fixture
def store(tmp_path):
    return tmp_path / "store"


@needs_age
def test_a_hidden_one_line_secret_arrives_exactly_and_is_never_printed(store):
    new = run_in(store, "--encrypted", "api-token")
    assert new.returncode == 0, new.stderr
    key = store / ".inbox" / "api-token.key"
    assert "AGE-SECRET-KEY" not in new.stdout + new.stderr and "AGE-SECRET-KEY" in key.read_text()
    block = user_runs(one_liner(new.stdout, "read -rsp"), stdin="  s3cr3t value \\ \n")
    assert "s3cr3t" not in block
    # Pasted back through chat with stray indentation and text around it.
    opened = run_in(store, "--open", "api-token", stdin="here you go:\n" + "\n".join("  " + l for l in block.splitlines()))
    assert opened.returncode == 0, opened.stderr
    assert "s3cr3t" not in opened.stdout + opened.stderr
    assert "17 bytes, in" in opened.stdout and "sha256" not in opened.stdout
    f = store / "api-token"
    assert f.read_bytes() == b"  s3cr3t value \\ "  # spaces and backslashes kept
    assert stat.S_IMODE(f.stat().st_mode) == 0o600
    assert stat.S_IMODE(store.stat().st_mode) == 0o700 and stat.S_IMODE((store / ".inbox").stat().st_mode) == 0o700
    assert not key.exists()  # one-time key
    assert run_in(store, "--path", "api-token").stdout.strip() == str(f)


@needs_age
def test_a_file_arrives_byte_for_byte(store, tmp_path):
    pem = tmp_path / "id"
    pem.write_bytes(b"-----BEGIN KEY-----\nabc\n-----END KEY-----\n")
    new = run_in(store, "--encrypted", "ssh-key")
    block = user_runs(one_liner(new.stdout, "< FILE"), replace_file=pem)
    assert run_in(store, "--open", "ssh-key", stdin=block).returncode == 0
    assert (store / "ssh-key").read_bytes() == pem.read_bytes()


@needs_age
def test_a_block_for_another_key_or_garbage_keeps_the_key(store):
    other = run_in(store, "--encrypted", "a")
    block = user_runs(one_liner(other.stdout, "read -rsp"), stdin="x\n")
    run_in(store, "--encrypted", "b")
    r = run_in(store, "--open", "b", stdin=block)
    assert r.returncode == 1 and "decryption failed" in r.stderr and not (store / "b").exists()
    assert (store / ".inbox" / "b.key").exists()
    assert run_in(store, "--open", "b", stdin="just text").returncode == 2
    assert [p.name for p in store.iterdir() if p.name.startswith(".tmp-")] == []


@needs_age
def test_open_without_a_pending_key_and_cancel(store):
    assert "no pending key" in run_in(store, "--open", "nope", stdin="").stderr
    run_in(store, "--encrypted", "c")
    assert run_in(store, "--cancel", "c").returncode == 0 and not (store / ".inbox" / "c.key").exists()


@needs_age
def test_an_existing_secret_is_replaced_only_with_force(store):
    store.mkdir(mode=0o700)
    (store / "tok").write_text("old")
    assert run_in(store, "--encrypted", "tok").returncode == 2
    assert run_in(store, "--encrypted", "tok", "--force").returncode == 0


@pytest.mark.parametrize("name", [".inbox", "../x", "a/b", ""])
@needs_age
def test_bad_names_are_refused(store, name):
    assert run_in(store, "--encrypted", name).returncode == 2


@pytest.mark.skipif(not shutil.which("git"), reason="git is not installed")
@needs_age
def test_a_store_inside_a_repository_must_be_ignored(tmp_path):
    repo = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    r = run_in(repo / "secrets", "--encrypted", "t")
    assert r.returncode == 2 and "git work tree" in r.stderr
    (repo / ".git" / "info" / "exclude").write_text("secrets/\n")
    assert run_in(repo / "secrets", "--encrypted", "t").returncode == 0


@pytest.mark.skipif(not shutil.which("git"), reason="git is not installed")
def test_the_local_prompt_also_refuses_a_store_inside_a_repository(tmp_path):
    repo = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    r = run_in(repo / "secrets", "tok", stdin="x\n")
    assert r.returncode == 2 and "git work tree" in r.stderr and not (repo / "secrets" / "tok").exists()
    (repo / ".git" / "info" / "exclude").write_text("secrets/\n")
    assert run_in(repo / "secrets", "tok", stdin="x\n").returncode == 0


@needs_age
def test_the_one_liners_install_age_with_pkg_or_apt(store, tmp_path):
    line = one_liner(run_in(store, "--encrypted", "t").stdout, "< FILE")
    assert re.search(r"\bage1[0-9a-z]+\b", line)
    stub = tmp_path / "stub"
    stub.mkdir()
    for tool in ("pkg", "apt-get"):
        (stub / tool).write_text(f'#!/bin/sh\necho "{tool} $*"\nexit 1\n')
        (stub / tool).chmod(0o755)
    r = subprocess.run(["/bin/bash", "-c", line], capture_output=True, text=True, env={"PATH": str(stub)})
    assert "pkg install -y age" in r.stdout and "apt-get" not in r.stdout  # Termux
    (stub / "pkg").unlink()
    r = subprocess.run(["/bin/bash", "-c", line], capture_output=True, text=True, env={"PATH": str(stub)})
    assert "apt-get update -qq" in r.stdout  # Debian, as root without sudo


@needs_age
def test_several_pasted_lines_arrive_with_their_newlines(store):
    new = run_in(store, "--encrypted", "lines")
    block = user_runs(one_liner(new.stdout, "stty -echo"), stdin="line one\nline two\n")
    assert run_in(store, "--open", "lines", stdin=block).returncode == 0
    assert (store / "lines").read_bytes() == b"line one\nline two\n"


@needs_age
def test_an_empty_secret_is_not_stored(store):
    new = run_in(store, "--encrypted", "empty")
    block = user_runs(one_liner(new.stdout, "read -rsp"), stdin="\n")
    r = run_in(store, "--open", "empty", stdin=block)
    assert r.returncode == 1 and "empty" in r.stderr
    assert not (store / "empty").exists() and (store / ".inbox" / "empty.key").exists()
