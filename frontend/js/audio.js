const STORAGE_KEY = "stick-battle-audio-settings";
const DEFAULT_SETTINGS = { enabled: true, volume: 0.45 };

const SOUND_PATTERNS = {
    attack: [{ frequency: 360, endFrequency: 120, duration: 0.16, type: "sawtooth" }],
    skill: [
        { frequency: 260, endFrequency: 760, duration: 0.22, type: "triangle" },
        { frequency: 520, endFrequency: 980, duration: 0.18, delay: 0.08, type: "sine" },
    ],
    defend: [{ frequency: 300, endFrequency: 620, duration: 0.2, type: "sine" }],
    heal: [
        { frequency: 440, duration: 0.13, type: "sine" },
        { frequency: 660, duration: 0.17, delay: 0.1, type: "sine" },
    ],
    hit: [{ frequency: 170, endFrequency: 75, duration: 0.12, type: "square" }],
    win: [
        { frequency: 523, duration: 0.16, type: "triangle" },
        { frequency: 659, duration: 0.16, delay: 0.12, type: "triangle" },
        { frequency: 784, duration: 0.24, delay: 0.24, type: "triangle" },
    ],
    lose: [
        { frequency: 392, endFrequency: 330, duration: 0.18, type: "triangle" },
        { frequency: 330, endFrequency: 220, duration: 0.28, delay: 0.15, type: "triangle" },
    ],
    upgrade: [
        { frequency: 660, duration: 0.12, type: "sine" },
        { frequency: 880, duration: 0.2, delay: 0.1, type: "sine" },
    ],
};

let settings = loadSettings();
let audioContext = null;
let masterGain = null;
let soundQueue = Promise.resolve();

function loadSettings() {
    try {
        const saved = window.localStorage.getItem(STORAGE_KEY);
        if (!saved) return { ...DEFAULT_SETTINGS };

        const parsed = JSON.parse(saved);
        return {
            enabled:
                typeof parsed.enabled === "boolean"
                    ? parsed.enabled
                    : DEFAULT_SETTINGS.enabled,
            volume:
                Number.isFinite(parsed.volume)
                    ? Math.max(0, Math.min(1, parsed.volume))
                    : DEFAULT_SETTINGS.volume,
        };
    } catch (error) {
        console.warn("Không thể đọc cài đặt âm thanh đã lưu:", error);
        return { ...DEFAULT_SETTINGS };
    }
}

function saveSettings() {
    try {
        window.localStorage.setItem(STORAGE_KEY, JSON.stringify(settings));
    } catch (error) {
        console.warn("Không thể lưu cài đặt âm thanh:", error);
    }
}

function getAudioContext() {
    if (audioContext) return audioContext;

    const AudioContextConstructor =
        window.AudioContext || window.webkitAudioContext;
    if (!AudioContextConstructor) return null;

    audioContext = new AudioContextConstructor();
    masterGain = audioContext.createGain();
    masterGain.gain.value = settings.enabled ? settings.volume : 0;
    masterGain.connect(audioContext.destination);
    return audioContext;
}

function updateMasterVolume() {
    if (!masterGain || !audioContext) return;
    masterGain.gain.setTargetAtTime(
        settings.enabled ? settings.volume : 0,
        audioContext.currentTime,
        0.015
    );
}

function syncControls() {
    const toggle = document.getElementById("audio-toggle");
    const slider = document.getElementById("audio-volume");
    const value = document.getElementById("audio-volume-value");

    if (toggle) {
        const audible = settings.enabled && settings.volume > 0;
        toggle.textContent = audible ? "🔊" : "🔇";
        toggle.setAttribute(
            "aria-label",
            settings.enabled ? "Tắt âm thanh" : "Bật âm thanh"
        );
        toggle.setAttribute("aria-pressed", String(settings.enabled));
        toggle.title = settings.enabled ? "Tắt âm thanh" : "Bật âm thanh";
    }
    if (slider) slider.value = String(Math.round(settings.volume * 100));
    if (value) value.textContent = `${Math.round(settings.volume * 100)}%`;
}

export function initializeAudioControls() {
    const toggle = document.getElementById("audio-toggle");
    const slider = document.getElementById("audio-volume");

    if (toggle && !toggle.dataset.audioBound) {
        toggle.dataset.audioBound = "true";
        toggle.addEventListener("click", () => {
            settings.enabled = !settings.enabled;
            saveSettings();
            syncControls();
            updateMasterVolume();
            primeAudio();
        });
    }

    if (slider && !slider.dataset.audioBound) {
        slider.dataset.audioBound = "true";
        slider.addEventListener("input", () => {
            settings.volume = Math.max(
                0,
                Math.min(1, Number(slider.value) / 100)
            );
            saveSettings();
            syncControls();
            updateMasterVolume();
        });
    }

    syncControls();
}

export function primeAudio() {
    try {
        const context = getAudioContext();
        if (context?.state === "suspended") {
            context.resume().catch(() => {
                // Browsers may defer audio until a user gesture is accepted.
            });
        }
    } catch (error) {
        console.warn("Không thể khởi tạo Web Audio:", error);
    }
}

function scheduleTone(context, note, startTime) {
    const oscillator = context.createOscillator();
    const envelope = context.createGain();
    const start = startTime + (note.delay || 0);
    const end = start + note.duration;
    const peak = note.level || 0.22;

    oscillator.type = note.type;
    oscillator.frequency.setValueAtTime(note.frequency, start);
    if (note.endFrequency) {
        oscillator.frequency.exponentialRampToValueAtTime(
            note.endFrequency,
            end
        );
    }

    envelope.gain.setValueAtTime(0.0001, start);
    envelope.gain.exponentialRampToValueAtTime(peak, start + 0.015);
    envelope.gain.exponentialRampToValueAtTime(0.0001, end);
    oscillator.connect(envelope);
    envelope.connect(masterGain);
    oscillator.start(start);
    oscillator.stop(end + 0.01);
}

export function playSound(type) {
    const pattern = SOUND_PATTERNS[type];
    if (!pattern || !settings.enabled || settings.volume <= 0) return;

    soundQueue = soundQueue
        .then(async () => {
            if (!settings.enabled || settings.volume <= 0) return;

            const context = getAudioContext();
            if (!context) return;
            if (context.state === "suspended") await context.resume();
            if (!settings.enabled || settings.volume <= 0) return;

            const startTime = context.currentTime + 0.015;
            for (const note of pattern) {
                scheduleTone(context, note, startTime);
            }
            const patternDuration = Math.max(
                ...pattern.map((note) => (note.delay || 0) + note.duration)
            );
            await new Promise((resolve) =>
                window.setTimeout(resolve, patternDuration * 1000 + 25)
            );
        })
        .catch((error) => {
            if (error?.name !== "NotAllowedError") {
                console.warn("Không thể phát hiệu ứng âm thanh:", error);
            }
        });
}
