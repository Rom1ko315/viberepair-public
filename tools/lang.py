"""The language of messages: English or Russian. Used by the other scripts, not run on its own.

The first that is set wins: the variable VIBEREPAIR_LANG (en or ru), "lang" in workshop.json of the folder
the script lives in, the language of Windows. Anything else means English."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _find():
    v = os.environ.get('VIBEREPAIR_LANG', '').lower()
    if v in ('en', 'ru'):
        return v
    try:
        return 'ru' if json.load(open(ROOT + '/workshop.json', encoding='utf-8-sig')).get('lang') == 'ru' else 'en'
    except (OSError, ValueError, AttributeError):
        pass
    try:
        import ctypes
        return 'ru' if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3ff == 0x19 else 'en'
    except (ImportError, AttributeError, OSError):
        return 'en'


LANG = _find()
RU = LANG == 'ru'


def t(en, ru):
    """The message in the chosen language."""
    return ru if RU else en


def english(argv, names):
    """Russian names of commands and options replaced by the English ones, so that both work.
    names: {'привязать': 'fit', '--опора': '--anchor'}. Values are left alone: only a whole argument that is in the list is changed,
    a command only in the first place, an option anywhere, also as --option=value."""
    out = []
    for i, a in enumerate(argv):
        key, eq, value = a.partition('=')
        if key.startswith('--') and key in names:
            a = names[key] + eq + value
        elif i == 0 and a in names:
            a = names[a]
        out.append(a)
    return out
