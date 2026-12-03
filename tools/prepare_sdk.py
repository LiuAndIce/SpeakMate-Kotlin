from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile
import shutil

project = Path(__file__).resolve().parents[1]
sdk = project / ".tools" / "android-sdk"
sdk.mkdir(parents=True, exist_ok=True)


def install(package):
    url, destination = package
    target = sdk / destination
    if target.exists():
        return str(target)
    archive = sdk.parent / url
    if not archive.exists():
        print("Downloading", url, flush=True)
        with urlopen("https://dl.google.com/android/repository/" + url, timeout=90) as source, archive.open("wb") as output:
            shutil.copyfileobj(source, output)
    staging = sdk.parent / (url + ".unpacked")
    with ZipFile(archive) as bundle:
        bundle.extractall(staging)
    roots = list(staging.iterdir())
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(roots[0]), str(target))
    print("Installed", destination, flush=True)
    return str(target)


with ThreadPoolExecutor(max_workers=3) as executor:
    list(executor.map(install, [
        ("platform-34-ext7_r03.zip", "platforms/android-34"),
        ("build-tools_r34-windows.zip", "build-tools/34.0.0"),
        ("platform-tools_r37.0.3-win.zip", "platform-tools"),
    ]))
(project / "android" / "local.properties").write_text("sdk.dir=" + sdk.as_posix() + "\n", encoding="utf-8")
