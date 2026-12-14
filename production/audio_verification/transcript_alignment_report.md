# A01 local ASR transcript and cue alignment

**Result: 8 of 10 cue strings recovered exactly after punctuation/case normalization.** All 7 English cues and the Japanese cue match. Both Portuguese main phrases are recognizable to the model, but their final “mano” is unconfirmed. This is an automated recognition result, not perceptual approval.

`audio_not_auditioned: true`  
`auditory_review: NOT_PERFORMED`  
`reference_audio_auditioned: false`

## Cue comparison

Times are seconds from the start of the adapted mix. Source cue intervals come from the existing cue sheet. Recognition spans are approximate ASR word times, not verified phonetic alignment.

| Cue | Allocated interval | Intended native speech | Local ASR output | ASR word span | Result |
|---|---:|---|---|---:|---|
| easy | 0.000–1.083 | This is so easy | This is so easy. | 0.000–0.980 | Exact after punctuation/case normalization |
| stop | 2.333–2.833 | Stop! | Stop. | 2.080–2.560 | Exact after punctuation/case normalization |
| son | 4.125–4.625 | Son... | Son, | 3.960–4.320 | Exact after punctuation/case normalization |
| carefully | 4.750–5.750 | listen carefully. | listen carefully. | 4.500–5.400 | Exact after punctuation/case normalization |
| one_way | 6.000–7.208 | There's only one way | There's only one way. | 5.960–6.840 | Exact after punctuation/case normalization |
| getting_out | 7.333–8.583 | we're getting out of this. | We're getting out of this. | 7.300–8.100 | Exact after punctuation/case normalization |
| damn | 9.000–10.125 | Caralho, mano! | Caralho Mãeus! | 8.850–9.990 | Final “mano” unconfirmed |
| doing | 10.333–11.250 | 何してるの? | 何してるの? | 10.183–11.003 | Exact after punctuation/case normalization |
| listen | 13.208–13.958 | listen to me | Listen to me. | 13.058–13.758 | Exact after punctuation/case normalization |
| what_was_that | 17.792–18.917 | Que porra é essa, mano? | que porra é essa menu. | 17.642–18.842 | Final “mano” unconfirmed |

## What was checked

The input was the existing local `results/audio_a01/mix.wav`, whose SHA-256 was verified against its existing audio manifest:

`f175601761d181c6555d79a7ae739d6163926a0c0adadad7b1faa678baf4883c`

The existing manifest supplied the 18.916666667-second duration and completed numerical measurements; RMS, peak, clipping and temporal-coverage checks were not repeated. All 10 intended synthesis texts match the native-language lines in the current `uphill/audio_cues.json`.

The first whole-mix pass incorrectly selected Portuguese, translated the opening English line, and showed timing drift. Its raw result is retained in the JSON report. Five known-language windows then covered the English opening block, later English cue, Japanese cue and two Portuguese cues. Expected words were never supplied as a prompt. Timing windows and language hints came from the cue sheet.

The English windows recovered “This is so easy,” “Stop,” “Son,” “listen carefully,” “There's only one way,” “We're getting out of this,” and “Listen to me.” The Japanese window recovered “何してるの?” The Portuguese outputs were “Caralho Mãeus!” and “que porra é essa menu.” Those two final-word mismatches remain unresolved; a small-model error does not establish an audible production defect.

## Local implementation and provenance

- faster-whisper 1.2.1, CTranslate2 4.9.3, CPU int8, four CPU threads.
- Multilingual `Systran/faster-whisper-base`, pinned revision `ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66`.
- Total model download 147,884,932 bytes, below the 250 MB limit; `model.bin` is 145,217,532 bytes.
- Software and model are MIT-licensed according to their primary repositories/model card.
- Only public software/model downloads used the network. Inference used local files with HuggingFace offline mode and telemetry disabled. No reference media or audio was uploaded; no paid service or new GHA job was used.
- PyAV 19 rejected faster-whisper’s `metadata_errors` decoder argument. Standard-library PCM decoding plus SciPy 48 kHz→16 kHz polyphase resampling in memory supplied the same local mix to the model; the original WAV was not modified.

Primary documentation/licensing:

- https://github.com/SYSTRAN/faster-whisper
- https://huggingface.co/Systran/faster-whisper-base
- https://github.com/openai/whisper/blob/main/LICENSE

## Limits

The ASR word starts for short clips can snap to the 150 ms padded input boundary, so the listed spans cannot certify exact speech onset or offset. This task did not assess timbre, naturalness, emotional delivery, mix balance, effect fidelity or human intelligibility. It does not compare the adaptation with the un-auditioned original soundtrack. No regeneration, source edits or rendering occurred.

The “Son” string matches, but its ASR word probability is low (0.1901); this is not calibrated confidence in human intelligibility. ASR onset estimates run up to 253 ms earlier than the allocated cue start, so exact speech onset/offset alignment remains unverified.
