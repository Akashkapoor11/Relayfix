import { useEffect, useRef, useState } from "react";
import { Pause, Play } from "lucide-react";

// Orthographic projection of three rounded slabs. Canvas keeps the demo usable
// on older laptops and in browsers with WebGL disabled.
export function RelayScene({
  stage,
  working,
}: {
  stage: number;
  working: boolean;
}) {
  const ref = useRef<HTMLCanvasElement>(null);
  const [paused, toggle] = useState(
    () => window.matchMedia("(prefers-reduced-motion: reduce)").matches,
  );
  useEffect(() => {
    const canvas = ref.current!,
      c = canvas.getContext("2d");
    if (!c) return;
    const g = c,
      tau = Math.PI * 2;
    let target = 0,
      tilt = 0,
      spin = 0,
      frame = 0,
      visible = true,
      ts = 0,
      now = 0;
    const palette = [
      ["#c8b4ff", "#9960ff", "#4a27c8"],
      ["#a6f8ff", "#33ccff", "#154ec8"],
      ["#ffc7fc", "#ea7dfa", "#8638ed"],
    ];
    const col = palette[stage];
    function draw() {
      const x = canvas.width / 2,
        y = canvas.height / 2,
        k = canvas.height / 240;
      g.setTransform(k, 0, 0, k, x, y);
      g.clearRect(-x / k, -120, (2 * x) / k, 240);
      const phase = now * 0.00055;
      function glow(
        x: number,
        y: number,
        r: number,
        color: string,
        alpha: number,
      ) {
        const grad = g.createRadialGradient(x, y, 0, x, y, r);
        grad.addColorStop(0, color);
        grad.addColorStop(1, color + "00");
        g.globalAlpha = alpha;
        g.fillStyle = grad;
        g.fillRect(x - r, y - r, r * 2, r * 2);
        g.globalAlpha = 1;
      }
      glow(0, 0, 184, col[1], 0.32);
      g.save();
      g.scale(1, 0.18);
      glow(0, 482, 157, col[1], 0.63);
      g.restore();
      const angle = 0.72 + spin + 0.045 * Math.sin(phase),
        pitch = 0.478 + tilt,
        cos = Math.cos(angle),
        sin = Math.sin(angle);
      const move = 4 * Math.sin(phase * 1.6);
      const dot = (x: number, y: number, r: number, color: string) => {
        g.fillStyle = color;
        g.beginPath();
        g.arc(x, y, r, 0, tau);
        g.fill();
      };
      for (let i = 0; i < 145; i++) {
        const px = 330 * Math.sin(i * 100.51),
          py = 120 * Math.cos(i * 354.14);
        g.globalAlpha = 0.38 + 0.24 * Math.sin(i + phase * 2);
        dot(px, py, 0.35 + (i % 5) * 0.11, "#cbdaff");
      }
      g.globalAlpha = 1;
      // The filaments converge at the active layer, with highlights moving along the curves.
      for (const sign of [-1, 1]) {
        for (let i = 0; i < 23; i++) {
          const f = (u: number) => sign * (32 + u * 420);
          const v = (u: number) =>
            (stage - 1) * 24 * (1 - u) +
            sign *
              (Math.sin(u * 5.6 + 0.08 * i + phase * 0.28) * (0.35 + u) * 51 +
                u * (i - 11) * 3);
          const line = g.createLinearGradient(0, 0, sign * 418, 0);
          line.addColorStop(0, col[0] + "da");
          line.addColorStop(0.46, i % 5 === 0 ? "#91adffc0" : "#9479ff65");
          line.addColorStop(1, "#5235b000");
          g.strokeStyle = line;
          g.lineWidth = i % 5 === 0 ? 1 : 0.5;
          g.beginPath();
          for (let j = 0; j <= 80; j++) g.lineTo(f(j / 80), v(j / 80));
          g.stroke();
          if (i % 4 === 0) {
            const a =
              0.16 + 0.64 * ((i * 0.141 + phase * (working ? 0.68 : 0.1)) % 1);
            glow(f(a), v(a), 10, col[1], 0.64);
            dot(f(a), v(a), 1.35, "#f5f7ff");
          }
        }
      }
      const rad = 74;
      for (let level = 2; level >= 0; level--) {
        const lift = (level - 1) * (working ? 43 : 36) + move - 5;
        const active = level === stage;
        const p = active ? col : palette[level === 2 ? 1 : 0];
        const gradient = (stops: string[]) => {
          const v = g.createLinearGradient(-101, 0, 101, 0);
          stops.forEach((s, i) => v.addColorStop(i / (stops.length - 1), s));
          return v;
        };
        const path = (height: number, inset = 0) => {
          const path = new Path2D();
          let size = rad - inset;
          path.roundRect(
            -size,
            -size,
            2 * size,
            2 * size,
            Math.max(3, 14 - inset * 0.13),
          );
          const projected = new Path2D();
          projected.addPath(
            path,
            new DOMMatrix([
              cos,
              pitch * sin,
              -sin,
              pitch * cos,
              0,
              lift + height,
            ]),
          );
          return projected;
        };
        g.lineWidth = 1;
        g.shadowColor = p[1];
        g.shadowBlur = (active ? 19 : 8) * k;
        g.strokeStyle = p[1];
        g.stroke(path(10));
        g.shadowBlur = 0;
        const edge = gradient([
          p[0],
          p[2],
          "#221650",
          p[1],
          p[0],
          p[2],
          "#1b215c",
          p[1],
          p[0],
        ]);
        for (let h = 12; h >= 0; h -= 1) {
          g.fillStyle = edge;
          g.fill(path(h));
        }
        g.strokeStyle = p[0] + "b3";
        g.stroke(path(11));
        g.strokeStyle = "#ffffff55";
        g.stroke(path(8));
        const face = g.createLinearGradient(-54, lift - 58, 47, lift + 55);
        face.addColorStop(0, p[0]);
        face.addColorStop(0.18, p[1]);
        face.addColorStop(0.58, p[2]);
        face.addColorStop(0.8, p[1]);
        face.addColorStop(1, p[0]);
        g.fillStyle = face;
        g.fill(path(0));
        if (!active) {
          g.fillStyle = "#0e093baa";
          g.fill(path(0));
        }
        g.lineWidth = 1.2;
        g.strokeStyle = "#f4edff";
        g.stroke(path(0));
        g.strokeStyle = "#ffffff60";
        g.stroke(path(0, 4));
        g.save();
        g.clip(path(0));
        for (let i = -9; i <= 9; i++) {
          g.lineWidth = 0.55;
          g.strokeStyle = "#e3dfff32";
          for (let j of [-1, 1]) {
            g.beginPath();
            g.moveTo(-118, lift + i * 12 - j * 64);
            g.lineTo(118, lift + i * 12 + j * 64);
            g.stroke();
          }
        }
        glow(5, lift, 67, p[1], active ? 0.7 : 0.39);
        g.restore();
        if (active) {
          g.lineWidth = 2;
          g.strokeStyle = "#f6fcff";
          g.stroke(path(0));
          glow(8, lift + 49, 21, p[0], 0.75);
        }
        if (level === 0) {
          g.save();
          g.translate(0, lift - 1);
          g.scale(1, 0.65);
          g.rotate((angle - 0.78) * 0.42);
          g.shadowColor = "#ffffff";
          g.shadowBlur = 7 * k;
          g.strokeStyle = "white";
          g.lineWidth = 4;
          g.lineJoin = "round";
          g.lineCap = "round";
          g.beginPath();
          g.moveTo(0, -30);
          g.lineTo(33, -12);
          g.lineTo(0, 6);
          g.lineTo(-33, -12);
          g.closePath();
          for (const y of [2, 16]) {
            g.moveTo(-32, y);
            g.lineTo(0, y + 17);
            g.lineTo(32, y);
          }
          g.stroke();
          g.restore();
        }
      }
    }
    function tick(time: number) {
      if (!visible || paused) return;
      if (time - ts > 1000 / 30) {
        now += Math.min(50, time - ts);
        ts = time;
        spin += (target - spin) * 0.11;
        draw();
      }
      frame = requestAnimationFrame(tick);
    }
    const resize = new ResizeObserver(() => {
      const ratio = Math.min(2, devicePixelRatio || 1);
      canvas.width = Math.max(1, Math.round(canvas.clientWidth * ratio));
      canvas.height = Math.max(1, Math.round(canvas.clientHeight * ratio));
      draw();
    });
    resize.observe(canvas);
    const observer = new IntersectionObserver(([e]) => {
      visible = e.isIntersecting;
      cancelAnimationFrame(frame);
      if (visible && !paused) frame = requestAnimationFrame(tick);
    });
    observer.observe(canvas);
    function point(e: PointerEvent) {
      if (paused) return;
      const r = canvas.getBoundingClientRect();
      target = ((e.clientX - r.left) / r.width - 0.5) * 1.4;
      tilt = ((e.clientY - r.top) / r.height - 0.5) * 0.17;
    }
    function leave() {
      target = 0;
      tilt = 0;
    }
    canvas.addEventListener("pointermove", point);
    canvas.addEventListener("pointerleave", leave);
    return () => {
      cancelAnimationFrame(frame);
      resize.disconnect();
      observer.disconnect();
      canvas.removeEventListener("pointermove", point);
      canvas.removeEventListener("pointerleave", leave);
    };
  }, [paused, stage, working]);
  return (
    <div className="scene">
      <canvas ref={ref} aria-hidden="true" />
      <button
        className="pause"
        title={paused ? "Resume motion" : "Pause motion"}
        aria-label={paused ? "Resume motion" : "Pause motion"}
        onClick={() => toggle(!paused)}
      >
        {paused ? <Play /> : <Pause />}
      </button>
    </div>
  );
}
