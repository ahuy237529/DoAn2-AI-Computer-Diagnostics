"""DoAn2 stage 7.4: audit and preview source formatting, then apply explicitly.
Run from the project root. Never formats migrations, generated assets or data.
"""
import argparse
import ast
import difflib
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if not (ROOT / 'manage.py').is_file():
    ROOT = Path.cwd().resolve()
AREAS = ('assistant_chat', 'support', 'guidance', 'config', 'templates', 'static', 'scripts')
EXT = {'.py', '.html', '.css', '.js'}
SKIP = {'migrations', '__pycache__', 'node_modules', 'doan2_ui', '.venv', 'vendor', 'dist', 'build'}
TOKEN = re.compile(r'({%.*?%}|{{.*?}}|{#.*?#})', re.S)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sources():
    for area in AREAS:
        for p in sorted((ROOT / area).rglob('*')):
            if not p.is_file() or p.is_symlink() or p.suffix not in EXT:
                continue
            if any(x in SKIP or 'backup' in x.lower() or x.startswith('.') for x in p.relative_to(ROOT).parts):
                continue
            if not p.resolve().is_relative_to(ROOT):
                continue
            if re.search(r'\.min\.|\.[0-9a-f]{8,}\.', p.name):
                continue
            if p.resolve() == Path(__file__).resolve():
                continue
            yield p


def audit(files):
    counts = defaultdict(int)
    duplicates = defaultdict(list)
    errors = []
    for p in files:
        rel = p.relative_to(ROOT).as_posix()
        counts[p.suffix] += 1
        data = p.read_bytes()
        duplicates[(p.suffix, digest(data))].append(rel)
        if p.suffix == '.py':
            try:
                ast.parse(data, filename=rel)
            except (SyntaxError, ValueError) as exc:
                errors.append(f'{rel}: {exc}')
    print('SOURCE COUNTS:', dict(counts))
    for paths in duplicates.values():
        if len(paths) > 1:
            print('IDENTICAL (review only):', ', '.join(paths))
    for p in ROOT.iterdir():
        if p.is_dir() and 'backup' in p.name.lower():
            print('BACKUP INSIDE PROJECT (review):', p.name)
    for e in errors:
        print('SYNTAX ERROR:', e)
    print('PYTHON SYNTAX:', 'FAIL' if errors else 'PASS')
    return not errors


def template_signature(text):
    # Conservative: do not allow changes to template tags or non-whitespace text.
    return ([t for t in TOKEN.findall(text)], re.sub(r'\s+', '', text))


def format_file(p, text):
    if p.suffix == '.py':
        import black
        formatted = black.format_str(text, mode=black.Mode(line_length=88))
        if ast.dump(ast.parse(text), include_attributes=False) != ast.dump(ast.parse(formatted), include_attributes=False):
            raise ValueError('Python AST changed')
        return formatted
    if p.suffix == '.html':
        # djLint runs against a temporary copy only. Skip if it changes template
        # expressions or any non-whitespace character (including HTML attributes).
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td) / p.name
            tmp.write_text(text, encoding='utf-8')
            result = subprocess.run([sys.executable, '-m', 'djlint', str(tmp), '--profile=django', '--reformat', '--indent=4'], capture_output=True, text=True, encoding='utf-8', errors='replace')
            if result.returncode not in (0, 1):
                raise ValueError('djLint failed: ' + result.stderr[:300])
            formatted = tmp.read_text(encoding='utf-8')
        if template_signature(text) != template_signature(formatted):
            raise ValueError('Template signature changed; manual review required')
        return formatted
    if p.suffix == '.css':
        import cssbeautifier
        opts = cssbeautifier.default_options()
        opts.indent_size = 4
        return cssbeautifier.beautify(text, opts)
    if p.suffix == '.js':
        import jsbeautifier
        opts = jsbeautifier.default_options()
        opts.indent_size = 4
        return jsbeautifier.beautify(text, opts)
    return text


def preview(files):
    if not audit(files):
        raise SystemExit('Fix syntax errors first.')
    dest = ROOT.parent / ('stage74_preview_' + datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
    dest.mkdir()
    changes = {}
    skipped = []
    with (dest / 'changes.diff').open('w', encoding='utf-8') as diff:
        for p in files:
            rel = p.relative_to(ROOT).as_posix()
            raw = p.read_bytes()
            try:
                text = raw.decode('utf-8-sig').replace('\r\n', '\n')
                new = format_file(p, text)
            except Exception as exc:
                skipped.append(f'{rel}: {exc}')
                continue
            if new == text:
                continue
            # Preserve BOM and dominant newline convention.
            encoded = new.replace('\n', '\r\n' if b'\r\n' in raw else '\n').encode('utf-8')
            if raw.startswith(b'\xef\xbb\xbf'):
                encoded = b'\xef\xbb\xbf' + encoded
            target = dest / 'formatted' / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(encoded)
            changes[rel] = {'before': digest(raw), 'after': digest(encoded)}
            diff.writelines(difflib.unified_diff(text.splitlines(True), new.splitlines(True), fromfile='before/'+rel, tofile='after/'+rel))
            print('PREVIEW:', rel)
    (dest / 'manifest.json').write_text(json.dumps({'root': str(ROOT), 'changes': changes}, indent=2), encoding='utf-8')
    (dest / 'skipped.txt').write_text('\n'.join(skipped), encoding='utf-8')
    print('CHANGED:', len(changes), 'SKIPPED:', len(skipped))
    print('PREVIEW FOLDER:', dest)
    print('No project files modified. Inspect changes.diff and skipped.txt.')


def apply(folder, extensions):
    folder = folder.resolve()
    manifest = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
    if Path(manifest['root']).resolve() != ROOT:
        raise SystemExit('Preview belongs to another project.')
    allowed = {p.relative_to(ROOT).as_posix(): p for p in sources()}
    batch = []
    for rel, hashes in manifest['changes'].items():
        if Path(rel).suffix not in extensions:
            continue
        if rel not in allowed:
            raise SystemExit('Unexpected path: ' + rel)
        p = allowed[rel]
        new = (folder / 'formatted' / rel).read_bytes()
        old = p.read_bytes()
        if digest(old) == hashes['after'] and digest(new) == hashes['after']:
            continue
        if digest(old) != hashes['before'] or digest(new) != hashes['after']:
            raise SystemExit('File changed since preview: ' + rel)
        batch.append((p, rel, old, new))
    if not batch:
        print('No pending changes for selected file types.')
        return
    backup = ROOT.parent / ('backup_stage74_' + datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
    backup.mkdir()
    for p, rel, old, new in batch:
        b = backup / rel
        b.parent.mkdir(parents=True, exist_ok=True)
        b.write_bytes(old)
    done = []
    try:
        for p, rel, old, new in batch:
            done.append((p, old))
            p.write_bytes(new)
    except Exception:
        for p, old in done:
            p.write_bytes(old)
        raise
    print('APPLIED:', len(batch))
    print('BACKUP:', backup)
    print('Run Django checks and regression tests now.')


def main():
    if not (ROOT / 'manage.py').is_file():
        raise SystemExit('Run from the DoAn2 project root.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['audit', 'preview', 'apply'])
    parser.add_argument('--from-preview', type=Path)
    parser.add_argument('--types', nargs='+', choices=['py', 'html', 'css', 'js'], default=['py'])
    args = parser.parse_args()
    if args.action == 'audit':
        sys.exit(0 if audit(list(sources())) else 1)
    if args.action == 'preview':
        preview(list(sources()))
    else:
        if args.from_preview is None:
            parser.error('--from-preview is required for apply')
        apply(args.from_preview, {'.'+x for x in args.types})


if __name__ == '__main__':
    main()
