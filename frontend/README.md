# CoachClips Frontend

The frontend is a modern, responsive single-page application built with **React** and **Vite**. It provides a polished, glassmorphism-inspired UI for coaches to upload videos and monitor the extraction pipeline in real-time.

## Core Technologies
- **React 18**: UI component architecture.
- **Vite**: Ultra-fast build tool and development server.
- **Tailwind-like Vanilla CSS**: We use a highly customized `index.css` implementing a design token system for dynamic, premium aesthetics (glassmorphism, neon accents, dark mode).
- **Lucide React**: Clean, modern iconography.

## Key Features
1. **Interactive Upload Zone**: Drag-and-drop support with real-time validation for video formats and sizes.
2. **Live Pipeline Monitoring**: The `ProcessingStatus` component polls the backend and provides a dynamic, granular view of the 10-step extraction process.
3. **Resilience**: The UI handles network timeouts gracefully. If the FastAPI backend restarts or drops connection during processing, the UI displays a non-blocking warning banner and auto-reconnects without losing state.
4. **Results Dashboard**: Clean presentation of the final vertical highlight reel, timestamp report, and session summary.

## Development
To run the frontend locally:
```bash
npm install
npm run dev
```
The server runs on `http://localhost:5173`.
