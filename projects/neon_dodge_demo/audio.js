/**
 * Procedural Web Audio API Sound System
 */
const NeonAudio = (() => {
    let audioCtx = null;

    const init = () => {
        if (!audioCtx) {
            audioCtx = new (window.AudioContext || window.webkitAudioContext)();
        }
    };

    const playTone = (freq, type, duration, volume) => {
        if (!audioCtx) return;
        const osc = audioCtx.createOscillator();
        const gain = audioCtx.createGain();

        osc.type = type;
        osc.frequency.setValueAtTime(freq, audioCtx.currentTime);
        
        gain.gain.setValueAtTime(volume, audioCtx.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.0001, audioCtx.currentTime + duration);

        osc.connect(gain);
        gain.connect(audioCtx.destination);

        osc.start();
        osc.stop(audioCtx.currentTime + duration);
    };

    return {
        init,
        playStart: () => {
            init();
            playTone(220, 'square', 0.5, 0.1);
            setTimeout(() => playTone(440, 'square', 0.5, 0.1), 100);
        },
        playHit: () => {
            init();
            playTone(150, 'sawtooth', 0.3, 0.2);
            playTone(60, 'sine', 0.4, 0.3);
        },
        playCollect: () => {
            init();
            playTone(880, 'sine', 0.2, 0.1);
        },
        playGameOver: () => {
            init();
            playTone(110, 'sawtooth', 1.0, 0.2);
            playTone(80, 'sawtooth', 1.2, 0.2);
        }
    };
})();
