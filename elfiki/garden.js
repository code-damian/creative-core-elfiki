const shapes = [
  { center: { x: -0.39, y: -0.29, z: 0.14 }, radius: 0.037, phase: 1.9, color: '#a84929', leaf: false },
  { center: { x: 0.44, y: 0.12, z: -0.2 }, radius: 0.045, phase: 0.5, color: '#668052', leaf: true },
  { center: { x: -0.37, y: 0.27, z: 0.32 }, radius: 0.048, phase: 2.8, color: '#eee9b2', leaf: true },
  { center: { x: 0.39, y: -0.31, z: 0.15 }, radius: 0.034, phase: 4.2, color: '#f8f4e8', leaf: false },
  { center: { x: 0.23, y: 0.39, z: 0.35 }, radius: 0.025, phase: 3.3, color: '#674359', leaf: false },
];
export class GardenScene {
  element;
  canvas;
  context;
  frame = 0;
  width = 0;
  height = 0;
  pixelRatio = 1;
  active = false;
  visible = true;
  target = { x: 0, y: 0 };
  pointer = { x: 0, y: 0 };
  constructor(element) {
    this.element = element;
    this.canvas = element.querySelector('canvas');
    this.context = this.canvas.getContext('2d');
    new ResizeObserver(() => this.resize()).observe(element);
    if ('IntersectionObserver' in window) {
      new IntersectionObserver(([entry]) => {
        this.visible = entry.isIntersecting;
        this.queue();
      }).observe(element);
    }
    element.addEventListener('pointermove', (event) => {
      if (!this.active || event.pointerType === 'touch') return;
      const rect = element.getBoundingClientRect();
      this.target = {
        x: (event.clientX - rect.left) / rect.width - 0.5,
        y: (event.clientY - rect.top) / rect.height - 0.5,
      };
    });
    element.addEventListener('pointerleave', () => {
      this.target = { x: 0, y: 0 };
    });
    document.addEventListener('visibilitychange', () => this.queue());
  }
  setEnabled(enabled) {
    this.active = enabled;
    if (!enabled) {
      cancelAnimationFrame(this.frame);
      this.frame = 0;
      this.element.style.removeProperty('--rx');
      this.element.style.removeProperty('--ry');
      this.element.style.removeProperty('--lift');
    }
    this.draw(0);
    this.queue();
  }
  resize() {
    this.width = this.element.clientWidth;
    this.height = this.element.clientHeight;
    this.pixelRatio = Math.min(devicePixelRatio || 1, 2);
    this.canvas.width = Math.round(this.width * this.pixelRatio);
    this.canvas.height = Math.round(this.height * this.pixelRatio);
    this.draw(0);
    this.queue();
  }
  queue() {
    if (this.frame || !this.active || !this.visible || document.hidden || !this.context) return;
    this.frame = requestAnimationFrame((time) => {
      this.frame = 0;
      if (!this.active || !this.visible || document.hidden) return;
      this.pointer.x += (this.target.x - this.pointer.x) * 0.09;
      this.pointer.y += (this.target.y - this.pointer.y) * 0.09;
      this.element.style.setProperty('--rx', -this.pointer.y * 13 + 'deg');
      this.element.style.setProperty('--ry', this.pointer.x * 15 + 'deg');
      this.element.style.setProperty('--lift', Math.min(42, scrollY * 0.09) + 'px');
      this.draw(time / 1000);
      this.queue();
    });
  }
  draw(time) {
    const ctx = this.context;
    if (!ctx || !this.width || !this.height) return;
    ctx.setTransform(this.pixelRatio, 0, 0, this.pixelRatio, 0, 0);
    ctx.clearRect(0, 0, this.width, this.height);
    const unit = Math.min(this.width, this.height);
    for (const shape of [...shapes].sort((a, b) => a.center.z - b.center.z)) {
      const { x, y, z } = shape.center;
      const sway = this.active ? Math.sin(time * 0.62 + shape.phase) * 0.021 : 0;
      const perspective = 1 / (1 - z * 0.55);
      const px = this.width / 2 + this.width * (x + this.pointer.x * z * 0.25) * perspective;
      const py = this.height / 2 + this.height * (y + sway + this.pointer.y * z * 0.3) * perspective;
      const radius = shape.radius * unit * perspective;
      ctx.save();
      ctx.translate(px, py);
      ctx.rotate(shape.phase + sway * 5);
      ctx.shadowColor = '#42261445';
      ctx.shadowBlur = radius * 0.4;
      ctx.shadowOffsetY = radius * 0.21;
      ctx.fillStyle = shape.color;
      ctx.beginPath();
      if (shape.leaf) {
        ctx.moveTo(-radius, 0);
        ctx.quadraticCurveTo(0, -radius, radius, 0);
        ctx.quadraticCurveTo(0, radius, -radius, 0);
      } else {
        for (let i = 0; i < 8; i++) {
          const angle = (i * Math.PI) / 4;
          const r = i % 2 ? radius * 0.32 : radius;
          const x = Math.cos(angle) * r;
          const y = Math.sin(angle) * r;
          if (i === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        }
      }
      ctx.closePath();
      ctx.fill();
      ctx.restore();
    }
  }
}
