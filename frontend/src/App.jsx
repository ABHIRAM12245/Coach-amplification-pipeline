/**
 * App.jsx — Root component and application state machine.
 *
 * Views:
 *   'upload'     → UploadZone (default)
 *   'processing' → ProcessingStatus (polling until done/failed)
 *   'results'    → ProcessingStatus (done) + ResultsPanel + DownloadPanel
 *
 * State transitions:
 *   upload → [user uploads] → processing → [pipeline done] → results
 *                                        → [pipeline failed] → processing (shows error)
 */
import { useState, useEffect, useRef, useCallback } from 'react'
import { getSession } from './api/client'
import UploadZone       from './components/UploadZone'
import ProcessingStatus from './components/ProcessingStatus'
import ResultsPanel     from './components/ResultsPanel'
import DownloadPanel    from './components/DownloadPanel'

const POLL_INTERVAL_MS = 2500

export default function App() {
  const [view,      setView]      = useState('upload')   // 'upload' | 'processing' | 'results'
  const [sessionId, setSessionId] = useState(null)
  const [session,   setSession]   = useState(null)
  const [pollError, setPollError] = useState(false)
  const pollRef = useRef(null)

  // ── Polling ──────────────────────────────────────────────────────────────
  const stopPolling = useCallback(() => {
    if (pollRef.current) {
      clearInterval(pollRef.current)
      pollRef.current = null
    }
  }, [])

  const startPolling = useCallback((id) => {
    stopPolling()
    setPollError(false)
    pollRef.current = setInterval(async () => {
      try {
        const data = await getSession(id)
        setSession(data)
        setPollError(false)
        if (data.status === 'completed' || data.status === 'failed') {
          stopPolling()
          if (data.status === 'completed') setView('results')
        }
      } catch (err) {
        console.error('Poll error:', err)
        setPollError(true)
      }
    }, POLL_INTERVAL_MS)
  }, [stopPolling])

  useEffect(() => () => stopPolling(), [stopPolling])

  // ── Handlers ─────────────────────────────────────────────────────────────
  const handleSessionCreated = useCallback((id) => {
    setSessionId(id)
    setView('processing')
    startPolling(id)
  }, [startPolling])

  const handleStartOver = useCallback(() => {
    stopPolling()
    setView('upload')
    setSessionId(null)
    setSession(null)
    setPollError(false)
  }, [stopPolling])

  // ── Render ────────────────────────────────────────────────────────────────
  return (
    <div className="app">
      {/* ── Header ─────────────────────────────────────────────────────── */}
      <header className="header">
        <div>
          <div className="header-logo">
            <div className="header-logo-icon">🎬</div>
            <span className="header-logo-name">CoachClips</span>
          </div>
        </div>

        {view === 'upload' && (
          <>
            <div className="header-badge">AI-Powered</div>
            <h1>
              Turn coaching sessions into<br />
              <span className="gradient-text">viral highlight reels</span>
            </h1>
            <p className="header-subtitle">
              Upload a coaching session of any length. Our AI identifies the most
              impactful moments and automatically produces a shareable highlight reel.
            </p>
          </>
        )}

        {view === 'processing' && (
          <h2 style={{ marginTop: 8 }}>
            Processing <span className="gradient-text">{session?.original_filename || 'your session'}</span>
          </h2>
        )}

        {view === 'results' && (
          <>
            <div className="success-banner" style={{ textAlign: 'left', margin: '12px auto', maxWidth: 600 }}>
              <span className="success-banner-icon">🎉</span>
              <div>
                <div className="success-banner-title">Highlight reel ready!</div>
                <div className="success-banner-sub">
                  {session?.highlights_count} highlights extracted from{' '}
                  {session?.original_filename}
                </div>
              </div>
            </div>
          </>
        )}
      </header>

      {/* ── Upload View ─────────────────────────────────────────────────── */}
      {view === 'upload' && (
        <UploadZone onSessionCreated={handleSessionCreated} />
      )}

      {/* ── Processing + Results Views ──────────────────────────────────── */}
      {(view === 'processing' || view === 'results') && session && (
        <>
          <ProcessingStatus
            session={session}
            pollError={pollError}
            onComplete={() => setView('results')}
          />

          {view === 'results' && (
            <>
              <DownloadPanel session={session} />
              <ResultsPanel  session={session} />
            </>
          )}

          <div style={{ textAlign: 'center', marginTop: 32 }}>
            <button
              id="start-over-btn"
              className="btn btn-ghost"
              onClick={handleStartOver}
            >
              ← Process another session
            </button>
          </div>
        </>
      )}

      {/* ── Feature Pills ───────────────────────────────────────────────── */}
      {view === 'upload' && (
        <div
          style={{
            display: 'flex',
            flexWrap: 'wrap',
            justifyContent: 'center',
            gap: 10,
            marginTop: 40,
          }}
        >
          {[
            '🎙 Auto-transcription',
            '🤖 AI highlight detection',
            '✂️ Automatic clip cutting',
            '🎬 One-click highlight reel',
            '📋 Session summary',
            '⏱ Timestamp report',
          ].map((f) => (
            <span key={f} className="theme-badge" style={{ fontSize: '0.82rem' }}>
              {f}
            </span>
          ))}
        </div>
      )}
    </div>
  )
}
