"""User-confirmed, public GitHub release updates. No admin helper or API token."""

import hashlib
import json
import os
import plistlib
import posixpath
import re
import secrets
import shutil
import sqlite3
import stat
import subprocess
import tempfile
import zipfile
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

REPO = "andre-fricke/goblin-quant"
LATEST = f"https://api.github.com/repos/{REPO}/releases/latest"
ASSET = "GoblinQuant-arm64.zip"
APP = "GoblinQuant.app"
HOSTS = {"api.github.com", "github.com", "release-assets.githubusercontent.com",
         "objects.githubusercontent.com", "github-releases.githubusercontent.com"}
LIMIT = 128 * 1024 * 1024


@dataclass(frozen=True)
class Release:
    version: str
    digest: str
    size: int

    @property
    def base(self):
        return f"https://github.com/{REPO}/releases/download/v{self.version}/"


def numbers(version):
    if not re.fullmatch(r"(?:0|[1-9][0-9]{0,5})(?:\.(?:0|[1-9][0-9]{0,5})){2}", version):
        raise ValueError("Invalid version")
    return tuple(map(int, version.split(".")))


def parse_release(data, current):
    tag = data["tag_name"]
    if data["draft"] or data["prerelease"] or not tag.startswith("v"):
        return None
    if numbers(tag[1:]) <= numbers(current):
        return None
    files = {f["name"]: f for f in data["assets"]}
    file = files[ASSET]
    digest = file.get("digest") or ""
    if not re.fullmatch(r"sha256:[a-f0-9]{64}", digest) or not 0 < file["size"] <= LIMIT:
        raise ValueError("Invalid GitHub artifact metadata")
    release = Release(tag[1:], digest[7:], file["size"])
    for name in (ASSET, "SHA256SUMS.txt"):
        if files[name]["browser_download_url"] != release.base + name:
            raise ValueError("Unexpected release URL")
    return release


def trusted(url):
    parts = urlsplit(url)
    return parts.scheme == "https" and parts.netloc in HOSTS


class GitHubOnly(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not trusted(newurl):
            raise ValueError("Unexpected redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def read_url(url, limit):
    if not trusted(url):
        raise ValueError("Unexpected URL")
    request = Request(url, headers={"User-Agent": "GoblinQuant-Updater", "Cache-Control": "no-cache"})
    with build_opener(GitHubOnly()).open(request, timeout=45) as response:
        payload = response.read(limit + 1)
    if len(payload) > limit:
        raise ValueError("Response too large")
    return payload


def check(current):
    return parse_release(json.loads(read_url(LATEST, 1024*1024)), current)


def download(release, path):
    checksum = read_url(release.base+"SHA256SUMS.txt", 1024).decode("ascii").split()
    if checksum != [release.digest, ASSET]:
        raise ValueError("Checksum manifest mismatch")
    payload = read_url(release.base+ASSET, release.size)
    if len(payload) != release.size or hashlib.sha256(payload).hexdigest() != release.digest:
        raise ValueError("Download integrity check failed")
    path.write_bytes(payload)


def validate_archive(path, version):
    with zipfile.ZipFile(path) as archive:
        files = archive.infolist()
        if len(files) > 10000 or sum(i.file_size for i in files) > LIMIT*4:
            raise ValueError("Unexpected archive size")
        names, links = set(), set()
        for entry in files:
            name = entry.filename.rstrip("/")
            parts = name.split("/")
            if (parts[0] != APP or any(p in ("", ".", "..") or ":" in p or "\\" in p for p in parts)
                    or name.casefold() in names):
                raise ValueError("Unexpected path in archive")
            names.add(name.casefold())
            mode = entry.external_attr >> 16
            if stat.S_ISLNK(mode):
                if entry.file_size > 4096:
                    raise ValueError("Invalid link size")
                target = archive.read(entry).decode()
                dest = posixpath.normpath(posixpath.join(posixpath.dirname(name), target))
                if not dest.startswith(APP+"/") or "\\" in target or ":" in target:
                    raise ValueError("External link in archive")
                links.add(name.casefold())
            elif not (stat.S_ISDIR(mode) or stat.S_ISREG(mode) or not stat.S_IFMT(mode)):
                raise ValueError("Unsupported archive entry")
        if any(str(parent) in links for name in names for parent in PurePosixPath(name).parents):
            raise ValueError("Archive writes through a link")
        info = plistlib.loads(archive.read(APP+"/Contents/Info.plist"))
        if (info["CFBundleIdentifier"] != "com.goblinquant.desktop"
                or info["CFBundleShortVersionString"] != version
                or info["CFBundleExecutable"] != "GoblinQuant"):
            raise ValueError("Wrong application or version")


def install_location(executable):
    app = Path(executable).resolve().parents[2]
    allowed = (Path("/Applications"), Path.home()/"Applications")
    if app.parent not in allowed or app.name != APP:
        raise ValueError("Move GoblinQuant.app to Applications or ~/Applications and reopen it.")
    return app


def verify_signature(installed, candidate):
    # An ad-hoc development build has no pin. A signed installation must retain
    # its actual signing certificate as well as the pin for the next update.
    def certificate(bundle):
        plist = bundle/"Contents/Info.plist"
        if not plist.exists():
            return None
        return plistlib.loads(plist.read_bytes()).get("GQSigningCertificate")

    current, incoming = certificate(installed), certificate(candidate)
    if current is not None and current != incoming:
        raise ValueError("Update blocked: the signing certificate has changed.")
    command = ["/usr/bin/codesign","--verify","--deep","--strict","--all-architectures"]
    if incoming is not None:
        if not isinstance(incoming,str) or not re.fullmatch(r"[a-fA-F0-9]{40}",incoming):
            raise ValueError("Invalid signing certificate identifier.")
        command.append(f'-R=identifier "com.goblinquant.desktop" and certificate leaf = H"{incoming}"')
    try:
        subprocess.run([*command,candidate],check=True,timeout=60)
    except subprocess.CalledProcessError:
        raise ValueError("Update blocked: invalid app signature or signing certificate.") from None


def prepare(release, app):
    # A private sibling directory keeps the swap on the same filesystem.
    stage = Path(tempfile.mkdtemp(prefix=".gq-update-", dir=app.parent)).resolve()
    try:
        archive = stage/"update.zip"
        download(release, archive)
        validate_archive(archive, release.version)
        subprocess.run(["/usr/bin/ditto", "-x", "-k", archive, stage], check=True, timeout=90)
        candidate = stage/APP
        for path in candidate.rglob("*"):
            if path.is_symlink() and not path.resolve(strict=True).is_relative_to(candidate):
                raise ValueError(f"Link leaves application: {path.name}")
        verify_signature(app,candidate)
        marker = stage/"tested"
        executable = candidate/"Contents/MacOS/GoblinQuant"
        subprocess.run([executable, "--smoke-test", marker], check=True, timeout=75,
                       env={**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"})
        if marker.read_text() != "ok":
            raise ValueError("New version did not pass the startup test")
        helper = Path(__file__).with_name("gq-swap")
        if not helper.exists():
            helper = Path(__file__).parent/"build/gq-swap"
        shutil.copy2(helper, stage/"swap")
        return stage
    except Exception:
        shutil.rmtree(stage, ignore_errors=True)
        raise


def backup(database):
    destination = database.with_name("before-update.sqlite3")
    with tempfile.TemporaryDirectory(dir=database.parent) as tmp:
        path = Path(tmp)/"backup.sqlite"
        with closing(sqlite3.connect(database)) as source, closing(sqlite3.connect(path)) as copy:
            source.backup(copy)
        path.replace(destination)


def launch(stage, app, database):
    backup(database)
    token = secrets.token_hex(16)
    script = Path(__file__).with_name("relaunch.sh").read_text()
    env = {"PATH": "/usr/bin:/bin", "HOME": str(Path.home())}
    with (database.parent/"update.log").open("a") as log:
        subprocess.Popen(["/bin/bash", "-c", script, "GoblinQuant", str(os.getpid()),
                          app, stage, database.parent, token],
                         stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                         start_new_session=True, cwd="/", env=env)


def ready(args, folder):
    if len(args) == 3 and args[1] == "--update-ready" and re.fullmatch("[0-9a-f]{32}", args[2]):
        (folder/("ready-"+args[2])).touch(exist_ok=False)
