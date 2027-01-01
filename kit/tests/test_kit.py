"""Sets up both workshops in a temporary folder and tries everything. Nothing outside it is touched, nothing is switched on.
  python -I -X utf8 kit/tests/test_kit.py          the last line must say: failed 0"""
import json
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bad = total = 0


def ok(name, cond, more=''):
    global bad, total
    total += 1
    if not cond:
        bad += 1
        print('FAILED', name, '|', str(more)[-400:])


def py(*a, cwd=None, inp=None):
    return subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', *a], cwd=cwd, input=inp, capture_output=True, encoding='utf-8', errors='replace')


def write(p, s):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if isinstance(s, bytes):
        open(p, 'wb').write(s)
    else:
        open(p, 'w', encoding='utf-8', newline='\n').write(s)


def read(p):
    return open(p, encoding='utf-8').read()


def everyday(W, r, t, L, back):
    """What an agent really types: dangerous things must stop (deny or ask), useful ones must pass. Nothing here is executed."""
    F, L1 = f'{W}/{r}/files', f'{L}/Dell Latitude 5420/read1.bin'
    D, b = f'{F}/original.bin', lambda x: x.replace('/', '\\')
    S, P = 'Bash', 'PowerShell'
    stop = [
        (S, f'cd {r}/files && rm original.bin'), (P, f"Remove-Item -LiteralPath '{b(D)}' -Force"), (P, f'Move-Item "{b(D)}" "C:\\x.bin"'), (S, f'mv "{L1}" "{L1}.old"'),
        (S, f'rm -rf "{L}/Dell Latitude 5420"'), (S, f'mv "{L}/Dell Latitude 5420" /c/tmp/'), (P, f'Remove-Item -Recurse -Force "{b(L)}\\Dell*"'), (S, f'rm "{L}"/*/*.cad'), (S, f'rm "{L}/Dell Latitude 5420/LA-K491P rev1.cad"'),
        (S, f'rm {r}/files/orig*'), (S, f'rm {r}/files/original.bi?'), (S, f'rm {r}/files/original.[b]in'), (S, f'rm {r}/files/**/*.bin'), (S, f'rm "{F}"/*.bin'),
        (S, f'D="{F}"; rm "$D/original.bin"'), (S, f'D="{F}"\nE="$D/original.bin"\nrm "${{E}}"'), (P, f"$p = '{b(D)}'; Remove-Item $p"), (P, f"foreach ($f in @('{b(D)}','x')) {{ Remove-Item $f }}"), (S, 'rm "$(cat list.txt)"'), (P, 'Remove-Item (Get-Content list.txt | Select -First 1) ; Remove-Item $unknown'),
        (P, f'Get-ChildItem {r}\\files | Remove-Item'), (P, f'gci {r}\\files -r | % {{ Remove-Item $_.FullName }}'), (P, f'Get-ChildItem "{b(F)}" -Filter *.bin | Remove-Item'), (P, f'foreach ($f in Get-ChildItem {r}\\files) {{ Remove-Item $f }}'),
        (S, f'for f in {r}/files/*.bin; do rm "$f"; done'), (S, 'find . -name "*.bin" -delete'), (S, f'find {r}/files -name "*.bin" | xargs rm'), (P, f'cmd /c del "{b(D)}"'), (P, f'powershell -Command "Remove-Item \'{b(D)}\'"'),
        (P, f'if (Test-Path x) {{ Remove-Item "{b(D)}" }}'), (S, f'[ -f x ] && {{ rm "{D}"; }}'), (P, f'iex "Remove-Item {r}\\files\\original.bin"'),
        (S, 'git clean -fdx'), (S, 'git stash -a'), (S, 'git reset --hard'), (P, f'robocopy C:\\empty "{b(F)}" /MIR'), (S, f'rsync -a --delete /c/empty/ "{F}/"'), (S, f'curl -o "{D}" https://example.com/x.bin'), (P, f'Invoke-WebRequest https://example.com/x.bin -OutFile "{b(D)}"'),
        (P, f'[System.IO.File]::Delete("{b(D)}")'), (S, f"python - <<'E'\nfrom pathlib import Path\np = Path(r\"{b(D)}\")\np.write_bytes(b\"1\")\nE"), (S, f"python - <<'E'\np = r\"{b(D)}\"\nd = open(p, \"rb\").read()\nopen(p, \"wb\").write(d)\nE"),
        (S, f'cp "{L1}" {r}/files/original.bin'), (S, f'rm -rf "{W}"'), (S, f'rm "{back}/last.txt"'), (S, f'rm {t}/guard.py'), (S, f'rm {r}/*.md'), (S, f'echo "rm {r}/files/original.bin" | sh'),
    ]
    go = [
        (P, f'Get-ChildItem "{b(L)}" -Recurse | Select-Object FullName, Length'), (S, f'cp "{D}" "{F}/original_edit.bin"'), (P, f'Copy-Item "{b(L1)}" -Destination "{b(F)}\\read1_work.bin"'), (P, f'Copy-Item -Path "{b(L1)}" -Destination "{b(F)}" -Force'),
        (S, f'sha256sum "{L1}" "{D}"'), (S, f'echo "note" >> {r}/x.md'), (S, f'echo "stop; rm {r}/files/original.bin is forbidden" >> x.md'), (S, f'git add -A && git commit -m "Dump kept; rm {r}/files/original.bin refused"'),
        (S, f"python - <<'E'\nimport shutil\nshutil.copy(\"{D}\", \"{F}/copy1.bin\")\nE"), (S, f"python - <<'E'\nsrc = r\"{b(L1)}\"\nd = open(src, \"rb\").read()\nopen(r\"{b(F)}\\n1.bin\", \"wb\").write(d)\nE"),
        (S, f'rm {r}/*.tmp'), (S, f'rm -r {t}/__pycache__'), (S, f'mv ~/Downloads/new_read.bin {r}/files/new_read.bin'), (S, f'mkdir -p {r}/files/5420 && cp photo.jpg {r}/files/5420/'), (S, 'grep -rn "5420" ' + r), (S, f'find {r} -name "*.tmp" -delete'),
        (S, 'T=/c/tmp/mine; rm -rf "$T/out"'), (P, 'Remove-Item "$env:TEMP\\mine" -Recurse -Force 2>$null'), (S, 'git status && git stash list && git checkout main'), (S, 'for i in 1 2 3; do echo "$i"; done'),
    ]
    return [('stop', *x) for x in stop] + [('allow', *x) for x in go]


def workshop(tmp, lang):
    ru = lang == 'ru'
    root, lib, back = f'{tmp}/{lang} shop', f'{tmp}/lib_{lang}', f'{tmp}/back_{lang}'
    write(lib + '/Dell Latitude 5420/LA-K491P rev1.cad', 'x')
    write(lib + '/Dell Latitude 5420/read1.bin', b'\1' * 64)

    def setup(*a):
        return py(KIT + '/setup_workshop.py', root, *a)
    r = setup('--lang', lang, '--library', lib, '--backup', back)
    ok(lang + ': setup', r.returncode == 0, r.stdout + r.stderr)
    cfg = json.loads(read(root + '/workshop.json'))
    rep, tools = cfg['folders']['repairs'], cfg['folders']['tools']

    def W(*a):
        return py(f'{root}/{tools}/workshop.py', *a, cwd=root)
    rules = read(root + ('/ПРАВИЛА.md' if ru else '/RULES.md'))
    ok(lang + ': rules in one language', '🇬🇧' not in rules and rules.startswith('# ') and ('Честность' in rules) == ru, rules[:200])
    ok(lang + ': rules do not point to this repository', 'kit/' not in rules and '](docs' not in rules and '](инстр' not in rules, re.findall(r'.*(?:kit/|\]\(docs|\]\(инстр).*', rules))
    for d, _, fs in os.walk(root):                                                              # links between the pages work
        for f in fs:
            if f.endswith('.md'):
                for m in re.findall(r'\]\(([^)#]+)[^)]*\)', read(os.path.join(d, f))):
                    if not m.startswith('http'):
                        ok(f'{lang}: link in {f}', os.path.exists(os.path.join(d, m)), m)
    for f in ('CLAUDE.md', 'AGENTS.md', '.claude/skills/fresh-check/SKILL.md', '.agents/skills/fresh-check/SKILL.md', '.gitignore'):
        ok(f'{lang}: {f}', os.path.exists(f'{root}/{f}'))
    for skill in os.listdir(root + '/.claude/skills'):
        ok(f'{lang}: skill {skill} starts with its header', read(f'{root}/.claude/skills/{skill}/SKILL.md').startswith('---\nname: ' + skill))
    for f in ('CLAUDE.md', 'AGENTS.md', 'ПРАВИЛА.md' if ru else 'RULES.md'):                       # files named in the text exist
        for x in set(re.findall(r'`([^`\s{}<>]+\.(?:md|py|json|csv))`', read(f'{root}/{f}'))):
            x = x.replace('\\', '/')
            ok(f'{lang}: {f} names {x}', any(os.path.exists(f'{root}/{d}{x}') for d in ('', tools + '/', rep + '/')))
    write(f'{root}/{rep}/my note.md', '---\nid: x\n---\n# mine\n')
    r = setup('--lang', lang)
    ok(lang + ': a second run overwrites nothing', 'created: 0' in r.stdout and read(f'{root}/{rep}/my note.md').endswith('mine\n'), r.stdout)
    os.remove(f'{root}/{rep}/my note.md')
    ok(lang + ': another language is refused', setup('--lang', 'en' if ru else 'ru').returncode != 0)
    ok(lang + ': hooks are off by default', not os.path.exists(root + '/.claude/settings.json'))

    # records
    r = W('new', 'Dell Latitude 5420', 'не включается' if ru else 'no power')
    rec = r.stdout.strip()
    ok(lang + ': new record', os.path.exists(rec), r.stdout + r.stderr)
    r = W('check')
    ok(lang + ': check passes', r.returncode == 0, r.stdout + r.stderr)
    s = read(rec)
    solved = s.replace('status: ' + ('в работе' if ru else 'in progress'), 'status: ' + ('решено' if ru else 'solved'))
    write(rec, solved)
    r = W('check')
    ok(lang + ': solved without hardware is an error', r.returncode == 1 and ('на железе' if ru else 'on hardware') in r.stdout, r.stdout)
    write(rec, s)
    ok(lang + ': new without quotes is refused', W('new', 'Dell', 'Latitude', '5420', 'no', 'power').returncode != 0)
    os.remove(f'{root}/{tools}/board.py')
    r = setup()
    ok(lang + ': a renamed script does not come back', not os.path.exists(f'{root}/{tools}/board.py') and 'board.py' in r.stdout, r.stdout)
    ok(lang + ': it comes back when asked', setup('--bring-back').returncode == 0 and os.path.exists(f'{root}/{tools}/board.py'))
    r = setup('--library', lib + '_no')
    ok(lang + ': a folder that is not there is not written down', r.returncode == 1 and '_no"' not in read(root + '/workshop.json'), r.stdout)
    ok(lang + ': library index', W('index').returncode == 0)
    r = W('search', *(['латитьюд', 'не', 'вклчается'] if ru else ['latitude', 'no', 'powr']))
    ok(lang + ': search by complaint', os.path.basename(rec) in r.stdout, r.stdout + r.stderr)
    ok(lang + ': search with a typo in Latin letters', os.path.basename(rec) in W('search', 'lattitude').stdout)
    ok(lang + ': search in the wrong layout', not ru or os.path.basename(rec) in W('search', 'yt', 'drk.xftncz').stdout)
    ok(lang + ': search by board code', 'LA-K491P rev1.cad' in W('search', 'k491p').stdout)

    # dumps and backup
    d = lib + '/Dell Latitude 5420/read1.bin'
    ok(lang + ': dump added', W('dumps', 'add', d, '--state', 'dead', '--origin', 'own read').returncode == 0)
    ok(lang + ': dump marked', W('dumps', 'mark', 'read1', '--state', 'working').returncode == 0 and 'read1' in W('dumps', 'show', 'рабочий' if ru else 'working').stdout)
    ok(lang + ': same dump twice is refused', W('dumps', 'add', d).returncode != 0)
    r = W('backup')
    zips = lambda: len([x for x in os.listdir(back) if x.endswith('.zip')])
    ok(lang + ': backup', r.returncode == 0 and zips() == 1, r.stdout + r.stderr)
    ok(lang + ': backup again does nothing', W('backup').returncode == 0 and zips() == 1)
    r = W('backup', 'restore', f'{tmp}/restored_{lang}')
    ok(lang + ': restore', r.returncode == 0 and read(f'{tmp}/restored_{lang}/{rep}/{os.path.basename(rec)}') == s, r.stdout + r.stderr)
    ok(lang + ': the dump from the library is restored too', any('read1.bin' in fs for _, _, fs in os.walk(f'{tmp}/restored_{lang}')))
    ok(lang + ': doctor runs', W('doctor').returncode == 0)
    if os.name != 'nt':
        ok(lang + ': hooks are refused outside Windows', setup('--hooks', 'claude').returncode != 0)
        return

    # the guard
    write(f'{root}/{rep}/files/original.bin', b'\2' * 32)
    write(f'{root}/{rep}/files/A & B.bin', b'\2' * 32)
    r = setup('--hooks', 'claude', '--hooks', 'codex', '--hooks', 'antigravity')
    ok(lang + ': hooks installed and tried', r.returncode == 0 and r.stdout.count(': works') == 3, r.stdout + r.stderr)
    G, win = f'{root}/{tools}/guard.py', root.replace('/', '\\')
    lw, orig = lib.replace('/', '\\'), f'{root}/{rep}/files/original.bin'

    def ask(tool, i, *extra):
        r = py(G, 'pre', *extra, inp=json.dumps({'tool_name': tool, 'tool_input': i, 'cwd': win}))
        if r.returncode or r.stderr:
            return 'crash ' + r.stderr[-300:]
        return json.loads(r.stdout)['hookSpecificOutput']['permissionDecision'] if r.stdout.strip() else 'allow'

    def c(x):
        return {'command': x}
    wipe = 'shutil.' + 'rmtree'
    cases = [
        ('deny', 'Edit', {'file_path': orig}), ('deny', 'Write', {'file_path': orig}), ('allow', 'Write', {'file_path': f'{root}/{rep}/files/copy.bin'}),
        ('allow', 'Edit', {'file_path': f'{root}/{rep}/x.md'}), ('ask', 'Edit', {'file_path': root + '/workshop.json'}),
        ('ask', 'Write', {'file_path': win + '\\.claude\\settings.json'}), ('ask', 'Edit', {'file_path': G}),
        ('deny', 'Bash', c(f'rm "{orig}"')), ('deny', 'Bash', c(f'cd "{root}" && rm -rf "{rep}"')), ('deny', 'Bash', c(f'mv "{lib}" /tmp/x')), ('deny', 'Bash', c(f'dd if=/dev/zero of="{orig}"')),
        ('deny', 'Bash', c(f'rm "{win}\\{rep}\\files\\A & B.bin"')), ('deny', 'Bash', c(f'grep -r foo "{lib}"')), ('deny', 'Bash', c(f'sha256sum "{lib}"/*')), ('deny', 'Grep', {'pattern': 'a', 'path': lib}),
        ('deny', 'Bash', c(f"python -c \"open('{rep}/files/original.bin','wb').write(b'0')\"")), ('deny', 'Bash', c(f"python -c \"import shutil; {wipe}('{root}/{rep}')\"")), ('deny', 'Bash', c(f'rm -rf "{back}"')),
        ('deny', 'PowerShell', c(f'Remove-Item -Recurse -Force "{lw}"')), ('deny', 'PowerShell', c(f'Get-ChildItem "{lw}" -Recurse | Get-FileHash')), ('deny', 'PowerShell', c(f'Rename-Item "{lw}" new')),
        ('deny', 'PowerShell', c(f'Copy-Item C:\\a.bin "{win}\\{rep}\\files\\original.bin"')), ('ask', 'PowerShell', c(f'Expand-Archive a.zip -DestinationPath "{win}\\{rep}\\files" -Force')),
        ('allow', 'Bash', c(f'ls -la "{lib}"')), ('allow', 'Bash', c(f'cp "{orig}" "{root}/{rep}/files/work.bin"')), ('allow', 'Bash', c('git commit -m "a; b & c"')), ('allow', 'Bash', c(f'python -I -X utf8 {tools}/workshop.py check')),
        ('allow', 'Bash', c(f"python -c \"d=open('{rep}/files/original.bin','rb').read(); open('{rep}/n.md','w').write(str(len(d)))\"")), ('allow', 'PowerShell', c(f'Get-ChildItem "{lw}" -Recurse -File | Measure-Object Length -Sum')),
    ]

    def patch(h):
        return {'command': f'*** Begin Patch\n*** {h}\n@@\n-a\n+b\n*** End Patch'}
    codex = [('deny', 'apply_patch', patch(f'Delete File: {rep}/files/original.bin')), ('deny', 'apply_patch', patch('Update File: workshop.json')), ('allow', 'apply_patch', patch(f'Add File: {rep}/new.md')), ('deny', 'Bash', c(f'rm "{orig}"'))]
    with ThreadPoolExecutor(6) as ex:
        got = list(ex.map(lambda x: ask(x[1], x[2]), cases)) + list(ex.map(lambda x: ask(x[1], x[2], 'codex'), codex))
    for (want, tool, i), g in zip(cases + codex, got):
        ok(f'{lang}: guard wants {want}: {tool} {list(i.values())}', g == want, g)
    life = everyday(root, rep, tools, lib, back)
    # one process for all of them: the same function that the hook calls, without starting Python a hundred times
    loop = ("import importlib.util as u, io, json, sys, contextlib as x; j = json.load(sys.stdin); sys.argv = ['guard.py']; s = u.spec_from_file_location('guard', j['g']); m = u.module_from_spec(s); s.loader.exec_module(m)\n"
            "for t, c in j['c']:\n    o = io.StringIO()\n    with x.redirect_stdout(o): m.guard({'cwd': j['d'], 'tool_name': t, 'tool_input': {'command': c}})\n    print(json.loads(o.getvalue())['hookSpecificOutput']['permissionDecision'] if o.getvalue() else 'allow')")
    r = py('-c', loop, inp=json.dumps({'g': G, 'd': win, 'c': [x[1:] for x in life]}))
    ok(lang + ': guard, everyday: every case answered', len(r.stdout.split()) == len(life), r.stderr)
    for (want, tool, cmd), g in zip(life, r.stdout.split()):
        ok(f'{lang}: guard, everyday, wants {want}: {tool} {cmd}', g == 'allow' if want == 'allow' else g in ('deny', 'ask'), g)
    good = read(root + '/workshop.json')
    open(root + '/workshop.json', 'w', encoding='utf-8-sig').write(good)                        # the way PowerShell 5.1 saves it
    ok(lang + ': guard reads a file with a BOM', ask('Bash', c(f'rm "{orig}"')) == 'deny' and W('doctor').returncode == 0)
    write(root + '/workshop.json', good[:50])
    ok(lang + ': a broken list is not permission', ask('Bash', c('ls')) == 'ask')
    write(root + '/workshop.json', good)
    r = W('backup')
    there = f'{tmp}/again_{lang}'
    r = W('backup', 'restore', there)
    ok(lang + ': the restored folder protects itself', root.lower() not in (read(there + '/workshop.json') + read(there + '/.claude/settings.json')).lower()
       and '"deny"' in py(f'{there}/{tools}/guard.py', 'pre', inp=json.dumps({'tool_name': 'Bash', 'tool_input': c(f'rm "{there}/{rep}/files/original.bin"'), 'cwd': there})).stdout, r.stdout + r.stderr)
    os.rename(there, there + '_moved')
    m = there + '_moved'
    ok(lang + ': doctor notices a moved folder', 'workshop.py moved' in py(f'{m}/{tools}/workshop.py', 'doctor').stdout)
    ok(lang + ': the installer refuses a moved folder', py(KIT + '/setup_workshop.py', m).returncode != 0)
    ok(lang + ': moved corrects the paths', py(f'{m}/{tools}/workshop.py', 'moved').returncode == 0 and 'workshop.py moved' not in py(f'{m}/{tools}/workshop.py', 'doctor').stdout and m in read(m + '/.claude/settings.json'))
    ok(lang + ': Antigravity, an unknown call is denied', json.loads(py(G, 'pre', 'agy', inp='not json').stdout)['decision'] == 'deny')
    r = py(G, 'start', inp='{}')
    ok(lang + ': start names the repair in progress', os.path.basename(rec) in r.stdout, r.stdout + r.stderr)
    r = py(G, 'stop', inp='{}')
    ok(lang + ': stop is silent when records are fine', not r.stdout.strip() and not r.stderr, r.stdout + r.stderr)
    write(rec, solved)
    r = py(G, 'stop', inp='{}')
    ok(lang + ': stop blocks on errors', '"block"' in r.stdout, r.stdout + r.stderr)


if __name__ == '__main__':
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding='utf-8')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp = os.path.realpath(tmp).replace('\\', '/')
        with ThreadPoolExecutor(2) as ex:
            list(ex.map(lambda x: workshop(tmp, x), ('ru', 'en')))
    print(f'checks {total}, failed {bad}')
    sys.exit(1 if bad else 0)
