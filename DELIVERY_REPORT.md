# AI Coaching Highlight Pipeline - Delivery Report

## Executive Summary

This application delivers an automated AI-powered coaching highlight pipeline. It transforms a long-form coaching session into a short vertical highlight reel, supported by a session summary, timestamp report, and clip-level explanations.

The product is designed for coaches who want to turn 45-120 minute coaching sessions into concise, professional content that demonstrates coaching value without manually reviewing, cutting, and assembling video clips.

The application is not a manual video editor. Its core value is automated reasoning: understanding the coaching conversation, identifying transformation moments, composing those moments into a coherent story, and producing client-ready deliverables.

## Delivered Application

The delivered MVP includes a reusable end-to-end pipeline that accepts a coaching session video and automatically produces:

- A vertical highlight reel
- A session summary
- A timestamp report
- A list of selected clips with explanations
- A narrative ordering of selected clips
- Downloadable output files
- A web interface for upload, progress tracking, results review, and downloads

## Core Workflow

The application follows this automated workflow:

1. The coach uploads a coaching session video.
2. The backend stores the session and starts processing.
3. Audio is extracted from the uploaded video.
4. The session audio is transcribed.
5. The transcript is analyzed for coaching value.
6. Important coaching moments are selected.
7. The Story Engine composes selected moments into a logical reel structure.
8. Clips are cut from the original video.
9. Clips are merged into a vertical highlight reel.
10. Summary, timestamp, and explanation deliverables are made available.

The coach does not need to manually select clips, edit timestamps, write summaries, or assemble the reel.

## Main Deliverables

### 1. Vertical Highlight Reel

The application generates a short-form vertical reel from the original coaching session. The reel is designed for social media and coaching portfolio use.

The target reel duration is configurable and currently supports the product goal of approximately 90-300 seconds.

The reel is assembled from selected coaching moments rather than randomly extracted clips.

### 2. Session Summary

The application generates a written summary of the coaching session, including:

- Main client challenges
- Key insights
- Important coaching themes
- Outcomes or direction established during the session

This summary helps the coach quickly understand and reuse the session content.

### 3. Timestamp Report

The application generates a timestamp report that identifies important sections of the session.

The report includes:

- Highlight titles
- Start and end timecodes
- Narrative role in the reel
- Impact score
- Explanation for why the clip was selected

This gives transparency into the AI’s choices and allows the coach to audit the selected clips.

### 4. Clip Selection Explanations

Each selected clip includes a short explanation describing why the moment was chosen.

The explanation focuses on coaching value, such as:

- Breakthroughs
- Reframes
- Client realizations
- Powerful questions
- Perspective shifts
- Resolution moments

This makes the output more useful than a simple list of timestamps.

## Story Engine

A dedicated Story Engine has been added to the system.

Its purpose is to turn individually valuable moments into an intentional highlight reel. Instead of simply concatenating the highest-scoring clips, it attempts to arrange clips around a coaching transformation arc:

Problem -> Exploration -> Coach Intervention -> Breakthrough -> Resolution

The Story Engine is responsible for:

- Removing redundant clips
- Preserving conversation continuity
- Ordering clips logically
- Assigning each clip a narrative role
- Adding transition notes
- Keeping the reel within duration constraints

This is the application’s main product differentiator.

## AI Reasoning Capabilities

The system prioritizes conversation reasoning over surface-level emotion detection.

The analysis is designed to identify:

- Coaching breakthroughs
- Client mindset shifts
- Reframes
- Powerful coaching questions
- Moments of clarity
- Transformational conversation points
- Story continuity

Body language analysis is treated as optional supporting evidence only. It is disabled by default because the current OpenRouter text model does not support image input.

## Automation Delivered

The MVP automates the major workflow steps required to turn a coaching session into deliverables:

- Upload handling
- Session storage
- Audio extraction
- Transcription
- AI conversation analysis
- Highlight selection
- Story composition
- Clip cutting
- Vertical video formatting
- Reel merging
- Summary generation
- Timestamp report generation
- Download delivery
- Frontend polling and progress updates

This creates a largely hands-off workflow for the coach.

## Technical Architecture

The application is organized as a modular full-stack system.

### Frontend

The frontend provides:

- Video upload interface
- Processing status display
- Results panel
- Highlight review
- Transcript view
- Summary view
- Download panel

### Backend

The backend provides:

- API routes for upload, session status, and downloads
- Session database tracking
- Pipeline orchestration
- Audio processing
- Transcription
- Conversation analysis
- Highlight selection
- Story composition
- Clip generation
- Output generation

### Modular Components

The backend is separated into focused modules:

- `pipeline`
- `audio_processing`
- `transcription`
- `conversation_analysis`
- `highlight_selection`
- `story_engine`
- `body_language`
- `clip_generation`
- `output_generation`
- `routes`
- `llm_provider`

This structure keeps models interchangeable and supports future improvements without tightly coupling the system.

## Model Configuration

The application supports configurable AI models through environment variables.

Current configured OpenRouter-style setup:

- `OPENAI_BASE_URL=https://openrouter.ai/api/v1`
- `OPENAI_MODEL=openai/gpt-oss-120b:free`

The system is designed so the model can be swapped without rewriting the pipeline logic.

Body-language vision analysis has separate configuration:

- `BODY_LANGUAGE_ENABLED`
- `VISION_MODEL`

This prevents text-only models from being used incorrectly for image analysis.

## Reliability Improvements Delivered

Several production-readiness improvements are included:

- Body language analysis is optional and fail-soft.
- Unsupported vision model errors no longer block the pipeline.
- AI JSON parsing is more robust.
- Common malformed JSON responses can be recovered.
- Rate-limit retry pressure has been reduced.
- Temporary highlight selection failures fall back to deterministic clip selection.
- Pipeline state is tracked in the database.
- Frontend can poll progress during long-running jobs.
- Long transcripts are chunked instead of truncated.
- Chunk-level coaching insights are cached and reused.
- The Story Engine now reasons over structured insights instead of raw transcript text.
- The LLM provider supports model failover, timeouts, response validation, and a single interface for text and vision calls.

These changes make the workflow more resilient when using free or rate-limited AI providers.

## Hierarchical Reasoning Architecture

The AI reasoning layer has been upgraded from a single large transcript prompt into a hierarchical workflow:

Transcript -> Transcript Chunker -> Chunk Analysis -> Insight Store -> Summary Builder -> Story Engine -> Highlight Selection

This prevents long coaching sessions from being truncated before analysis. Each transcript chunk preserves timestamps and conversation-stage metadata, then produces structured coaching insights. The Story Engine consumes the accumulated insight store to construct the final narrative reel.

Cached reasoning artifacts include:

- Transcript chunks
- Chunk insights
- Session summary analysis
- Story plan

If a downstream stage fails or the server reloads, the pipeline can reuse completed reasoning instead of repeating expensive model calls.

## Current MVP Limitations

The MVP is functional but has known limitations:

- Free OpenRouter models may be rate-limited.
- AI output quality depends on the selected model.
- Body language analysis is disabled unless a vision-capable model is configured.
- Clip selection fallback is useful for completion but should be reviewed before client delivery.
- Long transcripts may be truncated for model context limits.
- Advanced video editing features such as music, motion graphics, dynamic captions, and B-roll are not included yet.

These are acceptable MVP constraints and can be improved incrementally.

## Recommended Next Steps

### Short Term

- Use a paid or more reliable model for production processing.
- Add a queue system for long-running background jobs.
- Store the Story Engine plan separately for easier auditing.
- Add a retry button for failed pipeline stages.
- Improve frontend messaging when the AI provider is rate-limited.

### Medium Term

- Add speaker diarization for coach/client distinction.
- Improve transcript chunking for long sessions.
- Add editable clip review before final reel generation.
- Add branded caption templates.
- Add automatic title and social caption generation.

### Long Term

- Add coach-specific style profiles.
- Add reusable storytelling templates.
- Add multi-session learning across a coach’s content.
- Add production deployment support for VPS processing.
- Add user accounts and session history.

## Final Assessment

The delivered application successfully implements the core MVP vision: an automated AI coaching highlight pipeline that turns a long coaching session into a short vertical reel with supporting written deliverables.

The strongest delivered capability is the modular reasoning workflow, especially the new Story Engine layer. This moves the product beyond simple highlight detection and toward intentional reel composition, which aligns with the client’s stated priority: better storytelling and workflow automation before deeper model optimization.
