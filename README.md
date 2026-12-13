# SCSAM — Star Citizen Sound Assist Module

**Fly by instinct. Listen to your ship.**

![Status](https://img.shields.io/badge/Status-Alpha-orange)
![Version](https://img.shields.io/badge/Version-0.5.1-blue)
![Platform](https://img.shields.io/badge/Platform-Windows-blue)
![License](https://img.shields.io/badge/License-MIT-green)

## About

SCSAM is a free, open-source cockpit audio assistance application for Star Citizen, inspired by military aviation warning systems and the iconic "Bitching Betty".

SCSAM monitors ship conditions through the local gRPC telemetry interface and generates audible flight and combat warnings.

The application is designed to operate externally without modifying game files, reading game memory or automating gameplay.

## Current Features

- Live telemetry monitoring
- Automatic ship detection
- Two-stage proximity warnings
- Hostile radar lock warnings
- Incoming missile warnings
- Custom voice announcements
- Warning prioritisation
- Automatic telemetry reconnection

## Project Status

Version 0.5.1 — Early Alpha

Development and testing are ongoing.

False warnings, bugs and compatibility issues may occur.

## Requirements

- Windows
- Star Citizen
- Python
- pygame-ce
- grpcio
- protobuf
- Compatible telemetry schema
- Compatible audio assets

## Enable Telemetry

Open PowerShell and enter:

    setx GRPC_CLIENT_SERVER_ENABLED true

Restart the RSI Launcher and Star Citizen.

Local telemetry endpoint:

    127.0.0.1:2942

## Running SCSAM

With the required dependencies, schemas and assets installed:

    python main.py

## Development Roadmap

### Flight Assistance

- [ ] Ground Proximity Warning System (GPWS)
- [ ] Altitude callouts
- [ ] Sink rate warnings
- [ ] Pull-up warnings
- [ ] Landing assistance

### Combat Assistance

- [ ] Advanced radar warning receiver
- [ ] Hull damage warnings
- [ ] Shield warnings
- [ ] Component failure warnings
- [ ] Thruster warnings

### Resource Management

- [ ] Bingo fuel
- [ ] Bingo countermeasures
- [ ] Countermeasure depletion warnings
- [ ] Ammunition monitoring

### Customisation and Accessibility

- [ ] Custom voice packs
- [ ] User-defined MP3 and WAV alerts
- [ ] Restore default sounds
- [ ] Adjustable warning volumes
- [ ] Individual warning toggles
- [ ] Configurable master acknowledgement keybind
- [ ] Graphical user interface
- [ ] Standalone Windows executable

## Contributing

Community contributions are welcome.

- Software development
- Telemetry research
- Bug reporting
- Ship compatibility testing
- Documentation
- Original audio production
- Feature suggestions

## Development Philosophy

Developed by players, for players.

AI-assisted programming is openly acknowledged as part of the development process.

SCSAM is intended to remain free and community-driven.

No subscriptions. No paywalls. No paid features.

## Acknowledgements

Special thanks to Sokren, developer of SC Telemetry Deck, for his telemetry research and permission to reuse his project's schema files.

Upstream repository:
https://github.com/Sokren/sc-telemetry-deck

Upstream licence: Mozilla Public License 2.0 (MPL-2.0).

The upstream developer has permitted reuse of:

- schema/sc_extrait.desc
- schema/sc_extrait.proto

Alternatively, these schemas may be extracted locally using the upstream extraction tool:

- tools/sc_extract_proto.py

The underlying telemetry schema content originates from Star Citizen and remains the intellectual property of Cloud Imperium Games.

## Licence

Independently developed SCSAM source code is licensed under the MIT License.

Third-party files remain subject to their respective licences and copyright notices.

- [MIT License](LICENSE)
- [Upstream MPL-2.0 Licence](LICENSES/MPL-2.0.txt)
- [Third-Party Notices](THIRD_PARTY_NOTICES.md)

Audio assets are subject to separate licensing conditions.

## Telemetry and Distribution Status

Clarification from Cloud Imperium Games regarding telemetry usage and redistribution of extracted schema files is pending.

Permission from the upstream developer does not constitute authorization from Cloud Imperium Games.

Pending clarification, SCSAM intends to withhold public distribution of extracted telemetry schemas and executable packages containing them.

## Disclaimer

SCSAM is an independent, unofficial, non-commercial community project.

SCSAM is not affiliated with, sponsored by or endorsed by Cloud Imperium Games or Roberts Space Industries.

Star Citizen and associated intellectual property belong to their respective rights holders.

Official website:
https://robertsspaceindustries.com/

Official Fankit and Fandom FAQ:
https://support.robertsspaceindustries.com/hc/en-us/articles/360006895793-Star-Citizen-Fankit-and-Fandom-FAQ

---

**No mission too far. No task too small.**

— Jaeger, SCSAM Project
