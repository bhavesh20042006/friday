# Starfield 3D Runner: Architecture, Visual Theme, Edge-Case Checklist & Verification Plan

**Game Identifier:** `starfield_3d_runner`  
**Engine:** Three.js (WebGL 2.0 with automatic 2D Canvas Fallback)  
**Genre:** Futuristic 3D Space Dodger / Endless Runner  
**Author:** FRIDAY Squad Architect (id=pipe_d2f639) under Bhavesh Khullar's UNLIMITED LIMITLESS protocol.

---

## 1. Modular File Architecture

To ensure high maintainability, testability, and zero-bundler simplicity (or single-file embedding capability with ES modules), the project is structured into clean modular layers:

```
starfield_3d_runner/
├── index.html                  # Main entry point with Tailwind CDN, canvas container, and HUD overlays
├── css/
│   └── style.css               # Futuristic cyberpunk styling, scanlines, neon glow utilities, HUD animations
└── js/
    ├── main.js                 # Application bootstrap, initialization dispatcher, game loop lifecycle
    ├── core/
    │   ├── engine.js           # Three.js Scene, Camera, WebGLRenderer setup + Fallback 2D detector
    │   ├── renderer2d.js       # Complete 2D Canvas fallback renderer mirroring 3D gameplay if WebGL fails/offline
    │   └── state.js            # Game state machine (IDLE, PLAYING, PAUSED, GAME_OVER, HIGHSCORE)
    ├── entities/
    │   ├── player.js           # Glowing cyan craft (Mesh, neon glow material, banking tilt, bounding box)
    │   ├── obstacles.js        # Asteroid generator (rocky geometry, rotation physics, collision detection)
    │   ├── collectibles.js     # Neon rings (torus geometry, pulsing neon emission, score/multiplier logic)
    │   └── starfield.js        # Parallax starfield particle system with warp-speed acceleration
    ├── systems/
    │   ├── input.js            # Keyboard (Arrow Left/Right, A/D, Space/Esc) & Touch/Swipe controls
    │   ├── collision.js        # AABB / Sphere distance collision detection and spatial partitioning
    │   ├── audio.js            # Web Audio API procedural sound synthesizer (laser, explosion, ring collect)
    │   └── hud.js              # DOM-based reactive HUD (Live Score, Speedometer, Lives/Shield hearts, High Score)
    └── utils/
        └── helpers.js          # Math utils, clamping, lerp functions, local storage high-score persistence
```

---

## 2. Visual Theme & Styling Guide

### Color Palette (`Cyber-Neon Void`)
- **Deep Space Background:** `#03030c` (Near black with deep indigo tint)
- **Player Craft:** `#00f3ff` (Cyan glowing emissive with bloom/glow shader effect)
- **Neon Rings (Collectibles):** `#ff007f` (Hot neon magenta with pulsating intensity)
- **Asteroids (Hazards):** `#4a5568` to `#2d3748` (Gunmetal grey with orange/yellow magma cracks)
- **UI / HUD Text:** `#00f3ff` and `#39ff14` (Neon green for speeds, cyan for scores)

### Visual Effects & Atmosphere
1. **Engine Trail:** Particle emitter trailing behind the player craft emitting cyan sparks.
2. **Warp Speed Effect:** Starfield particles elongate into streaks when player speed exceeds threshold.
3. **Screen Shake:** Triggered on asteroid collision or shield impact using camera position offset damping.
4. **Scanline Overlay:** Optional subtle CRT scanlines CSS overlay for retro-futuristic arcade immersion.

---

## 3. Robust Edge-Case Checklist

| Edge Case ID | Scenario Description | Mitigation & Handling Strategy |
| :--- | :--- | :--- |
| **EC-01** | **WebGL Context Loss / Not Supported** | Detect `window.WebGLRenderingContext`. If `null` or context creation fails, immediately instantiate `renderer2d.js` fallback without crashing. |
| **EC-02** | **Window Resize & Orientation Change** | Listen to `window.resize`. Update camera aspect ratio, projection matrix, and WebGL renderer size dynamically to prevent stretching. |
| **EC-03** | **Tab Backgrounding / Visibility API** | Listen to `document.hidden`. Pause game loop, audio context, and timer when user switches tabs to prevent delta-time explosion upon return. |
| **EC-04** | **Rapid Keystroke Buffering** | Implement smooth dampening (`lerp`) on player lateral steering velocity (`targetX`) rather than instantaneous position jumps. |
| **EC-05** | **Low Performance / Low FPS (< 30fps)** | Track rolling average FPS. If FPS drops below 30 for 3 consecutive seconds, auto-reduce starfield particle count by 50% and disable heavy post-processing blooms. |
| **EC-06** | **High-Score Storage Failure** | Wrap `localStorage` calls in `try/catch` blocks. Fallback to in-memory session high score if storage is blocked/disabled by browser privacy settings. |

---

## 4. Verification Plan & Implementation Playbook

### Automated Verification Tests
1. **Initialization Test:** Verify that `index.html` loads without unhandled JavaScript exceptions and successfully initializes either the WebGL renderer or 2D fallback renderer on first frame.
2. **State Transition Test:** Assert state transitions from `IDLE` -> `PLAYING` -> `GAME_OVER` -> `PLAYING` correctly reset score, lives, and obstacle pools.
3. **Collision Precision Test:** Programmatically test player bounding box against asteroid and ring bounding spheres to ensure zero false positives/negatives.

### Manual Playtesting Checklist
- [ ] Verify immediate first-frame render (< 100ms time-to-first-paint).
- [ ] Confirm smooth left/right movement using both `A`/`D` and `Left`/`Right` arrow keys.
- [ ] Test collision feedback (heart lost, screen shake, audio beep).
- [ ] Test neon ring collection (score increments, chime sound).
- [ ] Disconnect internet / block CDN scripts to verify fallback 2D renderer activates seamlessly.
