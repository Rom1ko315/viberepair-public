"""One entry for the workshop folder: records, search, schematics, dumps, backup.

  workshop.py doctor                       what is installed and what is missing
  workshop.py new "Dell Latitude 5420" "no power"      start a repair record from the template
  workshop.py check                        headers of the records, "solved" only when checked on hardware; rebuilds INDEX.md
  workshop.py search no 19 V x409ja        search your own records and the names of files in the library, in plain words
  workshop.py index                        reread the names of the files in the library (contents are not read)
  workshop.py sheets add FILE.pdf ...      find on which sheets of a schematic the start sequence, charger, EC, Type-C are
  workshop.py sheets find LA-K491P         show what was found
  workshop.py signals FILE.pdf             what the start-up signals are called in this schematic
  workshop.py dumps add FILE --state working --origin "own read" --note "..."
  workshop.py dumps show [word]  |  dumps mark WORD --state working
  workshop.py backup                       copy to the folder named in workshop.json, if something has changed
  workshop.py backup list  |  backup restore NEW_FOLDER [NAME.zip]
  workshop.py moved                        the folder was moved or renamed: correct its own paths in workshop.json and in the hooks

Folders and language are in workshop.json. Needs only Python; sheets and signals also need Poppler.
"""
import csv
import datetime
import difflib
import glob
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import time
import zipfile

T = os.path.dirname(os.path.abspath(__file__)).replace('\\', '/')
R = os.path.dirname(T)
CFG_PATH = R + '/workshop.json'
CFG = json.load(open(CFG_PATH, encoding='utf-8-sig')) if os.path.exists(CFG_PATH) else {'lang': 'en', 'folders': {}}
RU = CFG.get('lang') == 'ru'
DIRS = {**({'repairs': 'ремонты', 'knowledge': 'знания'} if RU else {'repairs': 'repairs', 'knowledge': 'knowledge'}), **CFG.get('folders', {})}
REPAIRS, KNOWLEDGE, DATA = f"{R}/{DIRS['repairs']}", f"{R}/{DIRS['knowledge']}", R + '/data'
LIBRARY = [p.replace('\\', '/').rstrip('/') for p in CFG.get('library', [])]
SKIP = {'INDEX.md', '_TEMPLATE.md', '_ШАБЛОН.md', 'ИНДЕКС.md'}
DUMP = re.compile(r'\.(bin|rom|fd|cap)$', re.I)


def t(ru, en):
    return ru if RU else en


def fail(ru, en):
    sys.exit(t(ru, en))


# ---------------------------------------------------------------- records
NEED = ['id', 'type', 'created', 'updated', 'device', 'boards', 'chips', 'symptoms', 'status', 'verified', 'sources']
LISTS = {'boards', 'chips', 'symptoms', 'sources', 'related'}
SOLVED, HARDWARE, EMPTY = {'решено', 'solved'}, {'на железе', 'on hardware'}, {'', 'не установлено', 'unknown'}
VALUES = {
    'type': {'ремонт', 'знание', 'repair', 'knowledge'},
    'status': {'решено', 'в работе', 'закрыто без решения', 'справка', 'solved', 'in progress', 'closed without a solution', 'reference'},
    'verified': {'на железе', 'частично на железе', 'по файлам', 'предположение', 'on hardware', 'partly on hardware', 'from files', 'a guess'},
}


def records():
    """Every record: (path, fields, body, errors in the header)."""
    for f in sorted(glob.glob(REPAIRS + '/*.md') + glob.glob(KNOWLEDGE + '/*.md')):
        f = f.replace('\\', '/')
        if os.path.basename(f) in SKIP:
            continue
        s = open(f, encoding='utf-8-sig').read()
        m = re.match(r'---\n(.*?)\n---\n', s, re.S)
        if not m:
            yield f, {}, s, [t('нет шапки', 'no header')]
            continue
        d, err = {}, []
        for line in m[1].splitlines():
            k, _, v = line.partition(':')
            k, v = k.strip(), v.strip()
            if k in d:
                err.append(t('поле дважды: ', 'field given twice: ') + k)
            if k in LISTS:
                try:
                    v = json.loads(v)
                    assert isinstance(v, list)
                except (ValueError, AssertionError):
                    err.append(k + t(': нужен список в квадратных скобках и двойных кавычках', ': needs a list in square brackets with double quotes'))
                    v = []
            d[k] = v
        body = s[m.end():]
        h = re.search(r'^# (.+)', body, re.M)
        d['title'] = h[1].strip() if h else ''
        yield f, d, body, err


def closing(d, body):
    """What a repair lacks to be called solved."""
    err = []
    if d.get('verified') not in HARDWARE:
        err.append(t('«решено» ставится только при verified: на железе; пока не так — status: в работе', '"solved" needs verified: on hardware; until then status: in progress'))
    sec = re.search(r'^## [^\n]*(?:[Нн]е проверено|[Nn]ot checked)[^\n]*\n(.*?)(?=^## |\Z)', body, re.M | re.S)
    if not sec or not sec[1].strip():
        err.append(t('у «решено» нужен раздел «## Не проверено»; всё проверено — поставить «—»', '"solved" needs a section "## Not checked"; if everything is checked, put "-"'))
    err += [t(f'«решено», а поле {k} пустое', f'"solved", but {k} is empty') for k in ('device', 'symptoms', 'sources', 'cause', 'fix') if not d.get(k) or str(d.get(k)) in EMPTY]
    left = re.findall(r'<[^<>\n]{12,}>', body)
    if left:
        err.append(t('«решено», а подсказки шаблона не заполнены: ', '"solved", but hints of the template are still there: ') + '; '.join(x[:50] for x in left[:3]))
    return err


def check():
    bad, ids, recs = 0, {}, list(records())
    for f, d, body, err in recs:
        if d:
            need = NEED + (['cause', 'fix'] if d.get('type') in ('ремонт', 'repair') else [])
            err += [t('нет поля ', 'no field ') + k for k in need if k not in d]
            err += [t(f'{k}: «{d[k]}» нет в списке значений', f'{k}: "{d[k]}" is not one of the values') for k in VALUES if k in d and d[k] not in VALUES[k]]
            err += [t(f'дата {k}: {d[k]}', f'date {k}: {d[k]}') for k in ('created', 'updated') if k in d and not re.fullmatch(r'\d{4}-\d\d-\d\d', d[k])]
            if d.get('id') in ids:
                err.append(t('id уже занят: ', 'id already used: ') + ids[d['id']])
            ids[d.get('id')] = os.path.basename(f)
            if not d['title']:
                err.append(t('нет заголовка #', 'no # title'))
            if d.get('status') in SOLVED and d.get('type') in ('ремонт', 'repair'):
                err += closing(d, body)
        if re.search(r'\b(?:[A-Z0-9]{5}-){4}[A-Z0-9]{5}\b', body):
            err.append(t('похоже на ключ Windows в тексте', 'looks like a Windows key in the text'))
    for f, d, body, err in recs:
        err += [t('связь с несуществующей записью: ', 'link to a record that does not exist: ') + x for x in d.get('related', []) if x not in ids]
        if err:
            bad += 1
            print(f.replace(R + '/', '') + '\n   ' + '\n   '.join(err))
    cell = lambda x: str(x).replace('|', '/')
    rows = sorted((r for r in recs if r[1].get('type') in ('ремонт', 'repair')), key=lambda r: r[1].get('created', ''), reverse=True)
    text = t('# Ремонты\n\nСобирается сам: `workshop.py check`. Руками не править.\n\n| Дата | Аппарат | Симптом | Причина | Решение | Итог | Проверено | Файл |\n',
             '# Repairs\n\nBuilt by `workshop.py check`. Do not edit by hand.\n\n| Date | Device | Symptom | Cause | Fix | Status | Checked | File |\n') + '|---|---|---|---|---|---|---|---|\n'
    for f, d, _, _ in rows:
        text += '| ' + ' | '.join(cell(x) for x in (d.get('created', ''), d.get('device', ''), '; '.join(d.get('symptoms', [])), d.get('cause', ''), d.get('fix', ''), d.get('status', ''), d.get('verified', ''), f'`{os.path.basename(f)}`')) + ' |\n'
    p = REPAIRS + '/' + t('ИНДЕКС.md', 'INDEX.md')
    if not os.path.exists(p) or open(p, encoding='utf-8').read() != text:
        open(p, 'w', encoding='utf-8', newline='\n').write(text)
    print(t(f'записей {len(recs)}, с ошибками {bad}', f'records {len(recs)}, with errors {bad}'))
    return 1 if bad else 0


def new(device, symptom=''):
    today = datetime.date.today().isoformat()
    tpl = next((p for p in (REPAIRS + '/_ШАБЛОН.md', REPAIRS + '/_TEMPLATE.md') if os.path.exists(p)), None)
    if not tpl:
        fail('нет шаблона записи', 'there is no record template')
    safe = re.sub(r'[^\w.-]+', '_', f'{device}_{symptom}'.strip('_'))[:90]
    p = f'{REPAIRS}/{today}_{safe}.md'
    if os.path.exists(p):
        fail('такая запись уже есть: ' + p, 'such a record already exists: ' + p)
    s = open(tpl, encoding='utf-8').read().replace('\r\n', '\n')
    lat = re.sub(r'[^a-z0-9]+', '-', device.lower()).strip('-') or 'device'
    for k, v in (('id', f'rem-{today}-{lat}-{hashlib.sha256(safe.encode()).hexdigest()[:4]}'), ('created', today), ('updated', today), ('device', device), ('symptoms', json.dumps([symptom] if symptom else [], ensure_ascii=False))):
        s = re.sub(rf'^{k}:.*$', lambda m: f'{k}: {v}', s, count=1, flags=re.M)
    s = re.sub(r'^# .*$', lambda m: f'# {device}' + (f': {symptom}' if symptom else ''), s, count=1, flags=re.M)
    open(p, 'w', encoding='utf-8', newline='\n').write(s)
    print(p)


# ---------------------------------------------------------------- search
BRANDS = {'делл': 'dell', 'леново': 'lenovo', 'асус': 'asus', 'асер': 'acer', 'эйсер': 'acer', 'хп': 'hp', 'латитьюд': 'latitude', 'латитюд': 'latitude', 'инспирон': 'inspiron', 'востро': 'vostro',
          'синкпад': 'thinkpad', 'тинкпад': 'thinkpad', 'синкбук': 'thinkbook', 'тинкбук': 'thinkbook', 'элитбук': 'elitebook', 'пробук': 'probook', 'вивобук': 'vivobook', 'аспире': 'aspire'}
STOP = set('и в на не с по от до за у о к из при the a an of on in to is it no not and or for with'.split())
LAYOUT = str.maketrans("qwertyuiop[]asdfghjkl;'zxcvbnm,.", 'йцукенгшщзхъфывапролджэячсмитьбю')


def tokens(s):
    return re.findall(r'[a-z]+|\d+[a-z]*|[а-яё]+', s.lower().replace('ё', 'е'))


def stem(w):
    return w[:max(4, len(w) - 2)] if re.match(r'[а-я]', w) and len(w) > 5 else w


def documents():
    """(priority, where, text): sections of records, then other notes of the folder."""
    for f, d, body, _ in records():
        rel = f.replace(R + '/', '')
        pr = 0 if d.get('verified') in HARDWARE else 1
        head = ' '.join([d.get('title', ''), d.get('device', ''), *d.get('boards', []), *d.get('chips', []), *d.get('symptoms', []), d.get('cause', ''), d.get('fix', '')]) if d else ''
        yield pr, rel, head
        for m in re.finditer(r'^## (.+)\n(.*?)(?=^## |\Z)', body, re.M | re.S):
            if m[2].strip():
                yield pr + 1, f'{rel}, «{m[1].strip()}»', d.get('title', '') + ' ' + m[1] + ' ' + m[2]
    for f in sorted(glob.glob(R + '/*.md')):
        for line in open(f, encoding='utf-8'):
            if len(line) > 25 and line[0] in '-|':
                yield 3, os.path.basename(f), line


def index():
    """Names of the library files. Contents are never read here."""
    os.makedirs(DATA, exist_ok=True)
    n = 0
    with open(DATA + '/library.tsv', 'w', encoding='utf-8', newline='\n') as out:
        for root in LIBRARY:
            if not os.path.isdir(root):
                print(t('нет папки: ', 'no such folder: ') + root)
                continue
            for d, ds, fs in os.walk(root):
                ds.sort()
                for f in sorted(fs):
                    out.write(os.path.join(d, f).replace('\\', '/') + '\n')
                    n += 1
    print(t(f'файлов библиотеки: {n}', f'files in the library: {n}'))


def search(words, limit=8):
    q = [BRANDS.get(w, w) for w in tokens(' '.join(words)) if w not in STOP]
    if not q:
        fail('нечего искать', 'nothing to search for')
    docs = [(p, w, x, ' ' + ' '.join(tokens(x))) for p, w, x in documents()]
    lib = []
    if os.path.exists(DATA + '/library.tsv'):
        lib = [(4, line, line, ' ' + ' '.join(tokens('/'.join(line.split('/')[-4:])))) for line in open(DATA + '/library.tsv', encoding='utf-8').read().splitlines()]
    vocabulary = set(w for d in docs for w in d[3].split()) | set(w for d in lib[:60000] for w in d[3].split())

    def known(w):
        return any(v.startswith(stem(w)) for v in vocabulary)

    def near(w):
        return difflib.get_close_matches(w, vocabulary, 1, .78) if len(w) > 3 else []
    if not any(known(w) for w in q):                                  # wrong keyboard layout, but a typo is more likely if something similar exists
        other = [BRANDS.get(w, w) for w in tokens(' '.join(words).lower().translate(LAYOUT))]
        if any(known(w) for w in other) or (any(near(w) for w in other) and not any(near(w) for w in q)):
            q = other
    fixed = []
    for w in q:
        if not known(w) and len(w) > 3:
            like = near(w)
            if like:
                print(t(f'«{w}» не встречается, ищу «{like[0]}»', f'"{w}" is not found, looking for "{like[0]}"'))
                w = like[0]
        fixed.append(w)
    weight = {w: 1 / (1 + sum(1 for d in docs if ' ' + stem(w) in d[3])) ** .5 + .15 for w in fixed}

    def rank(rows):
        out = []
        for p, where, text, norm in rows:
            hit = [w for w in fixed if ' ' + stem(w) in norm]
            if hit:
                out.append((-len(set(hit)) / len(set(fixed)) - sum(weight[w] for w in set(hit)), p, where, text))
        return sorted(out, key=lambda x: (round(x[0], 1), x[1]))
    found, files = rank(docs), [x for x in rank(lib) if x[0] <= -.5]
    for _, _, where, text in found[:limit]:
        print('• ' + where)
        flat = ' '.join(text.split())
        at = min((i for i in (flat.lower().find(stem(w)) for w in fixed) if i >= 0), default=0)
        print('   ' + ('…' if at > 60 else '') + flat[max(0, at - 60):at + 260])
    if files:
        print(t('\nФайлы библиотеки:', '\nFiles of the library:'))
        for x in files[:limit]:
            print('   ' + x[2])
    if not found and not files:
        print(t('ничего не нашлось', 'nothing found'))
    return [x[2] for x in found[:limit]], [x[2] for x in files[:limit]]


# ---------------------------------------------------------------- schematics
SHEETS = {
    'start': r"POWER[\s\-_]*(ON|UP)?[\s\-_]*SEQUENC|PWR[\s\-_]*SEQ|SEQUENCE\s+DIAGRAM|TIMING\s+(DIAGRAM|CHART)|POWER\s+ON\s+TIMING|上电时序|时序",
    'power_tree': r"POWER\s*(TREE|MAP|RAIL|DELIVERY|BLOCK|DISTRIBUTION|BUDGET)|PWR\s*(TREE|MAP|BLOCK)|VOLTAGE\s+RAIL",
    'block': r"BLOCK\s*DIAGRAM|SYSTEM\s+BLOCK|BLOCK\s+DIA",
    'charger': r"\b(BQ24[0-9]{3}|BQ25[0-9]{3}|ISL95[0-9]{2}|ISL923[0-9]|ISL88[0-9]{2}|SN2867|OZ8[0-9]{2}|RT9466|MP2[0-9]{3})[A-Z]*\b|CHARGER",
    'ec': r"\b(IT8[0-9]{3}|IT55[0-9]{2}|KB9[0-9]{2,3}|KB39[0-9]{2}|NPCE[0-9]{2,3}|NPCX[0-9]{3}|MEC1[0-9]{3}|MEC5[0-9]{3}|ENE\s?KB)[A-Z0-9\-]*\b|EMBEDDED\s+CONTROLLER|\bKBC\b",
    'type_c': r"\b(TPS6598[0-9]|TPS6599[0-9]|CCG[3-8][A-Z]*|CYPD[0-9]{4}|RTS54[0-9]{2}|IT885[0-9]|RT17[0-9]{2}|ANX74[0-9]{2}|PS87[0-9]{2})[A-Z0-9\-]*\b|TYPE[\s\-]?C|USB[\s\-]?C\b",
    'cpu_power': r"\bVCORE\b|\bVCCCORE\b|CPU\s+(VR|CORE|POWER)|IMVP|\bSVID\b|\bVR_ON\b|VRM",
}
BOARD = re.compile(r"\b(LA-[A-Z]?[0-9]{3,4}P|NM-[A-Z][0-9]{3}|DA[0Z][A-Z0-9]{2,4}MB[0-9A-Z]{3,4}|6050A[0-9]{7}|[0-9]{5}-[0-9](?=\D)|MS-[0-9A-Z]{4,5}|X[0-9]{3}[A-Z]{1,3})\b", re.I)
SCOLS = ['file', 'pages', 'text', 'boards', *SHEETS]
SIGNALS = [
    ('3 V для EC', '3 V for the EC', r"\+?(3V|3\.3V|3D3V|3V3|V3P3)_?(LP|VL|PCU|LDO|EC|KBC|LDO_EC|A_EC|A|AUX_KBC|AUX_S5|RTC_LDO)|V3P3A?_(EC|KBC|LDO)|P3V3A?L?_(LDO|KBC|EC)|P3V3AL"),
    ('включить дежурные', 'standby supplies on', r"EC_ON\w{0,3}|ALW_?ON|ALWON\w*|S5_ON|S5_ENABLE|\w*VSUS_ON|3VADSW_ON|3V_?5V_EN|(3|5)V(ALW)?_EN|M_ON|ALW_EN|EN_(5V_3V|3V_5V|3V|5V)|KBC_PWR_ON"),
    ('дежурные готовы', 'standby supplies good', r"(ALW|3VALW|5VALW|S5|SUS|DSW|3V5V|3V_5V|POK|RSMRST)_?(PWR_?G(OO)?D|PGOOD|PG|PWROK|POK)|DPWROK|PCH_DPWROK\w*|POK|3V3DS_PG|(3|5)V_PG"),
    ('RSMRST#', 'RSMRST#', r"\w*RSM_?RST\w*"),
    ('кнопка от корпуса', 'button from the case', r"(EC_|KBC_)?(ON_?/?_?OFF)(BTN|_BTN|_KEY)?|PWR_?SW\w*|POWER_SW\w*|KBC_PWR_?BTN\w*|NBSWON\d?|(EC_)?PWR_BTN(?!_OUT)\w*"),
    ('кнопка → чипсет', 'button → chipset', r"PBTN_OUT|DNBSWON|(PM|SIO|PCH|SB|CPU|APU|FCH|AC)_PWR_?BTN\w*|PWR_BTN_OUT|PWR_?BTN(_[NRLQ])?"),
    ('SLP_S4# (S5#)', 'SLP_S4# (S5#)', r"\w*SLP_?S[45]\w*|(PM_)?SUSC(?!_EC)(_\w+)?"),
    ('SLP_S3#', 'SLP_S3#', r"\w*SLP_?S3\w*|(PM_)?SUSB(?!_EC)(_\w+)?"),
    ('включить питание памяти', 'memory supply on', r"SYSON\w{0,2}|SUS_?ON|SUSC_EC|1\.[1235]V_(ON|EN)|A_ON|(VDDQ|DDR|MEM|VMEM)_\w*(EN|ON)|EN_(VRP)?VDDQ"),
    ('включить основные', 'main supplies on', r"SUSP|MAINON\w{0,2}|MAIN_ON|RUN_?ON\w{0,2}|RUN_EN\w*|SUSB_EC|B_ON|S0_ON|PM_S0_EN"),
    ('питания готовы', 'supplies good', r"HWPG|ALL_?SYS(TEM)?_?PW\w*|RUN_?PWR_?(OK|GD)|RUNPWROK\w*|S0_PWR_?GOOD|PWR_GOOD_3|VDDA_PG|VCCST_P\w*G\w*|SYS_PWR_?GD"),
    ('включить питание CPU', 'CPU supply on', r"(IMVP\d?_)?VR_?(ON|EN)(_\w{1,4})?|VRON|CPUCORE_ON|VCORE_(EN|ON)|CPU_VR_?(EN|ON)|(CPU|APU)_CORE_(EN|ON)|\w{0,6}_VR_ON|EN_P?VCORE|VRAVR_ON"),
    ('питание CPU готово', 'CPU supply good', r"(IMVP\d?_)?VR_(READY|RDY|PWR_?GD|PG|PWROK)\w{0,3}|VRM_PWRGD|VGATE\w{0,3}|CORE_PWRGD|CPUCORE_PW\w*|IMVP\w*_PW\w*|\w{0,6}VCORE_P(G|WRGD)|APU_PWRGD"),
    ('PCH_PWROK, SYS_PWROK', 'PCH_PWROK, SYS_PWROK', r"(\w{1,5}_)?(PCH|SYS)_?PWR?_?OK\w{0,3}|(FCH|SB|KBC)_PWR_?(OK|GD|GOOD)\w{0,3}|PM_PWROK\w{0,3}|RESET_OUT"),
    ('PROCPWRGD', 'PROCPWRGD', r"\w*(PROC|CPU)_?PWR_?(GD|GOOD)\w{0,3}|H_PWRGD"),
    ('PLTRST#', 'PLTRST#', r"\w*PLT_?RST\w*|\w*PCI_?RST\w*|(APU|FCH|SOC)_PCIE_RST\w*|LPC_RST\w*"),
]


def poppler(name):
    exe = name + ('.exe' if os.name == 'nt' else '')
    found = sorted(glob.glob(os.path.join(os.environ.get('LOCALAPPDATA', '/none'), 'Microsoft/WinGet/Packages/*oppler*/*/Library/bin', exe)))
    found += [os.path.join(d, exe) for d in os.environ.get('PATH', '').split(os.pathsep) if os.path.isfile(os.path.join(d, exe))]
    return found[0] if found else None


def pages(path):
    exe = poppler('pdftotext')
    if not exe:
        fail('нет Poppler: без него схемы не читаются', 'Poppler is not installed: schematics cannot be read without it')
    p = subprocess.run([exe, '-layout', '-enc', 'UTF-8', path, '-'], capture_output=True, timeout=110)
    out = p.stdout.decode('utf-8', 'replace').split('\f')
    return out[:-1] if out and not out[-1].strip() else out


def squeeze(n):
    out, i = [], 0
    while i < len(n):
        j = i
        while j + 1 < len(n) and n[j + 1] == n[j] + 1:
            j += 1
        out.append(str(n[i]) if i == j else f'{n[i]}-{n[j]}')
        i = j + 1
    return ', '.join(out[:12]) + (' …' if len(out) > 12 else '')


def read_csv(name):
    p = f'{DATA}/{name}'
    return list(csv.DictReader(open(p, encoding='utf-8-sig', newline=''), delimiter=';')) if os.path.exists(p) else []


def write_csv(name, cols, rows):
    os.makedirs(DATA, exist_ok=True)
    with open(f'{DATA}/{name}.tmp', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, cols, delimiter=';')
        w.writeheader()
        w.writerows(rows)
    os.replace(f'{DATA}/{name}.tmp', f'{DATA}/{name}')


def sheets(args):
    if args[:1] == ['find'] and len(args) > 1:
        w = ' '.join(args[1:]).lower()
        hit = [r for r in read_csv('sheets.csv') if w in r['file'].lower() or w in r['boards'].lower()]
        for r in hit:
            print(r['file'] + t('\n   найдено по словам, лист открыть и проверить: ', '\n   found by words, open the sheet and check: ') + '; '.join(f'{k}: {r[k]}' for k in SCOLS[1:] if r[k]))
        if not hit:
            print(t('нет в указателе: sheets add ФАЙЛ.pdf', 'not in the index: sheets add FILE.pdf'))
        return
    if args[:1] != ['add'] or len(args) < 2:
        fail('sheets add ФАЙЛ.pdf … | sheets find СЛОВО', 'sheets add FILE.pdf … | sheets find WORD')
    rows = {r['file']: r for r in read_csv('sheets.csv')}
    for f in args[1:]:
        f = os.path.abspath(f).replace('\\', '/')
        if not (os.path.isfile(f) and f.lower().endswith('.pdf')):
            fail('нет такого PDF: ' + f, 'no such PDF: ' + f)
        pp = pages(f)
        r = dict.fromkeys(SCOLS, '')
        r.update(file=f, pages=len(pp), text='yes' if sum(len(x.strip()) for x in pp) > 50 * max(1, len(pp)) else 'scan')
        r['boards'] = ', '.join(dict.fromkeys(m[1].upper() for m in BOARD.finditer(' '.join(pp[:3]) + ' ' + os.path.basename(f))))
        for k, rx in SHEETS.items():
            n = [i + 1 for i, x in enumerate(pp) if re.search(rx, x, re.I)]
            r[k] = squeeze(n) if len(n) <= max(6, len(pp) // 3) else t(f'на {len(n)} листах', f'on {len(n)} sheets')
        rows[f] = r
        print(f'{os.path.basename(f)}: ' + '; '.join(f'{k}: {r[k]}' for k in SCOLS[1:] if r[k]))
    write_csv('sheets.csv', SCOLS, [rows[k] for k in sorted(rows)])


def signals(path):
    if not os.path.isfile(path):
        fail('нет такого файла: ' + path, 'no such file: ' + path)
    names = {}
    for i, x in enumerate(pages(path), 1):
        for w in re.findall(r"(?<![\w.#/])[+-]?[A-Z0-9][A-Z0-9_./]*[A-Z0-9](?:#|_N\b)?(?:_[A-Z0-9]+)?(?![\w])", x):
            names.setdefault(w, set()).add(i)
    print(t('Найдено по словам: лист открыть и проверить, точку брать из чертежа платы.', 'Found by words: open the sheet and check it, take the point from the board file.'))
    for ru, en, rx in SIGNALS:
        v = sorted(((w, sorted(p)) for w, p in names.items() if len(w) < 28 and re.fullmatch(rx, w.lstrip('+-').replace('#', ''))), key=lambda x: (-len(x[1]), x[0]))
        print(f"{t(ru, en)}: " + ('; '.join(f"{w} ({squeeze(p[:6])}{' …' if len(p) > 6 else ''})" for w, p in v[:5]) or t('не найдено, может называться иначе', 'not found, may have another name')))


# ---------------------------------------------------------------- dumps
DCOLS = ['path', 'device', 'state', 'origin', 'note', 'date', 'size', 'sha256']
STATES = {'working': 'рабочий', 'dead': 'нерабочий', 'did not fit': 'не подошёл', 'unknown': 'неизвестно'}


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        while x := f.read(1 << 22):
            h.update(x)
    return h.hexdigest()


def dumps(args):
    rows, cmd, rest, o, i = read_csv('dumps.csv'), (args or ['show'])[0], [], {}, 1
    while i < len(args):
        if args[i].startswith('--') and i + 1 < len(args):
            o[args[i][2:]] = args[i + 1]
            i += 1
        else:
            rest.append(args[i])
        i += 1
    bad = set(o) - {'state', 'origin', 'note', 'device'}
    if bad:
        fail('ключи не поняты: ' + ', '.join(bad), 'unknown options: ' + ', '.join(bad))
    if 'state' in o:
        o['state'] = next((en for en, ru in STATES.items() if o['state'].lower() in (en, ru)), None) or fail('состояние: ' + ', '.join(STATES.values()), 'state: ' + ', '.join(STATES))
    if cmd == 'show':
        w = ' '.join(rest).lower()
        for r in rows:
            if w in (' '.join(r.values()) + ' ' + STATES.get(r['state'], '')).lower():
                print(f"{t(STATES.get(r['state'], r['state']), r['state'])} | {r['origin'] or '?'} | {r['path']}" + (f"\n      {r['device']} {r['note']}".rstrip() if r['device'] or r['note'] else ''))
        print(t(f'всего в реестре {len(rows)}', f'{len(rows)} in the register'))
    elif cmd == 'add' and len(rest) == 1:
        p = os.path.abspath(rest[0]).replace('\\', '/')
        if not os.path.isfile(p):
            fail('нет такого файла: ' + p, 'no such file: ' + p)
        if any(r['path'].lower() == p.lower() for r in rows):
            fail('уже в реестре, менять командой dumps mark', 'already in the register, change it with dumps mark')
        rows.append({**dict.fromkeys(DCOLS, ''), 'state': 'unknown', **o, 'path': p, 'date': datetime.date.today().isoformat(), 'size': os.path.getsize(p), 'sha256': sha(p)})
        write_csv('dumps.csv', DCOLS, rows)
        print(t('добавлено: ', 'added: ') + p)
    elif cmd == 'mark' and len(rest) == 1 and o:
        hit = [r for r in rows if rest[0].lower() in r['path'].lower()]
        if len(hit) != 1:
            fail(f'нужна одна строка, а подходит {len(hit)}', f'exactly one line is needed, {len(hit)} match')
        hit[0].update(o, date=datetime.date.today().isoformat())
        write_csv('dumps.csv', DCOLS, rows)
        print(t('помечено: ', 'marked: ') + hit[0]['path'])
    else:
        fail('dumps add ФАЙЛ … | dumps show [слово] | dumps mark СЛОВО --state …', 'dumps add FILE … | dumps show [word] | dumps mark WORD --state …')


# ---------------------------------------------------------------- backup
HEAVY = re.compile(r'\.(bin|rom|fd|cap|fz|cad|brd|tvw|bdv|zip|rar|7z|pdf|png|jpe?g|webp|mp4|mov)$', re.I)


def backup_files():
    for d, ds, fs in os.walk(R):
        ds[:] = [x for x in ds if x not in ('__pycache__', '.git', 'node_modules')]
        for f in fs:
            p = os.path.join(d, f).replace('\\', '/')
            if not f.endswith('.tmp') and os.path.isfile(p):
                yield p[len(R) + 1:], p
    for r in read_csv('dumps.csv'):                                   # registered dumps that live elsewhere
        if os.path.isfile(r['path']) and not r['path'].lower().startswith(R.lower() + '/'):
            yield 'OUTSIDE/' + r['path'].replace(':', ''), r['path']


def backup(args):
    dest = (CFG.get('backup_to') or '').replace('\\', '/').rstrip('/')
    if not dest:
        fail('папка для копии не задана: backup_to в workshop.json', 'no folder for the backup: backup_to in workshop.json')
    if (dest.lower() + '/').startswith(R.lower() + '/'):
        fail('копия должна лежать вне папки мастерской, лучше на другом диске', 'the backup must be outside the workshop folder, better on another drive')
    zips = lambda: sorted(glob.glob(dest + '/20*.zip'))
    if args[:1] == ['list']:
        for z in zips():
            print(os.path.basename(z), os.path.getsize(z) // 1024, 'KB')
        return 0
    if args[:1] == ['restore'] and len(args) in (2, 3):
        to = os.path.abspath(args[1])
        if os.path.exists(to) and os.listdir(to):
            fail('папка не пустая, назвать новую: ' + to, 'the folder is not empty, name a new one: ' + to)
        z = f'{dest}/{args[2]}' if len(args) == 3 else (zips() or [None])[-1]
        if not z or not os.path.isfile(z):
            fail('нет такой копии', 'no such backup')
        lost = 0
        with zipfile.ZipFile(z) as a:
            a.extractall(to, [n for n in a.namelist() if n != '_heavy.json'])
            for rel, name in json.loads(a.read('_heavy.json')).items():
                src = f'{dest}/heavy/{name}'
                if os.path.isfile(src):
                    os.makedirs(os.path.dirname(os.path.join(to, rel)), exist_ok=True)
                    shutil.copy2(src, os.path.join(to, rel))
                else:
                    lost += 1
                    print(t('нет в копии: ', 'missing in the backup: ') + rel)
        print(t(f'развёрнуто в {to}, не хватает файлов {lost}. Истории git в копии нет.', f'restored to {to}, files missing {lost}. The git history is not in the backup.'))
        moved(to.replace('\\', '/'))
        return 1 if lost else 0
    if args:
        fail('backup | backup list | backup restore ПАПКА [ИМЯ.zip]', 'backup | backup list | backup restore FOLDER [NAME.zip]')
    os.makedirs(dest + '/heavy', exist_ok=True)
    files = list(backup_files())
    mark = hashlib.sha256(json.dumps([(a, os.path.getsize(b), os.stat(b).st_mtime_ns) for a, b in files]).encode()).hexdigest()
    try:
        last = open(dest + '/last.txt', encoding='utf-8').read()
    except OSError:
        last = ''
    if mark == last:
        print(t('ничего не изменилось', 'nothing has changed'))
        return 0
    try:
        cache = json.load(open(dest + '/sums.json', encoding='utf-8'))
    except (OSError, ValueError):
        cache = {}
    heavy, name = {}, f"{dest}/{time.strftime('%Y-%m-%d_%H%M%S')}.zip"
    with zipfile.ZipFile(name + '.part', 'w', zipfile.ZIP_DEFLATED) as z:
        for rel, p in files:
            if HEAVY.search(p) or os.path.getsize(p) > 20 << 20:
                key = f'{p}|{os.path.getsize(p)}|{os.stat(p).st_mtime_ns}'
                cache[key] = cache.get(key) or sha(p)
                keep = cache[key] + os.path.splitext(p)[1].lower()
                if not os.path.exists(f'{dest}/heavy/{keep}'):
                    shutil.copy2(p, f'{dest}/heavy/{keep}.part')
                    if sha(f'{dest}/heavy/{keep}.part') != cache[key]:
                        fail('файл не сошёлся при копировании: ' + p, 'the file changed while being copied: ' + p)
                    os.replace(f'{dest}/heavy/{keep}.part', f'{dest}/heavy/{keep}')
                heavy[rel] = keep
            else:
                z.write(p, rel)
        z.writestr('_heavy.json', json.dumps(heavy, ensure_ascii=False))
    os.replace(name + '.part', name)
    json.dump(cache, open(dest + '/sums.json', 'w', encoding='utf-8'), ensure_ascii=False)
    open(dest + '/last.txt', 'w', encoding='utf-8').write(mark)
    for z in zips()[:-max(10, int(CFG.get('backup_keep', 200)))]:
        os.remove(z)
    print(t(f'копия: {os.path.basename(name)}, тяжёлых файлов {len(heavy)}', f'backup: {os.path.basename(name)}, heavy files {len(heavy)}'))
    return 0


# ---------------------------------------------------------------- the folder has moved
def old_root(cfg):
    """Where the folder thinks it lives: its own workshop.json is in the list of what to ask about."""
    return next((x[:-len('/workshop.json')] for x in cfg.get('ask_first', []) if x.endswith('/workshop.json')), None)


def moved(root):
    """Replaces the old path of the folder with the new one; otherwise the guard would protect a place that is no longer there."""
    p = root + '/workshop.json'
    if not os.path.exists(p):
        return 0
    cfg = json.load(open(p, encoding='utf-8-sig'))
    old = old_root(cfg)
    if not old or old.lower() == root.lower():
        print(t('пути папки верные', 'the paths of the folder are right'))
        return 0
    fix = lambda x: root + x[len(old):] if isinstance(x, str) and (x.lower() + '/').startswith(old.lower() + '/') else x
    for k, v in cfg.items():
        cfg[k] = [fix(x) for x in v] if isinstance(v, list) else fix(v)
    json.dump(cfg, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=2)
    for f in ('.claude/settings.json', '.codex/hooks.json', '.agents/hooks.json'):
        if os.path.exists(f'{root}/{f}'):
            s = open(f'{root}/{f}', encoding='utf-8-sig').read()
            open(f'{root}/{f}', 'w', encoding='utf-8', newline='\n').write(re.sub(re.escape(old), lambda m: root, s, flags=re.I))
    print(t(f'пути исправлены: {old} → {root}. Защиту проверить заново в новой сессии.', f'paths corrected: {old} → {root}. Try the guard again in a new session.'))
    return 0


# ---------------------------------------------------------------- doctor
def doctor():
    bad, later = 0, []

    def line(ok, name, hint=''):
        print(('OK  ' if ok else '--  ') + name + ('' if ok else '. ' + hint))
        return 0 if ok else 1
    bad += line(sys.version_info >= (3, 10), f'Python {sys.version.split()[0]}', t('нужен 3.10 или новее', '3.10 or newer is needed'))
    bad += line(os.path.exists(CFG_PATH), 'workshop.json', t('папка не настроена', 'the folder is not set up'))
    old = old_root(CFG)
    if old and old.lower() != R.lower():
        bad += line(False, t('папку перенесли', 'the folder was moved'), t(f'защита смотрит на старое место {old}: запустить workshop.py moved', f'the guard looks at the old place {old}: run workshop.py moved'))
    for m, why in (('numpy', t('нужен для расчёта узла и точки на фото', 'needed for the circuit calculation and points on photos')), ('PIL', t('нужен для картинок: pip install pillow', 'needed for pictures: pip install pillow'))):
        try:
            __import__(m)
            line(True, m)
        except ImportError:
            bad += line(False, m, why)
    bad += line(bool(poppler('pdftotext')), 'Poppler', t('нужен, чтобы читать схемы в PDF', 'needed to read schematics in PDF'))
    bad += line(bool(shutil.which('git')), 'git', t('нужен для истории', 'needed for the history'))
    for p in LIBRARY:
        bad += line(os.path.isdir(p), t('библиотека ', 'library ') + p, t('папки нет', 'no such folder'))
    if not LIBRARY:
        later.append(t('библиотека', 'library')); line(False, t('библиотека', 'library'), t('не задана: library в workshop.json', 'not set: library in workshop.json'))
    b = CFG.get('backup_to', '')
    done = bool(b) and bool(glob.glob(b + '/20*.zip'))
    line(done, t('копия ', 'backup ') + b, t('не задана: backup_to в workshop.json', 'not set: backup_to in workshop.json') if not b else t('ещё ни разу не сделана: workshop.py backup', 'has never been made: workshop.py backup'))
    if not done:
        later.append(t('копия', 'backup'))
    if b and os.path.splitdrive(b)[0].lower() == os.path.splitdrive(R)[0].lower():
        print('    ' + t('копия на том же диске: от поломки диска не спасёт', 'the backup is on the same drive: it will not survive a broken drive'))
    on = [n for n, f in (('Claude Code', '.claude/settings.json'), ('Codex', '.codex/hooks.json'), ('Antigravity', '.agents/hooks.json')) if os.path.exists(f'{R}/{f}') and 'guard.py' in open(f'{R}/{f}', encoding='utf-8').read()]
    if not on:
        later.append(t('защита', 'guard'))
    line(bool(on), t('защита записана в настройки: ', 'the guard is in the settings of: ') + ', '.join(on), t('не включена', 'not switched on'))
    print('    ' + t('board.py нужна программа NexusBV с её MCP-сервером (переменная NEXUSBV_MCP); без неё место детали даёт board_file.py', 'board.py needs the program NexusBV with its MCP server (variable NEXUSBV_MCP); without it board_file.py gives the place of a part'))
    print(t(f'не хватает: {bad}', f'missing: {bad}') + (t('; ещё не настроено: ', '; not set up yet: ') + ', '.join(later) if later else ''))
    return 0


def main(a):
    cmd = {'осмотр': 'doctor', 'новый': 'new', 'проверить': 'check', 'искать': 'search', 'собрать': 'index', 'листы': 'sheets', 'сигналы': 'signals', 'дампы': 'dumps', 'копия': 'backup', 'перенесли': 'moved'}.get((a or [''])[0], (a or [''])[0])
    rest = a[1:]
    if cmd == 'doctor':
        return doctor()
    if cmd == 'new' and rest:
        if len(rest) > 2:
            fail('аппарат и жалобу взять в кавычки: new "Dell Latitude 5420" "не включается"', 'put the device and the complaint in quotes: new "Dell Latitude 5420" "no power"')
        return new(*rest)
    if cmd == 'check':
        return check()
    if cmd == 'search' and rest:
        search(rest)
    elif cmd == 'index':
        index()
    elif cmd == 'sheets':
        sheets(rest)
    elif cmd == 'signals' and len(rest) == 1:
        signals(rest[0])
    elif cmd == 'dumps':
        dumps(rest)
    elif cmd == 'backup':
        return backup(rest)
    elif cmd == 'moved' and not rest:
        return moved(R)
    else:
        print(__doc__)
        return 0 if not a else 1


if __name__ == '__main__':
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding='utf-8')
    sys.exit(main(sys.argv[1:]) or 0)
