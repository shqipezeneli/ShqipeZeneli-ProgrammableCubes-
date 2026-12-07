"""Archive new experiment code versions without touching original project files."""
from pathlib import Path
from datetime import datetime,timezone
import uuid,hashlib,json


def snapshot(destination_root,source_directory=None):
    root=Path(destination_root).resolve()
    source=Path(source_directory or Path(__file__).resolve().parent).resolve()
    folder=root/'code_versions'/(datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8])
    folder.mkdir(parents=True,exist_ok=False);files={}
    for path in sorted(source.glob('*.py')):
        data=path.read_bytes()
        with (folder/path.name).open('xb') as stream:stream.write(data)
        files[path.name]=hashlib.sha256(data).hexdigest()
    report=dict(created_utc=datetime.now(timezone.utc).isoformat(),source_files_sha256=files,
        scope='Snapshot of experiment Python source files on disk at this point; original simulator and datasets are unchanged.')
    with (folder/'manifest.json').open('x',encoding='utf-8') as stream:json.dump(report,stream,indent=2)
    return folder


if __name__=='__main__':print(snapshot(Path(__file__).resolve().parent))
