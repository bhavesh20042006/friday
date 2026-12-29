# Neon Dodge Demo

A high-performance HTML5 Canvas arcade game featuring a neon cyber aesthetic.

## Features
- **Smooth 60FPS Gameplay**: Uses `requestAnimationFrame` with delta-time physics.
- **Neon Visuals**: Real-time glow effects and a perspective-based animated grid.
- **Procedural Audio**: Sound effects generated on-the-fly using the Web Audio API (no external assets).
- **Responsive Controls**: Supports Keyboard (Arrows/WASD) and Mouse/Touch for starting.
- **State Management**: Includes Start, Playing, Paused, and Game Over states.
- **Persistence**: High scores are saved to `localStorage`.

## How to Play
1. Open `index.html` in any modern web browser.
2. Press **Space** or **Click** to start.
3. Use **Left/Right Arrows** or **A/D** to dodge the falling magenta plasma orbs.
4. Press **P** or **Esc** to pause.
5. Survive as long as possible to increase your score and difficulty!

## Technical Notes
- **Stack**: Pure HTML5, CSS3, and Vanilla JavaScript.
- **Architecture**: Separated into `Engine` (core loop/input) and `Game` (logic/entities).
- **Audio**: Uses `OscillatorNode` and `GainNode` to avoid asset loading latency and CORS issues.
