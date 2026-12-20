# SCSAM changelog

## v0.12.0 · 20 December 2026

### Voice packs

- Switch between Vesper, RadioMale and community packs without restarting.
- Import a folder of WAV or MP3 recordings, or drop it into VoicePacks and select Refresh. The [filename guide](VOICE-PACKS.txt) lists all 12 warnings.
- Use partial packs in any language. Vesper fills gaps when a recording is missing or unreadable.
- Preview and override individual sounds. Overrides follow you across packs. Clear one to restore the current pack's recording.
- Remember the selected voice and custom clips across restarts. Keep altitude calls and tones independent of pack selection.

### Verification

Offline tests covered pack switching and import, missing files, persistence, the control panel, telemetry reconnects, landing gear transitions and shields. Live flight testing confirmed low, critical and down shield callouts and quiet shield regeneration.

## v0.11.3 · 19 December 2026

- Suppress Obstacle, collision and proximity beeps, and Pull Up with its woop while landing gear is deployed.
- Keep airborne Sink Rate and altitude calls available and restore warnings for current hazards on retraction.

## Earlier milestones

- **v0.11.x** moved to the official Star Citizen 5.0 Telemetry SDK and in-game telemetry settings. Added automatic connection and manual session passphrases.
- **v0.10.x** introduced the cockpit control panel, configurable alerts, audio controls, keyboard and controller acknowledgement, custom sounds and saved preferences.
