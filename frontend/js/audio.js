// SB-67 [FE-2], [FE-3]: Phát âm thanh Audio FX bằng Web Audio API, có tắt/bật tiếng và chỉnh âm lượng
//
// Cách dùng:
//   playSound("attack");   // phát một mẫu âm
//   setVolume(50);         // đặt âm lượng 0-100 (%), mặc định 70
//   toggleMute();          // tắt/bật tiếng, trả về true nếu đang tắt tiếng
//   getVolume(), isMuted(), setMuted(true)   // đọc hoặc đặt trạng thái
// - Phát preset từ audio_presets.js; hit_burn có lớp âm mặc định riêng.
// - Âm chiến đấu cùng loại có khoảng nghỉ ngắn, các âm khác có thể chồng lên nhau.
// - Âm lượng và trạng thái tắt tiếng được lưu trong localStorage, tải lại trang vẫn giữ nguyên.
// - Trình duyệt chỉ cho phát âm thanh sau khi người dùng đã bấm, chạm hoặc gõ phím trên trang.
//   Trước đó playSound() âm thầm bỏ qua, không tạo cảnh báo hay lỗi nào trên Console.

import { SOUND_PRESETS } from "./audio_presets.js";

const DEFAULT_ATTACK_SECONDS = 0.008;
const RELEASE_SECONDS = 0.005;
const ENVELOPE_FLOOR = 0.0001;
const NOISE_SECONDS = 0.75;
const COMBAT_COOLDOWN_SECONDS = 0.05;
const COMBAT_PITCH_JITTER = 0.04;
const LAYER_HEADROOM = 0.75;

const FILTER_TYPES = new Set(["lowpass", "bandpass", "highpass"]);
const COMBAT_TONE_FILTERS = {
    attack: { type: "lowpass", from: 1900, to: 750, q: 0.7 },
    skill: { type: "lowpass", from: 2600, q: 0.7 },
    defend: { type: "lowpass", from: 1600, q: 0.7 },
    hit: { type: "lowpass", from: 1050, to: 380, q: 0.7 },
    hit_burn: { type: "lowpass", from: 1350, to: 500, q: 0.7 },
};
const COMBAT_NOISE_LAYERS = {
    attack: {
        noise: "pink", duration: 0.15, volume: 0.24,
        filter: { type: "bandpass", from: 1500, to: 420, q: 0.8 },
    },
    skill: {
        noise: "pink", duration: 0.23, attack: 0.01, volume: 0.15,
        filter: { type: "bandpass", from: 700, to: 1850, q: 0.7 },
    },
    hit: {
        noise: "pink", duration: 0.08, volume: 0.26,
        filter: { type: "lowpass", from: 1350, to: 550, q: 0.7 },
    },
    hit_burn: {
        noise: "white", duration: 0.20, attack: 0.009, volume: 0.17,
        filter: { type: "bandpass", from: 1650, to: 650, q: 0.75 },
    },
};
const BURN_FALLBACK = [
    { wave: "triangle", from: 165, to: 55, duration: 0.13, volume: 0.3, freqCurve: "exp" },
];

// Các âm chiến đấu gốc. Biến thể của chúng nhận diện qua tiền tố "skill_" hoặc "hit_" (xem isCombatSound).
const BASE_COMBAT_SOUNDS = new Set(["attack", "defend", "skill", "hit"]);

const noiseBuffersByContext = new WeakMap();
const lastCombatSound = new Map();

// Các thao tác của người dùng mà trình duyệt chấp nhận để cho phép phát âm thanh
const UNLOCK_EVENTS = ["pointerdown", "pointerup", "touchend", "keydown", "click"];

// Khóa lưu trong localStorage (đặt tên giống stick_battle_highest_stage_cleared)
const VOLUME_STORAGE_KEY = "stick_battle_audio_volume";
const MUTED_STORAGE_KEY = "stick_battle_audio_muted";

// Âm lượng mặc định (%) khi chưa lưu gì
const DEFAULT_VOLUME = 70;

// Thời gian trượt từ âm lượng cũ sang âm lượng mới (giây), để kéo thanh trượt không bị tiếng "tạch"
const GAIN_RAMP_SECONDS = 0.02;

let audioContext = null;
let audioResumePromise = null;
// Mọi tiếng đều đi qua nút này, nên chỉ cần chỉnh nút này để đổi âm lượng chung
let masterGain = null;
// Độ to đã đưa vào masterGain lần gần nhất (xem applyGain)
let appliedGain = 0;
// Dự phòng cho trình duyệt cũ chưa có navigator.userActivation
let sawUserGesture = false;

// Âm lượng người dùng chọn (số nguyên 0-100) và trạng thái tắt tiếng
let volume = DEFAULT_VOLUME;
let muted = false;

// Đọc localStorage. Trình duyệt chặn lưu trữ (chế độ riêng tư...) thì coi như chưa lưu gì.
function readStorage(key) {
    try {
        return globalThis.localStorage.getItem(key);
    } catch (error) {
        return null;
    }
}

// Ghi localStorage. Không ghi được thì bỏ qua, lần mở trang sau sẽ dùng giá trị mặc định.
function writeStorage(key, value) {
    try {
        globalThis.localStorage.setItem(key, value);
    } catch (error) {
        // Bỏ qua, không để lỗi này hiện lên Console
    }
}

// Đổi một giá trị bất kỳ (số hoặc chuỗi như "50") thành số nguyên từ 0 đến 100.
// Không phải số thì trả về null.
function toVolumePercent(value) {
    const number = Number.parseFloat(value);
    if (!Number.isFinite(number)) return null;
    return Math.round(Math.min(100, Math.max(0, number)));
}

// Đọc âm lượng và trạng thái tắt tiếng đã lưu từ lần chơi trước
function loadSettings() {
    const savedVolume = toVolumePercent(readStorage(VOLUME_STORAGE_KEY));
    if (savedVolume !== null) volume = savedVolume;
    muted = readStorage(MUTED_STORAGE_KEY) === "true";
}

function saveSettings() {
    writeStorage(VOLUME_STORAGE_KEY, String(volume));
    writeStorage(MUTED_STORAGE_KEY, String(muted));
}

// Độ to thực tế đưa vào masterGain: 0 khi tắt tiếng, còn lại là âm lượng chia 100
function currentGain() {
    return muted ? 0 : volume / 100;
}

// Đưa âm lượng hiện tại vào masterGain (nếu đã có), trượt từ từ trong 20 ms cho mượt.
// Luôn đặt rõ độ to bắt đầu rồi mới trượt tới đích. Nếu chỉ dùng setTargetAtTime thì khi chưa có
// tiếng nào đang phát, Chrome chưa cập nhật nút này, nên tiếng đầu tiên sau khi hạ âm lượng
// bị to hơn mức đã chọn.
function applyGain() {
    if (!masterGain) return;
    const target = currentGain();
    try {
        const now = audioContext.currentTime;
        const param = masterGain.gain;
        param.cancelScheduledValues(now);
        param.setValueAtTime(appliedGain, now);
        param.linearRampToValueAtTime(target, now + GAIN_RAMP_SECONDS);
        appliedGain = target;
    } catch (error) {
        // Bỏ qua: playSound() vẫn không phát tiếng nào khi đang tắt tiếng
    }
}

// Âm lượng hiện tại (%), số nguyên từ 0 đến 100
export function getVolume() {
    return volume;
}

// Đang tắt tiếng không?
export function isMuted() {
    return muted;
}

// Đặt âm lượng (%), nhận số hoặc chuỗi như "50". Quá giới hạn thì được kéo về 0 hoặc 100.
// Không phải số thì bỏ qua. Trả về âm lượng sau khi đặt.
export function setVolume(percent) {
    const next = toVolumePercent(percent);
    if (next === null) return volume;
    volume = next;
    applyGain();
    saveSettings();
    return volume;
}

// Tắt (true) hoặc bật (false) tiếng. Không đổi âm lượng đã chọn. Trả về trạng thái sau khi đặt.
export function setMuted(value) {
    muted = Boolean(value);
    applyGain();
    saveSettings();
    return muted;
}

// Đảo trạng thái tắt/bật tiếng. Trả về true nếu bây giờ đang tắt tiếng.
export function toggleMute() {
    return setMuted(!muted);
}

// Người dùng đã tương tác với trang chưa?
function userHasInteracted() {
    const activation = globalThis.navigator?.userActivation;
    if (activation) return activation.hasBeenActive;
    return sawUserGesture;
}

// Dành khoảng trống cho các tiếng chồng nhau và nén nhanh phần đỉnh trước khi đưa ra loa.
// Nếu trình duyệt không hỗ trợ thì nối thẳng ra loa.
function connectToOutput(node) {
    let limiter;
    try {
        limiter = audioContext.createDynamicsCompressor();
        limiter.threshold.value = -7;
        limiter.knee.value = 4;
        limiter.ratio.value = 20;
        limiter.attack.value = 0.002;
        limiter.release.value = 0.09;
        limiter.connect(audioContext.destination);
        node.connect(limiter);
    } catch (error) {
        limiter?.disconnect();
        node.connect(audioContext.destination);
    }
}

// Tạo AudioContext ở lần cần dùng đầu tiên. Nếu người dùng chưa tương tác thì không tạo,
// vì trình duyệt sẽ chặn và in cảnh báo ra Console.
function ensureAudioContext() {
    if (audioContext) return true;
    if (!userHasInteracted()) return false;

    const AudioContextClass = window.AudioContext || window.webkitAudioContext;
    if (!AudioContextClass) return false;

    try {
        audioContext = new AudioContextClass();
        masterGain = audioContext.createGain();
        appliedGain = currentGain();
        masterGain.gain.value = appliedGain;
        connectToOutput(masterGain);
        lastCombatSound.clear();
        return true;
    } catch (error) {
        audioContext = null;
        masterGain = null;
        return false;
    }
}

// Yêu cầu trình duyệt cho phát tiếp. Nếu bị từ chối thì bỏ qua, lần bấm sau sẽ thử lại.
function resumeAudio() {
    if (audioResumePromise) return audioResumePromise;

    let result;
    try {
        result = audioContext.resume();
    } catch (error) {
        result = Promise.reject(error);
    }

    audioResumePromise = Promise.resolve(result).then(
        () => {
            audioResumePromise = null;
        },
        (error) => {
            audioResumePromise = null;
            throw error;
        },
    );
    return audioResumePromise;
}

// Chạy mỗi khi người dùng bấm/chạm/gõ phím: mở khóa âm thanh ngay từ thao tác đầu tiên
function unlockAudio() {
    sawUserGesture = true;
    if (!ensureAudioContext()) return;
    if (audioContext.state !== "running") {
        resumeAudio().catch(() => {});
    }
}

function getNoiseType(note) {
    if (note?.noise === "white" || note?.noise === "pink") return note.noise;
    return note?.wave === "noise" ? "pink" : null;
}

function getNoiseBuffer(type) {
    let buffers = noiseBuffersByContext.get(audioContext);
    if (!buffers) {
        buffers = new Map();
        noiseBuffersByContext.set(audioContext, buffers);
    }
    if (buffers.has(type)) return buffers.get(type);

    const sampleRate = audioContext.sampleRate;
    const buffer = audioContext.createBuffer(1, Math.round(sampleRate * NOISE_SECONDS), sampleRate);
    const samples = buffer.getChannelData(0);
    let low = 0;
    let mid = 0;
    let high = 0;
    let peak = 0;
    for (let index = 0; index < samples.length; index += 1) {
        const white = Math.random() * 2 - 1;
        if (type === "white") {
            samples[index] = white;
        } else {
            // Xấp xỉ phổ pink noise bằng ba bộ lọc với tốc độ suy giảm khác nhau.
            low = 0.99765 * low + white * 0.099046;
            mid = 0.96300 * mid + white * 0.2965164;
            high = 0.57 * high + white * 1.0526913;
            samples[index] = (low + mid + high + white * 0.1848) * 0.16;
            peak = Math.max(peak, Math.abs(samples[index]));
        }
    }
    if (peak > 1) {
        for (let index = 0; index < samples.length; index += 1) {
            samples[index] /= peak;
        }
    }
    buffers.set(type, buffer);
    return buffer;
}

function scheduleFrequency(param, from, to, begin, end, curve) {
    const nyquist = audioContext.sampleRate / 2;
    const initial = Math.min(nyquist, Math.max(1, from));
    param.setValueAtTime(initial, begin);
    if (!Number.isFinite(to) || from === to) return;

    const target = Math.min(nyquist, Math.max(1, to));
    if (curve === "exp") param.exponentialRampToValueAtTime(target, end);
    else param.linearRampToValueAtTime(target, end);
}

function scheduleEnvelope(param, note, peak, begin) {
    const { duration } = note;
    const attack = Math.min(duration / 2, Math.max(0.001, note.attack ?? DEFAULT_ATTACK_SECONDS));
    const release = Math.min(RELEASE_SECONDS, duration / 4);
    const decayWindow = duration - attack - release;
    const decay = Math.min(decayWindow, Math.max(0.0001, note.decay ?? decayWindow));
    const peakAt = begin + attack;
    const decayAt = peakAt + decay;
    const end = decayAt + release;
    const floor = Math.min(peak, ENVELOPE_FLOOR);

    param.setValueAtTime(0, begin);
    param.linearRampToValueAtTime(peak, peakAt);
    if (note.curve === "linear") param.linearRampToValueAtTime(floor, decayAt);
    else param.exponentialRampToValueAtTime(floor, decayAt);
    param.linearRampToValueAtTime(0, end);
    return end;
}

// Một layer có thể chọn noise: "white" | "pink", filter, attack/decay, curve và freqCurve.
// Preset cũ vẫn dùng wave/from/to/start/duration/volume và có decay mềm mặc định.
function scheduleLayer(note, startAt, type, pitch) {
    if (!note || !Number.isFinite(note.duration) || note.duration <= 0 ||
        !Number.isFinite(note.volume) || note.volume <= 0) return false;

    let source;
    let filter;
    let gain;
    const disconnect = () => {
        if (source) {
            source.onended = null;
            source.disconnect();
        }
        filter?.disconnect();
        gain?.disconnect();
    };

    try {
        const begin = startAt + Math.max(0, note.start ?? 0);
        const peak = Math.min(1, note.volume) * LAYER_HEADROOM;
        const noiseType = getNoiseType(note);
        gain = audioContext.createGain();
        const end = scheduleEnvelope(gain.gain, note, peak, begin);
        let offset = 0;
        if (noiseType) {
            source = audioContext.createBufferSource();
            source.buffer = getNoiseBuffer(noiseType);
            const available = source.buffer.duration - (end - begin);
            source.loop = available < 0;
            offset = Math.random() * Math.max(0, available);
        } else {
            source = audioContext.createOscillator();
            source.type = note.wave ?? "sine";
            const pitchScale = note.pitchJitter === false ? 1 : pitch;
            const defaultCurve = type === "attack" || type === "hit" || type === "hit_burn"
                ? "exp"
                : "linear";
            scheduleFrequency(
                source.frequency, note.from * pitchScale, note.to * pitchScale,
                begin, end, note.freqCurve ?? defaultCurve
            );
        }

        const spec = note.filter === undefined && !noiseType ? COMBAT_TONE_FILTERS[type] : note.filter;
        if (spec && FILTER_TYPES.has(spec.type) && Number.isFinite(spec.from)) {
            filter = audioContext.createBiquadFilter();
            filter.type = spec.type;
            if (Number.isFinite(spec.q)) filter.Q.setValueAtTime(spec.q, begin);
            scheduleFrequency(filter.frequency, spec.from, spec.to, begin, end, "exp");
            source.connect(filter);
            filter.connect(gain);
        } else {
            source.connect(gain);
        }
        gain.connect(masterGain);
        source.onended = disconnect;
        if (noiseType) source.start(begin, offset);
        else source.start(begin);
        source.stop(end);
        return true;
    } catch (error) {
        disconnect();
        return false;
    }
}

// Âm chiến đấu được biến thiên cao độ và có khoảng nghỉ chống lặp; heal, win, lose, upgrade thì không.
function isCombatSound(type) {
    return BASE_COMBAT_SOUNDS.has(type) || type.startsWith("skill_") || type.startsWith("hit_");
}

// Trả về true khi lên lịch phát ngay, false khi bỏ qua hoặc đang chờ audio được mở lại.
export function playSound(type) {
    if (!Object.hasOwn(SOUND_PRESETS, type) && type !== "hit_burn") return false;
    if (currentGain() === 0) return false;
    if (!ensureAudioContext()) return false;

    // Chờ trình duyệt mở lại âm thanh để không bỏ mất hiệu ứng đầu tiên.
    if (audioContext.state !== "running") {
        resumeAudio()
            .then(() => triggerPreset(type))
            .catch(() => {});
        return false;
    }

    return triggerPreset(type);
}

function triggerPreset(type) {
    if (currentGain() === 0 || audioContext.state !== "running") return false;

    const startAt = audioContext.currentTime;
    const isCombat = isCombatSound(type);
    // Khoảng nghỉ tính riêng từng loại, để hit_recoil hay hit_burn không bị "hit" trong cùng pha nuốt mất.
    if (isCombat && startAt - (lastCombatSound.get(type) ?? -Infinity) < COMBAT_COOLDOWN_SECONDS) {
        return false;
    }

    const pitch = isCombat ? 1 + (Math.random() * 2 - 1) * COMBAT_PITCH_JITTER : 1;
    const preset = SOUND_PRESETS[type] ?? BURN_FALLBACK;
    const noiseLayer = COMBAT_NOISE_LAYERS[type];
    const layers = noiseLayer && !preset.some(getNoiseType) ? [...preset, noiseLayer] : preset;
    let played = false;
    for (const note of layers) {
        if (scheduleLayer(note, startAt, type, pitch)) played = true;
    }
    if (played && isCombat) lastCombatSound.set(type, startAt);
    return played;
}

// Lấy âm lượng và trạng thái tắt tiếng đã lưu ngay khi tải file
loadSettings();

if (typeof document !== "undefined") {
    // capture = true để chạy trước các hàm xử lý nút bấm khác, âm thanh sẵn sàng từ lần bấm đầu tiên
    for (const eventName of UNLOCK_EVENTS) {
        document.addEventListener(eventName, unlockAudio, true);
    }
}
