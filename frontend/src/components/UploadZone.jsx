/**
 * UploadZone — Drag-and-drop video upload component.
 *
 * States:
 *  - Empty:    show drag target + format hints
 *  - Has file: show file preview + process button
 *  - Uploading: show progress bar + spinner
 */
import { useState, useRef, useCallback } from 'react'
import { uploadVideo } from '../api/client'

const ALLOWED = ['mp4', 'mov', 'mkv', 'webm', 'avi']
const MAX_MB   = 2048

function formatBytes(bytes) {
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`
}

export default function UploadZone({ onSessionCreated }) {
  const [file,        setFile]        = useState(null)
  const [dragOver,    setDragOver]    = useState(false)
  const [uploading,   setUploading]   = useState(false)
  const [uploadPct,   setUploadPct]   = useState(0)
  const [error,       setError]       = useState('')
  const inputRef = useRef()

  // ── File validation ────────────────────────────────────────────────────────
  const validateFile = useCallback((f) => {
    const ext = f.name.split('.').pop().toLowerCase()
    if (!ALLOWED.includes(ext)) {
      setError(`Unsupported format: .${ext}. Please upload ${ALLOWED.join(', ')}.`)
      return false
    }
    const mb = f.size / 1024 / 1024
    if (mb > MAX_MB) {
      setError(`File too large (${mb.toFixed(0)} MB). Maximum is ${MAX_MB} MB.`)
      return false
    }
    return true
  }, [])

  const pickFile = useCallback((f) => {
    setError('')
    if (f && validateFile(f)) setFile(f)
  }, [validateFile])

  // ── Drag handlers ──────────────────────────────────────────────────────────
  const onDragOver  = (e) => { e.preventDefault(); setDragOver(true) }
  const onDragLeave = ()  => setDragOver(false)
  const onDrop      = (e) => {
    e.preventDefault()
    setDragOver(false)
    const f = e.dataTransfer.files?.[0]
    if (f) pickFile(f)
  }

  // ── Upload ─────────────────────────────────────────────────────────────────
  const handleUpload = async () => {
    if (!file) return
    setError('')
    setUploading(true)
    setUploadPct(0)
    try {
      const data = await uploadVideo(file, setUploadPct)
      onSessionCreated(data.session_id)
    } catch (err) {
      const msg = err.response?.data?.detail || err.message || 'Upload failed'
      setError(msg)
      setUploading(false)
    }
  }

  // ── Render ─────────────────────────────────────────────────────────────────
  return (
    <div className="fade-up">
      {/* Drop zone */}
      <div
        id="upload-dropzone"
        className={[
          'upload-zone',
          dragOver  ? 'drag-over'  : '',
          file      ? 'has-file'   : '',
        ].join(' ')}
        onDragOver={onDragOver}
        onDragLeave={onDragLeave}
        onDrop={onDrop}
        onClick={() => !uploading && inputRef.current?.click()}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => e.key === 'Enter' && inputRef.current?.click()}
        aria-label="Upload video file"
      >
        <input
          ref={inputRef}
          type="file"
          id="file-input"
          accept={ALLOWED.map(e => `.${e}`).join(',')}
          style={{ display: 'none' }}
          onChange={(e) => pickFile(e.target.files?.[0])}
        />

        <div className="upload-icon">
          {file ? '🎬' : '⬆'}
        </div>

        {!file ? (
          <>
            <div className="upload-title">Drop your coaching session here</div>
            <div className="upload-sub">or click to browse</div>
            <div className="upload-formats">
              Supports {ALLOWED.map(e => e.toUpperCase()).join(' · ')} · Up to {MAX_MB / 1024} GB
            </div>
          </>
        ) : (
          <>
            <div className="upload-title" style={{ fontSize: '1.1rem' }}>
              Ready to process
            </div>
            <div
              className="file-preview"
              onClick={(e) => e.stopPropagation()}
            >
              <span className="file-preview-icon">🎥</span>
              <div>
                <div className="file-preview-name">{file.name}</div>
                <div className="file-preview-size">{formatBytes(file.size)}</div>
              </div>
            </div>
            <div className="upload-formats">
              Click elsewhere to change file
            </div>
          </>
        )}
      </div>

      {/* Error */}
      {error && (
        <div className="error-box" style={{ marginTop: 14 }}>
          <div className="error-title">⚠ Upload Error</div>
          {error}
        </div>
      )}

      {/* Upload progress */}
      {uploading && (
        <div style={{ marginTop: 18 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 8 }}>
            <span style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
              <span className="spin">◌</span>&nbsp; Uploading…
            </span>
            <span style={{ fontSize: '0.85rem', color: 'var(--violet-400)', fontWeight: 600 }}>
              {uploadPct}%
            </span>
          </div>
          <div className="progress-bar-track">
            <div className="progress-bar-fill" style={{ width: `${uploadPct}%` }} />
          </div>
        </div>
      )}

      {/* Action buttons */}
      {!uploading && (
        <div style={{ display: 'flex', gap: 12, marginTop: 20 }}>
          {file && (
            <button
              id="clear-file-btn"
              className="btn btn-ghost"
              onClick={() => { setFile(null); setError('') }}
            >
              ✕ Clear
            </button>
          )}
          <button
            id="process-btn"
            className="btn btn-primary btn-lg"
            style={{ flex: 1 }}
            disabled={!file}
            onClick={handleUpload}
          >
            {file ? '⚡ Generate Highlights' : 'Select a video to begin'}
          </button>
        </div>
      )}
    </div>
  )
}
