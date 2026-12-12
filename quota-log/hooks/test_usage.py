import json
import os
import tempfile
import unittest
from unittest.mock import patch

import usage


class UsageTest(unittest.TestCase):
    def test_price_of(self):
        p, known = usage.price_of('claude-opus-5-5', 50_000)
        self.assertTrue(known)
        self.assertEqual(p, (4, 5, 8, 0.20, 20))

        p_low, known_low = usage.price_of('claude-haiku-5-5', 80_000)
        p_high, known_high = usage.price_of('claude-haiku-5-5', 150_000)
        self.assertTrue(known_low and known_high)
        self.assertNotEqual(p_low, p_high)

        p_fb, known_fb = usage.price_of('unknown-model-x', 1000)
        self.assertFalse(known_fb)
        self.assertEqual(p_fb, (4, 5, 8, 0.20, 20))

    def test_cost_of(self):
        u = {
            'input_tokens': 1_000_000,
            'cache_creation_input_tokens': 200_000,
            'cache_read_input_tokens': 500_000,
            'output_tokens': 100_000,
            'cache_creation': {'ephemeral_1h_input_tokens': 200_000, 'ephemeral_5m_input_tokens': 0},
        }
        usd, known = usage.cost_of('claude-opus-5-5', u)
        self.assertTrue(known)
        self.assertAlmostEqual(usd, 7.7, places=6)

        usd_fast, _ = usage.cost_of('claude-opus-5-5', {**u, 'speed': 'fast', 'inference_geo': 'us'})
        self.assertAlmostEqual(usd_fast, 7.7 * 2 * 1.1, places=6)

    def test_label_of(self):
        self.assertEqual(
            usage.label_of('<command-name>compact</command-name><command-args>focus on auth</command-args>'),
            '/compact focus on auth',
        )
        self.assertEqual(
            usage.label_of('<system-reminder>ignored</system-reminder> hello   world '),
            'hello world',
        )

    def test_cache_hit_and_invalidation_on_append(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = os.path.join(tmp, '.claude', 'projects', 'demo')
            os.makedirs(proj, exist_ok=True)
            sid = 'sess-cache-test'
            jsonl = os.path.join(proj, f'{sid}.jsonl')

            def write_round(fp, idx, pid):
                fp.write(json.dumps({
                    'type': 'user',
                    'timestamp': f'2026-12-04T10:0{idx}:00Z',
                    'promptId': pid,
                    'message': {'content': f'Question round {idx}'},
                }) + '\n')
                fp.write(json.dumps({
                    'type': 'assistant',
                    'timestamp': f'2026-12-04T10:0{idx}:10Z',
                    'message': {
                        'id': f'msg-{idx}',
                        'model': 'claude-opus-5-5',
                        'content': [{'type': 'text', 'text': f'Reply round {idx}'}],
                        'usage': {
                            'input_tokens': 100,
                            'cache_creation_input_tokens': 0,
                            'cache_read_input_tokens': 900,
                            'output_tokens': 50,
                        },
                    },
                }) + '\n')

            with open(jsonl, 'w', encoding='utf-8') as f:
                write_round(f, 1, 'p1')

            with patch.dict(os.environ, {'HOME': tmp, 'TMPDIR': tmp}):
                cold = usage.analyze_session(sid, use_cache=True)
                hot = usage.analyze_session(sid, use_cache=True)
                no_cache = usage.analyze_session(sid, use_cache=False)
                self.assertEqual(cold, no_cache)
                self.assertEqual(hot, cold)
                self.assertEqual(cold['count'], 1)

                # Appending a second round must invalidate the cache
                with open(jsonl, 'a', encoding='utf-8') as f:
                    write_round(f, 2, 'p2')

                updated = usage.analyze_session(sid, use_cache=True)
                fresh = usage.analyze_session(sid, use_cache=False)
                self.assertEqual(updated, fresh)
                self.assertEqual(updated['count'], 2)


if __name__ == '__main__':
    unittest.main()
