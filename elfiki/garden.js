const shapes = [
    { center: { x: -.39, y: -.29, z: .14 }, radius: .037, phase: 1.9, color: '#a84929', leaf: false },
    { center: { x: .44, y: .12, z: -.2 }, radius: .045, phase: .5, color: '#668052', leaf: true },
    { center: { x: -.37, y: .27, z: .32 }, radius: .048, phase: 2.8, color: '#eee9b2', leaf: true },
    { center: { x: .39, y: -.31, z: .15 }, radius: .034, phase: 4.2, color: '#f8f4e8', leaf: false },
    { center: { x: .23, y: .39, z: .35 }, radius: .025, phase: 3.3, color: '#674359', leaf: false },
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
        element.addEventListener('pointermove', event => {
            if (!this.active || event.pointerType === 'touch')
                return;
            const rect = element.getBoundingClientRect();
            this.target = {
                x: (event.clientX - rect.left) / rect.width - .5,
                y: (event.clientY - rect.top) / rect.height - .5,
            };
        });
        element.addEventListener('pointerleave', () => { this.target = { x: 0, y: 0 }; });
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
        if (this.frame || !this.active || !this.visible || document.hidden || !this.context)
            return;
        this.frame = requestAnimationFrame(time => {
            this.frame = 0;
            if (!this.active || !this.visible || document.hidden)
                return;
            this.pointer.x += (this.target.x - this.pointer.x) * .09;
            this.pointer.y += (this.target.y - this.pointer.y) * .09;
            this.element.style.setProperty('--rx', -this.pointer.y * 13 + 'deg');
            this.element.style.setProperty('--ry', this.pointer.x * 15 + 'deg');
            this.element.style.setProperty('--lift', Math.min(42, scrollY * .09) + 'px');
            this.draw(time / 1000);
            this.queue();
        });
    }
    draw(time) {
        const ctx = this.context;
        if (!ctx || !this.width || !this.height)
            return;
        ctx.setTransform(this.pixelRatio, 0, 0, this.pixelRatio, 0, 0);
        ctx.clearRect(0, 0, this.width, this.height);
        const unit = Math.min(this.width, this.height);
        for (const shape of [...shapes].sort((a, b) => a.center.z - b.center.z)) {
            const { x, y, z } = shape.center;
            const sway = this.active ? Math.sin(time * .62 + shape.phase) * .021 : 0;
            const perspective = 1 / (1 - z * .55);
            const px = this.width / 2 + this.width * (x + this.pointer.x * z * .25) * perspective;
            const py = this.height / 2 + this.height * (y + sway + this.pointer.y * z * .3) * perspective;
            const radius = shape.radius * unit * perspective;
            ctx.save();
            ctx.translate(px, py);
            ctx.rotate(shape.phase + sway * 5);
            ctx.shadowColor = '#42261445';
            ctx.shadowBlur = radius * .4;
            ctx.shadowOffsetY = radius * .21;
            ctx.fillStyle = shape.color;
            ctx.beginPath();
            if (shape.leaf) {
                ctx.moveTo(-radius, 0);
                ctx.quadraticCurveTo(0, -radius, radius, 0);
                ctx.quadraticCurveTo(0, radius, -radius, 0);
            }
            else {
                for (let i = 0; i < 8; i++) {
                    const angle = i * Math.PI / 4;
                    const r = i % 2 ? radius * .32 : radius;
                    const x = Math.cos(angle) * r;
                    const y = Math.sin(angle) * r;
                    if (i === 0)
                        ctx.moveTo(x, y);
                    else
                        ctx.lineTo(x, y);
                }
            }
            ctx.closePath();
            ctx.fill();
            ctx.restore();
        }
    }
}
