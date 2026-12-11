"""Cập nhật mã nguồn vào dự án hiện có, giữ nguyên dữ liệu và môi trường ảo."""
import argparse,hashlib,json,shutil,sys
from datetime import datetime
from pathlib import Path

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def update(source,target):
    source=source.resolve();target=target.resolve()
    if source==target:raise ValueError('Hãy giải nén bản mới vào thư mục riêng, rồi chỉ định --target tới dự án cũ.')
    if not (target/'manage.py').is_file() or not (target/'support/models.py').is_file():
        raise ValueError('Đường dẫn --target phải là thư mục dự án DoAn2 cũ chứa manage.py.')
    manifest=json.loads((source/'release_manifest.json').read_text(encoding='utf-8'))
    changes=[]
    for name,sha in manifest['files'].items():
        relative=Path(name)
        if relative.is_absolute() or '..' in relative.parts or relative.parts[0] in ['media','backups','.venv'] or name in ['db.sqlite3','.local-secret','.env']:
            raise ValueError('Đường dẫn không hợp lệ trong gói cập nhật.')
        original=source/relative;dest=target/relative
        if not original.is_file() or digest(original)!=sha:raise ValueError('Tệp nguồn không khớp gói phát hành: '+name)
        if dest.is_symlink() or any(parent.is_symlink() for parent in dest.parents if parent!=target):raise ValueError('Không ghi qua liên kết thư mục: '+name)
        if dest.exists() and not dest.is_file():raise ValueError('Đích không phải tệp: '+name)
        if not dest.exists() or digest(dest)!=sha:changes.append(relative)
    if not changes:
        print('Dự án đã có đầy đủ các tệp của bản cập nhật này.');return
    backup=target/'backups'/('ui_review_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
    backup.mkdir(parents=True)
    existing=[];added=[]
    for relative in changes:
        old=target/relative
        if old.exists():
            saved=backup/relative;saved.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(old,saved);existing.append(str(relative))
        else:added.append(str(relative))
    (backup/'manifest.json').write_text(json.dumps({'existing':existing,'new_files':added},ensure_ascii=False,indent=2),encoding='utf-8')
    try:
        for relative in changes:
            dest=target/relative;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source/relative,dest)
    except Exception:
        for name in existing:shutil.copy2(backup/name,target/name)
        for name in added:(target/name).unlink(missing_ok=True)
        raise
    print('Đã cập nhật',len(changes),'tệp mã nguồn. Sao lưu:',backup)
    print('Đã giữ nguyên CSDL, ảnh, khóa local và môi trường ảo. Tiếp tục cài requirements.txt, check và khởi động lại server.')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--target',required=True,type=Path);args=parser.parse_args()
    try:update(Path(__file__).resolve().parent,args.target)
    except Exception as exc:print('Chưa cập nhật được:',exc,file=sys.stderr);sys.exit(1)
