"""Confirm public release bytes with an anonymous, read-only client."""
import hashlib
import json
from pathlib import Path
import sys
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'verification'))
import publish_crates as registry

def require(test, message):
    if not test:
        raise SystemExit(message)

def fetch(url):
    for attempt in range(5):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "RE2-public-release-check/1.0", "Cache-Control": "no-cache"})
            with urllib.request.urlopen(request, timeout=60) as response:
                return response.read(64 * 1024 * 1024)
        except urllib.error.URLError:
            if attempt == 4:
                raise
            time.sleep(4 * (attempt + 1))

def load(name):
    return json.loads((ROOT / "release-control" / name).read_bytes())

def verify():
    receipt = load('local-linux-audit.json')
    server = load('mcp-distribution.json')
    publication = load('publisher-inputs.json')
    sha = receipt["commit"]
    version = receipt["version"]
    tag = "v" + version
    require(sha == server["commit"] == publication["candidate"] == "ad6b7a45c85e1c9db1aa1e51b7caf12da0b6ffee", "wrong commit")
    require(version == registry.VERSION == '2.0.0-alpha.10' and server['version'] == '0.8.0', 'wrong versions')
    repo = 'HMarcusWH/Riemann-Encabulator-2'
    api = f"https://api.github.com/repos/{repo}"
    require(json.loads(fetch(f"{api}/git/ref/tags/{tag}"))['object']['sha'] == sha, "wrong tag")
    release = json.loads(fetch(f"{api}/releases/tags/{tag}"))
    require(release['tag_name'] == tag and release['prerelease'] and not release['draft'] and sha in release['body'], 'wrong release')
    assets = {x["name"]: x for x in release["assets"]}
    pins = {"encabulator-mcp-0.8.0.zip": server['archives']['mcp'],
            "encabulator-full-linux-x86_64-0.8.0.zip": server['archives']['full'],
            **{name: h for name, h in server['files'].items() if name.endswith(('.whl', '.tar.gz'))}}
    require(len(pins) == 4, 'wrong asset set')
    downloads = []
    for name in sorted(pins):
        url = f'https://github.com/{repo}/releases/download/{tag}/{name}'
        data = fetch(url)
        asset = assets[name]
        require(asset['browser_download_url'] == url and asset['size'] == len(data) and asset['state'] == 'uploaded', name)
        require(hashlib.sha256(data).hexdigest() == pins[name] and asset['digest'] == "sha256:" + pins[name], name)
        downloads.append({key: asset[key] for key in ('name', 'browser_download_url', 'size', 'digest')})
    rows = []
    for entry in receipt['order']:
        name, digest = entry['name'], entry['sha256']
        require(digest in release['body'], 'missing release checksum')
        index = fetch(f'https://index.crates.io/{name[:2]}/{name[2:4]}/{name}')
        record, = (r for r in map(json.loads, index.splitlines()) if r['vers'] == version)
        require(record['name'] == name and not record['yanked'] and record['cksum'] == digest, name)
        data = fetch(f'https://static.crates.io/crates/{name}/{name}-{version}.crate')
        require(hashlib.sha256(data).hexdigest() == digest, name)
        url = f'https://docs.rs/{name}/{version}/{registry.library_name(name)}/index.html'
        require(b'content="rustdoc"' in fetch(url), url)
        rows.append(dict(name=name,sha256=digest,bytes=len(data),index_checksum=record['cksum'],yanked=record['yanked'],rustdoc=url))
    require(len(rows) == 12 and {r["name"] for r in rows} == set(registry.PACKAGES), 'wrong crate list')
    return dict(commit=sha,version=version,archives=rows,published_at=release['published_at'],tag=tag,mcp_assets=downloads)

if __name__ == '__main__':
    print(json.dumps(verify(), indent=2))
