"""Which fault in a circuit gives these readings. Describe the circuit in a few lines from the schematic, give the multimeter
readings, and the script tries the faults one at a time.

  python -I -X utf8 tools/circuit_faults.py circuit.txt                     what a healthy circuit should read
  python -I -X utf8 tools/circuit_faults.py circuit.txt ACDET=0.74 ADP=0    the list of suspects and the next point to probe
  python -I -X utf8 tools/circuit_faults.py circuit.txt --all               a table: fault - voltages
  python -I -X utf8 tools/circuit_faults.py test                            self-test on circuits with a known answer

The circuit (ground is 0, values are 10k 1M 0.05; do NOT list parts marked "not installed"):
  V  +3V 3.3               supply                       R  R369 +3V HWPG 10k      resistor
  D  D8 HWPG VRM 0.3       diode: anode cathode drop    M  PQ9 ACDET ADP 0 1.6    N-channel MOSFET: drain gate source threshold
  C  PC1 ACDET 0           capacitor: only its short    X  EC HWPG 0 1M           load of a chip, never treated as faulty
  F  PU VOUT FB 0.6 5      converter with feedback: output, FB pin, reference, highest possible output
  T  ACDET HWPG            points the probe can reach; without this line, all of them
Single faults are tried: open, value gone up or down (down also covers dirt in parallel and a wrong part), short, leakage from a net
to ground and to the supplies, a missing supply, a converter that gives no output. The value is fitted to the readings.
It cannot do: the logic inside chips, ripple, timing, two faults at once. A match is a version to check with the next measurement,
not a verdict. The 10 MOhm of the multimeter is taken into account.
"""
import math
import os
import sys
from typing import NamedTuple

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))     # with -I the folder of the script is not in the path by itself
from lang import english, t

HELP_RU = """Какая поломка в узле даёт такие замеры. Узел описать строчками по схеме, дать числа мультиметра — программа переберёт поломки по одной.

  python -I -X utf8 tools/circuit_faults.py узел.txt                         что покажет исправный узел
  python -I -X utf8 tools/circuit_faults.py узел.txt ACDET=0.74 ADP=0        список виновников и следующая точка
  python -I -X utf8 tools/circuit_faults.py узел.txt --all                   таблица: поломка — напряжения
  python -I -X utf8 tools/circuit_faults.py test                             самопроверка на узлах с известным ответом

Узел (земля — 0, номиналы 10k 1M 0.05; детали с пометкой «не ставится» НЕ вписывать):
  V  +3V 3.3               питание                  R  R369 +3V HWPG 10k      резистор
  D  D8 HWPG VRM 0.3       диод: анод катод падение  M  PQ9 ACDET ADP 0 1.6    N-ключ: сток затвор исток порог
  C  PC1 ACDET 0           конденсатор: только его пробой    X  EC HWPG 0 1M   нагрузка чипа, её не ломать
  F  PU VOUT FB 0.6 5      преобразователь с обратной связью: выход, вывод FB, опорное, потолок выхода
  T  ACDET HWPG            точки, куда можно встать щупом; нет строки — все
Перебираются одиночные поломки: обрыв, номинал вырос или упал (упал — это и грязь параллельно, и чужой номинал), пробой, утечка узла на землю
и на питания, нет питания, преобразователь молчит. Номинал подгоняется под замер.
Не умеет: логику микросхем, пульсации, время, две поломки сразу. Совпало — это версия для замера, а не приговор. Мультиметр 10 МОм учтён.
"""

OPEN_OHMS, SHORT_OHMS = 1e10, 0.5
GATE_SHORT_OHMS = 5.
METER_OHMS = 10e6
TOLERANCE_VOLTS, TOLERANCE_SHARE = 0.05, 0.07                      # a reading matches within 50 mV or 7 %, whichever is larger


# ---------------------------------------------------------------- values

def parse_value(text):
    """10k, 1M, 0.05. The Russian letters for kilo and mega are accepted too."""
    multipliers = {"k": 1e3, "к": 1e3, "K": 1e3, "К": 1e3, "M": 1e6, "М": 1e6}
    text = text.replace(",", ".")
    if text[-1] in "mм":
        raise ValueError(t("a lowercase m is unclear: mega is a capital M, milli is a decimal, 0.001",
                           "строчная m неясна: мега — большая M, милли — дробью, 0.001"))
    return float(text[:-1]) * multipliers[text[-1]] if text[-1] in multipliers else float(text)


def parse_ohms(text):
    if parse_value(text) <= 0:
        raise ValueError(t("resistance must be greater than zero", "сопротивление должно быть больше нуля"))
    return parse_value(text)


def short_ohms(ohms):
    """Resistance as a short text."""
    if ohms >= 1e6:
        return f"{ohms/1e6:.3g} " + t("MOhm", "МОм")
    if ohms >= 1e3:
        return f"{ohms/1e3:.3g} " + t("kOhm", "кОм")
    return f"{ohms:.3g} " + t("Ohm", "Ом")


# ---------------------------------------------------------------- the solver

class Circuit:
    """Nodal analysis of a DC circuit: resistors, supplies, diodes, N-channel MOSFETs, converters with feedback."""

    def __init__(self):
        self.nodes = {"0": 0}
        self.resistors = []
        self.diodes = []
        self.mosfets = []
        self.currents = []
        self.converters = []
        self.pump = None

    def node(self, name):
        return self.nodes.setdefault(name, len(self.nodes))

    def add_resistor(self, a, b, ohms):
        self.resistors.append((self.node(a), self.node(b), 1 / ohms))

    def add_supply(self, net, volts, ohms=0.05):
        self.add_resistor(net, "0", ohms)
        self.currents.append((self.node(net), volts / ohms))

    def add_diode(self, anode, cathode, drop=0.3):
        self.diodes.append((self.node(anode), self.node(cathode), 1e-3 * math.exp(-drop / 0.04)))

    def add_mosfet(self, drain, gate, source, threshold=1.8, gain=20.):
        self.mosfets.append((self.node(drain), self.node(gate), self.node(source), threshold, gain))

    def add_converter(self, output, feedback, reference, ceiling):
        self.converters.append((self.node(output), self.node(feedback), reference, ceiling))

    def add_charge_pump(self, output, base, volts=6.1, amps=60e-6):
        self.pump = (self.node(output), self.node(base), volts, amps)

    def solve(self, start=None):
        # a converter holds the reference on FB ("regulates"), or has hit its highest output ("ceiling") or zero ("zero")
        states = ["regulates"] * len(self.converters)
        for _ in range(4):
            x = self._solve(start, states)
            new_states = list(states)
            for i, (output, _feedback, _reference, ceiling) in enumerate(self.converters):
                if states[i] == "regulates":
                    new_states[i] = "ceiling" if x[output] > ceiling else "zero" if x[output] < -.01 else "regulates"
            if new_states == states:
                break
            states = new_states
        return x

    def _solve(self, start, states):
        size = len(self.nodes)
        x = np.zeros(size) if start is None or len(start) != size else start.copy()
        G_linear = np.zeros((size, size))
        I_linear = np.zeros(size)
        for a, b, g in self.resistors:
            G_linear[a, a] += g
            G_linear[b, b] += g
            G_linear[a, b] -= g
            G_linear[b, a] -= g
        for a, amps in self.currents:
            I_linear[a] += amps
        for tie in [10.0 ** -k for k in range(0, 13)]:             # the artificial tie of the nodes is released step by step, otherwise it does not converge
            anchor = x.copy()
            for _ in range(80):
                tied = tie > 2e-12
                G = G_linear + np.eye(size) * (tie if tied else 1e-12)
                I = I_linear + (tie * anchor if tied else 0)

                def add_branch(a, b, amps, slope_a, slope_b, extra=()):    # a current from a to b and its derivatives by node voltage
                    for node, slope in ((a, slope_a), (b, slope_b), *extra):
                        G[a, node] += slope
                        G[b, node] -= slope
                    rest = amps - slope_a * x[a] - slope_b * x[b] - sum(slope * x[node] for node, slope in extra)
                    I[a] -= rest
                    I[b] += rest

                for anode, cathode, saturation in self.diodes:
                    e = math.exp(max(min((x[anode] - x[cathode]) / 0.04, 32.), -60))
                    g = saturation / 0.04 * e + 1e-12
                    add_branch(anode, cathode, saturation * (e - 1) + 1e-12 * (x[anode] - x[cathode]), g, -g)
                for drain, gate, source, threshold, gain in self.mosfets:
                    high, low = (drain, source) if x[drain] >= x[source] else (source, drain)
                    overdrive, vds = x[gate] - x[low] - threshold, x[high] - x[low]
                    if overdrive <= 0:
                        amps, gm, gds = 0., 0., 1e-12
                    elif vds < overdrive:
                        amps, gm, gds = gain * (overdrive * vds - vds * vds / 2), gain * vds, gain * (overdrive - vds) + 1e-12
                    else:
                        amps, gm, gds = gain / 2 * overdrive * overdrive, gain * overdrive, 1e-12
                    add_branch(high, low, amps, gds, -gds - gm, ((gate, gm),))
                for (output, feedback, reference, ceiling), state in zip(self.converters, states):
                    G[output, output] += 1e3
                    if state == "regulates":
                        G[output, feedback] += 2e6
                        I[output] += 2e6 * reference
                    elif state == "ceiling":
                        I[output] += 1e3 * ceiling
                if self.pump:
                    output, base, volts, limit = self.pump
                    if volts - (x[output] - x[base]) > limit * 1e4:
                        I[output] += limit
                    else:
                        G[output, output] += 1e-4
                        G[output, base] -= 1e-4
                        I[output] += volts * 1e-4
                y = np.zeros(size)
                y[1:] = np.linalg.solve(G[1:, 1:], I[1:])
                step = np.clip(y - x, -1., 1.)
                x += step
                if np.abs(step).max() < 1e-6:
                    break
        return x


# ---------------------------------------------------------------- the circuit file

def nets_of(part):
    """Nets a part is connected to. A part is (letter, name, nets..., values...); for a supply the name is the net."""
    return {"V": part[1:2], "M": part[2:5]}.get(part[0], part[2:4])


def read_circuit(text):
    """Returns parts, points the probe can reach, all nets."""
    parts, points = [], []
    for number, line in enumerate(text.splitlines(), 1):
        words = line.split("#")[0].split()
        if not words:
            continue
        needed = {"V": (3,), "R": (5,), "X": (5,), "D": (4, 5), "M": (5, 6), "C": (4,), "F": (6,)}.get(words[0])
        if needed and len(words) not in needed:
            counts = t(" or ", " или ").join(map(str, needed))
            raise SystemExit(t(f'line {number}: "{line.strip()}" - {len(words)} words, {counts} needed',
                               f"строка {number}: «{line.strip()}» — слов {len(words)}, а нужно {counts}"))
        try:
            if words[0] == "T":
                points += words[1:]
            elif words[0] == "V":
                parts.append(("V", words[1], parse_value(words[2])))
            elif words[0] in ("R", "X"):
                parts.append((words[0], words[1], words[2], words[3], parse_ohms(words[4])))
            elif words[0] == "D":
                parts.append(("D", words[1], words[2], words[3], parse_value(words[4]) if len(words) > 4 else .3))
            elif words[0] == "M":
                parts.append(("M", words[1], words[2], words[3], words[4], parse_value(words[5]) if len(words) > 5 else 1.6))
            elif words[0] == "C":
                parts.append(("C", words[1], words[2], words[3]))
            elif words[0] == "F":
                parts.append(("F", words[1], words[2], words[3], parse_value(words[4]), parse_value(words[5])))
            else:
                raise ValueError(t("unknown kind of line", "не знаю такую строку"))
        except (IndexError, ValueError, KeyError) as e:
            raise SystemExit(t(f'line {number}: "{line.strip()}" - {e}', f"строка {number}: «{line.strip()}» — {e}"))
    if not any(part[0] == "V" for part in parts) and not any(part[0] == "F" for part in parts):
        raise SystemExit(t("no supply: add a V line", "нет питания: добавить строку V"))
    names = [part[1] for part in parts]
    for name in names:
        if names.count(name) > 1:
            raise SystemExit(t(f'"{name}" is listed twice: use different names', f"«{name}» вписано дважды: дать разные имена"))
    for part in parts:
        for net in nets_of(part):
            if net.upper() in ("GND", "ЗЕМЛЯ", "О", "O"):          # the letter O, Russian and Latin, typed instead of zero
                raise SystemExit(t(f'{part[1]}: write ground as the digit 0, not "{net}"',
                                   f"{part[1]}: землю писать цифрой 0, а не «{net}»"))
    nets = []
    for part in parts:
        for net in nets_of(part):
            if net != "0" and net not in nets:
                nets.append(net)
    for point in points:
        if point not in nets:
            raise SystemExit(t(f"there is no point {point} in the circuit", f"точки {point} в узле нет"))
    if points:                                                     # we ask to measure the supplies first, so they are always accepted
        points += [part[1] for part in parts if part[0] == "V" and part[1] not in points]
    return parts, points or nets, nets


# ---------------------------------------------------------------- faults

class Fault(NamedTuple):
    """One fault. The healthy circuit is None instead of a fault."""
    suspect: tuple              # ("part", name), ("supply", net), ("output", converter) or ("leak", net)
    kind: str                   # open, short, drain-source, gate-source, gate-drain, value, missing, silent, leak
    factor: float = 0.          # value: how many times the value has changed
    nominal: float = 0.         # value: what it should be, in ohms
    rail: str = ""              # leak: where to, "0" is ground
    ohms: float = 0.            # leak: its resistance


def suspect_name(fault):
    """Who is to blame, for a person."""
    what, name = fault.suspect
    if what == "supply":
        return t(f"supply {name}", f"питание {name}")
    if what == "output":
        return t(f"no output from {name}", f"выхода {name} нет")
    if what == "leak":
        return t(f"leakage {name}", f"утечка {name}")
    return name


def fault_text(fault):
    """What has happened to it, for a person."""
    if fault.kind == "value":
        before, after = short_ohms(fault.nominal), short_ohms(fault.nominal * fault.factor)
        if fault.factor > 1:
            return t(f"went up from {before} to {after}", f"вырос с {before} до {after}")
        return t(f"went down from {before} to {after}", f"упал с {before} до {after}")
    if fault.kind == "leak":
        where = t("ground", "землю") if fault.rail == "0" else fault.rail
        return t(f"{fault.ohms/1e3:.3g} kOhm to {where}", f"{fault.ohms/1e3:.3g} кОм на {where}")
    return {
        "open": t("open", "обрыв"),
        "short": t("shorted", "накоротко"),
        "drain-source": t("drain-source short", "сток–исток"),
        "gate-source": t("gate-source short", "затвор–исток"),
        "gate-drain": t("gate-drain short", "затвор–сток"),
        "missing": t("missing", "нет"),
        "silent": t("voltages will not show the reason: with the power off, output to ground - is there a short, then the upper FB resistor "
                    "in ohms, then the enable and the supply of the chip; the chip itself last",
                    "напряжения причину не покажут: без питания выход на землю — нет ли КЗ, потом верхнее плечо FB в омах, "
                    "потом команда и питание чипа; сам чип последним"),
    }[fault.kind]


def list_faults(parts, nets):
    """All single faults to try; the first one is None, the healthy circuit."""
    supplies = [part[1] for part in parts if part[0] == "V"]
    faults = [None]
    for part in parts:
        letter, name = part[:2]
        suspect = ("part", name)
        if letter == "R":
            faults.append(Fault(suspect, "open"))
            faults += [Fault(suspect, "value", factor=factor, nominal=part[4]) for factor in (3, 10, 50, 1000, .33, .1, .02)]
            if part[4] > 100:
                faults.append(Fault(suspect, "short"))
        if letter == "D":
            faults += [Fault(suspect, "open"), Fault(suspect, "short")]
        if letter == "M":
            faults += [Fault(suspect, kind) for kind in ("open", "drain-source", "gate-source", "gate-drain")]
        if letter == "C":
            faults.append(Fault(suspect, "short"))
        if letter == "V":
            faults.append(Fault(("supply", name), "missing"))
        if letter == "F":
            faults.append(Fault(("output", name), "silent"))
    for net in nets:
        if net in supplies:
            continue
        faults += [Fault(("leak", net), "leak", rail=rail, ohms=ohms)
                   for rail in ["0", *supplies] for ohms in (20., 2e3, 5e3, 1e4, 2e4, 5e4, 1e5, 2e5)]
    return faults


def build(parts, fault):
    """The circuit with this fault in it; None is the healthy one."""
    circuit = Circuit()
    suspect = fault.suspect if fault else None
    for part in parts:
        letter, name = part[:2]
        kind = fault.kind if suspect == ("part", name) else None
        if letter == "V":
            if suspect != ("supply", name):
                circuit.add_supply(name, part[2])
            else:
                circuit.add_resistor(name, "0", 100.)
        elif letter in ("R", "X"):
            circuit.add_resistor(part[2], part[3], OPEN_OHMS if kind == "open" else SHORT_OHMS if kind == "short"
                                 else part[4] * (fault.factor if kind else 1))
        elif letter == "D":
            if kind == "short":
                circuit.add_resistor(part[2], part[3], SHORT_OHMS)
            elif kind:
                circuit.add_resistor(part[2], part[3], OPEN_OHMS)
            else:
                circuit.add_diode(part[2], part[3], part[4])
        elif letter == "M":
            drain, gate, source, threshold = part[2:6]
            if kind != "open":
                circuit.add_mosfet(drain, gate, source, threshold, .1)
                circuit.add_diode(source, drain, .6)
            circuit.add_resistor(drain, source, SHORT_OHMS if kind == "drain-source" else OPEN_OHMS)
            circuit.add_resistor(gate, source, GATE_SHORT_OHMS if kind == "gate-source" else OPEN_OHMS)
            circuit.add_resistor(gate, drain, GATE_SHORT_OHMS if kind == "gate-drain" else OPEN_OHMS)
        elif letter == "C":
            circuit.add_resistor(part[2], part[3], SHORT_OHMS if kind else OPEN_OHMS)
        elif letter == "F":
            if suspect != ("output", name):
                circuit.add_converter(part[2], part[3], part[4], part[5])
            else:
                circuit.add_resistor(part[2], "0", 1e4)
    if fault and fault.kind == "leak":
        circuit.add_resistor(suspect[1], fault.rail, fault.ohms)
    return circuit


def readings(parts, points, fault):
    """What the multimeter shows at each point; it is connected to one point at a time and loads it."""
    x = None
    result = {}
    for point in points:
        circuit = build(parts, fault)
        circuit.add_resistor(point, "0", METER_OHMS)
        x = circuit.solve(x)
        result[point] = float(x[circuit.nodes[point]])
    return result


# ---------------------------------------------------------------- the search

def mismatch(measured, calculated):
    """The worst difference in units of the tolerance: up to 1 is a match."""
    return max(abs(measured[point] - calculated[point]) / max(TOLERANCE_VOLTS, TOLERANCE_SHARE * abs(calculated[point]))
               for point in measured)


def separation(values, weights):
    """How well a point separates the versions: 0 means they all read the same there."""
    groups = [0.]
    previous = None
    for value, weight in sorted(zip(values, weights)):
        if previous is not None and value - previous > 2 * max(TOLERANCE_VOLTS, TOLERANCE_SHARE * abs(value)):
            groups.append(0.)
        groups[-1] += weight
        previous = value
    total = sum(groups)
    return -sum(group / total * math.log(group / total) for group in groups if group)


def refine(parts, points, measured, fault):
    """The same fault with the value or the leakage fitted to the readings more closely than the step of the table."""
    if fault.kind == "value":
        current = fault.factor
        lowest = 1.05 if current > 1 else 0
        highest = min(current * 6, .95) if current < 1 else current * 6

        def variant(amount):
            return fault._replace(factor=amount)
    else:
        current = fault.ohms
        lowest = 5
        highest = current * 6

        def variant(amount):
            return fault._replace(ohms=amount)

    def cost(log_amount):
        return mismatch(measured, readings(parts, list(measured), variant(math.exp(log_amount))))

    low, high = math.log(max(current / 6, lowest) or 1e-9), math.log(highest)
    for _ in range(16):
        a, b = low + (high - low) * .382, low + (high - low) * .618
        if cost(a) <= cost(b):
            high = b
        else:
            low = a
    return variant(math.exp((low + high) / 2))


def diagnose(parts, points, nets, measured):
    """A list of (mismatch, fault, readings) from the best to the worst, those of it that match, and the next point to probe."""
    calculated = {fault: readings(parts, points, fault) for fault in list_faults(parts, nets)}
    best = {}
    for fault, values in calculated.items():
        if fault and fault.kind in ("value", "leak"):
            group = (fault.suspect, fault.rail if fault.kind == "leak" else fault.factor > 1)
            candidate = (mismatch(measured, values), fault)
            best[group] = min(best.get(group, (1e9, None)), candidate, key=lambda item: item[0])
    for distance, fault in best.values():
        if distance < .2 or distance > 30:
            continue
        refined = refine(parts, points, measured, fault)
        calculated[refined] = readings(parts, points, refined)
    ranked = sorted(((mismatch(measured, values), fault, values) for fault, values in calculated.items()), key=lambda item: item[0])
    matching = [item for item in ranked if item[0] <= 1]
    remaining = [point for point in points if point not in measured]
    next_point = None
    suspects = [fault.suspect if fault else None for _, fault, _ in matching]
    if len(set(suspects)) > 1 and remaining:
        weights = [1 / suspects.count(suspect) for suspect in suspects]    # every suspect weighs the same, however many variants it has
        scores = {point: separation([values[point] for _, _, values in matching], weights) for point in remaining}
        point = max(scores, key=scores.get)
        next_point = point if scores[point] > .01 else None
    return ranked, matching, next_point


# ---------------------------------------------------------------- self-test

Z8E = """V VA 19
R PR71 VA ADP 1M
R PR69 ADP 0 1M
R PJ6:3_contact ADP 0 0.1
M PQ9 ACDET ADP 0 1.6
R PR245 VA ACDET 866k
R PR246 ACDET 0 137k"""
HWPG = """V +3V 3.3
V VRM_supply 3.3
R R369 +3V HWPG 10k
R VRM_pullup VRM_supply VRM 10k
D D8 HWPG VRM 0.3
X EC HWPG 0 1M"""
VDDP = """F PU2000 VOUT FB 0.6 5
R PR2008 VOUT SENSE 10
R PR2010 SENSE FB 11.8k
R PR2011 FB 0 20k"""


def self_test():
    """Returns the number of failed checks."""
    failed = []

    def check(what, got, expected, tolerance=.03):
        good = abs(got - expected) <= tolerance
        print(t("ok  ", "ок  ") if good else t("BAD ", "НЕТ "), what, t(f"{got:.3f}, expected {expected}", f"{got:.3f}, ждали {expected}"))
        if not good:
            failed.append(what)

    def suspects(parts, points, nets, measured):
        return {fault.suspect for _, fault, _ in diagnose(parts, points, nets, measured)[1] if fault}

    parts, points, nets = read_circuit(Z8E)
    check(t("Z8E, healthy ACDET", "Z8E, ACDET исправный"), readings(parts, points, None)["ACDET"], 2.56)
    check(t("Z8E, contact 3 of the connector open", "Z8E, контакт 3 разъёма в обрыве"),
          readings(parts, points, Fault(("part", "PJ6:3_contact"), "open"))["ACDET"], 0.)
    found = suspects(parts, points, nets, {"ACDET": .74, "ADP": 0.})
    check(t("Z8E, 0.74 V: leakage of ACDET is among the suspects", "Z8E, 0,74 В: утечка ACDET среди виновников"),
          float(("leak", "ACDET") in found), 1.)
    check(t("Z8E, 0.74 V: the connector contact is not to blame", "Z8E, 0,74 В: контакт разъёма не виноват"),
          float(("part", "PJ6:3_contact") in found), 0.)

    parts, points, nets = read_circuit(VDDP)
    check(t("VDDP_S5 by the schematic sheet, 0.95 V", "VDDP_S5 по листу 0,95 В"), readings(parts, points, None)["VOUT"], .954, .01)
    fp6_parts = read_circuit(VDDP.replace("11.8k", "5.1k"))[0]
    check(t("VDDP_S5, the FP6 variant, 0.75 V", "VDDP_S5, вариант FP6 0,75 В"), readings(fp6_parts, points, None)["VOUT"], .753, .01)
    check(t("0.75 V: PR2010 that went down is to blame", "0,75 В: виноват упавший PR2010"),
          float(("part", "PR2010") in suspects(parts, points, nets, {"VOUT": .753, "FB": .6})), 1.)
    check(t("PR2008 went from 10 Ohm to 16.9 kOhm", "PR2008 10 Ом стал 16,9 кОм"),
          float(("part", "PR2008") in suspects(parts, points, nets, {"VOUT": 1.46, "FB": .6, "SENSE": .954})), 1.)
    check(t("HWPG = 0: supply +3V is missing", "HWPG = 0: нет питания +3V"),
          float(("supply", "+3V") in suspects(*read_circuit(HWPG), {"HWPG": 0.})), 1.)
    silent_found = any(fault.kind == "silent" for _, fault, _ in diagnose(parts, points, nets, {"VOUT": 0.})[1] if fault)
    check(t("VOUT = 0: the chip is not named as the only suspect", "VOUT = 0: чип не назван единственным виновником"), float(silent_found), 1.)
    check(t("T without the supply: the supply is accepted anyway", "T без питания: питание всё равно принимается"),
          float("+3V" in read_circuit(HWPG + "\nT HWPG")[1]), 1.)
    check(t("no lower resistor: the output equals the reference", "нет нижнего резистора — на выходе опорное"),
          readings(parts, points, Fault(("part", "PR2011"), "open"))["VOUT"], .6, .01)

    parts, points, nets = read_circuit(HWPG)
    check(t("healthy HWPG", "HWPG исправный"), readings(parts, points, None)["HWPG"], 3.27, .05)
    print(t("wrong:", "не так:"), len(failed))
    return len(failed)


# ---------------------------------------------------------------- command line

def parse_measured(arguments, points):
    """ACDET=0.74 ADP=0 -> {"ACDET": 0.74, "ADP": 0.0}"""
    measured = {}
    for argument in arguments:
        point, _, volts = argument.partition("=")
        if point not in points or not volts:
            known = ", ".join(points)
            raise SystemExit(t(f'cannot read "{argument}": POINT=VOLTS is needed, points: {known}',
                               f"не понял «{argument}»: нужно ТОЧКА=ВОЛЬТЫ, точки: {known}"))
        not_a_number = t(f'"{argument}": write volts as a number, for example {point}=0.74',
                         f"«{argument}»: вольты писать числом, например {point}=0.74")
        try:
            measured[point] = float(volts.replace(",", "."))
        except ValueError:
            raise SystemExit(not_a_number)
        if not math.isfinite(measured[point]):
            raise SystemExit(not_a_number)
    return measured


def volts_list(values, skip=()):
    return [f"{point}={volts:.2f}" for point, volts in values.items() if point not in skip]


def report(parts, points, nets, measured):
    """Prints the suspects and the next point."""
    ranked, matching, next_point = diagnose(parts, points, nets, measured)
    if any(fault is None for _, fault, _ in matching):
        print(t("the readings also fit a healthy circuit", "замеры укладываются и в исправный узел"))
    by_suspect = {}
    for item in matching:
        if item[1]:
            by_suspect.setdefault(item[1].suspect, []).append(item)
    if by_suspect:
        print(t("fits, from the best to the worst:", "подходит, от лучшего к худшему:"))
    for items in list(by_suspect.values())[:12]:
        variants = "; ".join(fault_text(fault) for _, fault, _ in items[:4])
        print(f"  {suspect_name(items[0][1])}: {variants}".ljust(70), *volts_list(items[0][2], measured))
    if not matching:
        print(t("no single fault fits: a mistake in the circuit file, two faults, or a chip is to blame. The closest:",
                "ни одна одиночная поломка не подходит: ошибка в узле, две поломки или виновата микросхема. Ближе всего:"))
        for _, fault, values in ranked[:4]:
            print(f"  {suspect_name(fault)}: {fault_text(fault)}" if fault else t("  healthy", "  исправный"), *volts_list(values))
    unmeasured = [part[1] for part in parts if part[0] == "V" and part[1] not in measured]
    for part in parts:
        if part[0] != "V" or part[1] not in measured:
            continue
        name, expected, got = part[1], part[2], measured[part[1]]
        blamed = any(fault and fault.suspect == ("supply", name) for _, fault, _ in matching)
        if not blamed and abs(got - expected) > max(TOLERANCE_VOLTS, TOLERANCE_SHARE * abs(expected)):
            print(t(f"supply {name} is {got:g} V instead of {expected:g}: find out why first; to calculate the rest, "
                    f"put V {name} {got:g} in the circuit file",
                    f"питание {name} — {got:g} В вместо {expected:g}: сначала искать, почему; чтобы посчитать остальное, "
                    f"вписать в узел V {name} {got:g}"))
    if unmeasured:
        print(t("measure the supplies first, they are assumed to be good:", "сначала померить питания, они приняты исправными:"),
              ", ".join(unmeasured))
    if matching and next_point and next_point not in unmeasured:
        when = t("then", "потом") if unmeasured else t("next", "следующая")
        print(t(f"{when} point: {next_point} - it separates these versions best", f"{when} точка: {next_point} — сильнее всего делит эти версии"))
    elif len(by_suspect) > 1 and not next_point:
        print(t("voltages cannot separate them any further: use an ohmmeter with the power off, then remove parts one at a time",
                "по напряжениям их больше не разделить: без питания — омметром, потом снимать по одной"))


def main(argv):
    argv = english(argv, {"проверка": "test", "--все": "--all"})
    if not argv or argv[0] in ("-h", "--help"):
        print(t(__doc__, HELP_RU))
        return 0
    if argv[0] == "test":
        return self_test()
    try:
        with open(argv[0], encoding="utf-8-sig") as file:
            text = file.read()
    except OSError:
        raise SystemExit(t(f"cannot open the circuit file: {argv[0]}", f"не открылся файл узла: {argv[0]}"))
    except UnicodeDecodeError:
        raise SystemExit(t(f"save the circuit file as UTF-8: {argv[0]}", f"файл узла сохранить в UTF-8: {argv[0]}"))
    parts, points, nets = read_circuit(text)
    healthy = readings(parts, points, None)
    unit = t("V", "В")
    print(t("healthy circuit:", "исправный узел:"), ", ".join(f"{point} {volts:.2f} {unit}" for point, volts in healthy.items()))
    if "--all" in argv:
        for fault in list_faults(parts, nets)[1:]:
            print(f"{suspect_name(fault)}: {fault_text(fault)}".ljust(52), *volts_list(readings(parts, points, fault)))
        return 0
    measured = parse_measured(argv[1:], points)
    if measured:
        report(parts, points, nets, measured)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
