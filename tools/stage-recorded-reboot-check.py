"""Package reporting-only launcher; keep installed runtime and original ZIP unchanged."""
import hashlib
import json
from pathlib import Path
import zipfile

root = Path(__file__).resolve().parents[1]
original = root / 'dist/KscPhase1-ServiceHttpsTest.zip'
assert hashlib.sha256(original.read_bytes()).hexdigest() == 'f5454969befbc8db4778a4fc04d0c12a8df301e3c29a6fe0f338aaec3b923292'
with zipfile.ZipFile(original) as source:
    manifest_hash = hashlib.sha256(source.read('LIFECYCLE_FILES.json')).hexdigest()
assert manifest_hash in (root / 'deployment/record-reboot-check.ps1').read_text()
names = ('record-reboot-check.ps1', 'Run-Recorded-Reboot-Check.bat', 'RECORDED_REBOOT_CHECK_README.md')
output = root / 'dist/KscPhase1-RecordedRebootCheck.zip'
with zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED) as archive:
    for name in names:
        archive.write(root / 'deployment' / name, name)
with zipfile.ZipFile(output) as archive:
    assert archive.testzip() is None
    assert set(archive.namelist()) == set(names)
    assert all(archive.read(name) == (root / 'deployment' / name).read_bytes() for name in names)
record = {'file': str(output), 'bytes': output.stat().st_size,
          'sha256': hashlib.sha256(output.read_bytes()).hexdigest(),
          'scope': 'Reporting-only launcher for existing candidate; no runtime rebuild or native acceptance',
          'originalPackageUnchanged': True, 'phase1Complete': False}
(root / 'docs/RECORDED_REBOOT_CHECK_PACKAGE.json').write_text(json.dumps(record, indent=2), encoding='utf-8')
print(json.dumps(record, indent=2))
