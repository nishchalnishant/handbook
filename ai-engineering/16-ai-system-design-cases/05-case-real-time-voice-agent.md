---
module: "AI System Design Cases"
topic: "AI System Design Cases"
subtopic: "Real-Time Voice Agent"
prerequisites: ["15-multimodal-and-voice-ai/03-audio-speech-and-native-multimodal", "15-multimodal-and-voice-ai/04-real-time-voice-agents", "12-ai-architecture-and-llmops/04-latency-engineering-and-ai-ux"]
difficulty: advanced
tags: ["system-design", "voice-agent", "asr", "tts", "barge-in", "telephony", "webrtc", "latency", "hipaa", "case-study"]
status: unread
---
# Case: Real-Time Voice Agent

**Interview Prompt:** *Design a production phone agent for a multi-location healthcare clinic network handling 2,000 concurrent calls at peak. It verifies patient identity, books/reschedules/cancels appointments, answers clinic FAQs, and detects urgent symptoms for immediate warm transfer. Voice-to-voice turn latency must stay under 800ms p50 under HIPAA controls.*

```mermaid
flowchart LR
    CALL["Caller<br/>(PSTN 8kHz / WebRTC)"] <-->|"Full-Duplex RTP Audio"| EDGE["Media Edge & SIP Gateway<br/>(Twilio / LiveKit · AEC · Jitter Buffer)"]
    EDGE -->|"20 ms PCM Frames"| VAD["VAD + Semantic EOU Detector<br/>(Silero VAD + Turn Classifier)"]
    VAD -->|"Speech Chunks"| ASR["Streaming ASR<br/>(Partials + Medical Vocab Boost)"]
    ASR -->|"Stable Partials / Final"| COORD["Turn & State Coordinator<br/>(Auth State · Filler Timer · Spoken Offset)"]

    VAD -. "Barge-In Onset:<br/>Flush Audio & Truncate History" .-> COORD

    COORD -->|"Transcript + Prefetched Slots"| LLM["Streaming LLM + Guardrails<br/>(Fast Small/Mid Model · Prompt Cache)"]
    LLM <-->|"Verified Patient Scope"| EHR["Clinic Scheduling & CRM APIs<br/>(Prefetch + < 350 ms Tools + DTMF)"]
    LLM -->|"Clause-Chunked Text"| TTS["Streaming TTS<br/>(First Audio < 120 ms)"]
    TTS -->|"Audio Frames"| EDGE

    LLM -->|"Urgent Symptom / Failure"| XFER["Warm Human Transfer<br/>(SIP REFER + Summary)"]
    COORD --> LOG[("HIPAA Audit Store<br/>(PHI-Redacted Traces · Latency Spans)")]
```

## 1. The Problem & Intuition

Text chat tolerates $1.5\text{ s}$ TTFT and $5\text{ s}$ total generation because users silently read streaming words. **Human voice conversation tolerates $300\text{--}600\text{ ms}$ turn gaps**; cross $1{,}200\text{ ms}$ of dead air and callers assume the line dropped (*"Hello? Are you there?"*), causing double-talk collisions that shatter turn-taking.

At the same time, healthcare adds hard deterministic requirements: zero medical diagnosis, strict identity verification (`DOB` + `phone/ZIP` match) before disclosing or changing PHI, zero hallucinated appointment times, and HIPAA-compliant BAA/encryption/retention across every audio and text hop.

### Clarifying Questions & Target Requirements

| Dimension | Agreed Scope & Target | Architectural Consequence |
|---|---|---|
| **Turn Latency SLO** | Voice-to-voice **$p_{50} < 800\text{ ms}$**, $p_{95} < 1{,}400\text{ ms}$ | Full-duplex streaming at *every* stage; semantic turn detection; clause-chunked TTS |
| **Peak Concurrency** | **2,000 concurrent calls** (~250–350 active turns/sec peak) | Stateful pinned session pods (LiveKit/Pipecat) + graceful drain on deploy |
| **Audio Transport** | PSTN telephony ($\mu$-law $8\text{ kHz}$ noisy cell audio) + WebRTC | Custom ASR vocabulary boosting, DTMF keypad fallback, read-back confirmation |
| **Safety & Clinical** | **Zero medical advice**; urgent symptoms -> immediate escalation/911 script | Input/output urgent-keyword & safety rail + deterministic warm SIP transfer |
| **Compliance** | HIPAA (BAA, encrypted transit/rest, consent notice, PHI-safe traces) | Self-hosted or BAA-backed ASR/LLM/TTS; redact PHI before analytics logs |

### Architecture Choice: Cascaded Streaming vs. Native Speech-to-Speech (S2S)

| Criterion | Cascaded (`VAD -> ASR -> LLM -> TTS`) | Native Speech-to-Speech (`Realtime Audio-In/Out`) |
|---|---|---|
| **Latency Floor** | Sum of streamed stages ($\sim 650\text{--}850\text{ ms}$) | Lowest ($\sim 300\text{--}500\text{ ms}$ native) |
| **Safety & Deterministic Control** | **High:** Inspectable text in the middle enables regex/classifier rails, exact tool calls, and PHI redaction | **Low:** Audio tokens bypass text guardrails; weaker tool-call adherence & harder auditing |
| **Domain Vocabulary** | **Strong:** ASR phrase-boosting handles `Dr. Subramanian` or `Metformin` | Harder to force-bias out-of-distribution proper nouns |
| **Unit Economics (2k Peak)** | **$\sim \$0.04\text{--}\$0.07/\text{min}$** (cheaper, self-hostable TTS/ASR) | **$\sim \$0.15\text{--}\$0.30/\text{min}$** (API-locked) |
| **Verdict Here** | **Choose Cascaded** for regulated, tool-heavy clinic scheduling | Reserve S2S for low-stakes conversational coaching/companions |

---

## 2. First-Principles Mechanics & Math

### Bottleneck 1: Sub-800ms Streaming Latency Budget & Semantic Turn Detection

Voice-to-voice turn latency is the sum of serialized pipeline head latencies (NOT total durations, because stages overlap via streaming):

$$T_{\text{V2V}} = T_{\text{net\_in}} + T_{\text{EOU}} + T_{\text{ASR\_tail}} + T_{\text{LLM\_TTFT}} + T_{\text{first\_clause}} + T_{\text{TTS\_TTFB}} + T_{\text{net\_out}}$$

**Why Fixed Silence Timers Break:**
If you set a naive fixed Voice Activity Detection (VAD) silence threshold:
- **$250\text{ ms}$ silence:** Cuts off callers mid-hesitation (*"I'd like Tuesday at... [300ms pause] ...3 PM"*), ruining UX.
- **$1{,}000\text{ ms}$ silence:** Preserves hesitations, **but consumes 100% of your $<800\text{ ms}$ latency budget before ASR even finalizes!**

**Solution — Two-Stage Semantic End-of-Utterance (EOU) + Speculative Prefill:**
1. Run acoustic **Silero VAD** on $20\text{ ms}$ audio frames ($<1\text{ ms}$ CPU). At $150\text{ ms}$ of trailing silence, pass the streaming ASR partial transcript + last 2 seconds of prosody to a lightweight **EOU transformer classifier** ($<15\text{ ms}$):
   - Incomplete clause (*"My date of birth is..."*): hold silence window up to $900\text{ ms}$.
   - Complete intent (*"Yes, Tuesday at 3:30 works."*): emit `EOU_COMMIT` immediately at **$150\text{--}200\text{ ms}$**!
2. **Speculative LLM Prefill:** Begin warming the LLM KV cache on stable ASR partials before `EOU_COMMIT` fires, canceling and reprefilling only if the final token changes.
3. **Clause-Level TTS Chunking:** Never buffer a full LLM paragraph before calling TTS. Flush text to streaming TTS on the first natural prosody boundary (`,`, `.`, `?`, `!`) once $\ge 5$ words have arrived ($\sim 8$ tokens $\approx 80\text{ ms}$).
4. **Latency Hiding for EHR Tools:** Prefetch the patient's profile and upcoming appointments as soon as caller ID / verification completes; if a live `search_slots` API call takes $>350\text{ ms}$, immediately inject a pre-cached low-latency filler audio clip (*"One moment while I check Dr. Rao's calendar..."*) so callers never hear dead air.

### Bottleneck 2: Full-Duplex Barge-In & Spoken-History Truncation

When the bot is speaking a 4-second response (*"I found openings on Tuesday at 9 AM, Wednesday at 2 PM, or Thursday at 4 PM with Dr. Rao — which..."*) and the caller interrupts at $t = 1.4\text{ s}$ (*"Tuesday 9 AM!"*), three things must happen atomically within **$<100\text{ ms}$**:

1. **Acoustic Echo Cancellation (AEC) Gate:** Ensure the incoming audio energy isn't just the caller's phone speaker leaking the bot's own TTS voice back into the mic (AEC + energy threshold + short ASR speech confirmation of $2$–$3$ phonemes before triggering full barge-in).
2. **Immediate Playout Flush:** Cancel the active TTS WebSocket stream, stop the LLM generation task (`task.cancel()`), and issue a `clear_audio_buffer` control frame to Twilio/LiveKit so buffered future audio packets stop playing instantly.
3. **Exact Spoken-History Truncation:** If the LLM context retains the full unplayed string (*"...Wednesday at 2 PM, or Thursday at 4 PM..."*), the bot wrongly believes the caller heard Thursday and gets confused in subsequent turns. Track cumulative milliseconds/character timestamps returned by TTS/WebRTC playout (`bytes_played / sample_rate_bytes`), slice the assistant message at `last_played_word_idx`, and append `[interrupted by caller]`.

### Bottleneck 3: Telephony Audio Degradation (8 kHz $\mu$-law) & Read-Back Confirmation

PSTN phone networks compress audio to $8\text{ kHz}$ G.711 $\mu$-law ($300\text{--}3{,}400\text{ Hz}$ bandpass), obliterating high-frequency fricatives (`f`/`s`/`th`, `15`/`50`, `B`/`P`/`D`/`T`). Mitigate at three layers:
- **ASR Domain Biasing:** Inject clinic doctor names, clinic locations, and medical visit types into the ASR hotword/phrase-boost list (`Dr. Rao: +5.0`, `Metformin: +4.0`).
- **Mandatory Read-Back Confirmation:** Any state-mutating write (date, time, provider name, phone number) requires explicit verbal confirmation (*"Just to confirm, Tuesday May 14th at 3:30 PM at our Midtown clinic with Dr. Rao — shall I book that?"*) before calling `commit_booking`.
- **DTMF Keypad Fallback & Voice-Safe Formatting:** After 1 failed ASR attempt on digits (DOB, member ID), prompt *"You can also enter your 8-digit birth date on your phone keypad"*, capturing crisp out-of-band RFC 2833 DTMF tones. Strip all Markdown (`**bold**`, bullet lists) and normalize `$45` / `14:30` to spoken prose before TTS.

---

## 3. Worked Numerical Example

### Latency Budget Breakdown (Cascaded Streaming)

| Pipeline Stage | Target $p_{50}$ | Target $p_{95}$ | Key Technique to Hit Budget |
|---|---|---|---|
| **Network Ingress + Jitter Buffer** | $35\text{ ms}$ | $70\text{ ms}$ | Regional WebRTC/SIP POPs near carrier |
| **VAD + Semantic EOU Detection** | $180\text{ ms}$ | $320\text{ ms}$ | Silero VAD + prosody/text EOU classifier |
| **Streaming ASR Finalization** | $90\text{ ms}$ | $160\text{ ms}$ | Incremental streaming frames + overlap with EOU |
| **LLM TTFT + First Clause (~6 words)** | $290\text{ ms}$ | $480\text{ ms}$ | Fast 8B/70B-FP8 or Haiku/Flash + cached sys prompt |
| **Streaming TTS First Audio Byte** | $110\text{ ms}$ | $190\text{ ms}$ | Clause-level chunking + warm TTS WebSocket |
| **Network Egress** | $35\text{ ms}$ | $70\text{ ms}$ | Co-located media + inference region |
| **Total Voice-to-Voice Latency** | **$740\text{ ms}$** | **$1{,}290\text{ ms}$** | **Beats $<800\text{ ms}$ $p_{50}$ / $<1.5\text{ s}$ $p_{95}$ SLO** |

### Capacity, Worker Concurrency & Per-Minute Economics (2,000 Peak Calls)
- **Turn Rate:** At avg 4 min/call and 12 turns/call ($\approx 1$ turn every 20s per call), 2,000 active calls yield $\frac{2{,}000}{20} = 100\text{ turns/s}$ avg across active slots, peaking around **$\sim 250\text{--}300\text{ turns/s}$** during synchronized bursts.
- **Stateful Media/Orchestrator Fleet:** Each concurrent call holds 1 WebRTC/SIP audio loop, Silero VAD, ring buffers, and async ASR/LLM/TTS sockets ($\sim 0.20\text{ vCPU}$ and $120\text{ MB RAM}$ per call).
  $$2{,}000\text{ calls} \implies 400\text{ vCPUs} + 240\text{ GB RAM} \implies \mathbf{16\text{--}20\text{ stateful pods}} \; (125\text{ calls/pod max, } N+3\text{ HA})$$
- **Per-Minute Cost Math (2,000 peak / ~600 avg active calls $\approx 26\text{M mins/month}$):**
  - Telephony/SIP trunking + media edge: $\$0.012/\text{min}$
  - Self-hosted Streaming ASR (Whisper/Conformer on L4/H100 batching): $\sim \$0.0025/\text{min}$ (vs. $\$0.006\text{--}\$0.012/\text{min}$ API)
  - LLM (3 turns/min $\times$ $2{,}000$ cached in + $45$ out on fast tier at $\$0.25/\$1.00$ per 1M): $\sim \$0.0007/\text{min}$
  - Streaming TTS ($\sim 400\text{ chars/min}$): self-hosted neural TTS $\sim \$0.004/\text{min}$ (vs. $\$0.02\text{--}\$0.05/\text{min}$ commercial API)
  - **Blended Unit Cost:** **$\sim \$0.019/\text{min}$ (hybrid self-hosted)** to **$\$0.055/\text{min}$ (managed APIs)** — saving $\sim \$300\text{k+/month}$ at 26M monthly minutes by self-hosting ASR/TTS with managed API failover!

---

## 4. Minimal Code Pattern

Async full-duplex `VoiceTurnCoordinator` managing speculative barge-in cancellation, exact spoken-word history truncation, clause-level TTS flushing, and tool filler playback:

```python
import asyncio
from dataclasses import dataclass, field


@dataclass
class ConversationSession:
    patient_verified: bool = False
    patient_id: str | None = None
    history: list[dict[str, str]] = field(default_factory=list)


class VoiceTurnCoordinator:
    def __init__(self, llm_stream, tts_stream, audio_out, session: ConversationSession):
        self.llm_stream = llm_stream
        self.tts_stream = tts_stream
        self.audio_out = audio_out
        self.session = session
        self._active_turn_task: asyncio.Task | None = None
        self._current_full_reply: str = ""
        self._spoken_char_offset: int = 0

    async def on_vad_barge_in(self) -> None:
        """Called immediately when AEC-gated VAD confirms caller started speaking."""
        if self._active_turn_task and not self._active_turn_task.done():
            self._active_turn_task.cancel()
            await self.audio_out.flush_playback_buffer()
            await self.tts_stream.abort()

            # Truncate assistant message in LLM memory to ONLY what caller actually heard
            heard_text = self._current_full_reply[: self._spoken_char_offset].strip()
            if heard_text:
                self.session.history.append({
                    "role": "assistant",
                    "content": f"{heard_text} [interrupted by caller]",
                })
            self._current_full_reply = ""
            self._spoken_char_offset = 0

    async def on_eou_commit(self, user_transcript: str) -> None:
        """Triggered by semantic EOU detector when caller finishes a thought."""
        await self.on_vad_barge_in()  # safety cleanup if prior turn still winding down
        self.session.history.append({"role": "user", "content": user_transcript})
        self._active_turn_task = asyncio.create_task(self._run_turn())

    async def _run_turn(self) -> None:
        self._current_full_reply = ""
        self._spoken_char_offset = 0
        clause_buf = []

        try:
            async for event in self.llm_stream(self.session):
                if event["type"] == "tool_start":
                    # Hide >350ms EHR API latency with fast pre-synthesized filler audio
                    await self.audio_out.play_cached_clip("checking_schedule.pcm")
                elif event["type"] == "token":
                    tok = event["text"]
                    self._current_full_reply += tok
                    clause_buf.append(tok)
                    # Flush TTS on first natural clause boundary >= 5 words
                    chunk = "".join(clause_buf)
                    if tok in {",", ".", "?", "!"} and len(chunk.split()) >= 5:
                        await self._speak_and_track(chunk)
                        clause_buf.clear()

            if clause_buf:
                await self._speak_and_track("".join(clause_buf))

            self.session.history.append({"role": "assistant", "content": self._current_full_reply})
        except asyncio.CancelledError:
            pass  # Barge-in already truncated history cleanly

    async def _speak_and_track(self, text_chunk: str) -> None:
        async for audio_frame, chars_played_delta in self.tts_stream.synthesize(text_chunk):
            await self.audio_out.send_frame(audio_frame)
            self._spoken_char_offset += chars_played_delta
```

---

## 5. Failure Modes, Tradeoffs & Production Reality

### Offline & Online Evaluation Plan

| Eval Dimension | Test Method | Metric & Launch Gate |
|---|---|---|
| **Domain ASR Robustness** | 1,000 recorded 8kHz calls with accented speech, clinic doctor names, background noise, & packet loss | Overall WER $\le 8\%$; **Entity/Doctor/Date WER $\le 4\%$** |
| **Semantic EOU Precision** | Annotated turn-taking audio corpus (hesitations vs. true end-of-turn) | False-interruption rate $<5\%$ at $\le 220\text{ ms}$ EOU latency |
| **End-to-End Acoustic Sim** | Dual-agent simulator (caller TTS + noise injection + scripted barge-in + EHR mock) over 500 scenarios | Task booking success $\ge 92\%$; **100% urgent symptom escalation**; 0 unverified PHI disclosures |
| **Online Production** | Per-call distributed latency traces (`vad_ms`, `asr_ms`, `llm_ms`, `tts_ms`) + 5% -> 100% clinic rollout | **Mid-turn hang-up rate**, **booking completion rate**, **read-back correction rate**, warm transfer latency |

### Failure Modes & What Breaks First

| Failure Mode | Symptom / What Breaks First | Detection Signal | Mitigation |
|---|---|---|---|
| **Self-Echo Barge-In Loop** | Bot interrupts itself mid-sentence because PSTN speaker leaks TTS back to mic | Barge-in events correlate with quiet rooms / bot audio peaks | Hardware/WebRTC AEC + energy gating + require $>150\text{ ms}$ voiced ASR phoneme confirmation |
| **Background Noise Triggers Turn Stall** | Caller at noisy airport; VAD stays permanently `SPEAKING`, turn never triggers | `eou_timeout` rate spikes | Noise suppression (Krisp/RNNoise) + adaptive SNR threshold + max-utterance soft timeout |
| **Misheard Names / Times** | `15th` heard as `50th` or `Dr. Rao` as `Dr. Brown` on 8kHz phone line | High booking modification / post-call complaints | ASR phrase boosting + **mandatory read-back confirmation** + DTMF keypad fallback |
| **Dead Air During EHR Outage** | EHR API takes 2.5s; caller hangs up thinking line disconnected | `mid_turn_hangup_rate` jumps when `ehr_ms > 800` | Prefetch patient appointments at call start + immediate cached filler clip + 2s tool timeout -> human transfer |
| **Deploy Drops Live Calls** | Rolling Kubernetes deploy sends `SIGTERM`, killing 100 active calls/pod | Dropped-call spike aligned with CI/CD timestamps | Set `preStop` sleep + **connection drain** (reject new SIP invites, wait up to 15 min for active calls to finish naturally) |
| **Urgent Clinical Liability** | Caller says *"I have crushing chest pain"* and bot tries to book next Tuesday | Safety audit / keyword trigger miss | Parallel zero-latency keyword + classifier safety check -> immediate scripted 911/nurse warm transfer |

---

## 6. Interview Angles

### Q1: Why choose a cascaded (`ASR -> LLM -> TTS`) architecture over a native Speech-to-Speech (Realtime) model here, even though S2S has lower latency? [Easy]

**A:** Healthcare appointment scheduling is **tool-heavy, verification-gated, and regulated**. In a cascaded pipeline, text sits explicitly between ASR and TTS, which unlocks four essential production capabilities: (1) deterministic safety/medical-advice rails and urgent-symptom triggers before any audio plays; (2) clean PHI redaction before logging traces; (3) custom ASR vocabulary boosting for doctor/drug names over 8kHz telephony; and (4) cheaper, independent scaling and self-hosting of ASR/TTS at 2,000-call scale ($\sim \$0.02\text{--}\$0.05/\text{min}$ vs. $\$0.15\text{--}\$0.30/\text{min}$). Native S2S shines in open-ended emotional conversation, not strict transactional healthcare workflows.

**Cross-questions to expect:**
- *Could you ever combine both?* -> Yes, in a hybrid fallback or dual-path router: e.g., use S2S only for non-PHI empathetic greeting/routing if latency demands it, or feed cascaded transcripts as ground-truth audit logs alongside audio.
- *What happens if the LLM starts generating medical advice halfway through streaming to TTS?* -> Because TTS receives clause chunks, keep a small $1$-clause ($\sim 150\text{ ms}$) safety buffer or run fast regex/classifier filtering per clause before sending to TTS, interrupting immediately on violation.

**Trap:** Choosing Realtime S2S blindly because "it's newer and 300ms faster," ignoring HIPAA auditability, ASR proper-noun accuracy, and $5\times$ higher minute costs at 2,000 concurrent calls.

---

### Q2: Walk through what breaks in the LLM's conversation state when a caller interrupts ("barges in") halfway through a response, and how you fix it accurately. [Medium]

**A:** Suppose the TTS finishes synthesizing 5 seconds of audio up front and streams frames to the WebRTC jitter buffer, while the caller interrupts at $t = 1.5\text{ s}$. Simply stopping playback fixes the audio, **but leaves the full 5-second unplayed response inside `session.history`**. On the next turn, the caller says *"Wait, what was the second option?"* and the LLM replies *"I just told you Wednesday at 2 PM"* — even though the caller never heard it! The fix requires tracking **actual playout acknowledgments** (bytes/frames played or TTS word-alignment timestamps up to the interrupt millisecond), truncating the assistant turn strictly at `last_played_word` + `[interrupted]`, and flushing both the TTS queue and carrier jitter buffer simultaneously.

**Cross-questions to expect:**
- *What if the user just says "uh-huh" or "okay" while the bot is speaking — is that a barge-in?* -> Differentiate **backchanneling** (*"mm-hmm"*, *"yeah"*, *"go ahead"*) from true interruptions! Let a lightweight classifier or minimum 2–3 word content gate ignore short affirmative backchannels so the bot doesn't awkwardly freeze every time a polite caller says "okay".
- *How do you handle a barge-in that happens DURING a tool call (e.g., while `book_appointment` is in flight)?* -> Never cancel an already-dispatched idempotent write silently; let the tool finish or check status, and update the resumed prompt with the exact tool outcome so the bot doesn't double-book.

**Trap:** Stopping only the TTS API request without flushing the downstream Twilio/WebRTC playout buffer (leaving 500–800ms of ghost audio still playing!) or failing to truncate `session.history`.

---

### Q3: Your p50 voice-to-voice latency is 740ms, but p95 is 2.6 seconds and mid-turn hang-ups just spiked. How do you debug using telemetry? [Hard]

**A:** Voice calls live and die by stage-level distributed spans. Inspect the breakdown `(net_in, eou_ms, asr_ms, llm_ttft_ms, tool_ms, tts_ttfb_ms)` specifically for the $p_{95}$ tail and compare callers who hung up mid-turn:
1. If **`eou_ms` dominates ($>1{,}000\text{ ms}$):** Background noise (TV, car traffic) is keeping Silero VAD artificially active, waiting for the max-silence fallback timer. Fix with denoiser tuning and semantic EOU timeout caps.
2. If **`tool_ms` dominates:** Uncached clinic EHR lookups are stalling turns without filler phrases. Fix with call-start prefetching + deterministic $350\text{ ms}$ filler trigger.
3. If **`tts_ttfb_ms` dominates:** The LLM output lacked punctuation (e.g., long bulleted text or missing commas), forcing the clause chunker to wait for 40 tokens before flushing to TTS! Fix with prompt formatting rules + token-count max-flush fallback (flush at 12 words even without punctuation).
4. If **`llm_ttft_ms` spikes:** Prompt cache eviction or provider cold start -> check prefix cache hit ratio and add fast model latency-hedging fallback.

**Cross-questions to expect:**
- *Why specifically monitor `mid_turn_hangup_rate` instead of post-call CSAT surveys?* -> Angry callers who suffer 2.5-second dead air hang up immediately and never stay on the line for a post-call survey, creating severe survivorship bias in CSAT!
- *Can you hedge LLM requests for voice latency?* -> Yes, for $p_{99}$ protection: if primary LLM TTFT hasn't returned within $450\text{ ms}$, fire a hedged request to a warm standby region/model and take whichever yields the first token first.

**Trap:** Looking only at LLM TTFT when debugging voice tail latency; in production voice systems, EOU waiting timers and unpunctuated TTS buffering cause half of all $p_{95}$ stalls.

---

### Q4: How do you perform zero-downtime Kubernetes rollouts on 2,000 active stateful WebRTC/SIP voice calls? [Medium]

**A:** Unlike stateless REST pods, killing a voice worker drops live patient calls mid-sentence. Implement **graceful connection draining**:
1. On deploy, spin up new pods cleanly; wait for readiness probes before removing old pods from the SIP/LiveKit dispatch pool (`mark_draining = True` so old pods accept **zero new calls**).
2. Configure Kubernetes `terminationGracePeriodSeconds: 1200` (20 min) and a `preStop` hook that pauses pod termination until `active_calls == 0` (monitoring a Prometheus gauge).
3. For long-running outliers ($>15\text{ min}$) or sudden pod crash recovery, checkpoint lightweight `ConversationSession` JSON state into Redis on every turn so a caller who reconnects (or gets warm-transferred via SIP `REFER`) restores seamlessly without re-verifying identity.

**Cross-questions to expect:**
- *Wait — what if an old pod has a memory leak or bug and needs urgent rollback while 50 calls are still on it?* -> Keep max call duration cap ($15\text{--}20\text{ min}$) with polite wrap-up/transfer, and support live **SIP call handoff** (`re-INVITE`/`REFER` to an active healthy pod reading the shared Redis session) for emergency evacuations.
- *Why pin a call to one worker instead of round-robining every audio chunk across stateless pods?* -> Audio jitter buffers, AEC reference streams, VAD state, and persistent ASR/TTS WebSockets are stateful per-frame pipelines; cross-pod serialization every 20ms destroys latency and doubles network chatter.

**Trap:** Using default Kubernetes `terminationGracePeriodSeconds: 30`, which sends `SIGKILL` 30 seconds into a deploy and disconnects hundreds of live patients mid-booking.

---

## 7. Takeaways & Connections

- **Voice is an overlapping streaming pipeline:** Budget every millisecond from VAD/semantic EOU through clause-chunked TTS, overlap ASR partials with EOU, and mask $>350\text{ ms}$ tools with cached fillers.
- **Full-duplex correctness requires state synchronization:** Gate barge-in with AEC, flush carrier playout buffers, and truncate LLM history at the exact spoken character offset.
- **Cascaded beats S2S for regulated transactions:** Text in the middle unlocks HIPAA PHI redaction, clinical guardrails, custom ASR vocabulary boosting, read-back confirmations, and $3\times$–$5\times$ lower cost via self-hosted ASR/TTS.

### Connected Modules
- **Voice & Multimodal:** [Audio, Speech & Native Multimodal](../15-multimodal-and-voice-ai/03-audio-speech-and-native-multimodal.md) · [Real-Time Voice Agents](../15-multimodal-and-voice-ai/04-real-time-voice-agents.md)
- **Latency & Resilience:** [Async Concurrency & Resilience](../01-python-and-api-foundations/02-async-concurrency-and-resilience.md) · [Latency Engineering & AI UX](../12-ai-architecture-and-llmops/04-latency-engineering-and-ai-ux.md)
- **Safety & Governance:** [Guardrails Architecture & Red Teaming](../14-safety-security-and-governance/04-guardrails-architecture-and-red-teaming.md) · [Compliance, Privacy & Governance](../14-safety-security-and-governance/05-compliance-privacy-and-governance.md)
