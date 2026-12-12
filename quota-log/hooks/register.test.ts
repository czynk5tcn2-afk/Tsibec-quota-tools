import { describe, expect, test } from 'claude-code/testing'

import { contextLine, diff, fromCsv, hitOf, levelOf, roundTitle, sideLines, sumOf, toCsv, tok, usd } from './register'
import type { UsageReport, UsageRound } from '../types'

const round = (over: Partial<UsageRound> = {}): UsageRound => ({
  n: 1,
  at: '2026-10-09T12:00:00.000Z',
  end: '2026-10-09T12:02:10.000Z',
  prompt: 'Show the entire session on the right half',
  reply: 'Drafting the implementation plan and open questions',
  auto: false,
  aborted: false,
  compacted: false,
  tools: 3,
  requests: 4,
  input: 100,
  cacheWrite: 900,
  cacheRead: 9000,
  output: 500,
  usd: 0.31,
  context: 200_000,
  ...over,
})

describe('Number formatting', () => {
  test('token formatting', () => {
    expect(tok(843)).toBe('843')
    expect(tok(32_000)).toBe('32.0k')
    expect(tok(5_160_000)).toBe('5.16M')
    expect(tok(125_000_000)).toBe('125.0M')
  })
  test('USD formatting', () => {
    expect(usd(0.314)).toBe('~$0.31')
    expect(usd(15.41)).toBe('~$15.4')
  })
  test('total tokens and cache hit rate', () => {
    expect(sumOf(round())).toBe(10_500)
    expect(hitOf(round())).toBe(90)
    expect(hitOf(round({ input: 0, cacheWrite: 0, cacheRead: 0 }))).toBe(0)
  })
})

describe('Context weather', () => {
  test('1M window thresholds at 20/40/60', () => {
    expect(levelOf(10, 1_000_000)).toBe(0)
    expect(levelOf(20, 1_000_000)).toBe(1)
    expect(levelOf(45, 1_000_000)).toBe(2)
    expect(levelOf(70, 1_000_000)).toBe(3)
  })
  test('200k window thresholds at 40/60/75', () => {
    expect(levelOf(30, 200_000)).toBe(0)
    expect(levelOf(50, 200_000)).toBe(1)
    expect(levelOf(80, 200_000)).toBe(3)
  })
  test('hints and colors', () => {
    const at = Date.parse('2026-10-09T12:10:00.000Z')
    const report = { lastAt: '2026-10-09T12:05:00.000Z', ttlMinutes: 60 } as UsageReport
    expect(contextLine({ contextPercent: 5, contextTokens: 50_000, window: 1_000_000 }, report, at)?.text).toBe('☀ Context 5% (50.0k)')
    const rainy = contextLine({ contextPercent: 45, window: 1_000_000 }, report, at)
    expect(rainy?.text).toBe('🌧 Context 45% · Time to /compact or hand off')
    expect(rainy?.color).toBe('warning')
    expect(contextLine({ contextPercent: 65, window: 1_000_000 }, report, at)?.color).toBe('error')
    const later = at + 2 * 3_600_000
    expect(contextLine({ contextPercent: 25, window: 1_000_000 }, report, later)?.text).toContain('cache expired')
  })
})

describe('Side lines and panel', () => {
  test('three lines', () => {
    const report: UsageReport = {
      rounds: [round(), round({ n: 2, usd: 0.5 })],
      count: 2,
      model: 'claude-opus-5-5',
      unknownModels: [],
      ttlMinutes: 60,
      lastAt: '2026-10-09T12:02:10.000Z',
      total: { input: 200, cacheWrite: 1800, cacheRead: 18000, output: 1000, usd: 0.81, tools: 6 },
    }
    const lines = sideLines({ contextPercent: 12, contextTokens: 120_000, window: 1_000_000 }, report, Date.parse(report.lastAt))
    expect(lines.map(l => l.text)).toEqual([
      '☀ Context 12% (120k)',
      'Session 2 turns · 21.0k tok · 90% hit · ~$0.81',
      'Last turn 10.5k tok · 90% hit · ~$0.50',
    ])
    expect(sideLines(null, null, 0).map(l => l.text)).toEqual(['Usage: loading…'])
  })
  test('after compaction', () => {
    const report: UsageReport = {
      rounds: [round({ n: 1, usd: 0.5 }), round({ n: 2, prompt: '/compact', requests: 0, input: 0, cacheWrite: 0, cacheRead: 0, output: 0, usd: 0 })],
      count: 2,
      model: 'claude-opus-5-5',
      unknownModels: [],
      ttlMinutes: 60,
      lastAt: '2026-10-09T12:02:10.000Z',
      total: { input: 100, cacheWrite: 900, cacheRead: 9000, output: 500, usd: 0.5, tools: 3 },
    }
    const lines = sideLines({ window: 1_000_000, isStale: true }, report, Date.parse(report.lastAt))
    expect(lines[0].text).toBe('Context: compacted, updates next turn')
    expect(lines[2].text).toBe('Last turn 10.5k tok · 90% hit · ~$0.50')
  })
  test('round title', () => {
    expect(roundTitle(round())).toBe('"Show the entire session …" -> "Drafting the implementat…"')
    expect(roundTitle(round({ reply: '', aborted: true }))).toContain('(aborted)')
    expect(roundTitle(round({ auto: true, prompt: '' }))).toBe('(auto)  -> "Drafting the implementat…"')
  })
})

describe('Quota CSV contract', () => {
  test('diff / toCsv / fromCsv roundtrip', () => {
    const t1 = new Date(2026, 9, 9, 16, 26, 35).getTime()
    const t2 = new Date(2026, 9, 9, 17, 10, 0).getTime()
    const resetsAt = new Date(2026, 9, 9, 21, 0, 0).toISOString()

    const r1 = diff([], { kind: 'five_hour', percentUsed: 25, resetsAt }, t1)!
    expect(r1.delta).toBe(0)
    expect(r1.isReset).toBe(false)

    // Unchanged percentage produces no new record
    expect(diff([r1], { kind: 'five_hour', percentUsed: 25, resetsAt }, t2)).toBeUndefined()

    // Percentage drop marks a quota reset
    const r2 = diff([r1], { kind: 'five_hour', percentUsed: 5, resetsAt }, t2)!
    expect(r2.delta).toBe(-20)
    expect(r2.isReset).toBe(true)

    const csv = toCsv([r1, r2])
    const lines = csv.trimEnd().split('\n')
    expect(lines[0]).toBe('time,window,used_percent,delta,note,resets_at')
    expect(lines[1]).toBe('2026-10-09 16:26:35,5h,25,0,,2026-10-09 21:00:00')
    expect(lines[2]).toBe('2026-10-09 17:10:00,5h,5,-20,reset,2026-10-09 21:00:00')

    const parsed = fromCsv(csv)
    expect(parsed).toEqual([r1, r2])
  })
})
