"""F2621 (owner 2026-12-26, he watches the live log: nothing for ten minutes while the author step asked its further sources): a run says at least every 30 seconds where it is.

`each(items, what, unit)` goes round a loop and knows its place, `at(what)` names the step that follows. A thread writes a line when nothing else was written for SILENCE seconds:
'Authors, further sources: 12 of 40 people, about 3 min left' - the time only from what this very loop has measured, never a guess."""
import logging, threading, time

SILENCE, TICK = 25, 2   # seconds without a line; how often the thread looks. Together under 30
_S = {'last': time.monotonic(), 'at': '', 'since': time.monotonic(), 'loops': [], 'on': None, 'off': False}


def said():
    """A line was written (called by the log router of abs_ratings.py)."""
    _S['last'] = time.monotonic()


def at(what):
    """The step that begins now."""
    _S.update(at=what, since=time.monotonic())


def each(items, what, unit=''):
    """Goes round the items like a plain loop and keeps the place."""
    items = list(items); me = {'what': what, 'unit': unit, 'n': 0, 'of': len(items), 't': time.monotonic()}; _S['loops'].append(me)
    try:
        for x in items: yield x; me['n'] += 1
    finally: _S['loops'][:] = [x for x in _S['loops'] if x is not me]


def left(me, now):
    """', about 3 min left' as measured, or '' (fewer than three done, or under ten seconds)."""
    gone = now - me['t']
    if me['n'] < 3 or gone < 10 or me['n'] >= me['of']: return ''
    s = gone / me['n'] * (me['of'] - me['n']); return f', about {max(1, round(s / 60))} min left' if s >= 60 else ', less than a minute left'


def line(now=None):
    now = now or time.monotonic(); me = next((x for x in reversed(_S['loops']) if x['of'] > 1), None)
    if me: return f"   ⏳ {me['what']}: {me['n']} of {me['of']}{' ' + me['unit'] if me['unit'] else ''}{left(me, now)}"
    return f"   ⏳ {_S['at'] or 'The run'}: still at work ({(s := int(now - _S['since'])) // 60}:{s % 60:02d} min)"


def look(now=None):
    """Writes the line when it is time. -> True when it did"""
    if _S['off'] or (now or time.monotonic()) - _S['last'] < SILENCE: return False
    said(); logging.info(line(now)); return True


def stop():
    """The run is over: no line after its summary."""
    _S['off'] = True


def start():
    if _S['on'] and _S['on'].is_alive(): return
    def go():
        while not _S['off']:
            time.sleep(TICK)
            try: look()
            except Exception: pass   # a line in the log never stops a run
    said(); _S['off'] = False; _S['since'] = time.monotonic(); _S['on'] = threading.Thread(target=go, name='pulse', daemon=True); _S['on'].start()
