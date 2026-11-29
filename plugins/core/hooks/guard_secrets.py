#!/usr/bin/env python
"""PreToolUse guardrail: block writes (Edit/Write/MultiEdit) to secret and key files.
exit 2 = blocked (the reason is passed to Claude). Ordinary files pass (exit 0).
Only the file name (basename) is checked, after normalization: Windows opens a name with trailing
dots/spaces or a ':stream' suffix (.env::$DATA) as the same file, so without normalization
`.env.` or `id_rsa ` would bypass the check.
A name that contains 'credential' or an SSH private-key name (id_rsa, id_dsa, id_ecdsa, id_ed25519)
anywhere is blocked (including variants such as deploy_id_rsa and gcpcredentials.json). Code and
document extensions (CredentialService.java, credentials-guide.md, valid_ecdsa.py) are not secret
files and pass, as do .env sample files (.env.example and similar) and SSH public keys (.pub)."""
import sys, json, os, re

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

# Code and document extensions that are not secret files even when the name contains credential or a key name
CODE_DOC_EXT = {
    "py", "js", "jsx", "ts", "tsx", "mjs", "cjs", "java", "kt", "kts", "scala", "groovy", "go", "rs", "rb",
    "php", "cs", "fs", "vb", "swift", "m", "mm", "c", "h", "cc", "cpp", "hpp", "dart", "lua", "pl", "sh",
    "ps1", "sql", "vue", "svelte", "html", "css", "scss", "md", "mdx", "rst", "adoc",
}

HIGH_RISK = [
    # Certificates and key stores
    r"\.pem$", r"\.key$", r"\.p12$", r"\.pfx$", r"\.jks$", r"\.keystore$", r"\.ppk$",
    # SSH private keys and their copies (id_rsa.bak, id_ed25519_old ...). Public .pub keys are excluded in is_secret below
    r"^id_(rsa|dsa|ecdsa|ed25519)",
    # Credential file formats (.git-credentials, .netrc)
    r"^\.git-credentials", r"^[._]netrc$",
    # Secret value files
    r"\.secret", r"secrets?\.(json|ya?ml|txt)$",
    # Environment files (.env, .env.local, .env.production ...), excluding sample files
    r"^\.env$", r"^\.env\.(?!(example|sample|template|dist|defaults)$).+$",
    # Package registry tokens
    r"^\.npmrc$", r"^\.pypirc$",
]
# A key name or credential inside the name (deploy_id_rsa, backup-id_ed25519, gcpcredentials.json); code and document extensions pass
EMBEDDED = re.compile(r"id_(rsa|dsa|ecdsa|ed25519)|credential")


def normalize(path):
    base = os.path.basename(str(path).replace("\\", "/"))
    base = base.split(":", 1)[0]          # NTFS alternate data streams (.env::$DATA, id_rsa:x)
    base = base.rstrip(" .")              # trailing dots/spaces that Windows ignores (.env. / id_rsa )
    return base.lower()


def is_secret(base):
    if not base:
        return False
    if base.endswith(".pub") and re.search(r"id_(rsa|dsa|ecdsa|ed25519)", base):
        return False
    if any(re.search(p, base) for p in HIGH_RISK):
        return True
    if EMBEDDED.search(base):
        ext = base.rsplit(".", 1)[1] if "." in base.lstrip(".") else ""
        return ext not in CODE_DOC_EXT
    return False


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    if not isinstance(data, dict):
        sys.exit(0)
    ti = data.get("tool_input") or {}
    if not isinstance(ti, dict):  # Edit/Write always send an object; nothing to inspect otherwise
        sys.exit(0)
    path = ti.get("file_path") or ti.get("path") or ""
    if not path:
        sys.exit(0)
    raw = os.path.basename(str(path).replace("\\", "/")).lower()
    base = normalize(path)
    # Block when either the raw or the normalized name is a secret file
    if is_secret(base) or is_secret(raw):
        sys.stderr.write(
            f"[guard-secrets] '{base or raw}' 은(는) 비밀/키 파일로 보여 쓰기를 막았습니다. "
            f"의도된 변경이면 사람이 직접 편집하거나, core 플러그인의 hooks/guard_secrets.py 에서 예외 처리하세요.\n"
        )
        sys.exit(2)
    sys.exit(0)

if __name__ == "__main__":
    main()
