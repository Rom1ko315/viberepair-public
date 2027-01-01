"""Workshop guard: hooks that stop an agent from harming dumps and records.
  guard.py pre      before every edit and command (Claude Code)
  guard.py pre codex | guard.py pre agy      the same for Codex and Antigravity
  guard.py stop     at the end of an answer: records must pass the check
  guard.py start    at the start: remind what is in progress
What is protected is listed in workshop.json. This is insurance against a slip, not a wall: it does not see
what happens inside a running program. Windows only: paths are understood the Windows way, drive letter first."""
import sys, os, re, json, glob, fnmatch, itertools, collections, subprocess
T = os.path.dirname(os.path.abspath(__file__)).replace('\\', '/'); R = os.path.dirname(T)
DUMP = re.compile(r'\.(bin|rom|fd|cap)$', re.I)
AGY = sys.argv[2:3] == ['agy']
try: CFG, BROKEN = json.load(open(R + '/workshop.json', encoding='utf-8-sig')), None
except (OSError, ValueError) as e: CFG, BROKEN = {}, e       # a broken list must not look like permission
def tr(ru, en): return ru if CFG.get('lang') == 'ru' else en
BULK = tr('массовое чтение здесь запрещено: антивирус может удалить файлы. Имена и размеры смотреть можно, содержимое - по одному файлу',
         'bulk reading is off here: an antivirus may delete files. Names and sizes are fine, contents one file at a time')
def say(**k):
    if AGY: k = to_agy(k)
    if k: print(json.dumps(k, ensure_ascii=AGY))
# ---------- Antigravity: the same decisions in another shape ----------
def from_agy(j):
    t = j.get('toolCall') or {}; a = t.get('args') or {}; n = t.get('name', '')
    if n in ('write_file', 'edit_file'):
        p = a.get('Path') or ''
        n, i = {'write_file': 'Write', 'edit_file': 'Edit'}[n], {'file_path': p[8:] if p.lower().startswith('file:///') else p}
    else: i = {'command': a.get('CommandLine') or a.get('Input') or ''}
    return {**j, 'tool_name': n, 'tool_input': i, 'outside_sandbox': bool(a.get('BypassSandbox')),'cwd': a.get('Cwd') or j.get('cwd') or R, 'stop_hook_active': j.get('continuationActive')}
def to_agy(k):
    h = k.get('hookSpecificOutput') or {}
    if h.get('hookEventName') == 'PreToolUse': return {'decision': 'force_ask' if h['permissionDecision'] == 'ask' else h['permissionDecision'], 'reason': h['permissionDecisionReason']}
    if h.get('hookEventName') == 'SessionStart': return {'injectSteps': [{'systemMessage': {'systemMessage': h['additionalContext']}}]}
    if k.get('decision') == 'block': return {'decision': 'continue', 'reason': ' '.join(filter(None, (k.get('systemMessage'), k['reason'])))}
    if k.get('systemMessage'): print(k['systemMessage'], file=sys.stderr)

# ---------- start and stop ----------
def start(j):
    solved = re.compile(r'^status: *(в работе|in progress)\s*$', re.M); d = R + '/' + CFG['folders']['repairs']
    work = [os.path.basename(f) for f in sorted(glob.glob(d + '/2*.md')) if solved.search(open(f, encoding='utf-8').read(2000))]
    note = tr('Опирайся на файлы, а не на память о переписке: журнал и открытые вопросы. Ремонты в работе: ', 'Rely on the files, not on the memory of the chat: the journal and the open list. Repairs in progress: ')
    say(hookSpecificOutput={'hookEventName': 'SessionStart', 'additionalContext': note + (', '.join(work) or tr('нет', 'none'))})
def stop(j):
    try: r = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', T + '/workshop.py', 'check'], capture_output=True, encoding='utf-8', timeout=60)
    except subprocess.TimeoutExpired: say(systemMessage=tr('проверка записей не уложилась в минуту', 'the check of the records took over a minute')); return
    if r.returncode == 0: return
    if j.get('stop_hook_active'): say(systemMessage=tr('В записях остались ошибки: workshop.py check', 'There are still errors in the records: workshop.py check'))
    else: say(decision='block', reason=tr('проверка записей нашла ошибки, исправить:', 'the check found errors in the records, fix them:') + '\n' + (r.stdout + r.stderr).strip()[-3000:])

# ---------- deciding ----------
MANY = 50000                                                          # names looked through before giving up
def strict(vs):
    """The strictest of several answers."""
    vs = [v for v in vs if v]
    return next((v for v in vs if v[0] == 'deny'), vs[0] if vs else None)
def norm(p, cwd):
    p = p.strip().strip('"\'`').replace('\\', '/'); home = os.path.expanduser('~').replace('\\', '/')
    p = re.sub(r'^(\$env:USERPROFILE|\$\{?HOME\}?|%USERPROFILE%|~)(?=/|$)', lambda m: home, p, flags=re.I)
    p = re.sub(r'^//[?.]/', '', p); p = re.sub(r'^/(?:cygdrive/|mnt/)?([a-zA-Z])(?=/|$)', r'\1:', p); p = re.sub(r'^(Microsoft\.PowerShell\.Core/)?FileSystem::', '', p, flags=re.I)
    if re.match(r'^[a-zA-Z]:$', p): p += '/'
    if p.startswith('/') and re.match(r'^[a-zA-Z]:', cwd): p = cwd[:2] + p          # from the root of the current drive
    if not re.match(r'^[a-zA-Z]:', p): p = cwd + '/' + p
    p = os.path.normpath(p).replace('\\', '/'); parts = [x.rstrip(' .') or x for x in p.split('/')]
    return '/'.join(parts).lower().rstrip('/')
def under(p, root): return p == root or p.startswith(root + '/')
class Guard:
    def __init__(s, cwd):
        c = CFG; n = lambda k: [norm(x, R) for x in c.get(k, [])]
        s.cwd = (cwd or R).replace('\\', '/'); s.no, s.ask, s.dumps, s.quiet, s.lib = n('protect_no_change'), n('ask_first'), n('protect_dumps'), n('no_bulk_read'), n('library')
        s.notes = [norm(x, R) for k, x in c.get('folders', {}).items() if k != 'tools']
    def judge(s, p, new=False):
        """May p be written? new: the file is being created, existing dumps are not harmed."""
        for r in s.no:
            if under(p, r): return 'deny', tr(f'{r} защищено от изменений', f'{r} is protected from changes')
        if DUMP.search(p) and any(under(p, r) for r in s.dumps) and not (new and not glob.has_magic(p) and not os.path.exists(p)): return 'deny', tr(f'исходный дамп не изменять, работать с копией под новым именем: {p}', f'do not change an original dump, work on a copy under a new name: {p}')
        for r in s.ask:
            if under(p, r): return 'ask', tr(f'{r} меняется только с разрешения владельца', f'{r} changes only with the owner\'s permission')
    def above(s, p):
        """A whole folder is deleted or moved, and something protected is inside it."""
        for r in s.no + s.dumps + s.ask:
            if (r != p or r in s.dumps) and under(r, p): return 'deny', tr(f'внутри {p} лежит защищённое: {r}', f'there is something protected inside {p}: {r}')
    def gone(s, p, moved=False):
        """p is deleted or moved away: a file, a mask or a whole folder."""
        if glob.has_magic(p) and not os.path.exists(p):
            if '**' in p: return s.masked(p.split('**')[0].rstrip('/'), p.split('/')[-1].replace('**', '*'))
            found = list(itertools.islice(itertools.chain(glob.iglob(p), glob.iglob(p.replace('[', '[[]'))), 5001))
            if len(found) > 5000: return 'ask', tr(f'под маску подходит слишком много файлов: {p}', f'too many files match the mask: {p}')
            return strict([s.judge(p)] + [s.gone(x.replace('\\', '/').lower(), moved) for x in found])
        v = strict([s.judge(p), s.above(p)])
        if v and v[0] == 'deny': return v
        if os.path.isdir(p) and any(under(p, r) for r in s.dumps):
            n = 0
            for d, _, fs in os.walk(p):
                n += len(fs) + 1
                if n > MANY or any(DUMP.search(f) for f in fs): return 'deny', tr(f'внутри {p} лежат дампы', f'there are dumps inside {p}')
        if any(under(p, r) for r in s.lib): return 'ask', tr(f'{p} лежит в библиотеке, удалять и переносить только с разрешения владельца', f'{p} is in the library, delete or move it only with the owner\'s permission')
        if not moved and p.endswith('.md') and os.path.isfile(p) and any(under(p, r) for r in s.notes): return 'ask', tr(f'запись {p} удаляется только с разрешения владельца', f'the record {p} is deleted only with the owner\'s permission')
        return v
    def masked(s, base, mask):
        """Everything under base whose name fits the mask is deleted."""
        n, v = 0, s.judge(base)
        if v: return v
        for d, ds, fs in os.walk(base):
            for f in ds + fs:
                n += 1
                if n > MANY: return 'ask', tr(f'слишком много файлов: {base}', f'too many files: {base}')
                if fnmatch.fnmatch(f.lower(), mask.lower()):
                    v = s.gone((d + '/' + f).replace('\\', '/').lower())
                    if v: return v
KILL = r'rm|rmdir|rd|del|erase|unlink|shred|remove-item|ri'
RENAME = r'ren|rename|rename-item|rni'
MOVE = r'mv|move|move-item|mi|' + RENAME
WRITE = r'touch|mkdir|md|tee|truncate|chmod|chown|attrib|icacls|takeown|set-content|sc|add-content|ac|out-file|clear-content|clc|new-item|ni|set-itemproperty|sp|set-acl|tee-object|export-csv|export-clixml'
COPY = r'cp|copy|copy-item|cpi|xcopy|robocopy|rsync|install|ln|expand-archive|unzip|tar|7z|unrar'
FETCH = r'curl|wget|iwr|irm|invoke-webrequest|invoke-restmethod|start-bitstransfer'
CODE = re.compile(r"""open\s*\([^)\n]*['"][rb]*[wax]b?\+?['"]|open\s*\([^)\n]*['"]r?b?\+b?['"]|os\.(remove|unlink|rename|replace|rmdir|removedirs|makedirs|mkdir|truncate)|shutil\.(rmtree|move|copy\w*)|\.(write_text|write_bytes|unlink|rename|rmdir|touch)\s*\(|\[(system\.)?io\.(file|directory)\]::(write|delete|move|copy|append|create|replace)|fs\.(write|unlink|rm|rename|append|truncate)""", re.I)
def words(seg): return [a or b or c for a, b, c in re.findall(r'"([^"]*)"|\'([^\']*)\'|([^\s"\'(){},]+)', seg)]
def joined(seg): return [re.sub(r'"([^"]*)"|\'([^\']*)\'', lambda m: m[1] or m[2] or '', x) for x in re.findall(r'(?:"[^"]*"|\'[^\']*\'|[^\s"\'(){},])+', seg)]
SPLIT = r'\|\||&&|[;\n|]|(?<![>&\d])&(?!>)|(?<![$\w/.])\{(?=\s*[A-Za-z&][\w-]*\s)'        # the last one: the body of if (...) { ... }
def quoted(cmd, by=SPLIT):
    """Parts of a command; separators inside quotes do not split it."""
    keep = []; t = re.sub(r'"[^"]*"|\'[^\']*\'', lambda m: keep.append(m[0]) or f'\0{len(keep) - 1}\0', cmd)
    return [re.sub(r'\0(\d+)\0', lambda m: keep[int(m[1])], x) for x in re.split(by, t)]
OVER = re.compile(r'\s-force\b|\s-aoa\b|\s-o\+|\s-y\b', re.I)
FOLDER = re.compile(r'rmtree|removedirs|shutil\.move|os\.(rename|replace|rmdir)|\.(rename|rmdir)\s*\(|directory\]::(delete|move)|fs\.(rm|rename)', re.I)
STR = r'"[^"\n]*"|\'[^\'\n]*\''
def variants(cmd, cwd):
    """Simple variables and loops replaced by their values, one command for every value. What cannot be worked out stays with its $."""
    for k in ('TEMP', 'TMP', 'TMPDIR', 'APPDATA', 'LOCALAPPDATA', 'PWD'):
        v = cwd if k == 'PWD' else os.environ.get(k)
        if v: cmd = re.sub(rf'\$env:{k}\b|\$\{{{k}\}}|\${k}\b|%{k}%', lambda m: v, cmd, flags=re.I)
    out = [cmd]
    for _ in range(3):
        new = []
        for c in out:
            V = {}
            for m in re.finditer(rf'(?:^|[;&|\n(]\s*|\bexport\s+)(\w+)=({STR}|[^\s;&|"\'()]+)', c): V.setdefault(m[1], []).append(m[2].strip('"\''))
            for m in re.finditer(rf'\$(\w+)\s*=\s*(?:@\(\s*)?((?:{STR})(?:\s*,\s*(?:{STR}))*)', c): V.setdefault(m[1], []).extend(x[1:-1] for x in re.findall(STR, m[2]))
            for m in re.finditer(r'\bfor\s+(\w+)\s+in\s+(.+?)\s*(?:;|\n)\s*do\b', c): V.setdefault(m[1], []).extend(['$?'] if '$(' in m[2] or '`' in m[2] else joined(m[2]))
            for m in re.finditer(r'\bforeach\s*\(\s*\$(\w+)\s+in\s+([^)]*)\)', c, re.I):
                w = words(m[2])
                V.setdefault(m[1], []).extend([x + '/*' for x in w[1:] if not x.startswith('-')] or ['$?'] if w and re.match(r'get-childitem|gci|ls|dir', w[0], re.I) else w)
            vs = [c]
            for name, vals in V.items():
                rx = re.compile(rf'\$\{{{name}\}}|\${name}\b', re.I)
                if not rx.search(c): continue
                def put(text, v): return rx.sub(lambda m: v if text[:m.start()].count('"') % 2 or not re.search(r'\s', v) else f'"{v}"', text)
                vs = [put(x, v) for x in vs for v in dict.fromkeys(vals)][:200]
            new += vs
        new = list(dict.fromkeys(new))[:200]
        if new == out: break
        out = new
    return out
RUNS = re.compile(r'\|\s*(ba|z|da)?sh\b|\biex\b|invoke-expression|\beval\b', re.I)         # text is run as a command
def spoken(cmd):
    """Text that is only printed or goes into a commit message is not a command."""
    if RUNS.search(cmd): return cmd
    return re.sub(rf'(\b(?:echo|printf|write-output|write-host)\s+(?:-\w+\s+)*|\s(?:-m|-am|--message)(?:\s+|=))({STR})', lambda m: m[0] if '$(' in m[2] or '`' in m[2] else m[1] + '""', cmd, flags=re.I)
def shell(g, cmd):
    """The command is parsed in two ways, by parts and respecting quotes; the stricter answer wins."""
    inner = [shell(g, m[1:-1]) for m in re.findall(STR, cmd)] if RUNS.search(cmd) else []
    return strict(inner + [v for c in variants(cmd, g.cwd) for v in (parse(g, spoken(c), re.split(SPLIT, spoken(c)), words), parse(g, c, quoted(c), joined))])
LIT = r"""(?:r?"([^"\n`]{3,300})"|r?'([^'\n`]{3,300})'|\b([A-Za-z_]\w*)\b)"""
READS = [re.compile(x.replace('{0}', LIT), re.I) for x in (r"""\bopen\s*\(\s*{0}\s*(?=\)|,\s*['"]rb?['"])""", r'\bshutil\.copy\w*\s*\(\s*{0}', r'\]::(?:Copy|Read\w+)\s*\(\s*{0}', r'\bPath\s*\(\s*{0}\s*\)\.read_\w+', r'\blen\s*\(\s*{0}',
                                                                     r'\bos\.path\.(?:exists|isfile|isdir|getsize|getmtime|basename|splitext)\s*\(\s*{0}', r'{0}\.(?:read_\w+|exists|stat)\b')]
def read_only(cmd):
    """Paths that a script only reads: everywhere they are met, a file is opened for reading or copied from."""
    count = collections.Counter
    reads = count(x for rx in READS for m in rx.findall(cmd) for x in m if x)
    uses = count(re.findall(r'"([^"\n`]{3,300})"', cmd) + re.findall(r"'([^'\n`]{3,300})'", cmd)); names = count(re.findall(r'\b[A-Za-z_]\w*\b', cmd))
    for name, a, b in re.findall(r"""(?:^|[;\n"'])\s*([A-Za-z_]\w*)\s*=\s*(?:Path\s*\(\s*)?r?(?:"([^"\n`]{3,300})"|'([^'\n`]{3,300})')""", cmd):
        if reads[name] and reads[name] == names[name] - 1: reads[a or b] += 1          # a variable that is only read
    return {q for q in uses if reads[q] >= uses[q]}
def parse(g, cmd, segs, words):
    cwd, worst = g.cwd, None
    def hit(v):
        nonlocal worst
        worst = strict([worst, v])
    piped = pipeline(g, cmd)
    for v in piped: hit(v)
    code = CODE.search(cmd); read = read_only(cmd) if code else ()
    if code:
        for q in re.findall(r'"([^"\n`]{3,300})"', cmd) + re.findall(r"'([^'\n`]{3,300})'", cmd):
            if q in read: continue
            q = q.replace('\\\\', '\\')
            if re.match(r'^(/|[a-zA-Z]:|~|%|\$)', q): hit(g.judge(norm(q, cwd), new=True))
    for seg in segs:
        if code:
            for q in set(re.findall(r'"([^"\n`]{3,300})"', seg) + re.findall(r"'([^'\n`]{3,300})'", seg)):
                if q in read: continue
                q = q.replace('\\\\', '\\'); p = norm(q, cwd)
                if re.search(r'[()=;]', q): continue
                if not re.match(r'^(/|[a-zA-Z]:|~|%|\$)', q): hit(g.judge(p, new=True))
                if FOLDER.search(cmd): hit(g.gone(p) if os.path.isdir(p) else g.above(p))
        for m in re.finditer(r'(?<![=-])>{1,2}\s*("[^"]+"|\'[^\']+\'|[^\s&|;<>]+)', seg):
            if not re.match(r'^(&|/dev/null|\$null|nul$)', m.group(1), re.I): hit(g.judge(norm(m.group(1), cwd), new=True))
        w = words(seg)
        while w and (re.match(r'^\w+=', w[0]) or w[0].lower() in ('sudo', 'env', 'command', 'then', 'do', 'else', 'time', '&', 'xargs', 'nohup', '%', 'foreach-object')): w = w[1:]
        if not w: continue
        v = re.sub(r'\.exe$', '', w[0].replace('\\', '/').split('/')[-1].lower()); args = w[1:]; low = [x.lower() for x in args]
        if v in ('cmd', 'powershell', 'pwsh', 'bash', 'sh') and len(args) > 1:
            inner = [x for x in args if not re.match(r'^[-/]{1,2}\w+$', x)]; again = lambda xs: ' '.join(f'"{x}"' if ' ' in x and '"' not in x else x for x in xs)
            if inner: hit(shell(Guard(cwd), inner[0] if ' ' in inner[0] else again(inner)))
            for k in range(1, len(inner)): hit(shell(Guard(cwd), inner[k] if ' ' in inner[k] else again(inner[k:])))
            continue
        if v in ('cd', 'chdir', 'pushd', 'set-location', 'sl', 'push-location'):
            t = [x for x in args if not re.match(r'^(-\w+|/d)$', x, re.I)]
            if t: cwd = norm(t[0], cwd)
            continue
        named = [re.sub(r'^(of|if)=', '', x) for x in args if (not re.match(r'^-', x) and not re.match(r'^/[a-zA-Z]{1,4}(:.*)?$', x) or re.match(r'^/[a-zA-Z]/', x)) and not re.match(r'^\d*>|^\$(null|true|false)$|^\$_\.Exception|^\$Error\b', x, re.I)]
        paths = [norm(x, cwd) for x in named]
        if re.fullmatch(KILL + '|' + MOVE, v):
            for x in named:                                             # what exactly is deleted cannot be seen
                if re.search(r'[$`]|^%\w+%', re.sub(r'^(\$env:USERPROFILE|\$\{?HOME\}?|%USERPROFILE%)(?=[\\/]|$)', '', x, flags=re.I)) and not ('$_' in x and piped is not NONE):
                    hit(('ask', tr(f'не видно, что удаляется или переносится: {x}. Написать путь прямо', f'it cannot be seen what is deleted or moved: {x}. Write the path itself')))
        if re.fullmatch(KILL, v):
            for p in paths: hit(g.gone(p))
        elif re.fullmatch(MOVE, v):
            dst = next((norm(args[i + 1], cwd) for i, x in enumerate(low[:-1]) if x in ('-destination', '-t', '--target-directory', '-newname')), paths[-1] if len(paths) > 1 else None)
            src = [p for p in paths if p != dst] or paths[:1]
            for p in src: hit(g.gone(p, moved=True))
            if dst and not re.fullmatch(RENAME, v):
                hit(g.judge(dst, new=True))
                if os.path.isdir(dst):
                    for p in src: hit(g.judge(dst + '/' + p.split('/')[-1], new=True))
        elif re.fullmatch(WRITE, v) or (v == 'sed' and any(re.match(r'^(-[a-z]*i|--in-place)', x) for x in args)) or (v == 'perl' and any(re.match(r'^-\w*i', x) for x in args)):
            for p in paths: hit(g.judge(p, new=v in ('touch', 'mkdir', 'md', 'new-item', 'ni')))
        elif re.fullmatch(FETCH, v):
            for i, x in enumerate(args[:-1]):
                if re.fullmatch(r'-o|--output|--output-document|-outf\w*|-dest\w*', x, re.I) and not (v == 'curl' and x == '-O'): hit(g.judge(norm(args[i + 1], cwd), new=True))
        elif v == 'git':
            a = [x for i, x in enumerate(args) if not x.startswith('-') and (i == 0 or args[i - 1] not in ('-C', '-c'))][:1]; f = ' '.join(low)
            if a == ['clean'] and re.search(r'-[a-z]*f|--force', f) and not re.search(r'-[a-z]*n\b|--dry-run', f) or a == ['stash'] and re.search(r'\s(-[a-z]*[au][a-z]*|--all|--include-untracked)\b', f) or a == ['reset'] and '--hard' in f:
                hit(('ask', tr('git уберёт файлы, которых нет в истории: дампы и новые записи', 'git will remove files that are not in the history: dumps and new records')))
        elif v == 'dd':
            for x in args:
                if x.startswith('of='): hit(g.judge(norm(x[3:], cwd), new=True))
        elif re.fullmatch(COPY, v):
            dst = [args[i + 1] for i, x in enumerate(low[:-1]) if x in ('-destination', '-destinationpath', '-d', '-t', '--target-directory') or (v == 'tar' and args[i] == '-C')]
            if v == 'robocopy': dst = [x for x in args if not x.startswith('/') or re.match(r'^/[a-zA-Z]/', x)][1:2]
            elif not dst and paths and v not in ('tar', '7z', 'unzip', 'unrar'): dst = [x for x in args if not x.startswith('-')][-1:]
            if v in ('copy', 'xcopy'): dst = dst + [x for x in args if not re.match(r'^[-/][a-zA-Z]{1,4}(:.*)?$', x)][-1:]
            if v == 'unrar': dst = dst + [x for x in args if not x.startswith('-')][3 - 1:][-1:]
            if v in ('unzip', 'unrar') or (v == 'tar' and re.search(r'x', args[0] if args else '')) or (v == '7z' and args and args[0] in ('x', 'e')): dst = dst or [x[2:] for x in args if x.startswith('-o') and len(x) > 2] or ['.']
            for d in dst:
                p = norm(d, cwd); hit(g.judge(p, new=True))
                if v == 'robocopy' and re.search(r'/(mir|purge)\b', seg, re.I) or v == 'rsync' and '--del' in seg: hit(g.gone(p))      # a mirror deletes what the source does not have
                if v in ('expand-archive', 'unzip', 'tar', '7z', 'unrar') and (v == 'tar' or OVER.search(seg)) and any(under(p, r) for r in g.dumps): hit(('ask', tr(f'распаковка с заменой может затереть дампы в {p}', f'unpacking with overwrite may destroy dumps in {p}')))
                if os.path.isdir(p):
                    for s in paths:
                        if s != p and DUMP.search(s): hit(g.judge(p + '/' + s.split('/')[-1], new=True))
            if v == 'robocopy' and re.search(r'/mov(e)?\b', seg, re.I) and paths: hit(g.gone(paths[0]))
        elif v == 'find' and re.search(r'-delete|-exec(dir)?\s+(rm|mv|sed)', seg):
            m = re.search(rf'-i?name\s+({STR}|\S+)', seg)
            for p in paths[:1]: hit(g.masked(p, m[1].strip('"\'')) if m else g.gone(p))
        deep = {'cp': r'\s(-(?!des|pat|for|lit|con|err|fil|inc|exc|ver|wha)[a-zA-Z]*[rRa][a-zA-Z]*|--recursive|--archive)(\s|$)', 'xcopy': r'\s/[sSeE](\s|$)'}.get(v, r'\s-r(e\w*)?(\s|$)')
        many = v in ('du', 'rg') or (v in ('grep', 'egrep', 'fgrep') and re.search(r'\s(-[a-zA-Z]*[rR][a-zA-Z]*|--recursive)\b', seg)) or (v in ('sha256sum', 'sha1sum', 'md5sum', 'cat', 'file', 'strings', 'get-filehash', 'select-string', 'sls', 'get-content', 'gc') and re.search(r'\*|-recurse', seg, re.I)) or (v in ('robocopy', 'rsync')) or (v in ('cp', 'copy-item', 'cpi', 'xcopy') and re.search(deep, seg, 0 if v == 'cp' else re.I)) or (v == 'find' and re.search(r'-exec\s+(sha|md5|grep|cat|file|strings|du|cp)', seg))
        if many:
            for p in paths or [cwd]:
                if any(under(p.split('*')[0].rstrip('/'), r) or under(r, p.split('*')[0].rstrip('/')) for r in g.quiet): hit(('deny', BULK))
    if re.search(r'get-childitem|\bgci\b|\bls\b|\bdir\b|find\b', cmd, re.I) and re.search(r'get-filehash|select-string|\bsls\b|xargs\s+(-\S+\s+)*(sha|md5|grep|cat)', cmd, re.I):
        for x in words(cmd):
            if re.match(r'^(/|[a-zA-Z]:|~|\$env)', x) and any(under(norm(x, cwd), r) for r in g.quiet): hit(('deny', BULK))
    return worst
NONE = ()
def pipeline(g, cmd):
    """A list of files goes into a command that deletes or moves them. NONE: there is no such thing here."""
    out, cwd = None, g.cwd
    for line in quoted(cmd, r'[;\n]|&&'):
        parts = quoted(line, r'\|'); w = [x for x in words(parts[0]) if x not in ('do', 'then')]
        if w and w[0].lower() in ('cd', 'set-location', 'pushd') and len(w) > 1: cwd = norm(w[-1], cwd); continue
        if len(parts) < 2 or not w or not re.fullmatch(r'get-childitem|gci|ls|dir|find|get-item|gi', w[0], re.I): continue
        if not re.search(r'(?:^|[\s{(])(remove-item|move-item|ri|mi|del|rm|mv|erase)\b|\.delete\(', ' '.join(parts[1:]), re.I): continue
        m = re.search(rf'-(?:filter|include|i?name)\s+({STR}|\S+)', parts[0], re.I); mask = m[1].strip('"\'') if m else None
        ps = [x for i, x in enumerate(w) if i and not x.startswith('-') and not re.match(r'^-(filter|include|exclude|i?name|type|depth|maxdepth|mindepth|erroraction|ea)$', w[i - 1], re.I)] or ['.']
        out = (out or []) + [g.masked(norm(x, cwd), mask) if mask else g.gone(norm(x, cwd)) for x in ps]
    return NONE if out is None else out
PATCH = re.compile(r'^\s*\*\*\* (Add File|Update File|Delete File|Move to): (.+?)\s*$', re.M)
def patch(g, text):
    """File edits from Codex: the paths are in the headers of the patch. The strictest answer wins."""
    return strict([g.gone(norm(p, g.cwd)) if k == 'Delete File' else g.judge(norm(p, g.cwd), new=k in ('Add File', 'Move to')) for k, p in PATCH.findall(text)])
def guard(j, codex=False):
    n, i = j.get('tool_name', ''), j.get('tool_input') or {}; g = Guard(j.get('cwd')); v = None
    if codex:
        t = i if isinstance(i, str) else next((i[k] for k in ('command', 'cmd', 'code', 'input', 'text') if i.get(k)), '')
        if isinstance(t, list): t = subprocess.list2cmdline(map(str, t))
        if isinstance(i, dict) and i.get('workdir'): g = Guard(norm(i['workdir'], g.cwd))
        p = patch(g, t) if n == 'apply_patch' or '*** Begin Patch' in t else None
        v = p if p and p[0] == 'deny' or n == 'apply_patch' else shell(g, t) or p
        if v and v[0] == 'ask': v = 'deny', v[1] + tr('. Здесь спросить нельзя: назвать владельцу файл и причину', '. Asking is not possible here: tell the owner the file and the reason')
    elif n in ('Edit', 'Write', 'NotebookEdit'): v = g.judge(norm(i.get('file_path') or i.get('notebook_path') or '', g.cwd), new=n == 'Write')
    elif n == 'Grep':
        p = norm(i.get('path') or g.cwd, g.cwd)
        if not os.path.isfile(p) and any(under(p, r) or under(r, p) for r in g.quiet): v = 'deny', BULK
    else: v = shell(g, i.get('command') or i.get('text') or '')
    if not v and j.get('outside_sandbox'): v = 'ask', tr('команда просит работать вне песочницы', 'the command asks to run outside the sandbox')
    if v: say(hookSpecificOutput={'hookEventName': 'PreToolUse', 'permissionDecision': v[0], 'permissionDecisionReason': tr(f'Защита мастерской: {v[1]}. Обходить нельзя; нужно иначе — спросить владельца (список: workshop.json).', f'Workshop guard: {v[1]}. Do not work around it; if it has to be done, ask the owner (the list: workshop.json).')})
if __name__ == '__main__':
    for s in (sys.stdout, sys.stderr): s.reconfigure(encoding='utf-8')
    a = sys.argv[1:2]
    try: j = json.loads(sys.stdin.buffer.read().decode('utf-8') or '{}')
    except ValueError: j = {}
    if AGY:
        try:                                                           # Antigravity takes a failed hook for permission, so on failure answer "deny" ourselves
            if a == ['pre'] and not j.get('toolCall'): raise ValueError('unknown call')
            if a == ['pre'] and BROKEN: raise BROKEN
            {'start': start, 'stop': stop, 'pre': guard}[a[0]](from_agy(j))
        except Exception as e:
            if a != ['pre']: raise
            print(json.dumps({'decision': 'deny', 'reason': f'Workshop guard failed ({type(e).__name__}: {e}). Stop and tell the owner.'}))
    elif a == ['start']: start(j)
    elif a == ['stop']: stop(j)
    elif a == ['pre']:
        codex = sys.argv[2:3] == ['codex']
        try:                                                           # a guard that failed must not look like permission either
            if BROKEN: raise BROKEN
            guard(j, codex)
        except Exception as e: say(hookSpecificOutput={'hookEventName': 'PreToolUse', 'permissionDecision': 'deny' if codex else 'ask', 'permissionDecisionReason': f'Workshop guard failed ({type(e).__name__}: {e}). Check workshop.json and tell the owner.'})
    else: print(__doc__)
