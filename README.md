# AfterHours.

**Study together, after hours.**

![Version](https://img.shields.io/badge/version-0.1.0--beta-blueviolet)
![Platform](https://img.shields.io/badge/platform-Windows-blue)
![Python](https://img.shields.io/badge/Python-3.10-yellow)
![Status](https://img.shields.io/badge/status-live-brightgreen)
![WebRTC](https://img.shields.io/badge/WebRTC-P2P-orange)

AfterHours is a lightweight, self-hosted video conferencing platform designed for students, friends, and small communities who want to connect, collaborate, and study together.

Unlike conventional conferencing platforms, AfterHours allows users to host their own meeting servers directly on their computers, without requiring a dedicated cloud server.

**Your meetings. Your server. Your control.**

## Live Website

https://afterhours-mpg.netlify.app/

## Features

- **Self-hosted meetings** — Host meetings directly from your computer.
- **Peer-to-peer communication** — Real-time audio and video powered by WebRTC.
- **Automatic tunnelling** — Public connectivity through Cloudflare Tunnel without manual port forwarding.
- **Simple meeting codes** — Join meetings using automatically generated six-digit codes.
- **Waiting rooms** — Approve participants before they enter a meeting.
- **Host moderation** — Admit, reject, and remove participants.
- **Meeting locking** — Control whether participants can join automatically.
- **Custom server names** — Personalize your meeting server.
- **Persistent settings** — Server names are saved across sessions.
- **Minimal interface** — A clean, distraction-free dark interface.
- **Browser-based client** — Participants do not need to install additional software.
- **Standalone Windows server** — No separate Python installation required when using the packaged executable.

## Getting Started

### Hosting a Meeting

1. Obtain the `AfterHours Server.exe` executable.
2. Launch the executable.
3. Enter a name for your meeting server.
4. Wait for the server to establish a connection.
5. Copy the generated six-digit meeting code.
6. Share the code and the AfterHours website with your friends.
7. Manage participants directly from the server console.

Keep the server running throughout the meeting.

### Joining a Meeting

1. Visit https://afterhours-mpg.netlify.app/
2. Enter your username.
3. Enter the six-digit meeting code.
4. Click **Join meeting**.
5. Wait for the host to admit you if the meeting is locked.
6. Enable your microphone or camera when needed.

## Server Commands

| Command | Description |
|---|---|
| `help` | Display available commands |
| `info` | Display server information |
| `name` | Display the current server name |
| `rename <name>` | Change the server name |
| `list` | List connected participants |
| `pending` | List pending join requests |
| `admit <id>` | Admit a participant |
| `admit all` | Admit all waiting participants |
| `reject <id>` | Reject a join request |
| `kick <id>` | Remove a participant |
| `lock` | Enable manual admission |
| `unlock` | Allow automatic admission |

Press `Ctrl + C` in the main server console to shut down the server.

## Architecture

AfterHours separates its web client, meeting discovery service, signaling server, and media communication.

- **Netlify** hosts the static web client.
- **Supabase** maintains a temporary registry of active meetings.
- **Cloudflare Tunnel** exposes the self-hosted signaling server.
- **Flask-SocketIO** handles signaling, participant management, and moderation.
- **WebRTC** establishes peer-to-peer audio and video connections.

Meeting registrations are periodically refreshed and automatically expire when the host stops refreshing them.

Audio and video are transmitted through WebRTC rather than through the Flask signaling server.

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Backend | Python, Flask |
| Real-time signaling | Socket.IO |
| Audio and video | WebRTC |
| NAT traversal | STUN |
| Meeting registry | Supabase |
| Tunnelling | Cloudflare Tunnel |
| Web hosting | Netlify |
| Server console | Prompt Toolkit |
| Packaging | PyInstaller |
| Icons | Lucide |

## Project Structure

```
AfterHours/
├── client/
│   ├── static/
│   │   ├── fonts/
│   │   ├── index.js
│   │   ├── registry.js
│   │   ├── socket.js
│   │   ├── media.js
│   │   ├── webrtc.js
│   │   ├── socket.io.min.js
│   │   ├── lucide.min.js
│   │   └── style.css
│   ├── index.html
│   ├── meet.html
│   ├── _redirects
│   └── netlify.toml
├── server/
│   ├── server.py
│   ├── config.py
│   ├── registry.py
│   ├── moderation.py
│   ├── tunnel.py
│   ├── cloudflared.exe
│   ├── requirements.txt
│   └── build.ps1
├── .gitignore
└── README.md
```

## Running from Source

### Requirements

- Windows
- Python 3.10
- Cloudflare Tunnel executable
- Configured Supabase project
- Active internet connection

### Installation

Navigate to the server directory:

```powershell
cd server
```

Create a virtual environment:

```powershell
py -3.10 -m venv .venv
```

Install dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Configure the Supabase project URL and publishable key in `config.py`.

The Supabase project must contain the required meeting registry table and registration, discovery, refresh, and removal RPC functions.

Place `cloudflared.exe` inside the server directory and ensure that your frontend origin is included in the server's CORS configuration.

Start the server:

```powershell
.\.venv\Scripts\python.exe server.py
```

## Building the Executable

AfterHours uses PyInstaller to package the Python runtime, server dependencies, and Cloudflare executable into a standalone Windows application.

Run the build script:

```powershell
powershell -ExecutionPolicy Bypass -File .\build.ps1
```

The generated executable will be available at:

```
server/dist/AfterHours Server.exe
```

An optional `icon.ico` file can be placed inside the server directory to customize the executable icon.

## Privacy and Security

AfterHours is designed around self-hosted meetings and host-controlled access.

- Meeting servers run on the host's computer.
- WebRTC encrypts audio and video during transmission.
- Meeting registrations are temporary.
- Hosts control participant admission.
- Microphones and cameras are initially disabled.

AfterHours is currently in beta and has not undergone an independent security audit. Meeting codes should only be shared with trusted participants.

## Current Limitations

- The packaged server currently targets Windows.
- The host must remain online throughout the meeting.
- Some restrictive networks may prevent peer-to-peer connections.
- TURN relay support is not currently implemented.
- Large meetings may require significant participant bandwidth.
- Cloudflare Quick Tunnels are intended for development and testing.
- Meeting codes and moderation do not constitute a complete authentication system.

## Roadmap

- [x] Self-hosted signaling server
- [x] Peer-to-peer video and audio
- [x] Automatic Cloudflare tunnelling
- [x] Meeting discovery
- [x] Waiting rooms
- [x] Host moderation
- [x] Custom server names
- [x] Static website deployment
- [x] Windows executable packaging
- [ ] Screen sharing
- [ ] In-meeting text chat
- [ ] Device selection
- [ ] TURN server support
- [ ] Connection quality indicators
- [ ] Collaborative study tools
- [ ] Cross-platform server support
- [ ] Graphical host dashboard
- [ ] Improved authentication and security

## Project Status

**v0.1.0 Beta — Live**

AfterHours is under development. Bugs, compatibility issues, and unexpected behavior may occur.

Feedback and suggestions are welcome.

## Developer

Developed by **MrPsyghost**.

---

**AfterHours.**

*Because learning doesn't end when the day does.*