/**
 * ResultsPanel — Tabbed view of all session results.
 * Tabs: Highlights | Transcript | Summary
 */
import { useState } from 'react'

function fmtTime(secs) {
  const s = Math.floor(secs)
  const h = Math.floor(s / 3600)
  const m = Math.floor((s % 3600) / 60)
  const ss = s % 60
  if (h > 0) return `${h}:${String(m).padStart(2, '0')}:${String(ss).padStart(2, '0')}`
  return `${m}:${String(ss).padStart(2, '0')}`
}

function fmtDuration(secs) {
  if (!secs) return '—'
  const m = Math.floor(secs / 60)
  const s = Math.floor(secs % 60)
  return `${m}m ${s}s`
}

// ── Transcript Tab ────────────────────────────────────────────────────────────
function TranscriptTab({ transcript }) {
  if (!transcript) return <p style={{ padding: 20, textAlign: 'center' }}>No transcript available.</p>

  // Parse "[HH:MM:SS → HH:MM:SS]  Text" lines
  const lines = transcript.split('\n').filter(Boolean)

  return (
    <div className="transcript-box" id="transcript-content">
      {lines.map((line, i) => {
        const match = line.match(/^\[([^\]]+)\]\s+(.+)$/)
        if (match) {
          return (
            <div key={i} className="transcript-segment">
              <span className="transcript-timestamp">{match[1]}</span>
              {match[2]}
            </div>
          )
        }
        return <div key={i} className="transcript-segment">{line}</div>
      })}
    </div>
  )
}

// ── Highlights Tab ────────────────────────────────────────────────────────────
function HighlightsTab({ highlightsJson }) {
  let highlights = []
  try { highlights = JSON.parse(highlightsJson || '[]') } catch {}

  if (!highlights.length)
    return <p style={{ textAlign: 'center', padding: 20 }}>No highlights detected.</p>

  return (
    <div className="highlights-list" id="highlights-list">
      {highlights.map((h, i) => (
        <div key={i} className="highlight-card">
          <div className="highlight-number">{i + 1}</div>
          <div style={{ flex: 1 }}>
            <div className="highlight-title">{h.title || `Highlight ${i + 1}`}</div>
            <div className="highlight-meta">
              <span className="highlight-time">
                {fmtTime(h.start_seconds)} → {fmtTime(h.end_seconds)}
              </span>
              {h.narrative_role && (
                <span className="highlight-role">{h.narrative_role}</span>
              )}
              <span className="highlight-score">
                ★ {h.impact_score}/10
              </span>
            </div>
            {h.clip_explanation && (
              <div className="highlight-reason">{h.clip_explanation}</div>
            )}
            {h.transition_note && (
              <div className="highlight-transition">{h.transition_note}</div>
            )}
          </div>
        </div>
      ))}
    </div>
  )
}

// ── Summary Tab ───────────────────────────────────────────────────────────────
function SummaryTab({ summary, themesJson, timestampReportJson }) {
  let themes = []
  let timestampReport = []
  try { themes = JSON.parse(themesJson || '[]') } catch {}
  try { timestampReport = JSON.parse(timestampReportJson || '[]') } catch {}

  return (
    <div>
      <div className="summary-text" id="summary-content">
        {summary || 'No summary available.'}
      </div>
      
      {themes.length > 0 && (
        <>
          <div className="divider" />
          <h4 style={{ marginBottom: 12, color: 'var(--text-secondary)' }}>Key Themes</h4>
          <div className="themes-list">
            {themes.map((t, i) => (
              <span key={i} className="theme-badge">{t}</span>
            ))}
          </div>
        </>
      )}

      {timestampReport.length > 0 && (
        <>
          <div className="divider" />
          <h4 style={{ marginBottom: 12, color: 'var(--text-secondary)' }}>Timestamp Report</h4>
          <div className="timestamp-list">
            {timestampReport.map((t, i) => (
              <div key={i} style={{ marginBottom: 12 }}>
                <strong style={{ color: 'var(--text-primary)' }}>
                  {fmtTime(t.start_seconds)} → {fmtTime(t.end_seconds)}: {t.topic}
                </strong>
                <p style={{ margin: '4px 0 0 0', color: 'var(--text-secondary)' }}>{t.description}</p>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  )
}

// ── Main component ────────────────────────────────────────────────────────────
const TABS = [
  { id: 'highlights', label: '✨ Highlights', },
  { id: 'transcript', label: '📝 Transcript', },
  { id: 'summary',    label: '📋 Summary',    },
]

export default function ResultsPanel({ session }) {
  const [activeTab, setActiveTab] = useState('highlights')

  if (!session) return null

  const highlights = (() => {
    try { return JSON.parse(session.highlights_json || '[]') } catch { return [] }
  })()

  const durationStr  = fmtDuration(session.duration_seconds)
  const totalClipSec = highlights.reduce((acc, h) => acc + (h.end_seconds - h.start_seconds), 0)

  return (
    <div className="fade-up" style={{ marginTop: 24 }}>
      {/* Stats */}
      <div className="stats-row">
        <div className="stat-card">
          <div className="stat-value">{session.highlights_count}</div>
          <div className="stat-label">Highlights Found</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{durationStr}</div>
          <div className="stat-label">Session Length</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{fmtDuration(totalClipSec)}</div>
          <div className="stat-label">Reel Duration</div>
        </div>
      </div>

      {/* Tabs */}
      <div className="card">
        <div className="tabs" role="tablist">
          {TABS.map((tab) => (
            <button
              key={tab.id}
              id={`tab-${tab.id}`}
              className={`tab-btn ${activeTab === tab.id ? 'active' : ''}`}
              role="tab"
              aria-selected={activeTab === tab.id}
              onClick={() => setActiveTab(tab.id)}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {activeTab === 'highlights' && (
          <HighlightsTab highlightsJson={session.highlights_json} />
        )}
        {activeTab === 'transcript' && (
          <TranscriptTab transcript={session.transcript_text} />
        )}
        {activeTab === 'summary' && (
          <SummaryTab summary={session.summary_text} themesJson={session.key_themes_json} timestampReportJson={session.timestamp_report_json} />
        )}
      </div>
    </div>
  )
}
