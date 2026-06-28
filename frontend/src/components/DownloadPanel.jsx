/**
 * DownloadPanel — Download buttons for all processed outputs.
 * Links directly to the backend /download endpoints.
 */
import { downloadUrl } from '../api/client'

const DOWNLOADS = [
  {
    type:  'reel',
    icon:  '🎬',
    label: 'Highlight Reel',
    desc:  'MP4 video ready to share',
  },
  {
    type:  'transcript',
    icon:  '📝',
    label: 'Full Transcript',
    desc:  'Text with timestamps',
  },
  {
    type:  'timestamps',
    icon:  '⏱',
    label: 'Timestamp Report',
    desc:  'All highlight timecodes',
  },
  {
    type:  'summary',
    icon:  '📋',
    label: 'Session Summary',
    desc:  'AI-written session notes',
  },
]

export default function DownloadPanel({ session }) {
  if (!session || session.status !== 'completed') return null

  return (
    <div className="fade-up" style={{ marginTop: 16 }}>
      <div className="card">
        <div className="section-header">
          <div className="section-title">⬇ Download Outputs</div>
        </div>
        <div className="download-grid">
          {DOWNLOADS.map(({ type, icon, label, desc }) => (
            <a
              key={type}
              id={`download-${type}`}
              href={downloadUrl(session.id, type)}
              className="download-card"
              download
              rel="noopener noreferrer"
              aria-label={`Download ${label}`}
            >
              <span className="download-card-icon">{icon}</span>
              <div className="download-card-label">{label}</div>
              <div className="download-card-desc">{desc}</div>
            </a>
          ))}
        </div>
      </div>
    </div>
  )
}
