"""Interactive 3D atom simulation using only the Python standard library.

Run:
    python atom_3d_simulation.py

Controls:
    Space   pause / resume
    R       reset view
    +/-     change electron speed
    Mouse   drag to rotate the atom
"""

from __future__ import annotations

import math
import random
import tkinter as tk
from dataclasses import dataclass


WIDTH = 1000
HEIGHT = 720
CAMERA_DISTANCE = 720
FOCAL_LENGTH = 720


Color = str
Point3D = tuple[float, float, float]


@dataclass
class Electron:
    orbit_radius: float
    orbit_tilt_x: float
    orbit_tilt_y: float
    phase: float
    speed: float
    color: Color


def rotate_x(point: Point3D, angle: float) -> Point3D:
    x, y, z = point
    ca = math.cos(angle)
    sa = math.sin(angle)
    return x, y * ca - z * sa, y * sa + z * ca


def rotate_y(point: Point3D, angle: float) -> Point3D:
    x, y, z = point
    ca = math.cos(angle)
    sa = math.sin(angle)
    return x * ca + z * sa, y, -x * sa + z * ca


def rotate_z(point: Point3D, angle: float) -> Point3D:
    x, y, z = point
    ca = math.cos(angle)
    sa = math.sin(angle)
    return x * ca - y * sa, x * sa + y * ca, z


def transform(point: Point3D, rx: float, ry: float, rz: float = 0.0) -> Point3D:
    point = rotate_x(point, rx)
    point = rotate_y(point, ry)
    point = rotate_z(point, rz)
    return point


class AtomSimulation:
    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("3D Atom Simulation - Python")
        self.root.geometry(f"{WIDTH}x{HEIGHT}")
        self.root.minsize(760, 540)

        self.canvas = tk.Canvas(self.root, bg="#09111f", highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)

        self.rx = -0.45
        self.ry = 0.55
        self.auto_rotate = True
        self.paused = False
        self.speed_multiplier = 1.0
        self.frame = 0
        self.last_mouse: tuple[int, int] | None = None

        self.electrons = [
            Electron(190, 0.15, 0.0, 0.0, 0.024, "#69d2ff"),
            Electron(190, 1.25, 0.3, 2.1, 0.021, "#9fffd0"),
            Electron(190, -1.05, 0.75, 4.2, 0.019, "#ffd166"),
            Electron(265, 0.75, -0.85, 1.2, 0.016, "#ff7aa2"),
            Electron(265, -0.55, 1.15, 3.7, 0.014, "#b69cff"),
        ]

        self.nucleons = self.make_nucleus()

        self.canvas.bind("<Configure>", lambda _event: self.draw())
        self.canvas.bind("<ButtonPress-1>", self.on_mouse_down)
        self.canvas.bind("<B1-Motion>", self.on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_mouse_up)
        self.root.bind("<space>", self.toggle_pause)
        self.root.bind("r", self.reset_view)
        self.root.bind("R", self.reset_view)
        self.root.bind("+", self.faster)
        self.root.bind("=", self.faster)
        self.root.bind("-", self.slower)

    def make_nucleus(self) -> list[tuple[Point3D, int, Color]]:
        rng = random.Random(7)
        nucleons: list[tuple[Point3D, int, Color]] = []
        colors = ["#ff5a6a", "#4fa3ff"]
        for index in range(22):
            theta = rng.uniform(0, math.tau)
            phi = math.acos(rng.uniform(-1, 1))
            radius = rng.uniform(3, 44)
            x = radius * math.sin(phi) * math.cos(theta)
            y = radius * math.sin(phi) * math.sin(theta)
            z = radius * math.cos(phi)
            nucleons.append(((x, y, z), rng.randint(17, 24), colors[index % 2]))
        return nucleons

    def project(self, point: Point3D) -> tuple[float, float, float]:
        width = max(self.canvas.winfo_width(), 1)
        height = max(self.canvas.winfo_height(), 1)
        x, y, z = point
        perspective = FOCAL_LENGTH / (CAMERA_DISTANCE + z)
        sx = width / 2 + x * perspective
        sy = height / 2 + y * perspective
        return sx, sy, perspective

    def orbit_point(self, electron: Electron, angle: float) -> Point3D:
        point = (
            electron.orbit_radius * math.cos(angle),
            electron.orbit_radius * math.sin(angle),
            0.0,
        )
        return transform(point, electron.orbit_tilt_x, electron.orbit_tilt_y)

    def draw_glow_text(self, text: str, x: int, y: int, anchor: str, fill: Color) -> None:
        self.canvas.create_text(x + 1, y + 1, text=text, anchor=anchor, fill="#000814", font=("Segoe UI", 11, "bold"))
        self.canvas.create_text(x, y, text=text, anchor=anchor, fill=fill, font=("Segoe UI", 11, "bold"))

    def draw_background(self) -> None:
        width = max(self.canvas.winfo_width(), 1)
        height = max(self.canvas.winfo_height(), 1)
        self.canvas.create_rectangle(0, 0, width, height, fill="#09111f", outline="")
        for radius, color in [(420, "#102744"), (285, "#112f4f"), (150, "#15385d")]:
            self.canvas.create_oval(
                width / 2 - radius,
                height / 2 - radius,
                width / 2 + radius,
                height / 2 + radius,
                outline=color,
            )

    def draw_orbit(self, electron: Electron) -> None:
        points: list[tuple[float, float, float]] = []
        for step in range(144):
            angle = step / 144 * math.tau
            point = self.orbit_point(electron, angle)
            point = transform(point, self.rx, self.ry)
            points.append(self.project(point))

        for index in range(len(points)):
            sx1, sy1, p1 = points[index]
            sx2, sy2, _p2 = points[(index + 1) % len(points)]
            shade = "#203b5f" if p1 < 1.0 else "#315f8f"
            self.canvas.create_line(sx1, sy1, sx2, sy2, fill=shade, width=2)

    def draw_nucleus(self) -> None:
        projected = []
        for point, radius, color in self.nucleons:
            wobble = math.sin(self.frame * 0.05 + point[0]) * 2.0
            moved = (point[0] + wobble, point[1], point[2])
            rotated = transform(moved, self.rx, self.ry)
            sx, sy, perspective = self.project(rotated)
            projected.append((rotated[2], sx, sy, radius * perspective, color))

        for _z, sx, sy, radius, color in sorted(projected):
            self.canvas.create_oval(
                sx - radius - 5,
                sy - radius - 5,
                sx + radius + 5,
                sy + radius + 5,
                fill="#0e1c2d",
                outline="",
            )
            self.canvas.create_oval(
                sx - radius,
                sy - radius,
                sx + radius,
                sy + radius,
                fill=color,
                outline="#d8f3ff",
                width=1,
            )

    def draw_electrons(self) -> None:
        projected = []
        for electron in self.electrons:
            angle = self.frame * electron.speed * self.speed_multiplier + electron.phase
            point = self.orbit_point(electron, angle)
            point = transform(point, self.rx, self.ry)
            sx, sy, perspective = self.project(point)
            projected.append((point[2], sx, sy, 10 * perspective, electron.color))

        for _z, sx, sy, radius, color in sorted(projected):
            self.canvas.create_oval(
                sx - radius * 2.2,
                sy - radius * 2.2,
                sx + radius * 2.2,
                sy + radius * 2.2,
                fill=color,
                outline="",
                stipple="gray50",
            )
            self.canvas.create_oval(
                sx - radius,
                sy - radius,
                sx + radius,
                sy + radius,
                fill=color,
                outline="#f8fbff",
                width=1,
            )

    def draw_hud(self) -> None:
        width = max(self.canvas.winfo_width(), 1)
        status = "paused" if self.paused else "running"
        self.draw_glow_text("3D Atom Simulation", 24, 24, tk.NW, "#f4fbff")
        self.draw_glow_text(
            f"drag rotate   space {status}   +/- speed {self.speed_multiplier:.1f}x   R reset",
            width - 24,
            24,
            tk.NE,
            "#9ec8e8",
        )

    def draw(self) -> None:
        self.canvas.delete("all")
        self.draw_background()
        for electron in self.electrons:
            self.draw_orbit(electron)
        self.draw_nucleus()
        self.draw_electrons()
        self.draw_hud()

    def tick(self) -> None:
        if not self.paused:
            self.frame += 1
            if self.auto_rotate:
                self.ry += 0.004
                self.rx += 0.0015
        self.draw()
        self.root.after(16, self.tick)

    def on_mouse_down(self, event: tk.Event) -> None:
        self.last_mouse = (event.x, event.y)
        self.auto_rotate = False

    def on_mouse_drag(self, event: tk.Event) -> None:
        if self.last_mouse is None:
            return
        last_x, last_y = self.last_mouse
        self.ry += (event.x - last_x) * 0.01
        self.rx += (event.y - last_y) * 0.01
        self.last_mouse = (event.x, event.y)

    def on_mouse_up(self, _event: tk.Event) -> None:
        self.last_mouse = None

    def toggle_pause(self, _event: tk.Event | None = None) -> None:
        self.paused = not self.paused

    def reset_view(self, _event: tk.Event | None = None) -> None:
        self.rx = -0.45
        self.ry = 0.55
        self.auto_rotate = True
        self.speed_multiplier = 1.0

    def faster(self, _event: tk.Event | None = None) -> None:
        self.speed_multiplier = min(4.0, self.speed_multiplier + 0.2)

    def slower(self, _event: tk.Event | None = None) -> None:
        self.speed_multiplier = max(0.2, self.speed_multiplier - 0.2)

    def run(self) -> None:
        self.tick()
        self.root.mainloop()


if __name__ == "__main__":
    AtomSimulation().run()
