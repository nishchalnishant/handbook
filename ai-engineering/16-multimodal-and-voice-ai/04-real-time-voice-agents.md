---
module: "16 — Multimodal & Voice AI"
topic: "Real-Time Voice Agents"
subtopic: "Sub-800ms Latency Budget, WebRTC Media Plane, Semantic Turn Detection & Barge-In Coordinator"
prerequisites: ["../16-multimodal-and-voice-ai/03-audio-speech-and-native-multimodal.md", "../13-ai-architecture-and-llmops/04-latency-engineering-and-ai-ux.md"]
difficulty: advanced
tags: ["voice-agents", "realtime", "latency-budget", "vad", "turn-detection", "barge-in", "webrtc", "telephony"]
status: unread
---
# Real-Time Voice Agents

```mermaid
flowchart LR
    MIC["Caller Mic / PSTN 8kHz"] --> TRN["Transport (WebRTC / Twilio Media Streams)"]
    TRN --> VAD["VAD + Semantic Turn Detector"]
    TRN --> ASR["Streaming ASR (Partials -> Final)"]
    VAD & ASR -->|"End-of-Turn (~180ms)"| LLM["Fast Streaming LLM (Clause Buffer)"]
    LLM -->|"First Clause (~240ms)"| TTS["Streaming TTS (PCM Chunks)"]
    TTS -->|"TTFB (~110ms)"| SPK["Playback Buffer"]
    VAD -->|"Barge-In Detected!"| INT["Cancel LLM/TTS + Flush Audio + Truncate History to Played Chars"]
    INT -.-> LLM & TTS & SPK
```

## 1. The Problem & Intuition

In natural human conversation, speakers hand off turns with a gap of roughly **$200\text{–}300\text{ ms}$**. Once a voice agent's response latency crosses **$800\text{–}1{,}000\text{ ms}$**, callers instinctively perceive dead air, say *"Hello? Are you still there?"*, and collide with the agent's delayed reply.

Achieving **$<800\text{ ms}$ voice-to-voice latency** in a cascaded (`STT -> LLM -> TTS`) or speech-to-speech pipeline is not about buying one faster GPU—it is an end-to-end **streaming concurrency and state-synchronization problem**:
1. Overlapping ASR transcription *while* the user is still speaking.
2. Replacing clumsy fixed-silence timeouts with **semantic turn detection**.
3. Streaming LLM output at **clause boundaries** directly into streaming TTS.
4. Handling **barge-in interruptions** cleanly—flushing playback buffers and truncating assistant conversation history to *only what the caller actually heard*.

## 2. First-Principles Mechanics & Math

### The `<800 ms` Voice-to-Voice Latency Budget
Voice-to-voice latency ($T_{\text{V2V}}$) is measured from the moment the user stops speaking the final phoneme of their turn to the moment the first audible byte of the agent's reply reaches the caller's speaker:

$$
T_{\text{V2V}} = T_{\text{net\_in}} + T_{\text{endpoint}} + T_{\text{ASR\_final}} + T_{\text{LLM\_TTFT}} + T_{\text{clause\_buf}} + T_{\text{TTS\_TTFB}} + T_{\text{net\_out}}
$$

- **Why naive turn-by-turn fails:** Waiting for full LLM generation ($500\text{–}1{,}500\text{ ms}$) and full TTS synthesis ($300\text{–}600\text{ ms}$) before playing audio pushes $T_{\text{V2V}} > 2{,}000\text{ ms}$.
- **Streaming overlap rule:** Audio enters ASR continuously in $20\text{ ms}$ frames, so $T_{\text{ASR\_final}}$ is only the finalization delta after endpointing. LLM tokens stream into a sentence/clause splitter (flushing on `.`, `?`, `!`, or `,` after $\ge 6$ words), and TTS begins streaming PCM chunks on the very first clause.

### VAD vs. Semantic Turn Detection
Standard **Voice Activity Detection (VAD)** (e.g., Silero VAD) classifies $20\text{–}30\text{ ms}$ frames into speech vs. silence. Using a fixed silence duration $T_{\text{sil}}$ creates an unavoidable tradeoff:
- **Short $T_{\text{sil}} = 200\text{ ms}$:** Fast responses, but interrupts callers mid-thought whenever they pause (*"My order ID is... [250ms pause] ...four nine two"*).
- **Long $T_{\text{sil}} = 700\text{ ms}$:** Rarely interrupts, but burns nearly the entire $800\text{ ms}$ budget before the LLM even starts!

**Semantic Turn Detection** (used in LiveKit Agents / Krisp / Pipecat smart-turn) runs a lightweight transformer/prosody classifier over the partial ASR transcript + silence duration + falling pitch contour:

$$
P(\text{EOT} \mid w_{1:t}, \Delta t_{\text{sil}}, \text{prosody})
$$

- Complete semantic & syntactic closure (*"What's my account balance?"*) $\implies$ fire end-of-turn aggressively at $\Delta t_{\text{sil}} \approx 150\text{–}200\text{ ms}$.
- Incomplete utterance (*"Hold on, let me check my..."*) $\implies$ dynamically stretch timeout to $\Delta t_{\text{sil}} \approx 1{,}200\text{–}2{,}000\text{ ms}$ without false interruption.

### Barge-In Cancellation, Spoken-Offset & Context Truncation
When the caller speaks over the agent:
1. **Echo Cancellation (AEC) first:** Acoustic echo from the agent's own speaker bleeding back into the caller's mic must be stripped (WebRTC AEC or telephony carrier echo suppression); otherwise the agent interrupts *itself*.
2. **Debounce false barge-ins & backchannels:** Require $\ge 150\text{–}250\text{ ms}$ of sustained user speech (or non-backchannel ASR tokens) before cancelling, so a brief cough or *"mm-hmm"* / *"yeah"* backchannel doesn't kill an important answer.
3. **Spoken-Offset Truncation:** Suppose the LLM generated 180 characters ($12\text{ seconds}$ of speech) into the TTS stream, and the user interrupted at $t = 2.0\text{ s}$ (when only 30 characters were actually played out of the speaker). If you leave all 180 characters in `history`, the LLM believes the user heard the rest and will say *"As I just mentioned..."*. Track exact played audio duration or client playback ACKs (`played_chars`) and truncate the interrupted assistant turn to `generated_text[:played_chars] + " [interrupted]"` before appending the interrupting user turn.
4. **Rolling Context Window (`system + last 6 turns`):** In long calls, keep latency and TTFT flat by compacting `history` to preserve the system prompt plus the last 6 conversation turns (`[history[0], *history[-6:]]`) rather than truncating aggressively down to `history[-1:]`, which would erase recent slot/verification context mid-call.

### WebRTC Media Plane vs. PSTN SIP Telephony
Production voice transport separates browser/mobile WebRTC media from legacy PSTN phone trunks:
- **WebRTC Media Plane (`ICE / STUN / TURN`, `SFU`, `Opus DTX/PLC`, `Adaptive Jitter Buffer`):**
  - **`ICE / STUN / TURN`:** Clients behind home or corporate NATs use **ICE** to negotiate paths: **STUN** discovers public IP:port mappings, while **TURN** relays UDP/TLS media when strict symmetric NATs or enterprise firewalls block peer UDP (~10–15% of enterprise calls).
  - **`SFU` (Selective Forwarding Unit) vs. `PSTN SIP` trunk:** Browser/mobile clients stream 16–48 kHz **Opus** over UDP/SRTP to a regional **SFU** (e.g., LiveKit), where the voice worker joins as a low-latency room participant. Traditional phone calls enter via a **PSTN SIP trunk** (SIP INVITE + RTP $\mu$-law $8\text{ kHz}$ mono) and bridge into the SFU/worker, compressing frequencies above $3.4\text{ kHz}$ and crushing consonants (`f`/`s`/`th`, `5`/`9`, `b`/`p`/`d`).
  - **`Opus DTX` & `PLC`:** **Discontinuous Transmission (DTX)** suspends full packet encoding during silence (cutting uplink bandwidth ~50–70% while sending tiny comfort-noise frames so VAD stays synchronized), and **Packet Loss Concealment (PLC)** interpolates missing $20\text{ ms}$ frames over flaky LTE/Wi-Fi.
  - **Adaptive Jitter Buffer:** Smooths UDP packet arrival variance with a dynamic $20\text{–}60\text{ ms}$ playout window—tight enough to preserve the $<800\text{ ms}$ budget while preventing robotic audio underruns.
- **Read-Back & Backchannels:** For high-stakes slots (phone numbers, dollar amounts, booking dates, confirmation codes), enforce deterministic **read-back confirmation** (*"Got it, transferring two hundred fifty dollars—is that right?"*) or DTMF keypad fallback for card/PIN digits. When external CRM/DB tool calls exceed $\sim 500\text{ ms}$, immediately inject pre-cached filler audio (*"One moment while I pull that up..."*) so callers never hear dead silence. (For distributed fleet sizing, stateful pod draining via `preStop`, and Redis call failover across 2,000+ calls, see [Case: Real-Time Voice Agent](../17-ai-system-design-cases/05-case-real-time-voice-agent.md).)

## 3. Worked Numerical Example

**Part A — Latency Budget Breakdown (Cascaded Pipeline):**

| Stage | Naive Turn-Based (ms) | Optimized Streaming + Semantic EOT (ms) | Optimization Lever |
|---|---|---|---|
| Network Ingest | $50$ | $25$ | Edge WebRTC PoP co-located with STT/LLM/TTS |
| Endpointing / Turn Detection | $600$ (fixed silence) | $180$ (semantic EOT) | Lightweight turn classifier on complete utterance |
| ASR Finalization | $250$ | $90$ | Streaming WebSocket partials; minor final delta |
| LLM TTFT | $350$ | $190$ | Fast model tier (`mini`/`flash`/`Haiku`) + prompt caching |
| First-Clause Buffering | $550$ (full completion) | $45$ ($\sim 4\text{–}6$ words) | Flush to TTS on first clause/punctuation |
| TTS Time-to-First-Audio | $250$ | $110$ | Streaming PCM (`Cartesia` / `Aura` / `ElevenLabs Flash`) |
| Network Outbound | $50$ | $25$ | Edge streaming playback |
| **Total Voice-to-Voice ($T_{\text{V2V}}$)** | **$2{,}100\text{ ms}$** | **$665\text{ ms}$** | **$3.16\times$ reduction (clears `<800 ms` bar)** |

**Part B — Barge-In Context Truncation Calculation:**
Suppose the LLM streams a 150-character reply at 80 tokens/s, and TTS synthesizes PCM audio at a speaking rate of $15\text{ chars/s}$ ($10\text{ s}$ total audio). At $t = 1{,}800\text{ ms}$ after playback starts, the caller interrupts with *"Wait, cancel that!"*:
- Audio bytes actually played by the client playback buffer: $1.8\text{ s} \times 16{,}000\text{ Hz} \times 2\text{ bytes} = 57{,}600\text{ bytes}$.
- Characters actually heard by the user (tracked via TTS word/character timestamps or proportional rate):
  $$\text{played\_chars} \approx 1.8\text{ s} \times 15\text{ chars/s} = 27\text{ chars}$$
- We cancel the LLM + TTS tasks, flush remaining buffered bytes, append `full_text[:27] + " [interrupted]"` as the interrupted assistant turn, and retain the system prompt plus last 6 turns (`[history[0], *history[-6:]]`) before appending the user's new turn.

## 4. Minimal Code Pattern

```python
from __future__ import annotations

import asyncio
import time

BACKCHANNELS = {"uh-huh", "mm-hmm", "yeah", "okay", "ok", "right"}


class VoiceTurnCoordinator:
    """Single-session voice turn loop with clause streaming, spoken-offset barge-in, and history cap."""

    def __init__(self, llm_stream, tts_stream, audio_out, history: list[dict], max_recent_turns: int = 6):
        self.llm_stream = llm_stream
        self.tts_stream = tts_stream
        self.audio_out = audio_out
        self.history = list(history)  # history[0] is system prompt
        self.max_recent_turns = max_recent_turns
        self.active_task: asyncio.Task | None = None
        self.generated_text = ""
        self.play_started_at = 0.0
        self.played_chars = 0

    def _compacted_history(self) -> list[dict]:
        """Always preserve system prompt + last 6 turns (never truncate down to history[-1:])."""
        if len(self.history) <= 1 + self.max_recent_turns:
            return list(self.history)
        return [self.history[0], *self.history[-self.max_recent_turns:]]

    @staticmethod
    def should_barge_in(voiced_ms: int, partial_text: str, min_voiced_ms: int = 180) -> bool:
        """Ignore sub-180ms coughs and brief affirmative backchannels while agent speaks."""
        if voiced_ms < min_voiced_ms:
            return False
        words = [w.strip(".,!?").lower() for w in partial_text.split() if w.strip()]
        return not (words and len(words) <= 2 and all(w in BACKCHANNELS for w in words))

    async def handle_user_turn(self, transcript: str) -> None:
        self.history.append({"role": "user", "content": transcript})
        self.history = self._compacted_history()
        self.generated_text = ""
        self.played_chars = 0
        self.active_task = asyncio.create_task(self._speak_response())

    async def _speak_response(self) -> None:
        clause_buf = ""
        self.play_started_at = time.monotonic()
        try:
            async for token in self.llm_stream(self.history):
                self.generated_text += token
                clause_buf += token
                # Stream to TTS at first natural clause boundary instead of waiting for full answer
                if any(p in clause_buf for p in (".", "?", "!", ",")) and len(clause_buf.split()) >= 5:
                    await self._synthesize_and_play(clause_buf)
                    clause_buf = ""
            if clause_buf.strip():
                await self._synthesize_and_play(clause_buf)
            self.history.append({"role": "assistant", "content": self.generated_text})
        except asyncio.CancelledError:
            raise

    async def _synthesize_and_play(self, text_chunk: str) -> None:
        async for pcm_bytes, char_count in self.tts_stream(text_chunk):
            await self.audio_out.send(pcm_bytes)
            self.played_chars += char_count  # Exact alignment from TTS/playback ack

    async def on_barge_in(self, acked_played_chars: int | None = None) -> None:
        """Immediately halt playback, cancel inference, and truncate assistant turn to spoken offset."""
        if self.active_task and not self.active_task.done():
            self.active_task.cancel()
            try:
                await self.active_task
            except asyncio.CancelledError:
                pass
            await self.audio_out.flush_buffer()
            offset = self.played_chars if acked_played_chars is None else min(acked_played_chars, len(self.generated_text))
            spoken = self.generated_text[:offset].rstrip()
            if spoken:
                self.history.append({"role": "assistant", "content": f"{spoken} [interrupted]"})
```

## 5. Failure Modes, Tradeoffs & Production Reality

| Failure Mode | Mechanism | What Breaks First | Practical Mitigation |
|---|---|---|---|
| **Agent Self-Interruption (Echo Loop)** | Agent's speaker audio feeds back into mic; VAD triggers false barge-in | Agent cuts itself off mid-sentence endlessly | Enforce WebRTC AEC (Acoustic Echo Cancellation); mute/raise VAD threshold slightly during playback on poor PSTN lines |
| **Mid-Pause Interruption** | Fixed $250\text{ ms}$ silence VAD fires while caller pauses to read a card/ID | Agent talks over caller before they finish speaking | Deploy **semantic turn detection** combining partial transcript completeness + silence + prosody |
| **Hallucinated Context After Barge-In** | Conversation history saves full LLM output even though user interrupted at word 4 | Next turn references unplayed information ("As I explained...") | Track exact playback byte/char timestamps and truncate interrupted assistant turns |
| **8 kHz $\mu$-Law Digit Confusion** | Narrowband PSTN clips frequencies $>3.4\text{ kHz}$ (`f`/`s`, `15`/`50`, `B`/`D`) | Wrong account numbers, addresses, or appointment times | Require explicit **read-back confirmation**, spell out alphanumerics phonetically, and support **DTMF** touch-tone entry |
| **Dead Air During Slow Tool Calls** | CRM/booking API takes $2\text{–}4\text{ s}$ while TTS sits silent | Callers hang up or repeat *"hello?"* thinking call dropped | Trigger immediate natural backchannel audio (*"Let me check your account..."*) whenever tool execution starts |
| **WebSocket Head-of-Line Blocking** | Packet loss stalls entire TCP stream, causing bursty audio delays | Stuttering voice and cumulative drift | Use **WebRTC (UDP/SRTP)** at edge PoPs for browser/mobile clients; keep jitter buffers tight ($20\text{–}40\text{ ms}$) |

## 6. Interview Angles

### Q1 (Easy): Break down the `<800 ms` voice-to-voice latency budget and explain why fixed silence-based VAD fails.
- **Answer:** Voice-to-voice latency is the sum of network ingress ($\sim 25\text{ ms}$), turn endpointing ($\sim 180\text{ ms}$), ASR finalization ($\sim 90\text{ ms}$), LLM TTFT ($\sim 190\text{ ms}$), first-clause buffering ($\sim 45\text{ ms}$), TTS TTFB ($\sim 110\text{ ms}$), and network egress ($\sim 25\text{ ms}$) $\approx 665\text{ ms}$. **Fixed silence-based VAD** is usually the biggest bottleneck and fails in both directions: setting silence to $200\text{ ms}$ keeps latency low but rudely interrupts users during natural mid-sentence thinking pauses, whereas setting it to $700\text{ ms}$ eats almost the entire $800\text{ ms}$ budget before the LLM even receives the prompt. **Semantic turn detection** solves this by inspecting partial transcript completeness alongside silence and pitch contour.
- **Cross-questions to expect:**
  - *Why stream TTS on the first clause rather than waiting for the full LLM response?* — Waiting for full LLM decode adds $500\text{–}1{,}500\text{ ms}$ of pure dead air; clause-level pipelining hides decode latency behind playback of the first sentence.
  - *What happens if you flush TTS on every single token instead of a clause?* — Per-word TTS calls break prosody/intonation and waste synthesis overhead; wait for ~5–8 words or punctuation.
- **Trap:** Optimizing only LLM tokens/sec while leaving a $700\text{ ms}$ fixed VAD timeout and TCP WebSocket jitter unaddressed—decode speed barely affects TTFT or endpointing!

### Q2 (Medium): Walk through everything that must happen within 50 ms when a caller barges in mid-sentence. What subtle bug happens if you only stop the speaker?
- **Answer:** On validated barge-in (debounced against coughs/echo via AEC + sustained speech window), the orchestrator must: (1) immediately flush the client's audio playback buffer so the caller isn't talked over, (2) cancel both the in-flight TTS synthesis stream and the upstream LLM generation task to stop wasting compute, and (3) **truncate the assistant's last message in conversation history to the exact characters/words actually played out of the speaker** (`played_chars`) before processing the user's interrupting utterance. If you only mute the speaker and leave the full LLM text in `history`, the model hallucinates a shared conversational state—believing the caller heard sentences that were never played—causing nonsensical follow-ups.
- **Cross-questions to expect:**
  - *Why shouldn't you trigger barge-in on a single 20 ms VAD frame?* — Background noise, lip smacks, or brief backchannels (*"uh-huh"*, *"yeah"*) will wipe out useful responses; require sustained speech (e.g., 150–250 ms) or an ASR partial token before cancelling.
  - *How do you know `played_chars` accurately when client playback buffers hold 200–500 ms of queued audio?* — Receive playback position/timestamp ACKs from the WebRTC/audio client or align TTS word timestamps against elapsed playback clock minus buffer depth.
- **Trap:** Truncating by *generated* tokens instead of *played* audio—TTS and network buffers routinely sit 300–800 ms ahead of what the user's ear has actually heard.

### Q3 (Hard): Design a production telephony voice agent (Twilio PSTN) that books medical appointments and collects patient verification data under `<800 ms` latency.
- **Answer:** PSTN calls arrive over Twilio Media Streams as **8 kHz $\mu$-law mono**, which degrades consonant clarity and adds carrier jitter. Architecture: (1) **Edge Co-Location & Audio Prep:** Terminate SIP/WebSocket close to ASR/LLM/TTS services (LiveKit/Pipecat worker), decode $\mu$-law to 16 kHz PCM for Silero VAD + **semantic turn detection**, and apply echo/noise suppression. (2) **Fast Cascaded Pipeline:** Streaming ASR with medical/name keyterm biasing $\to$ fast small LLM (`flash`/`mini`/`Haiku`) with prompt caching $\to$ streaming low-TTFB TTS (`Cartesia`/`Aura`). (3) **Slow Tool Latency Masking:** Appointment lookup APIs take $500\text{–}1{,}500\text{ ms}$, so trigger immediate cached conversational fillers (*"Checking Tuesday availability now..."*) on tool-call start. (4) **Accuracy & Safety:** Enforce **read-back confirmation** for DOB, phone numbers, and appointment slots; offer **DTMF keypad fallback** for numeric IDs/payments (with PCI pause-and-resume so card digits never hit transcripts/logs); run HIPAA-compliant zero-retention BAAs and clear AI-assistant disclosure at call start.
- **Cross-questions to expect:**
  - *How do you test this system reliably before launch?* — Build an automated **simulated-caller harness** (an adversarial LLM + TTS caller injecting accents, 8 kHz codec noise, background chatter, mid-sentence pauses, and barge-ins) measuring p50/p95 $T_{\text{V2V}}$, false barge-in rate, task completion, and containment rate.
  - *What operational metrics alert you to silent regressions?* — Spikes in caller barge-in rate (indicates endpointing fired too early or latency degraded), containment drop (human transfers), and p95 $T_{\text{V2V}} > 1{,}000\text{ ms}$.
- **Trap:** Designing purely for clean browser WebRTC mics and assuming 8 kHz PSTN audio will transcribe patient names and digits cleanly without read-back confirmation or DTMF fallback.

## 7. Takeaways & Connections

- **Every stage in `<800 ms` must stream and overlap:** Co-locate services, use WebRTC at the edge, stream ASR partials, flush LLM clauses to streaming TTS, and keep total $T_{\text{V2V}} < 800\text{ ms}$.
- **Semantic turn detection replaces crude silence timers:** Combine partial transcript completion, silence duration, and prosody to stop cutting users off without burning latency.
- **Barge-in requires truthful history truncation:** Cancel LLM/TTS, flush audio buffers, and slice assistant history strictly to what was actually heard by the caller.
- **Telephony demands defensive UX:** Handle 8 kHz $\mu$-law degradation with read-back confirmation, DTMF fallbacks, tool-call backchannels, and mandatory recording/AI disclosures.
- **Next & Related:**
  - [Audio, Speech & Native Multimodal Models](../16-multimodal-and-voice-ai/03-audio-speech-and-native-multimodal.md) — Whisper, RVQ codecs, and cascaded vs. native S2S tradeoffs
  - [Case: Real-Time Voice Agent](../17-ai-system-design-cases/05-case-real-time-voice-agent.md) — Cluster draining (`preStop`), stateful pod routing, and 2,000-call capacity sizing
  - [Latency Engineering & AI UX](../13-ai-architecture-and-llmops/04-latency-engineering-and-ai-ux.md) — Streaming patterns, TTFT optimization, and perceived latency
