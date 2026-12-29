/**
 * Neon Dodge Game Logic
 */
class NeonDodge extends Engine {
    constructor() {
        super('gameCanvas');
        
        this.player = {
            x: this.width / 2,
            y: this.height - 60,
            w: 30,
            h: 30,
            speed: 450,
            color: '#00f2ff'
        };

        this.enemies = [];
        this.particles = [];
        this.score = 0;
        this.highScore = localStorage.getItem('neon_dodge_hi') || 0;
        this.lives = 3;
        this.spawnTimer = 0;
        this.difficulty = 1;
        this.gridOffset = 0;

        this.ui = {
            score: document.getElementById('score-val'),
            high: document.getElementById('high-val'),
            lives: document.getElementById('lives-val'),
            overlay: document.getElementById('overlay'),
            instr: document.getElementById('instruction'),
            title: document.querySelector('.neon-text')
        };

        this.updateUI();
        this.startLoop();
    }

    onStart() {
        this.state = 'PLAYING';
        this.score = 0;
        this.lives = 3;
        this.difficulty = 1;
        this.enemies = [];
        this.particles = [];
        this.player.x = this.width / 2;
        this.ui.overlay.classList.remove('visible');
        NeonAudio.playStart();
        this.updateUI();
    }

    gameOver() {
        this.state = 'GAMEOVER';
        if (this.score > this.highScore) {
            this.highScore = this.score;
            localStorage.setItem('neon_dodge_hi', this.highScore);
        }
        this.ui.title.innerText = "GAME OVER";
        this.ui.instr.innerText = "PRESS [SPACE] TO RESTART";
        this.ui.overlay.classList.add('visible');
        NeonAudio.playGameOver();
        this.updateUI();
    }

    updateUI() {
        this.ui.score.innerText = Math.floor(this.score).toString().padStart(4, '0');
        this.ui.high.innerText = Math.floor(this.highScore).toString().padStart(4, '0');
        this.ui.lives.innerText = this.lives;
    }

    spawnEnemy() {
        const size = 15 + Math.random() * 20;
        this.enemies.push({
            x: Math.random() * this.width,
            y: -50,
            radius: size,
            speed: 200 + (Math.random() * 150 * this.difficulty),
            color: '#ff00ff'
        });
    }

    createExplosion(x, y, color) {
        for (let i = 0; i < 15; i++) {
            this.particles.push({
                x, y,
                vx: (Math.random() - 0.5) * 10,
                vy: (Math.random() - 0.5) * 10,
                life: 1.0,
                color
            });
        }
    }

    update(dt) {
        // Grid animation always runs
        this.gridOffset = (this.gridOffset + dt * 100) % 50;

        if (this.state !== 'PLAYING') return;

        // Difficulty scaling
        this.difficulty += dt * 0.05;
        this.score += dt * 10;
        this.updateUI();

        // Input
        if (this.keys['ArrowLeft'] || this.keys['KeyA']) this.player.x -= this.player.speed * dt;
        if (this.keys['ArrowRight'] || this.keys['KeyD']) this.player.x += this.player.speed * dt;

        // Bounds
        this.player.x = Math.max(this.player.w, Math.min(this.width - this.player.w, this.player.x));

        // Spawning
        this.spawnTimer -= dt;
        if (this.spawnTimer <= 0) {
            this.spawnEnemy();
            this.spawnTimer = Math.max(0.2, 0.8 - (this.difficulty * 0.05));
        }

        // Update Enemies
        for (let i = this.enemies.length - 1; i >= 0; i--) {
            const e = this.enemies[i];
            e.y += e.speed * dt;

            // Collision
            const dx = e.x - this.player.x;
            const dy = e.y - this.player.y;
            const dist = Math.sqrt(dx * dx + dy * dy);

            if (dist < e.radius + 15) {
                this.lives--;
                this.createExplosion(e.x, e.y, '#ff00ff');
                this.enemies.splice(i, 1);
                NeonAudio.playHit();
                this.updateUI();
                if (this.lives <= 0) this.gameOver();
                continue;
            }

            if (e.y > this.height + 50) {
                this.enemies.splice(i, 1);
            }
        }

        // Update Particles
        for (let i = this.particles.length - 1; i >= 0; i--) {
            const p = this.particles[i];
            p.x += p.vx;
            p.y += p.vy;
            p.life -= dt * 2;
            if (p.life <= 0) this.particles.splice(i, 1);
        }
    }

    drawGrid() {
        const ctx = this.ctx;
        ctx.strokeStyle = 'rgba(0, 242, 255, 0.15)';
        ctx.lineWidth = 1;

        // Horizontal lines (perspective)
        for (let y = this.gridOffset; y < this.height; y += 50) {
            ctx.beginPath();
            ctx.moveTo(0, y);
            ctx.lineTo(this.width, y);
            ctx.stroke();
        }

        // Vertical lines (converging)
        const centerX = this.width / 2;
        for (let x = -400; x <= 1200; x += 80) {
            ctx.beginPath();
            ctx.moveTo(centerX, -200);
            ctx.lineTo(x, this.height);
            ctx.stroke();
        }
    }

    render() {
        const ctx = this.ctx;

        // Background
        ctx.fillStyle = '#05050a';
        ctx.fillRect(0, 0, this.width, this.height);

        this.drawGrid();

        // Draw Particles
        this.particles.forEach(p => {
            ctx.globalAlpha = p.life;
            ctx.fillStyle = p.color;
            ctx.fillRect(p.x, p.y, 3, 3);
        });
        ctx.globalAlpha = 1;

        // Draw Player
        ctx.shadowBlur = 15;
        ctx.shadowColor = this.player.color;
        ctx.fillStyle = this.player.color;
        ctx.beginPath();
        ctx.moveTo(this.player.x, this.player.y - 20);
        ctx.lineTo(this.player.x - 20, this.player.y + 15);
        ctx.lineTo(this.player.x + 20, this.player.y + 15);
        ctx.closePath();
        ctx.fill();

        // Draw Enemies
        this.enemies.forEach(e => {
            ctx.shadowColor = e.color;
            ctx.shadowBlur = 10;
            ctx.fillStyle = e.color;
            ctx.beginPath();
            ctx.arc(e.x, e.y, e.radius, 0, Math.PI * 2);
            ctx.fill();
            
            // Inner core
            ctx.shadowBlur = 0;
            ctx.fillStyle = '#fff';
            ctx.beginPath();
            ctx.arc(e.x, e.y, e.radius * 0.4, 0, Math.PI * 2);
            ctx.fill();
        });

        ctx.shadowBlur = 0;

        if (this.state === 'PAUSED') {
            ctx.fillStyle = 'rgba(0,0,0,0.5)';
            ctx.fillRect(0, 0, this.width, this.height);
            ctx.fillStyle = '#fff';
            ctx.font = '40px Arial';
            ctx.textAlign = 'center';
            ctx.fillText('PAUSED', this.width / 2, this.height / 2);
        }
    }
}

// Initialize
window.onload = () => {
    new NeonDodge();
};
