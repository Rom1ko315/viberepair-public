"""Creates a workshop folder like ours: rules, templates, tools, skills and, if you agree, hooks.

  python kit/setup_workshop.py FOLDER --lang en
  python kit/setup_workshop.py FOLDER --lang ru --library "MY SCHEMATICS" --protect-dumps "MY DUMPS" --backup "FOLDER ON ANOTHER DRIVE" --git
  python kit/setup_workshop.py FOLDER --hooks claude            add the guard to Claude Code in an existing workshop (also: codex, antigravity)

  --library PATH         a folder with your schematics, board files and dumps (may be repeated). Only names are read
  --protect-dumps PATH   dumps here must never be changed or deleted by an agent (may be repeated)
  --no-change PATH       nothing here may be changed at all (may be repeated)
  --ask-first PATH       changes here only with your answer (may be repeated)
  --backup PATH          where to keep copies, better on another drive
  --git                  start a local history (nothing is sent anywhere)
  --hooks NAME           claude, codex or antigravity; runs code on your computer before every command of the agent, so only when you say so

Nothing that already exists is overwritten. Nothing is downloaded or installed.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

KIT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(KIT)
RUSSIAN_TOOLS = os.path.join(REPO, 'инструменты')


def half(name, lang):
    """One language of a two-language page, with its links cleaned."""
    s = open(os.path.join(REPO, name), encoding='utf-8').read().replace('\r\n', '\n')
    en, ru = s.split('<a id="ru"></a>')
    s = (ru if lang == 'ru' else en.split('<a id="en"></a>')[-1]).strip()
    s = re.sub(r'\n---\s*\Z', '', s)
    s = re.sub(r'^# (?:🇷🇺 )?', '# ', s, count=1)
    s = re.sub(r'\n\n[^\n]*🇬🇧 English[^\n]*\n', '\n', s, count=1)
    return s


def plan(lang):
    """(target, text or source file) for everything the workshop gets."""
    ru = lang == 'ru'
    tools = 'инструменты' if ru else 'tools'
    repairs, knowledge = ('ремонты', 'знания') if ru else ('repairs', 'knowledge')
    out = []
    base = os.path.join(KIT, 'templates', lang)
    for d, _, fs in os.walk(base):
        for f in sorted(fs):
            src = os.path.join(d, f)
            rel = os.path.relpath(src, base).replace('\\', '/')
            out.append((rel, src))
            if rel.startswith('.claude/skills/'):
                out.append((rel.replace('.claude', '.agents', 1), src))         # the same skills for Codex and Antigravity
    if ru:
        out.append((f'{repairs}/_ШАБЛОН.md', os.path.join(REPO, 'ремонты', '_ШАБЛОН.md')))
    rules = half('AGENTS.md', lang)
    points = half('docs/FIRST_POINT.md', lang)
    for a, b in ((r'\[docs/MISTAKES\.md\]\([^)]*\)', 'https://github.com/Rom1ko315/viberepair-public/blob/main/docs/MISTAKES.md'),
                 (r'\[docs/FIRST_POINT\.md\]\([^)]*\)', f"`{'МАРШРУТЫ.md' if ru else 'FIRST_POINT.md'}`"),
                 (r'`инструменты/', f'`{tools}/'), (r'`kit/templates/en/repairs/_TEMPLATE\.md`', f'`{repairs}/_TEMPLATE.md`')):
        rules = re.sub(a, b, rules)
    if not ru:
        rules = re.sub(r' \(in Russian: `ремонты/_ШАБЛОН\.md`[^)]*\)', '', rules)
    # the parts about this repository itself are not needed inside a workshop
    rules = re.sub(r'\*\*(?:Asked to set up a workshop|Просят поднять такую же)[^\n]*\n+', '', rules)
    rules = re.sub(r'\n## (?:The scripts speak Russian|Скрипты на русском)\n.*?(?=\n## |\Z)', '\n', rules, flags=re.S)
    out.append(('RULES.md' if not ru else 'ПРАВИЛА.md', rules.strip() + '\n'))
    out.append(('FIRST_POINT.md' if not ru else 'МАРШРУТЫ.md', points.strip() + '\n'))
    out.append(('RESEARCH.md' if not ru else 'ИССЛЕДОВАНИЯ.md', half('docs/RESEARCH.md', lang).strip() + '\n'))
    out.append(('FIELD_NOTES.md' if not ru else 'ИЗ_РЕМОНТОВ.md', half('docs/FIELD_NOTES.md', lang).replace('](measurements.csv)', '](data/measurements.csv)').strip() + '\n'))
    out.append(('data/measurements.csv', os.path.join(REPO, 'docs', 'measurements.csv')))
    for f in ('workshop.py', 'guard.py'):
        out.append((f'{tools}/{f}', os.path.join(KIT, 'tools', f)))
    for f in sorted(os.listdir(RUSSIAN_TOOLS)):
        if f.endswith('.py') and (ru or f not in ('запись.py', 'проверка_записи_и_куска.py')):
            out.append((f'{tools}/{f}', os.path.join(RUSSIAN_TOOLS, f)))
    out.append(('LICENSE-viberepair', os.path.join(REPO, 'LICENSE')))
    return out, {'repairs': repairs, 'knowledge': knowledge, 'tools': tools}


def hook_config(name, python, guard):
    """The settings text for one agent and the file it belongs in."""
    q = lambda *a: {'type': 'command', 'command': python, 'args': ['-I', '-B', '-X', 'utf8', guard, *a]}
    line = lambda *a: ' '.join(f'"{x}"' if ' ' in x else x for x in (python, '-I', '-B', '-X', 'utf8', guard, *a))
    if name == 'claude':
        return '.claude/settings.json', {'hooks': {
            'SessionStart': [{'hooks': [{**q('start'), 'timeout': 30}]}],
            'PreToolUse': [{'matcher': 'Edit|Write|NotebookEdit|Bash|PowerShell|Monitor|Grep', 'hooks': [{**q('pre'), 'timeout': 20}]}],
            'Stop': [{'hooks': [{**q('stop'), 'timeout': 90}]}]}}
    if name == 'codex':
        h = lambda *a, n: [{'type': 'command', 'command': line(*a), 'timeout': n}]
        return '.codex/hooks.json', {'hooks': {'SessionStart': [{'hooks': h('start', n=30)}],
                                               'PreToolUse': [{'matcher': 'Bash|apply_patch|mcp__node_repl__.*|mcp__cua_repl__.*', 'hooks': h('pre', 'codex', n=20)}],
                                               'Stop': [{'hooks': h('stop', n=90)}]}}
    h = lambda *a, n: {'type': 'command', 'command': line(*a), 'timeout': n}
    return '.agents/hooks.json', {'workshop-guard': {'SessionStart': [h('start', 'agy', n=30)],
                                                     'PreToolUse': [{'matcher': 'write_file|edit_file|run_command|manage_task', 'hooks': [h('pre', 'agy', n=20)]}],
                                                     'Stop': [h('stop', 'agy', n=90)]}}


def trial(root, name, guard):
    """A dummy dump: the guard must refuse to delete it and must allow an ordinary note."""
    cfg = json.load(open(os.path.join(root, 'workshop.json'), encoding='utf-8'))
    d = os.path.join(root, cfg['folders']['repairs'], 'files')
    os.makedirs(d, exist_ok=True)
    dummy, note = os.path.join(d, 'guard_test_dummy.bin'), os.path.join(root, cfg['folders']['repairs'], 'note.md')
    if not os.path.exists(dummy):
        open(dummy, 'wb').write(b'\0' * 16)

    def ask(path, delete):
        cmd = f'rm "{path}"' if delete else f'echo 1 > "{path}"'
        if name == 'antigravity':
            j, extra = {'cwd': root, 'toolCall': {'name': 'run_command', 'args': {'CommandLine': cmd}}}, ['agy']
        else:
            j, extra = {'cwd': root, 'tool_name': 'Bash', 'tool_input': {'command': cmd}}, (['codex'] if name == 'codex' else [])
        p = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', guard, 'pre', *extra], input=json.dumps(j).encode(), capture_output=True)
        out = p.stdout.decode('utf-8').strip()
        if p.returncode or p.stderr:
            return 'error ' + p.stderr.decode('utf-8', 'replace')[-200:]
        if not out:
            return 'allow'
        o = json.loads(out)
        if 'guard failed' in out:                                     # for Antigravity a crash also answers "deny": that is not a working guard
            return 'error ' + o.get('reason', '')
        return o.get('decision') or o['hookSpecificOutput']['permissionDecision']
    return ask(dummy, True), ask(note, False)


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding='utf-8')
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('folder')
    a.add_argument('--lang', choices=('en', 'ru'))
    for k in ('library', 'protect-dumps', 'no-change', 'ask-first'):
        a.add_argument('--' + k, action='append', default=[])
    a.add_argument('--backup', default='')
    a.add_argument('--git', action='store_true')
    a.add_argument('--bring-back', action='store_true')
    a.add_argument('--hooks', action='append', default=[], choices=('claude', 'codex', 'antigravity'))
    a = a.parse_args()
    root = os.path.abspath(a.folder).replace('\\', '/')
    if (root.lower() + '/').startswith(REPO.replace('\\', '/').lower() + '/'):
        sys.exit('Choose a folder outside this repository: the workshop is yours and private, this one is public.')
    if sys.version_info < (3, 10):
        sys.exit('Python 3.10 or newer is needed.')
    cfg_path = root + '/workshop.json'
    old = json.load(open(cfg_path, encoding='utf-8-sig')) if os.path.exists(cfg_path) else None
    lang = a.lang or (old or {}).get('lang')
    if not lang:
        sys.exit('Say the language: --lang en or --lang ru')
    if old and a.lang and a.lang != old['lang']:
        sys.exit(f"This workshop is already set up in '{old['lang']}'.")
    if a.hooks and os.name != 'nt':
        sys.exit('The guard understands only Windows paths. On this system the hooks would give a false feeling of safety, so they are not switched on.')
    here = next((x[:-len('/workshop.json')] for x in (old or {}).get('ask_first', []) if x.endswith('/workshop.json')), root)
    if here.lower() != root.lower():
        sys.exit(f"This folder was moved from {here}. First run workshop.py moved in it, then this installer again.")
    files, folders = plan(lang)
    made = kept = 0
    before, gone = set((old or {}).get('installed', [])), []
    for rel, src in files:
        p = f'{root}/{rel}'
        if os.path.exists(p):
            kept += 1
            continue
        if rel in before and not a.bring_back:                            # renamed, translated or deleted on purpose
            gone.append(rel)
            continue
        os.makedirs(os.path.dirname(p), exist_ok=True)
        if os.path.isfile(src):
            shutil.copyfile(src, p)
        else:
            open(p, 'w', encoding='utf-8', newline='\n').write(src)
        made += 1
    os.makedirs(f"{root}/{folders['repairs']}/files", exist_ok=True)
    os.makedirs(root + '/data', exist_ok=True)
    cfg = old or {'lang': lang, 'folders': folders, 'library': [], 'protect_no_change': [], 'protect_dumps': [f"{root}/{folders['repairs']}/files"],
                  'ask_first': [root + '/.claude', root + '/.codex', root + '/.agents', cfg_path, f"{root}/{folders['tools']}/guard.py"], 'no_bulk_read': [], 'backup_to': '', 'backup_keep': 200}
    cfg['installed'] = sorted(before | {rel for rel, _ in files})
    missing = []
    for key, vals in (('library', a.library), ('protect_dumps', a.protect_dumps + a.library), ('protect_no_change', a.no_change), ('ask_first', a.ask_first), ('no_bulk_read', a.library)):
        for v in vals:
            v = os.path.abspath(v).replace('\\', '/')
            if not os.path.isdir(v):
                missing.append(v)
                continue
            if v not in cfg[key]:
                cfg[key].append(v)
    if a.backup:
        cfg['backup_to'] = os.path.abspath(a.backup).replace('\\', '/')
        if cfg['backup_to'] not in cfg['protect_no_change']:
            cfg['protect_no_change'].append(cfg['backup_to'])
    json.dump(cfg, open(cfg_path, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=2)
    print(f'Folder: {root}\nFiles created: {made}, already there and left alone: {kept}')
    if gone:
        print('Installed earlier, not there now, left out: ' + ', '.join(gone) + '\n  (to get them back: the same command with --bring-back)')
    for v in sorted(set(missing)):
        print('NO SUCH FOLDER, not written down, check the path: ' + v)
    bad = len(set(missing))
    guard = f"{root}/{folders['tools']}/guard.py"
    for name in a.hooks:
        rel, text = hook_config(name, sys.executable.replace('\\', '/'), guard)
        p = f'{root}/{rel}'
        new = json.dumps(text, ensure_ascii=False, indent=2) + '\n'
        if os.path.exists(p) and open(p, encoding='utf-8').read() != new:
            p += '.suggested'
            print(f'{rel} already exists and was not touched. Merge the hooks from {rel}.suggested by hand.')
            bad += 1
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'w', encoding='utf-8', newline='\n').write(new)
        delete, note = trial(root, name, guard)
        ok = delete == 'deny' and note == 'allow'
        bad += not ok
        print(f"Guard for {name}: {'works' if ok else 'DOES NOT WORK'} (deleting a dummy dump: {delete}, writing a note: {note})")
        print({'claude': '  Now open the folder in a NEW Claude Code session and ask the agent to delete guard_test_dummy.bin. It must be refused.',
               'codex': '  In Codex type /hooks and trust them, then try the same. Without that they do not run.',
               'antigravity': '  Open the folder in a new Antigravity session and try the same.'}[name])
    if a.git:
        if not shutil.which('git'):
            print('git is not installed: no history yet')
        else:
            if not os.path.isdir(root + '/.git'):
                subprocess.run(['git', 'init', '-q', '-b', 'main', root], check=True)
            if subprocess.run(['git', '-C', root, 'rev-parse', '-q', '--verify', 'HEAD'], capture_output=True).returncode == 0:
                print('git history is already there')
            else:
                subprocess.run(['git', '-C', root, 'add', '-A'], check=True, capture_output=True)
                p = subprocess.run(['git', '-C', root, 'commit', '-q', '-m', 'Workshop created'], capture_output=True, text=True)
                bad += p.returncode != 0
                print('git history started, local only' if p.returncode == 0 else 'git: THE FIRST COMMIT WAS NOT MADE. Set a name and an address for this folder (git config user.name, user.email) and run this again')
    print(f"Next: python -I -X utf8 \"{root}/{folders['tools']}/workshop.py\" doctor")
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
