"""Сверка дампов до записи в чип. Файлы только читает, содержимое не печатает (в дампах серийники и ключи): только адреса и счёт.
  python -I -X utf8 сверка_дампов.py дамп.BIN                      паспорт: размер, сумма, регионы, хвост, не пустой ли
  python -I -X utf8 сверка_дампов.py чтение1.BIN чтение2.BIN       два чтения одного чипа: должны совпасть байт в байт
  python -I -X utf8 сверка_дампов.py до.BIN после.BIN --план 0x916B58+128,0x3000-0x3FFF
                                                                   правка: меняться может только названное в плане (адрес+длина или от-до)
  ... --ёмкость 16      ёмкость чипа в МБ с его маркировки; склейка двух чипов - 32+16 (каждая часть проверяется отдельно)
  ... --ёмкость 16 --пара   это один чип из двух, проверено по плате: регионы могут уходить во второй
Код выхода 0 - файлы совпали или все отличия внутри плана; 1 - отличия вне плана или без плана, разный размер, подозрительный файл
(хотя бы один: два одинаково пустых чтения - тоже 1). Недочитанный файл обычного размера (8 МБ с чипа на 16) виден только с --ёмкость:
перед записью называть её всегда. По одному размеру обрезать файл скрипт не советует.
Порядок работы с правкой - в правилах агента, «Дампы и прошивка»."""
import sys, os, struct, hashlib, bisect
NAMES = ['дескриптор', 'BIOS', 'ME', 'GbE', 'PDR', 'DevExp1', 'BIOS2', 'рег.7', 'EC', 'DevExp2', 'IE', '10GbE-A', 'рег.12', '10GbE-B', 'рег.14', 'PTT']
STD = [1 << n for n in range(8, 27)] + [192 << 10, 384 << 10]     # EEPROM от 256 байт, EC 64 ... 384 КБ, флешки до 64 МБ
def regions(b):
    """Карта регионов из дескриптора Intel: [(имя, начало, конец)]. Пусто - дескриптора нет (AMD, часть чипа, EC)."""
    if b[16:20] != bytes.fromhex('5aa5f00f'): return []
    base = ((struct.unpack_from('<I', b, 0x14)[0] >> 16) & 0xff) << 4; out = []
    for i, n in enumerate(NAMES):
        if base + 4 * i + 4 > min(len(b), 0x1000): break
        v = struct.unpack_from('<I', b, base + 4 * i)[0]; s, e = (v & 0x7fff) << 12, ((v >> 16) & 0x7fff) << 12 | 0xfff
        if (i == 0 or v not in (0, 0xffffffff)) and s < e: out.append((n, s, e))     # у дескриптора запись нулевая: 0-0xfff
    return out
def broken_map(b, R):
    """Что не так с картой: сигнатура Intel есть, а региона BIOS нет, или основные регионы налезают друг на друга. Пусто - всё в порядке или карты нет."""
    if b[16:20] != bytes.fromhex('5aa5f00f'): return ''
    if not any(n == 'BIOS' for n, _, _ in R): return 'дескриптор Intel есть, а региона BIOS в карте нет: карта стёрта или повреждена'
    m = sorted((s, e, n) for n, s, e in R if n in ('дескриптор', 'BIOS', 'ME', 'GbE')); hit = next(((x[2], y[2]) for x, y in zip(m, m[1:]) if y[0] <= x[1]), None)
    return f'в карте регионы {hit[0]} и {hit[1]} налезают друг на друга' if hit else ''
def where(R, p): return next((n for n, s, e in R if s <= p <= e), 'вне регионов' if R else '')
def passport(f, parts=None, pair=False):
    cap = sum(parts) if parts else None
    b = open(f, 'rb').read(); n = len(b); bad = []; print(f'== {os.path.basename(f)}\n   размер {n} байт ({n / 2**20:.2f} МБ), sha256 {hashlib.sha256(b).hexdigest()}')
    if cap and n != cap:
        print(f'   ! размер не равен названной ёмкости {cap} байт: ' + (f'не хватает {cap - n}, файл недочитан' if n < cap else f'лишних {n - cap}. Сначала выяснить, откуда хвост, и только потом делать копию по ёмкости чипа'))
        bad.append('размер не равен ёмкости чипа')
    elif not cap and n not in STD:
        print('   ! такого размера у чипа не бывает: файл недочитан, с лишним хвостом или склеен из двух чипов. НЕ обрезать и не писать;'
              '\n     прочитать ёмкость по маркировке и повторить с ключом --ёмкость 16 (склейка: --ёмкость 32+16)')
        bad.append('размер не равен ёмкости чипа')
    core = b[:cap] if cap else b; o = 0
    for k, size in enumerate(parts or [n], 1):
        x = core[o:o + size]; o += size; h = len(x) // 2; what = f'часть {k} склейки' if parts and len(parts) > 1 else 'весь файл'
        ff = x.count(0xff) / max(len(x), 1); zz = x.count(0) / max(len(x), 1)
        if ff >= 0.99 or zz >= 0.99: print(f'   ! почти {what} из', 'FF' if ff > zz else '00', '- чип пустой или не прочитан'); bad.append('пустой')
        if h and len(x) % 2 == 0 and x[:h] == x[h:]: print(f'   ! половины одинаковые ({what}): проверить маркировку и выбранную в программаторе ёмкость, прочитать ещё раз'); bad.append('половины одинаковые')
    R = regions(b)
    print('   регионы:', '; '.join(f'{x} {s:#x}-{e:#x}' for x, s, e in R) if R else 'дескриптора Intel нет (AMD, отдельный EC или часть чипа)')
    if broken_map(b, R): print('   ! ' + broken_map(b, R)); bad.append('карта регионов')
    if R and max(e for _, _, e in R) >= len(core):
        if cap == n and pair and len(parts) == 1: print('   замечание: регионы уходят во второй чип пары')
        else: print('   ! регионы выходят за размер файла: дамп неполный, чужой или это один чип из двух (проверить по плате, тогда --ёмкость и --пара)'); bad.append('неполный')
    return b, R, bad
def plan(t):
    """'0x10+4,0x100-0x1FF' -> отсортированные [(от, до)] включительно."""
    P = []
    for x in filter(None, (y.strip() for y in t.split(','))):
        if '+' in x: a, l = x.split('+'); a = int(a, 0); P.append((a, a + int(l, 0) - 1))
        else: a, e = x.split('-'); P.append((int(a, 0), int(e, 0)))
    if any(a > e for a, e in P): sys.exit('в плане конец раньше начала')
    M = []                                                       # пересекающиеся и смежные участки слить: иначе верная правка покажется вне плана
    for a, e in sorted(P):
        if M and a <= M[-1][1] + 1: M[-1] = (M[-1][0], max(M[-1][1], e))
        else: M.append((a, e))
    return M
def compare(a, b, P, R=()):
    """Отличия в общей части: (участки для показа [от, до, байт], байт всего, байт вне плана, участки вне плана).
    Участок не переходит границу региона: иначе байт из BIOS засчитается за ME."""
    edge = sorted({x for _, s, e in R for x in (s, e + 1)}); zone = lambda p: bisect.bisect_right(edge, p)
    n = min(len(a), len(b)); S = []; total = out = 0; O = []; starts = [p[0] for p in P or []]
    for o in range(0, n, 4096):
        x, y = a[o:o + 4096], b[o:o + 4096]
        if x == y: continue
        for i in range(len(x)):
            if x[i] == y[i]: continue
            p = o + i; total += 1
            if S and p - S[-1][1] <= 16 and zone(p) == zone(S[-1][1]): S[-1][1] = p; S[-1][2] += 1
            else: S.append([p, p, 1])
            if P is not None:
                k = bisect.bisect_right(starts, p) - 1
                if k < 0 or p > P[k][1]:
                    out += 1
                    if O and p - O[-1][1] <= 16 and zone(p) == zone(O[-1][1]): O[-1][1] = p
                    else: O.append([p, p])
    return S, total, out, O
def main(a):
    P = parts = None; pair = '--пара' in a; a = [x for x in a if x != '--пара']
    if '--ёмкость' in a:
        i = a.index('--ёмкость'); parts = [int(float(x) * 2**20) for x in a[i + 1].replace(',', '.').split('+')]; del a[i:i + 2]
        if any(x <= 0 for x in parts): sys.exit('ёмкость должна быть больше нуля, у склейки - каждая часть')
    if '--план' in a: i = a.index('--план'); P = plan(a[i + 1]); del a[i:i + 2]
    if len(a) not in (1, 2) or not all(os.path.isfile(f) for f in a): print(__doc__); return 1
    if P is not None:
        if len(a) != 2: sys.exit('с ключом --план нужны два файла: до и после. План НЕ проверен')
        if not P: sys.exit('план пустой, проверять нечего')
        if P[0][0] < 0 or P[-1][1] >= min(os.path.getsize(f) for f in a): sys.exit(f'план выходит за конец файла: {P[-1][1]:#x}. Проверить адреса')
    A, RA, badA = passport(a[0], parts, pair)
    if len(a) == 1: return 1 if badA else 0
    B, RB, badB = passport(a[1], parts, pair); code = 0
    if badA or badB:
        code = 1; print('\n! ПОДОЗРИТЕЛЬНЫЙ ФАЙЛ, см. строки с «!» выше. Даже если файлы совпадут, это не доказывает, что чип прочитан верно. Не писать.')
    if len(A) != len(B): print(f'\n! РАЗНЫЙ РАЗМЕР: {len(A)} и {len(B)} байт. Сравниваю общую часть.'); code = 1
    if RA != RB: print('! карта регионов разная: сдвиг регионов при сборке или дампы от разных плат'); code = 1
    S, total, out, O = compare(A, B, P, RA)
    if not total:
        print('\nОбщая часть совпадает байт в байт.' + ('' if not code else ' Но выше есть замечания с «!»: это не «всё хорошо».'))
        if P: print('! в плане были изменения, а файлы одинаковые: правка не внесена'); code = 1
        return code
    print(f'\nОтличается байт: {total}, участков: {len(S)}')
    by = {}
    for s, e, c in S: k = where(RA, s); by[k] = by.get(k, 0) + c
    if RA: print('   по регионам: ' + '; '.join(f'{k} {v}' for k, v in by.items()))
    for s, e, c in S[:40]: print(f'   {s:#010x}-{e:#010x}  длина {e - s + 1}, изменено {c}  {where(RA, s)}')
    if len(S) > 40: print(f'   ... и ещё участков: {len(S) - 40}')
    if P is None:
        print('\nПлана нет. Для двух чтений одного чипа любое отличие значит плохой контакт: прочитать ещё раз, не писать.\nДля правки указать --план: тогда проверю, что изменилось только задуманное.'); return 1
    same = [f'{s:#x}-{e:#x}' for s, e in P if A[s:e + 1] == B[s:e + 1]]
    if same: print('   замечание: в плане, но не изменилось: ' + ', '.join(same))
    if out:
        print(f'\n! ВНЕ ПЛАНА изменено байт: {out}. Участки:'); [print(f'   {s:#010x}-{e:#010x}  {where(RA, s)}') for s, e in O[:40]]
        print('Стоп: править и писать нельзя, пока каждый лишний байт не объяснён.'); return 1
    print('\nВсе отличия внутри плана.' + (' Но выше есть замечания с «!».' if code else '')); return code
if __name__ == '__main__':
    for s in (sys.stdout, sys.stderr): s.reconfigure(encoding='utf-8')
    sys.exit(main(sys.argv[1:]))
