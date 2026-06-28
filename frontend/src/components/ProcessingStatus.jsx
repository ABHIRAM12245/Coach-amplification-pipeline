/**
 * ProcessingStatus — Shows live pipeline progress while the backend works.
 *
 * Polls GET /api/sessions/{id} every 2.5 seconds.
 * Renders each pipeline step with done/active/pending states.
 */
import { useEffect, useRef } from 'react'

const STEPS = [
  { key: 'processing',       icon: '🔊', label: 'Extracting audio'          },
  { key: 'transcribing',     icon: '📝', label: 'Transcribing speech'        },
  { key: 'analyzing',        icon: '🤖', label: 'AI detecting highlights'    },
  { key: 'generating_clips', icon: '✂️',  label: 'Cutting highlight clips'    },
  { key: 'merging',          icon: '🎬', label: 'Merging highlight reel'     },
  { key: 'completed',        icon: '✅', label: 'Done!'                      },
]

const STATUS_ORDER = [
  'pending', 'processing', 'transcribing', 'analyzing',
  'generating_clips', 'merging', 'completed',
]

function getStepState(stepKey, currentStatus) {
  const currentIdx = STATUS_ORDER.indexOf(currentStatus)
  const stepIdx    = STATUS_ORDER.indexOf(stepKey)
  if (currentStatus === 'completed') return 'done'
  if (stepIdx < currentIdx)  return 'done'
  if (stepIdx === currentIdx) return 'active'
  return 'pending'
}

export default function ProcessingStatus({ session, pollError, onComplete }) {
  const prevStatus = useRef(null)

  useEffect(() => {
    if (session?.status === 'completed' && prevStatus.current !== 'completed') {
      onComplete?.()
    }
    prevStatus.current = session?.status
  }, [session?.status, onComplete])

  if (!session) return null

  const status  = session.status
  const progress = session.progress || 0
  const isFailed = status === 'failed'

  return (
    <div className="fade-up">
      {pollError && (
        <div style={{ background: '#f59e0b22', border: '1px solid #f59e0b', color: '#fcd34d', padding: '10px 14px', borderRadius: 8, marginBottom: 16, fontSize: '0.85rem', textAlign: 'center' }}>
          <span className="spin" style={{ marginRight: 6 }}>◌</span>
          Waiting for server connection (Network delay or server restart)...
        </div>
      )}
      <div className="card">
        {/* Header */}
        <div className="section-header">
          <div className="section-title">
            {isFailed ? '⚠ Processing Failed' : '⚡ Processing Session'}
          </div>
          <span style={{ fontSize: '0.85rem', color: 'var(--violet-400)', fontWeight: 700 }}>
            {progress}%
          </span>
        </div>

        {/* Progress bar */}
        <div className="progress-bar-track" style={{ marginBottom: 8 }}>
          <div
            className="progress-bar-fill"
            style={{
              width: `${progress}%`,
              background: isFailed
                ? 'linear-gradient(90deg, #7f1d1d, var(--error))'
                : undefined,
            }}
          />
        </div>

        {/* Status message */}
        <p style={{ fontSize: '0.85rem', margin: '10px 0 20px', color: 'var(--text-secondary)' }}>
          {isFailed
            ? 'Something went wrong during processing.'
            : <><span className="spin" style={{ marginRight: 6 }}>◌</span>{session.progress_message}</>
          }
        </p>

        {/* Failed error detail */}
        {isFailed && session.error_message && (
          <div className="error-box" style={{ marginBottom: 20 }}>
            <div className="error-title">Error Details</div>
            <code style={{ fontSize: '0.8rem', fontFamily: 'monospace', wordBreak: 'break-all' }}>
              {session.error_message}
            </code>
          </div>
        )}

        {/* Pipeline steps */}
        {!isFailed && (
          <div className="pipeline-steps">
            {STEPS.map((step) => {
              const state = getStepState(step.key, status)
              return (
                <div key={step.key} className={`pipeline-step step-${state}`}>
                  <div className="step-icon">{step.icon}</div>
                  <span className="step-label">{step.label}</span>
                  {state === 'done' && (
                    <span style={{ marginLeft: 'auto', color: 'var(--success)', fontSize: '0.8rem' }}>
                      ✓
                    </span>
                  )}
                  {state === 'active' && (
                    <span style={{ marginLeft: 'auto', color: 'var(--violet-400)', fontSize: '0.78rem' }}>
                      In progress…
                    </span>
                  )}
                </div>
              )
            })}
          </div>
        )}

        {/* Hint */}
        {!isFailed && status !== 'completed' && (
          <p style={{ marginTop: 20, fontSize: '0.78rem', color: 'var(--text-muted)', textAlign: 'center' }}>
            This page updates automatically — you can leave it open while waiting.
          </p>
        )}
      </div>
    </div>
  )
}
