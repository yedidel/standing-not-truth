"""Push dist/huggingface to the data release, removing what the release no
longer carries.

    python scripts/build_data_release.py      # rebuild and gate first
    python scripts/push_data_release.py --dry-run
    python scripts/push_data_release.py

Needs HF_TOKEN with write access to the dataset (a fine-grained token with
`repo.content.write` on it). The deletion list is computed at run time as the
remote files that the local tree no longer has, and the script refuses to
delete anything that is not prose, so a data file can never be removed by it.
"""
import argparse
import os
import sys
from pathlib import Path

from huggingface_hub import HfApi

RID = "anonymos-2321135/standing-not-truth"
BASE = Path(__file__).resolve().parent.parent / "dist" / "huggingface"
KEEP_REMOTE = {".gitattributes"}


def local_files():
    out = set()
    for p in BASE.rglob("*"):
        if p.is_file() and not ({".cache", ".git"} & set(p.relative_to(BASE).parts)):
            out.add(p.relative_to(BASE).as_posix())
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    token = os.environ.get("HF_TOKEN")
    if not token:
        sys.exit("HF_TOKEN is not set; nothing was sent.")
    api = HfApi(token=token)
    remote = set(api.list_repo_files(RID, repo_type="dataset"))
    local = local_files()
    delete = sorted(remote - local - KEEP_REMOTE)
    add = sorted(local - remote)

    bad = [d for d in delete if not d.endswith((".md", ".txt"))]
    if bad:
        sys.exit("refusing: %d non-prose file(s) would be deleted, e.g. %s"
                 % (len(bad), bad[:5]))
    print("remote %d  local %d  delete %d (all prose)  new %d"
          % (len(remote), len(local), len(delete), len(add)))
    if a.dry_run:
        for d in delete[:20]:
            print("  - " + d)
        return

    scopes = api.whoami().get("auth", {}).get("accessToken", {})
    print("token role:", scopes.get("role"))
    info = api.upload_folder(
        repo_id=RID, repo_type="dataset", folder_path=str(BASE),
        ignore_patterns=[".cache/**", ".git/**"], delete_patterns=delete,
        commit_message="Data release: add the panel control and order arms, "
                       "update the ledger, publish data, labels and codebooks only")
    print("commit:", getattr(info, "oid", info))
    after = set(api.list_repo_files(RID, repo_type="dataset"))
    left = [d for d in delete if d in after]
    prose = sorted(f for f in after if f.endswith((".md", ".txt")))
    print("remote files now %d, deletions still present %d" % (len(after), len(left)))
    print("prose on the remote:", prose)


if __name__ == "__main__":
    main()
