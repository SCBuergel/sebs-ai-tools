---
name: secret-store
description: Get confidential information from the user (an API key, token, password, private key, seed phrase or credentials file) into a private file on this machine without its value entering the session. By default the session makes a one-time age key pair and gives the user a copy-paste one-liner for bash on Debian or Termux (Android) that installs age if needed and encrypts on their device; it decrypts the block they paste back. A user at this machine can instead type it into a hidden prompt. Use whenever a task needs the user to send a secret, before they paste it, and right after they pasted one in plain text.
---

# Secret store

A secret typed into the chat lands in the session's transcript and goes to
the model provider. `scripts/secret-store` (in this skill's folder; Python 3
standard library, plus `age` for the encrypted route) gets it into a private
file instead and never prints the value. Files live under
`~/.config/secret-store/` (or `$SECRET_STORE_DIR`), one per name.

| Command | What it does |
| --- | --- |
| `secret-store --encrypted NAME` | Makes a one-time age key pair for NAME and prints the user's one-liners, with the public key filled in. |
| `secret-store --open NAME` | Reads the pasted encrypted block on stdin, decrypts it into the store, deletes the key, and prints only the length. |
| `secret-store --cancel NAME` | Deletes NAME's pending key. |
| `secret-store NAME` | For a user at a terminal on this machine: prompts with the input hidden, or reads a pipe, and stores it. |
| `secret-store NAME --clipboard` | Takes it from this machine's clipboard (`wl-paste`, `xclip` or `xsel`). |
| `secret-store --path NAME` | Prints the file a program reads the secret from. |
| `secret-store --list` | Lists the stored names with size and age, never the values. |
| `secret-store --rm NAME` | Deletes one. |

Below, `secret-store` stands for `python3 <skill folder>/scripts/secret-store`
with the absolute path; the script is not on PATH.

## Steps

1. **Before the user sends anything**, pick a NAME (for example
   `cloudflare-token`) and run `secret-store --encrypted NAME`. If `age` is
   missing here, install it first (`sudo apt-get install -y age`).
   (If the user sits at a terminal on this machine, giving them
   `secret-store NAME` to run there is enough, and you can skip to step 5.)
2. **Post one one-liner** from its output, the one that fits, in a code
   block and exactly as printed. Add one line saying what you need, that it
   runs in Termux or a Debian terminal, and that they should paste back the
   whole block from `-----BEGIN AGE ENCRYPTED FILE-----` to
   `-----END AGE ENCRYPTED FILE-----`.
   - A token, key or password on one line: the `read -rsp` one. Input is
     hidden.
   - A file, such as an SSH key or a credentials JSON: the `< FILE` one;
     tell them to replace `FILE` with its path. On Termux, a file in the
     phone's Downloads is at `~/storage/downloads/` after
     `termux-setup-storage`.
   - Several lines they have in the clipboard: the `stty -echo` one. They
     paste, press Enter, then Ctrl-D (in Termux, the CTRL key of the extra
     keys row, then D). Input is hidden, and echo comes back even after
     Ctrl-C.

   Each one-liner installs `age` when it is missing (`pkg` on Termux,
   `apt-get` with `sudo` on Debian). The public key in it is not secret.
3. **Open the block** the user pasted, through a quoted heredoc so the
   shell changes nothing:

   ```bash
   python3 <skill folder>/scripts/secret-store --open NAME <<'EOF'
   <the pasted block>
   EOF
   ```

   The encrypted block in the chat is harmless: only the key on this
   machine opens it, and `--open` deletes that key. Tell the user the
   length it printed, so they can check the right value arrived. If
   decryption fails, the key is kept: ask them to paste the block again,
   complete. If the task is dropped, run `--cancel NAME`.
4. **If the user pasted the secret in plain text anyway**, store it at once
   with `secret-store NAME`, giving the value on stdin through a quoted
   heredoc, never as an argument. Use only the file from then on, never
   repeat the value, and tell the user once that it is now in this
   session's transcript and should be rotated when the task is done.
5. **Use it** as below, and when the task is over, offer to delete it with
   `secret-store --rm NAME`.

## Keep it out of the session's context

- Never print the file: no `cat`, `head`, `grep`, `less`, `diff` or `od` on
  it, and no `echo` of a variable holding it.
- Read it inside the command that uses it, so the value never appears in
  the command or its output:
  `TOKEN=$(cat "$(secret-store --path NAME)") some-cli ...`, or give the
  path to an option that reads a file (`--token-file`, `ssh -i`).
- Avoid anything that echoes it back: `set -x`, `curl -v`, `env`,
  `printenv`, debug logging. If output might still contain it, filter it:
  `... 2>&1 | grep -vF -f "$(secret-store --path NAME)"`, which drops every
  line containing any line of the secret.
- Never write it into another file, a commit, a memory, a log or a message
  to another session. To check it is there, use `--list`.

## Keep it out of GitHub

- The store is outside every repository; leave it there and never copy a
  secret into a work tree. The script refuses a store inside a git work
  tree unless git ignores it.
- If a tool insists on a file inside a repository, add that path to
  `.git/info/exclude` (local, never committed), check with
  `git check-ignore -v PATH` that it is ignored, and only then write it.
  Before any commit, `git status --porcelain` must not list it.

## Keep it from other users

- The store and its pending keys are mode 700 and every file mode 600;
  never loosen them, and never copy a secret to `/tmp` or another shared
  folder.
- Do not pass a secret as a command-line argument: other users can read
  command lines in `ps`. Use a file, stdin, or a variable set inside the
  command as above.

The script never sends the secret anywhere. A program the agent starts with
it can, so pass a secret only to the tool the user meant it for.
