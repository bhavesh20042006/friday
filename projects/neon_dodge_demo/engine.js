/**
 * Core Game Engine
 */
class Engine {
    constructor(canvasId) {
        this.canvas = document.getElementById(canvasId);
        this.ctx = this.canvas.getContext('2d');
        this.width = 800;
        this.height = 600;
        this.canvas.width = this.width;
        this.canvas.height = this.height;

        this.lastTime = 0;
        this.keys = {};
        this.state = 'START'; // START, PLAYING, PAUSED, GAMEOVER

        window.addEventListener('keydown', e => this.keys[e.code] = true);
        window.addEventListener('keyup', e => this.keys[e.code] = false);
        
        // Handle Start/Restart
        window.addEventListener('keydown', e => {
            if (e.code === 'Space') this.handleAction();
            if (e.code === 'KeyP' || e.code === 'Escape') this.togglePause();
        });

        this.canvas.addEventListener('mousedown', () => this.handleAction());
    }

    handleAction() {
        if (this.state === 'START' || this.state === 'GAMEOVER') {
            this.onStart();
        }
    }

    togglePause() {
        if (this.state === 'PLAYING') this.state = 'PAUSED';
        else if (this.state === 'PAUSED') this.state = 'PLAYING';
    }

    startLoop() {
        const loop = (now) => {
            const dt = Math.min((now - this.lastTime) / 1000, 0.1); // Cap delta to prevent tunneling
            this.lastTime = now;

            this.update(dt);
            this.render();

            requestAnimationFrame(loop);
        };
        requestAnimationFrame(loop);
    }

    update(dt) {
        // To be overridden
    }

    render() {
        // To be overridden
    }
}
