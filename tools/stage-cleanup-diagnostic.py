"""Data-free read-only diagnosis for the exact R2 leftovers on the spare PC."""
import hashlib
import json
from pathlib import Path
import shutil
import uuid
root=Path(__file__).resolve().parents[1]
stage=root/('dist/KscPhase1-CleanupDiagnostic-'+uuid.uuid4().hex[:12])
stage.mkdir()
files=[]
for name in ('cleanup-diagnostic.ps1','Run-Cleanup-Diagnostic.bat','CLEANUP_DIAGNOSTIC_README.md'):
    file=Path(shutil.copy2(root/'deployment'/name,stage/name))
    files.append({'path':name,'sha256':hashlib.sha256(file.read_bytes()).hexdigest()})
(stage/'FILES.json').write_text(json.dumps({'files':files},indent=2),encoding='utf8')
archive=Path(shutil.make_archive(str(root/'dist/KscPhase1-CleanupDiagnostic'),'zip',root_dir=stage))
record={'file':str(archive),'bytes':archive.stat().st_size,'sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
        'scope':'Read-only exact R2 profile/account cleanup diagnosis; writes its report only; no database or cleanup retry'}
(root/'docs/CLEANUP_DIAGNOSTIC_PACKAGE.json').write_text(json.dumps(record,indent=2),encoding='utf8')
print(json.dumps(record,indent=2))
