# SCSAM — Star Citizen Sound Assist Module

**Fly by instinct. Listen to your ship.**

![Status](https://img.shields.io/badge/Status-Alpha-orange)
![Version](https://img.shields.io/badge/Version-0.5.1-blue)
![Platform](https://img.shields.io/badge/Platform-Windows-blue)
![License](https://img.shields.io/badge/License-MIT-green)

## About

SCSAM is a free, open-source cockpit audio assistance application for Star Citizen, inspired by aviation warning systems and the iconic "Bitching Betty".

SCSAM monitors ship conditions through the local gRPC telemetry interface and generates audible flight and combat warnings.

The application operates externally and is designed without game file modification, game memory reading or gameplay automation.

## Current Features

- Live telemetry monitoring
- Automatic ship detection
- Two-stage proximity warnings
- Hostile radar lock alerts
- Incoming missile alerts
- Custom voice announcements
- Warning prioritisation
- Automatic telemetry reconnection

## Project Status

**Version 0.5.1 — Early Alpha**

Initial testing has been conducted in Arena Commander.

Development is ongoing. False warnings, bugs and compatibility problems may occur.

## Requirements

- Windows
- Star Citizen
- Python 3.14
- pygame-ce
- grpcio
- protobuf
- Compatible telemetry schema
- Compatible audio assets

## Installation

Complete installation instructions are currently being prepared.

### Enable Telemetry

Open PowerShell and enter:

    setx GRPC_CLIENT_SERVER_ENABLED true

Restart the RSI Launcher and Star Citizen.

Local telemetry endpoint:

    127.0.0.1:2942

### Running SCSAM

With the necessary dependencies and assets installed:

    python main.py

### Telemetry Debugging

    python telemetry_decoder.py

## Development Roadmap

### Flight Assistance

- [ ] Ground Proximity Warning System (GPWS)
- [ ] Altitude callouts
- [ ] Sink rate warnings
- [ ] Predictive terrain warnings
- [ ] Landing assistance
- [ ] Master obstacle warning

### Combat Assistance

- [ ] Outgoing missile lock confirmation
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
- [ ] Configurable warning priorities
- [ ] Individual warning toggles
- [ ] Configurable master acknowledgement keybind
- [ ] Graphical user interface
- [ ] Standalone Windows executable

## Contributing

Community contributions are welcome.

You can contribute through:

- Telemetry research
- Software development
- Bug reporting
- Ship compatibility testing
- Documentation
- Original audio production
- Feature suggestions
- Performance improvements

## Development Philosophy

Developed by players, for players.

AI-assisted programming is openly acknowledged as part of the development process.

SCSAM is intended to remain free and community-driven.

No subscriptions. No paywalls. No paid features.

## Acknowledgements

Special thanks to Sokren, developer of SC Telemetry Deck, for his telemetry research and permission to reuse his project's schema files, subject to applicable licensing conditions.

Upstream project:
https://github.com/Sokren/sc-telemetry-deck

Upstream licence: Mozilla Public License 2.0 (MPL-2.0).

Permission discussion:
https://github.com/Sokren/sc-telemetry-deck/issues/3

## Licence

Independently developed SCSAM source code is licensed under the MIT License.

Third-party components remain subject to their respective licences and copyright notices.

Audio assets and voice recordings may be subject to separate licensing conditions.

The underlying Star Citizen telemetry schema originates from Cloud Imperium Games.

See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for further information.

## Telemetry and Distribution Status

Clarification from Cloud Imperium Games regarding permitted telemetry usage and redistribution of extracted schema files is being sought.

Public distribution of extracted telemetry schemas and executable packages containing them is intended to remain on hold pending clarification.

Permission from third-party developers does not constitute authorization from Cloud Imperium Games.

## Disclaimer

SCSAM is an unofficial community project and is not affiliated with, sponsored by or endorsed by Cloud Imperium Games or Roberts Space Industries.

Star Citizen and associated intellectual property belong to their respective rights holders.

Future game compatibility is not guaranteed.

Official website:
https://robertsspaceindustries.com/

Official Fankit and Fandom FAQ:
https://support.robertsspaceindustries.com/hc/en-us/articles/360006895793-Star-Citizen-Fankit-and-Fandom-FAQ

---

**No mission too far. No task too small.**

— Jaeger, SCSAM Project
