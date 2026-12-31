#!/usr/bin/env python3
"""Build and publish the Aerostratospheric HRRR panel to GitHub raw hosting.

The dedicated data branch contains one snapshot commit, retaining the current
and previous forecast runs. This prevents hourly/3-hourly binary history from
filling the main branch. The main branch is never force-pushed.
"""
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
OUT = BASE / "out"
STATE = BASE / "state.json"
BRANCH = "hrrr-forecast-data"


def git(*args, check=True, env=None, input=None):
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=check, text=True,
        capture_output=True, env=env, input=input
    )


def retry(fn, attempts=3):
    for n in range(attempts):
        try:
            return fn()
        except subprocess.CalledProcessError as e:
            print(e.stderr or e.stdout, flush=True)
            if n == attempts - 1:
                raise
            time.sleep(5 * (n + 1))


def main():
    branch = os.environ.get("HRRR_DATA_BRANCH", BRANCH)
    ls = retry(lambda: git("ls-remote", "--heads", "origin", "refs/heads/" + branch))
    previous_sha = ls.stdout.split()[0] if ls.stdout.strip() else ""
    previous = None
    with tempfile.TemporaryDirectory(prefix="hrrr-publish-") as tmp:
        tmp = Path(tmp)
        tree = tmp / "tree"
        tree.mkdir()
        if previous_sha:
            retry(lambda: git("fetch", "--depth=1", "origin", "refs/heads/" + branch))
            previous_sha = git("rev-parse", "FETCH_HEAD").stdout.strip()
            previous = json.loads(git("show", previous_sha + ":latest.json").stdout)

        STATE.unlink(missing_ok=True)
        if previous:
            STATE.write_text(json.dumps({"init": previous["init_time"]}))
        shutil.rmtree(OUT, ignore_errors=True)

        cmd = [sys.executable, str(BASE / "hrrr_panel.py")]
        if "--force" in sys.argv:
            cmd.append("--force")
        subprocess.run(cmd, cwd=ROOT, check=True)

        manifest_path = OUT / "latest.json"
        if not manifest_path.exists():
            if previous:
                print("No new complete forecast run; existing published data retained.")
                return
            raise RuntimeError("Forecast generation produced no data.")

        manifest = json.loads(manifest_path.read_text())
        leads = manifest["lead_hours"]
        assert len(leads) == len(manifest["valid_time"]) and len(leads) > 0
        for var in ("temp", "wind", "precip", "cloud"):
            for lead in leads:
                p = OUT / f"{var}_f{lead:02d}.webp"
                if not p.is_file() or p.stat().st_size == 0:
                    raise RuntimeError(f"Missing forecast image: {p.name}")
        tiles = list((OUT / "pts").glob("*.bin"))
        if not tiles:
            raise RuntimeError("No city forecast tiles generated.")

        run = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        rel = f"runs/{run}/"
        dest = tree / rel
        shutil.copytree(OUT, dest)
        manifest["path"] = rel
        # The top-level manifest is the only entry point and is published atomically.
        text = json.dumps(manifest, separators=(",", ":"))
        (tree / "latest.json").write_text(text)
        (dest / "latest.json").write_text(text)
        (tree / ".nojekyll").write_text("")
        (tree / "README.md").write_text(
            "# Aerostratospheric HRRR forecast data\n\n"
            "Powered by dynamical.org. NOAA NWS NCEP HRRR data processed by "
            "dynamical.org from NOAA Open Data Dissemination archives.\n\n"
            "Licensed under CC BY 4.0: https://creativecommons.org/licenses/by/4.0/\n"
            "Cropped and rendered by Aerostratospheric.\n\n"
            "This branch is replaced on each update and retains the current and previous runs.\n"
        )

        env = dict(os.environ, GIT_INDEX_FILE=str(tmp / "index"))
        def idx(*args):
            return git(*args, env=env)

        idx("read-tree", "--empty")
        # Keep only the immediately preceding run for visitors with an open page.
        if previous and previous.get("path"):
            prev = previous["path"].rstrip("/")
            listing = git("ls-tree", "-r", "-z", previous_sha, "--", prev).stdout
            entries = []
            for row in listing.split("\0"):
                if row:
                    entries.append(row)
            if entries:
                git("update-index", "-z", "--index-info", env=env,
                    input="\0".join(
                        meta.split()[0] + " " + meta.split()[2] + "\t" + path
                        for meta, path in (r.split("\t", 1) for r in entries)
                    ) + "\0")

        for folder, _, files in os.walk(tree):
            for name in files:
                p = Path(folder) / name
                blob = git("hash-object", "-w", str(p)).stdout.strip()
                idx("update-index", "--add", "--cacheinfo", f"100644,{blob},{p.relative_to(tree).as_posix()}")

        tree_sha = idx("write-tree").stdout.strip()
        commit_env = dict(env,
            GIT_AUTHOR_NAME="github-actions[bot]",
            GIT_AUTHOR_EMAIL="41898282+github-actions[bot]@users.noreply.github.com",
            GIT_COMMITTER_NAME="github-actions[bot]",
            GIT_COMMITTER_EMAIL="41898282+github-actions[bot]@users.noreply.github.com")
        commit = git("commit-tree", tree_sha, "-m",
                     "data: Aerostratospheric HRRR forecast " + manifest["init_time"],
                     env=commit_env).stdout.strip()
        retry(lambda: git("push", f"--force-with-lease=refs/heads/{branch}:{previous_sha}",
                          "origin", f"{commit}:refs/heads/{branch}"))
        print(f"Published {manifest['init_time']} as {commit}; {len(tiles)} city tiles.")


if __name__ == "__main__":
    main()
