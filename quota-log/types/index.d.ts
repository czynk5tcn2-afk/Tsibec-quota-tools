export type QuotaRecord = {
  /** Timestamp in milliseconds */
  at: number
  /** five_hour / seven_day / spend_limit */
  kind: string
  percentUsed: number
  /** Delta from previous record in percentage points; 0 for first entry */
  delta: number
  /** Whether quota reset (percentage dropped) */
  isReset: boolean
  resetsAt?: string
}

/** Live context indicator displayed above the input box */
export type Live = {
  contextPercent?: number
  contextTokens?: number
  /** Context window size in tokens (1M or 200k) */
  window?: number
  /** Just compacted, waiting for next request to report new size */
  isStale?: boolean
}

/** A single conversation turn (user prompt to assistant reply), parsed by hooks/usage.py */
export type UsageRound = {
  /** 1-based turn index */
  n: number
  /** Start and end timestamps (ISO) */
  at: string
  end: string
  /** Prompt prefix; slash commands keep only command name */
  prompt: string
  /** Opening snippet of the final reply text in this turn */
  reply: string
  /** Triggered automatically (cron, background notification, etc.) */
  auto: boolean
  aborted: boolean
  compacted: boolean
  tools: number
  requests: number
  input: number
  cacheWrite: number
  cacheRead: number
  output: number
  /** Estimated USD cost at API list pricing */
  usd: number
  /** Context tokens read by the last request in this turn */
  context: number
}

export type UsageReport = {
  rounds: UsageRound[]
  count: number
  model: string
  /** Models missing from the pricing table */
  unknownModels: string[]
  /** Cache TTL in minutes */
  ttlMinutes: number
  /** Timestamp of the latest entry (ISO) */
  lastAt: string
  total: { input: number; cacheWrite: number; cacheRead: number; output: number; usd: number; tools: number }
}

// ---- Clawd state (adapted from Revono/clawd-pet, MIT)
export type BaseKind = 'hi' | 'thinking' | 'working' | 'needs' | 'done' | 'compacting' | 'idle'

export type Base = {
  kind: BaseKind
  since: number
  /** thinking verb, tool detail, done summary, what is needed */
  line: string
  /** tool name, or permission / question / plan for needs */
  detail: string
}

export type ReactionKind = 'oops' | 'testsFail' | 'testsPass' | 'loved' | 'hmm' | 'fit'

export type Reaction = { kind: ReactionKind; line: string; until: number }

export type Settings = {
  isHidden: boolean
  moods: boolean
  reactions: boolean
  tantrums: boolean
  hemisphere: 'north' | 'south'
}

export type ToolsToday = { date: string; count: number }

declare module 'claude-code' {
  interface PluginState {
    'quota-log': {
      usage: UsageReport | null
      live: Live | null
      base: Base
      reaction: Reaction | null
      settings: Settings
      tick: number
      toolsToday: ToolsToday
      demoStart: number | null
    }
  }
}
