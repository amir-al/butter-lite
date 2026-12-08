"""Download an official, version-pinned Chrome for Testing channel build for CI."""
import argparse, hashlib, json, os, platform, shutil, tempfile, urllib.request, zipfile
from pathlib import Path

VERSIONS = {"stable": "158.0.8127.107", "beta": "160.0.8195.7", "dev": "161.0.8198.0"}
parser=argparse.ArgumentParser()
parser.add_argument("channel", choices=VERSIONS)
parser.add_argument("--dest", default=".cft")
args=parser.parse_args()
version=VERSIONS[args.channel]
target={"Linux":"linux64","Windows":"win64"}[platform.system()]
metadata=f"https://googlechromelabs.github.io/chrome-for-testing/{version}.json"
with urllib.request.urlopen(metadata,timeout=60) as response:
    data=json.load(response)
assert data["version"]==version
url=next(x["url"] for x in data["downloads"]["chrome"] if x["platform"]==target)
expected=f"https://storage.googleapis.com/chrome-for-testing-public/{version}/{target}/chrome-{target}.zip"
assert url==expected, url
root=Path(args.dest).resolve()
root.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory() as work:
    archive=Path(work)/"chrome.zip"
    with urllib.request.urlopen(url,timeout=120) as response, archive.open("wb") as out:
        shutil.copyfileobj(response,out)
    with archive.open("rb") as stream:
        digest=hashlib.file_digest(stream,"sha256").hexdigest()
    with zipfile.ZipFile(archive) as z:
        for entry in z.infolist():
            path=(root/entry.filename).resolve()
            if not path.is_relative_to(root):
                raise ValueError("Invalid archive path")
            z.extract(entry,root)
            mode=(entry.external_attr>>16)&0o777
            if mode and platform.system()=="Linux":
                path.chmod(mode)
binary=root/f"chrome-{target}"/("chrome.exe" if target=="win64" else "chrome")
assert binary.is_file()
if target=="linux64":
    for name in ("chrome","chrome_crashpad_handler","chrome_sandbox","chrome-sandbox"):
        path=binary.parent/name
        if path.exists(): path.chmod(0o755)
record={"channel":args.channel,"version":version,"platform":target,"archive_sha256":digest}
Path("browser-version.json").write_text(json.dumps(record,indent=2)+"\n")
print(json.dumps(record))
if "GITHUB_ENV" in os.environ:
    with open(os.environ["GITHUB_ENV"],"a",encoding="utf-8") as out:
        out.write(f"CHROMIUM_PATH={binary}\nEXPECTED_CHROME_VERSION={version}\nBROWSER_LABEL={args.channel}\n")
