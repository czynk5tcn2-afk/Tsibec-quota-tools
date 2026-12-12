#!/usr/bin/env python3
"""Compute per-turn tokens, cache hit rate, and estimated cost from Claude Code transcripts.

Usage: python3 usage.py <session-id>
Finds ~/.claude/projects/*/<session-id>.jsonl (and <session-id>/subagents/*.jsonl),
and prints one JSON line: {"rounds": [...], "model": "..."}.

Plugins have a 4 MB file-read limit while long transcripts can exceed 10 MB,
so this script handles transcript parsing out-of-process.
"""
import glob
import hashlib
import json
import os
import re
import sys
import tempfile

# USD per 1M tokens (checked 2026-10-09 at platform.claude.com/docs/en/about-claude/pricing)
# Order: input, cache write (5m), cache write (1h), cache read, output
# Longer prefixes go first so more specific models match before shorter ones.
PRICES = [
    ('fable-5-1', (10, 12.5, 20, 0.25, 50)),
    ('mythos-5-1', (10, 12.5, 20, 0.25, 50)),
    ('fable-5', (10, 12.5, 20, 1, 50)),
    ('mythos-5', (10, 12.5, 20, 1, 50)),
    ('opus-5-5', (4, 5, 8, 0.20, 20)),
    ('opus-5', (5, 6.25, 10, 0.50, 25)),
    ('opus-4-8', (5, 6.25, 10, 0.50, 25)),
    ('opus-4-7', (5, 6.25, 10, 0.50, 25)),
    ('opus-4-6', (5, 6.25, 10, 0.50, 25)),
    ('opus-4-5', (5, 6.25, 10, 0.50, 25)),
    ('opus-4', (15, 18.75, 30, 1.50, 75)),
    ('sonnet-5-5', (2, 2.5, 4, 0.10, 10)),
    ('sonnet-5', (2, 2.5, 4, 0.20, 10)),
    ('sonnet-4', (3, 3.75, 6, 0.30, 15)),
    ('haiku-4-5', (1, 1.25, 2, 0.10, 5)),
    ('haiku-3-5', (0.8, 1, 1.6, 0.08, 4)),
]
# Haiku 5.5 uses two tiers based on prompt length (100k tokens)
HAIKU_55 = ((0.10, 0.125, 0.20, 0.01, 0.50), (0.50, 0.625, 1, 0.05, 2.50))
FALLBACK = 'opus-5-5'


def price_of(model, prompt_tokens):
    m = (model or '').lower()
    if 'haiku-5-5' in m:
        return HAIKU_55[1 if prompt_tokens > 100_000 else 0], True
    for key, p in PRICES:
        if key in m:
            return p, True
    return dict(PRICES)[FALLBACK], False


def cost_of(model, u):
    inp = u.get('input_tokens') or 0
    cr = u.get('cache_read_input_tokens') or 0
    cw = u.get('cache_creation_input_tokens') or 0
    split = u.get('cache_creation') or {}
    cw1h = split.get('ephemeral_1h_input_tokens') or 0
    cw5 = split.get('ephemeral_5m_input_tokens') or 0
    if cw5 + cw1h != cw:
        cw5 = cw - cw1h
    out = u.get('output_tokens') or 0
    p, known = price_of(model, inp + cr + cw)
    usd = (inp * p[0] + cw5 * p[1] + cw1h * p[2] + cr * p[3] + out * p[4]) / 1_000_000
    if u.get('speed') == 'fast':
        usd *= 2
    if u.get('inference_geo') == 'us':
        usd *= 1.1
    return usd, known


TAG = re.compile(r'<([a-zA-Z][\w-]*)[^>]*>[\s\S]*?</\1>')


def text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return '\n'.join(c.get('text', '') for c in content if isinstance(c, dict) and c.get('type') == 'text')
    return ''


def is_tool_result(content):
    return isinstance(content, list) and len(content) > 0 and all(
        isinstance(c, dict) and c.get('type') == 'tool_result' for c in content
    )


def label_of(text):
    """Prompt prefix: keep only the slash command name and strip system tags."""
    cmd = re.search(r'<command-name>\s*(/?[^<\s]+)\s*</command-name>', text)
    if cmd:
        name = cmd.group(1)
        args = re.search(r'<command-args>([\s\S]*?)</command-args>', text)
        rest = (args.group(1).strip() if args else '')
        return (name if name.startswith('/') else '/' + name) + (' ' + rest if rest else '')
    return ' '.join(TAG.sub(' ', text).split())


def read_lines(path):
    try:
        with open(path, encoding='utf-8') as f:
            for line in f:
                try:
                    yield json.loads(line)
                except ValueError:
                    continue
    except OSError:
        return


def find(session):
    base = os.path.expanduser('~/.claude/projects')
    hits = glob.glob(os.path.join(base, '*', session + '.jsonl'))
    if not hits:
        return None
    return max(hits, key=lambda p: os.path.getmtime(p))


def _cache_file(path):
    cache_dir = os.path.join(tempfile.gettempdir(), 'quota-log-usage-cache')
    key = hashlib.sha256(path.encode('utf-8')).hexdigest()[:16]
    return cache_dir, os.path.join(cache_dir, f'{key}.json')


def _signature(paths):
    sig = []
    for p in paths:
        try:
            st = os.stat(p)
            sig.append([p, st.st_mtime_ns, st.st_size])
        except OSError:
            sig.append([p, None, None])
    return sig


def analyze_session(session, use_cache=True):
    path = find(session)
    if not path:
        return {'error': 'transcript not found', 'rounds': []}

    sub_dir = os.path.join(os.path.dirname(path), session, 'subagents')
    sub_files = sorted(glob.glob(os.path.join(sub_dir, '*.jsonl')))
    sig = _signature([path, *sub_files])
    cache_dir, cache_path = _cache_file(path)

    if use_cache:
        try:
            with open(cache_path, encoding='utf-8') as f:
                cached = json.load(f)
            if cached.get('sig') == sig and isinstance(cached.get('result'), dict):
                return cached['result']
        except (OSError, ValueError):
            pass

    rounds = []
    seen_prompts = set()
    # A single reply may span multiple JSONL lines with identical usage; keep the last line per message id.
    msgs = {}
    order = []
    last_model = ''

    def new_round(entry, text, auto):
        rounds.append({
            'at': entry.get('timestamp', ''),
            'end': entry.get('timestamp', ''),
            'prompt': label_of(text)[:60],
            'reply': '',
            'auto': auto,
            'aborted': False,
            'compacted': False,
            'tools': 0,
        })

    for e in read_lines(path):
        t = e.get('type')
        if t == 'user':
            msg = e.get('message') or {}
            content = msg.get('content')
            if e.get('isMeta') or e.get('isCompactSummary') or e.get('isVisibleInTranscriptOnly'):
                continue
            text = text_of(content)
            if rounds and 'Request interrupted by user' in text:
                rounds[-1]['aborted'] = True
                continue
            if is_tool_result(content):
                if rounds:
                    rounds[-1]['end'] = e.get('timestamp', rounds[-1]['end'])
                continue
            pid = e.get('promptId')
            if pid and pid in seen_prompts:
                continue
            if '<local-command-stdout>' in text or '<local-command-stderr>' in text:
                continue
            if pid:
                seen_prompts.add(pid)
            kind = (e.get('origin') or {}).get('kind')
            new_round(e, text, kind is not None and kind != 'human')
        elif t == 'assistant':
            if not rounds or e.get('isApiErrorMessage'):
                continue
            msg = e.get('message') or {}
            mid = msg.get('id') or e.get('uuid')
            r = rounds[-1]
            r['end'] = e.get('timestamp', r['end'])
            side = bool(e.get('isSidechain'))
            if mid not in msgs:
                order.append(mid)
            msgs[mid] = (len(rounds) - 1, msg.get('model', ''), msg.get('usage') or {}, side)
            if not side:
                if msg.get('model') and msg.get('model') != '<synthetic>':
                    last_model = msg.get('model')
                for c in msg.get('content') or []:
                    if not isinstance(c, dict):
                        continue
                    if c.get('type') == 'tool_use':
                        r['tools'] += 1
                    elif c.get('type') == 'text' and c.get('text', '').strip():
                        # Overwrite on each text block so we keep the opening snippet of the final reply.
                        r['reply'] = ' '.join(c['text'].split())[:60]
        elif t == 'system':
            if e.get('subtype') == 'compact_boundary' and rounds:
                rounds[-1]['compacted'] = True

    # Subagent transcripts live under <session-id>/subagents/; attribute each to the round that spawned it.
    starts = [r['at'] for r in rounds]
    for sub in sub_files:
        for e in read_lines(sub):
            if e.get('type') != 'assistant' or e.get('isApiErrorMessage'):
                continue
            ts = e.get('timestamp', '')
            idx = 0
            for i, s in enumerate(starts):
                if s and ts >= s:
                    idx = i
            if not rounds:
                continue
            msg = e.get('message') or {}
            mid = 'sub:' + (msg.get('id') or e.get('uuid') or '')
            if mid not in msgs:
                order.append(mid)
            msgs[mid] = (idx, msg.get('model', ''), msg.get('usage') or {}, True)

    for r in rounds:
        r.update({'input': 0, 'cacheWrite': 0, 'cacheRead': 0, 'output': 0, 'usd': 0.0, 'context': 0, 'requests': 0})
    unknown = set()
    ttl = 5
    for mid in order:
        idx, model, u, side = msgs[mid]
        if not u or model == '<synthetic>':
            continue
        r = rounds[idx]
        inp = u.get('input_tokens') or 0
        cw = u.get('cache_creation_input_tokens') or 0
        cr = u.get('cache_read_input_tokens') or 0
        r['input'] += inp
        r['cacheWrite'] += cw
        r['cacheRead'] += cr
        r['output'] += u.get('output_tokens') or 0
        usd, known = cost_of(model, u)
        r['usd'] += usd
        if not known:
            unknown.add(model)
        if not side:
            r['requests'] += 1
            r['context'] = inp + cw + cr
            split = u.get('cache_creation') or {}
            if split.get('ephemeral_1h_input_tokens'):
                ttl = 60
            elif split.get('ephemeral_5m_input_tokens'):
                ttl = 5

    for i, r in enumerate(rounds):
        r['n'] = i + 1
        r['usd'] = round(r['usd'], 4)

    result = {
        'rounds': rounds[-400:],
        'count': len(rounds),
        'model': last_model,
        # Cache TTL in minutes based on whether the latest cache write used 1h or 5m tier.
        'ttlMinutes': ttl,
        'lastAt': rounds[-1]['end'] if rounds else '',
        'unknownModels': sorted(unknown),
        'total': {
            k: sum(r[k] for r in rounds) for k in ('input', 'cacheWrite', 'cacheRead', 'output', 'usd', 'tools')
        },
    }

    if use_cache:
        try:
            os.makedirs(cache_dir, exist_ok=True)
            tmp_path = f'{cache_path}.{os.getpid()}.tmp'
            with open(tmp_path, 'w', encoding='utf-8') as f:
                json.dump({'sig': sig, 'result': result}, f, ensure_ascii=False)
            os.replace(tmp_path, cache_path)
        except OSError:
            pass

    return result


def main():
    if len(sys.argv) < 2:
        print(json.dumps({'error': 'no session id'}))
        return
    print(json.dumps(analyze_session(sys.argv[1]), ensure_ascii=False))


if __name__ == '__main__':
    main()
