"""Make a small fake firefly video (dark scene, blinking dots, a few swarm bursts) for testing."""
import sys, numpy as np, cv2

def make(path, seconds=20, fps=24, w=960, h=540, n=120, period=1.6, seed=1):
    rng = np.random.default_rng(seed)
    xy = rng.uniform([20, 20], [w - 20, h - 20], (n, 2)); phase = rng.normal(0, 0.12, n)
    vw = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
    sky = np.linspace(14, 26, h)[:, None] * np.ones((1, w))
    for i in range(int(seconds * fps)):
        t = i / fps; f = np.repeat(sky[..., None], 3, 2).astype(np.float32)
        f += rng.normal(0, 1.5, f.shape)
        on = ((t / period + phase) % 1.0) < 0.12
        for (x, y), o in zip(xy, on):
            if o: cv2.circle(f, (int(x), int(y)), 2, (60, 200, 255), -1)
        cv2.circle(f, (60, 60), 3, (255, 255, 255), -1)  # always-on lamp
        vw.write(np.clip(f, 0, 255).astype(np.uint8))
    vw.release()

if __name__ == "__main__":
    make(sys.argv[1] if len(sys.argv) > 1 else "synthetic.mp4")
