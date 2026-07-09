import json
import math
import random
import time
import tkinter as tk
from dataclasses import dataclass
from pathlib import Path

WIDTH = 960
HEIGHT = 600
LOWER_FLIGHT_LINE = int(HEIGHT * 0.58)
SHIP_SPEED = 330.0
BULLET_SPEED = 460.0
SPAWN_MIN = 0.45
SPAWN_MAX = 0.9
BASE_FIRE_COOLDOWN = 0.18
INITIAL_LIVES = 3
POWERUP_SPEED = 140.0
POWERUP_DROP_CHANCE = 0.24
MAX_RAPID_LEVEL = 4
MAX_SPEED_LEVEL = 4
MAX_GUN_LEVEL = 4
DIFFICULTY_RAMP_KILLS = 10
START_SPAWN_MIN = 0.95
START_SPAWN_MAX = 1.45
START_ENEMY_SPEED_MIN = 54.0
START_ENEMY_SPEED_MAX = 102.0
END_ENEMY_SPEED_MIN = 92.0
END_ENEMY_SPEED_MAX = 168.0
LEADERBOARD_SIZE = 8
LEADERBOARD_PATH = Path(__file__).with_name("leaderboard.json")

PALETTES = {
    "mothcat": ("#ff8fab", "#ffd6a5", "#fdfcdc"),
    "batbunny": ("#c77dff", "#80ed99", "#e9ecef"),
    "owlfox": ("#90e0ef", "#ffafcc", "#fde4cf"),
}

POWERUP_COLORS = {
    "rapid": "#ffe66d",
    "speed": "#7ae582",
    "guns": "#7ddaff",
}

WEAPON_NAMES = {
    1: "Single",
    2: "Twin",
    3: "Spread",
    4: "Storm",
}


def clamp(value, low, high):
    return max(low, min(high, value))


def lerp(start, end, progress):
    return start + (end - start) * progress


@dataclass
class Star:
    x: float
    y: float
    size: float
    speed: float
    alpha: int


@dataclass
class Bullet:
    x: float
    y: float
    dx: float = 0.0
    radius: float = 4.0
    speed: float = BULLET_SPEED


@dataclass
class Enemy:
    x: float
    y: float
    width: float
    height: float
    speed: float
    drift: float
    drift_phase: float
    wing_phase: float
    animal: str


@dataclass
class Particle:
    x: float
    y: float
    dx: float
    dy: float
    life: float
    max_life: float
    color: str


@dataclass
class PowerUp:
    x: float
    y: float
    kind: str
    drift: float
    phase: float
    size: float = 13.0
    speed: float = POWERUP_SPEED


@dataclass
class Ship:
    x: float
    y: float
    radius: float = 18.0
    speed: float = SHIP_SPEED


class SpaceBlasterApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Space Blaster")
        self.root.configure(bg="#02060f")
        self.root.resizable(False, False)

        self.score_var = tk.StringVar(value="0")
        self.lives_var = tk.StringVar(value=str(INITIAL_LIVES))
        self.weapon_var = tk.StringVar(value=WEAPON_NAMES[1])
        self.threat_var = tk.StringVar(value="Calm 0/10")
        self.boost_var = tk.StringVar(value="SPD 1 | RPM 1")
        self.leaderboard_var = tk.StringVar(value="No scores yet")
        self.name_var = tk.StringVar(value="")
        self.entry_notice_var = tk.StringVar(value="")

        self.leaderboard = self.load_leaderboard()
        self.score_saved = False

        self._build_ui()

        self.keys = set()
        self.running = False
        self.score = 0
        self.lives = INITIAL_LIVES
        self.spawn_timer = 0.0
        self.fire_timer = 0.0
        self.rapid_level = 0
        self.speed_level = 0
        self.gun_level = 1
        self.kills = 0
        self.ship = Ship(WIDTH / 2, HEIGHT - 68)
        self.bullets = []
        self.enemies = []
        self.powerups = []
        self.particles = []
        self.stars = self._create_stars()
        self.last_time = time.perf_counter()

        self.root.bind("<KeyPress>", self.on_key_press)
        self.root.bind("<KeyRelease>", self.on_key_release)
        self.name_entry.bind("<Return>", self.submit_score)
        self.root.protocol("WM_DELETE_WINDOW", self.root.destroy)

        self.show_launch_overlay()

    def _build_ui(self):
        frame = tk.Frame(self.root, bg="#02060f", padx=18, pady=18)
        frame.pack(fill="both", expand=True)

        header = tk.Frame(frame, bg="#02060f")
        header.pack(fill="x", pady=(0, 12))

        title_block = tk.Frame(header, bg="#02060f")
        title_block.pack(side="left")

        tk.Label(
            title_block,
            text="ARCADE FIELD",
            fg="#ffb703",
            bg="#02060f",
            font=("Arial", 10, "bold"),
        ).pack(anchor="w")
        tk.Label(
            title_block,
            text="SPACE BLASTER",
            fg="#f4f8ff",
            bg="#02060f",
            font=("Impact", 28),
        ).pack(anchor="w")
        tk.Label(
            title_block,
            text="WASD moves. Space fires. Grab drops for faster thrusters, faster fire, and extra guns.",
            fg="#9cb3c9",
            bg="#02060f",
            font=("Segoe UI", 11),
        ).pack(anchor="w", pady=(4, 0))

        stats = tk.Frame(header, bg="#02060f")
        stats.pack(side="right")
        self._make_stat(stats, "Score", self.score_var).pack(side="left", padx=(0, 10))
        self._make_stat(stats, "Lives", self.lives_var).pack(side="left", padx=(0, 10))
        self._make_stat(stats, "Weapon", self.weapon_var).pack(side="left", padx=(0, 10))
        self.threat_panel = self._make_stat(stats, "Threat", self.threat_var)
        self.threat_panel.pack(side="left", padx=(0, 10))
        self._make_stat(stats, "Boosts", self.boost_var).pack(side="left")

        self.canvas = tk.Canvas(
            frame,
            width=WIDTH,
            height=HEIGHT,
            bg="#030910",
            highlightthickness=1,
            highlightbackground="#3b6b89",
        )
        self.canvas.pack()

        self.overlay = tk.Frame(
            self.canvas,
            bg="#08162b",
            padx=30,
            pady=24,
            highlightthickness=1,
            highlightbackground="#7ddaff",
        )
        self.overlay_title = tk.Label(
            self.overlay,
            text="",
            fg="#f4f8ff",
            bg="#08162b",
            font=("Impact", 24),
        )
        self.overlay_title.pack()
        self.overlay_text = tk.Label(
            self.overlay,
            text="",
            fg="#c6d6e6",
            bg="#08162b",
            wraplength=380,
            justify="center",
            font=("Segoe UI", 11),
            pady=10,
        )
        self.overlay_text.pack()

        self.entry_notice = tk.Label(
            self.overlay,
            textvariable=self.entry_notice_var,
            fg="#ffe08a",
            bg="#08162b",
            font=("Segoe UI", 10, "bold"),
            pady=4,
        )
        self.entry_notice.pack()

        self.name_row = tk.Frame(self.overlay, bg="#08162b")
        tk.Label(
            self.name_row,
            text="Pilot Name",
            fg="#9cb3c9",
            bg="#08162b",
            font=("Segoe UI", 10),
        ).pack(side="left", padx=(0, 10))
        self.name_entry = tk.Entry(
            self.name_row,
            textvariable=self.name_var,
            width=18,
            font=("Segoe UI", 11),
            relief="flat",
            highlightthickness=1,
            highlightbackground="#3b6b89",
        )
        self.name_entry.pack(side="left")

        self.submit_button = tk.Button(
            self.overlay,
            text="Save Score",
            command=self.submit_score,
            bg="#7ddaff",
            fg="#08162b",
            activebackground="#40c99b",
            activeforeground="#08162b",
            relief="flat",
            padx=18,
            pady=8,
            font=("Segoe UI", 10, "bold"),
        )

        self.overlay_button = tk.Button(
            self.overlay,
            text="",
            command=self.start_game,
            bg="#ffb703",
            fg="#10151f",
            activebackground="#fb8500",
            activeforeground="#10151f",
            relief="flat",
            padx=18,
            pady=8,
            font=("Segoe UI", 10, "bold"),
        )
        self.overlay_button.pack(pady=(10, 0))

        self.leaderboard_title = tk.Label(
            self.overlay,
            text="Top Pilots",
            fg="#f4f8ff",
            bg="#08162b",
            font=("Impact", 18),
            pady=12,
        )
        self.leaderboard_title.pack()
        self.leaderboard_label = tk.Label(
            self.overlay,
            textvariable=self.leaderboard_var,
            fg="#d8e7f4",
            bg="#08162b",
            justify="left",
            anchor="w",
            font=("Consolas", 11),
        )
        self.leaderboard_label.pack(fill="x")

        self.overlay_window = self.canvas.create_window(WIDTH / 2, HEIGHT / 2, window=self.overlay)

    def _make_stat(self, parent, label, variable):
        panel = tk.Frame(parent, bg="#0b1729", padx=16, pady=10, highlightthickness=1, highlightbackground="#244660")
        label_widget = tk.Label(panel, text=label, fg="#9cb3c9", bg="#0b1729", font=("Segoe UI", 10))
        label_widget.pack(anchor="w")
        value_widget = tk.Label(panel, textvariable=variable, fg="#f4f8ff", bg="#0b1729", font=("Impact", 18))
        value_widget.pack(anchor="w")
        panel.label_widget = label_widget
        panel.value_widget = value_widget
        return panel

    def _create_stars(self):
        stars = []
        for _ in range(90):
            stars.append(
                Star(
                    x=random.uniform(0, WIDTH),
                    y=random.uniform(0, HEIGHT),
                    size=random.uniform(1, 3),
                    speed=random.uniform(12, 34),
                    alpha=random.randint(90, 220),
                )
            )
        return stars

    def load_leaderboard(self):
        if not LEADERBOARD_PATH.exists():
            return []
        try:
            data = json.loads(LEADERBOARD_PATH.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return []

        scores = []
        for entry in data:
            if not isinstance(entry, dict):
                continue
            name = str(entry.get("name", "Pilot")).strip() or "Pilot"
            score = entry.get("score", 0)
            if not isinstance(score, int):
                continue
            scores.append({"name": name[:12], "score": score})
        return sorted(scores, key=lambda item: item["score"], reverse=True)[:LEADERBOARD_SIZE]

    def save_leaderboard(self):
        try:
            LEADERBOARD_PATH.write_text(json.dumps(self.leaderboard, indent=2), encoding="utf-8")
        except OSError:
            pass

    def refresh_leaderboard_display(self):
        if not self.leaderboard:
            self.leaderboard_var.set("No scores yet\n\nBlast a few sky-beasts\nand claim the board.")
            return

        lines = []
        for index, entry in enumerate(self.leaderboard, start=1):
            lines.append(f"{index:>2}. {entry['name']:<12} {entry['score']:>5}")
        self.leaderboard_var.set("\n".join(lines))

    def qualifies_for_leaderboard(self):
        if self.score <= 0:
            return False
        if len(self.leaderboard) < LEADERBOARD_SIZE:
            return True
        return self.score > self.leaderboard[-1]["score"]

    def add_leaderboard_score(self, name):
        clean_name = (name.strip() or "Pilot")[:12]
        self.leaderboard.append({"name": clean_name, "score": self.score})
        self.leaderboard = sorted(self.leaderboard, key=lambda item: item["score"], reverse=True)[:LEADERBOARD_SIZE]
        self.save_leaderboard()
        self.refresh_leaderboard_display()

    def prepare_overlay(self, title, text, button_text):
        self.overlay_title.config(text=title)
        self.overlay_text.config(text=text)
        self.overlay_button.config(text=button_text)
        self.refresh_leaderboard_display()
        self.canvas.itemconfigure(self.overlay_window, state="normal")

    def set_entry_mode(self, visible, notice=""):
        self.entry_notice_var.set(notice)
        if visible:
            self.name_row.pack(pady=(4, 0))
            self.submit_button.pack(pady=(10, 0))
            self.name_entry.focus_set()
            self.name_entry.selection_range(0, tk.END)
        else:
            self.name_row.pack_forget()
            self.submit_button.pack_forget()

    def show_launch_overlay(self):
        self.name_var.set("")
        self.entry_notice_var.set("")
        self.prepare_overlay(
            "Launch Run",
            "Move with WASD, fire with Space, and scoop up upgrade drops to boost speed, fire rate, and weapon spread.",
            "Start Game",
        )
        self.set_entry_mode(False)

    def show_game_over_overlay(self):
        self.score_saved = False
        self.name_var.set("")
        if self.qualifies_for_leaderboard():
            self.prepare_overlay(
                "New High Score",
                f"You scored {self.score}. Enter your pilot name to claim a leaderboard slot.",
                "Play Again",
            )
            self.set_entry_mode(True, "Top run detected. Save it before your next launch.")
        else:
            self.prepare_overlay(
                "Run Over",
                f"Your score: {self.score}. Fight for the board and press start to fly again.",
                "Play Again",
            )
            self.set_entry_mode(False)

    def submit_score(self, event=None):
        if self.score_saved or not self.qualifies_for_leaderboard():
            return
        self.add_leaderboard_score(self.name_var.get())
        self.score_saved = True
        self.entry_notice_var.set("Score saved to the board.")
        self.set_entry_mode(False)
        self.prepare_overlay(
            "Score Logged",
            f"{self.name_var.get().strip() or 'Pilot'} locked in {self.score} points.",
            "Play Again",
        )

    def hide_overlay(self):
        self.canvas.itemconfigure(self.overlay_window, state="hidden")

    def refresh_hud(self):
        self.score_var.set(str(self.score))
        self.lives_var.set(str(self.lives))
        self.weapon_var.set(WEAPON_NAMES[self.gun_level])
        self.threat_var.set(self.current_threat_label())
        self.update_threat_panel()
        self.boost_var.set(f"SPD {self.speed_level + 1} | RPM {self.rapid_level + 1}")

    def current_threat_style(self):
        progress = self.difficulty_progress()
        if progress >= 1.0:
            return ("#3a0f16", "#ff6b6b", "#ffd7d7", "#ff9f9f")
        if progress >= 0.67:
            return ("#3d1d0b", "#fb8500", "#ffe2c2", "#ffc37a")
        if progress >= 0.34:
            return ("#3a2d08", "#ffb703", "#fff0b3", "#ffe08a")
        return ("#0f2a22", "#40c99b", "#d7fff2", "#91e7ca")

    def update_threat_panel(self):
        bg, border, value_fg, label_fg = self.current_threat_style()
        self.threat_panel.configure(bg=bg, highlightbackground=border)
        self.threat_panel.label_widget.configure(bg=bg, fg=label_fg)
        self.threat_panel.value_widget.configure(bg=bg, fg=value_fg)

    def current_threat_label(self):
        progress = self.difficulty_progress()
        kill_display = min(self.kills, DIFFICULTY_RAMP_KILLS)
        if progress >= 1.0:
            mood = "Max"
        elif progress >= 0.67:
            mood = "Hot"
        elif progress >= 0.34:
            mood = "Rising"
        else:
            mood = "Calm"
        return f"{mood} {kill_display}/{DIFFICULTY_RAMP_KILLS}"

    def current_fire_cooldown(self):
        return max(0.06, BASE_FIRE_COOLDOWN - self.rapid_level * 0.03)

    def current_ship_speed(self):
        return SHIP_SPEED + self.speed_level * 55

    def current_gun_pattern(self):
        patterns = {
            1: [(0, -24, 0)],
            2: [(-12, -18, 0), (12, -18, 0)],
            3: [(-14, -18, -105), (0, -24, 0), (14, -18, 105)],
            4: [(-18, -12, -145), (-6, -20, -38), (6, -20, 38), (18, -12, 145)],
        }
        return patterns[self.gun_level]

    def difficulty_progress(self):
        return min(1.0, self.kills / DIFFICULTY_RAMP_KILLS)

    def current_spawn_window(self):
        progress = self.difficulty_progress()
        return (
            lerp(START_SPAWN_MIN, SPAWN_MIN, progress),
            lerp(START_SPAWN_MAX, SPAWN_MAX, progress),
        )

    def current_enemy_speed_range(self):
        progress = self.difficulty_progress()
        return (
            lerp(START_ENEMY_SPEED_MIN, END_ENEMY_SPEED_MIN, progress),
            lerp(START_ENEMY_SPEED_MAX, END_ENEMY_SPEED_MAX, progress),
        )

    def reset_game(self):
        self.score = 0
        self.lives = INITIAL_LIVES
        self.spawn_timer = 0.0
        self.fire_timer = 0.0
        self.rapid_level = 0
        self.speed_level = 0
        self.gun_level = 1
        self.kills = 0
        self.score_saved = False
        self.ship = Ship(WIDTH / 2, HEIGHT - 68)
        self.bullets = []
        self.enemies = []
        self.powerups = []
        self.particles = []
        self.refresh_hud()

    def start_game(self):
        self.reset_game()
        self.hide_overlay()
        self.running = True
        self.last_time = time.perf_counter()

    def game_over(self):
        self.running = False
        self.show_game_over_overlay()

    def on_key_press(self, event):
        key = event.keysym.lower()
        if key in {"w", "a", "s", "d"}:
            self.keys.add(key)
        if event.keysym == "space" and self.running:
            self.shoot()

    def on_key_release(self, event):
        key = event.keysym.lower()
        if key in self.keys:
            self.keys.remove(key)

    def shoot(self):
        if self.fire_timer > 0:
            return
        for offset_x, offset_y, velocity_x in self.current_gun_pattern():
            self.bullets.append(Bullet(self.ship.x + offset_x, self.ship.y + offset_y, dx=velocity_x))
        self.fire_timer = self.current_fire_cooldown()

    def spawn_enemy(self):
        scale = random.uniform(0.9, 1.35)
        animal = random.choice(list(PALETTES.keys()))
        speed_min, speed_max = self.current_enemy_speed_range()
        self.enemies.append(
            Enemy(
                x=random.uniform(58, WIDTH - 58),
                y=-48,
                width=44 * scale,
                height=34 * scale,
                speed=random.uniform(speed_min, speed_max),
                drift=random.uniform(-48, 48),
                drift_phase=random.uniform(0, math.tau),
                wing_phase=random.uniform(0, math.tau),
                animal=animal,
            )
        )

    def maybe_spawn_powerup(self, x, y):
        if random.random() > POWERUP_DROP_CHANCE:
            return
        kind = random.choices(["rapid", "speed", "guns"], weights=[0.4, 0.35, 0.25], k=1)[0]
        self.powerups.append(
            PowerUp(
                x=x,
                y=y,
                kind=kind,
                drift=random.uniform(-32, 32),
                phase=random.uniform(0, math.tau),
            )
        )

    def create_burst(self, x, y, color):
        for _ in range(14):
            lifespan = random.uniform(0.25, 0.55)
            self.particles.append(
                Particle(
                    x=x,
                    y=y,
                    dx=random.uniform(-120, 120),
                    dy=random.uniform(-120, 120),
                    life=lifespan,
                    max_life=lifespan,
                    color=color,
                )
            )

    def apply_powerup(self, powerup):
        if powerup.kind == "rapid":
            if self.rapid_level < MAX_RAPID_LEVEL:
                self.rapid_level += 1
            else:
                self.score += 15
        elif powerup.kind == "speed":
            if self.speed_level < MAX_SPEED_LEVEL:
                self.speed_level += 1
            else:
                self.score += 15
        elif powerup.kind == "guns":
            if self.gun_level < MAX_GUN_LEVEL:
                self.gun_level += 1
            else:
                self.score += 20

        self.refresh_hud()
        self.create_burst(powerup.x, powerup.y, POWERUP_COLORS[powerup.kind])

    def update(self, dt):
        for star in self.stars:
            star.y += star.speed * dt
            if star.y > HEIGHT + star.size:
                star.y = -star.size
                star.x = random.uniform(0, WIDTH)

        if not self.running:
            return

        dx = 0
        dy = 0
        if "a" in self.keys:
            dx -= 1
        if "d" in self.keys:
            dx += 1
        if "w" in self.keys:
            dy -= 1
        if "s" in self.keys:
            dy += 1

        magnitude = math.hypot(dx, dy) or 1
        ship_speed = self.current_ship_speed()
        self.ship.x += (dx / magnitude) * ship_speed * dt
        self.ship.y += (dy / magnitude) * ship_speed * dt
        self.ship.x = clamp(self.ship.x, 28, WIDTH - 28)
        self.ship.y = clamp(self.ship.y, LOWER_FLIGHT_LINE, HEIGHT - 28)

        self.fire_timer = max(0.0, self.fire_timer - dt)
        self.spawn_timer -= dt
        if self.spawn_timer <= 0:
            self.spawn_enemy()
            spawn_min, spawn_max = self.current_spawn_window()
            self.spawn_timer = random.uniform(spawn_min, spawn_max)

        active_bullets = []
        for bullet in self.bullets:
            bullet.x += bullet.dx * dt
            bullet.y -= bullet.speed * dt
            if bullet.y > -20 and -20 < bullet.x < WIDTH + 20:
                active_bullets.append(bullet)
        self.bullets = active_bullets

        active_enemies = []
        for enemy in self.enemies:
            enemy.y += enemy.speed * dt
            enemy.drift_phase += dt * 1.8
            enemy.wing_phase += dt * random.uniform(6, 9)
            enemy.x += math.sin(enemy.drift_phase) * enemy.drift * dt
            enemy.x = clamp(enemy.x, 48, WIDTH - 48)

            if enemy.y - enemy.height > HEIGHT:
                self.lives -= 1
                self.refresh_hud()
                self.create_burst(enemy.x, HEIGHT - 8, "#ff6b6b")
                if self.lives <= 0:
                    self.game_over()
                continue
            active_enemies.append(enemy)
        self.enemies = active_enemies

        survivors = []
        for enemy in self.enemies:
            destroyed = False
            for bullet in self.bullets:
                hit = abs(bullet.x - enemy.x) < enemy.width * 0.46 and abs(bullet.y - enemy.y) < enemy.height * 0.52
                if hit:
                    bullet.y = -999
                    destroyed = True
                    self.score += 10
                    self.kills += 1
                    self.refresh_hud()
                    self.create_burst(enemy.x, enemy.y, "#ffb703")
                    self.maybe_spawn_powerup(enemy.x, enemy.y)
                    break
            if not destroyed:
                survivors.append(enemy)
        self.enemies = survivors
        self.bullets = [bullet for bullet in self.bullets if bullet.y > -100]

        ship_survivors = []
        for enemy in self.enemies:
            hit = abs(enemy.x - self.ship.x) < enemy.width * 0.38 + self.ship.radius and abs(enemy.y - self.ship.y) < enemy.height * 0.38 + self.ship.radius
            if not hit:
                ship_survivors.append(enemy)
                continue
            self.lives -= 1
            self.refresh_hud()
            self.create_burst(enemy.x, enemy.y, "#75e6ff")
            self.create_burst(self.ship.x, self.ship.y, "#ffffff")
            if self.lives <= 0:
                self.game_over()
        self.enemies = ship_survivors

        active_powerups = []
        for powerup in self.powerups:
            powerup.y += powerup.speed * dt
            powerup.phase += dt * 3.2
            powerup.x += math.sin(powerup.phase) * powerup.drift * dt
            powerup.x = clamp(powerup.x, 22, WIDTH - 22)

            if powerup.y - powerup.size > HEIGHT:
                continue

            collected = (
                abs(powerup.x - self.ship.x) < powerup.size + self.ship.radius
                and abs(powerup.y - self.ship.y) < powerup.size + self.ship.radius
            )
            if collected:
                self.apply_powerup(powerup)
                continue

            active_powerups.append(powerup)
        self.powerups = active_powerups

        active_particles = []
        for particle in self.particles:
            particle.x += particle.dx * dt
            particle.y += particle.dy * dt
            particle.life -= dt
            if particle.life > 0:
                active_particles.append(particle)
        self.particles = active_particles

    def draw(self):
        self.canvas.delete("draw")
        self.canvas.create_rectangle(0, 0, WIDTH, HEIGHT, fill="#020710", outline="", tags="draw")
        self.canvas.create_rectangle(0, 0, WIDTH, HEIGHT * 0.45, fill="#08162b", outline="", tags="draw")
        self.canvas.create_rectangle(0, LOWER_FLIGHT_LINE, WIDTH, HEIGHT, fill="#0a1d31", outline="", stipple="gray25", tags="draw")

        for star in self.stars:
            color = f"#{star.alpha:02x}{star.alpha:02x}{star.alpha:02x}"
            self.canvas.create_oval(star.x - star.size, star.y - star.size, star.x + star.size, star.y + star.size, fill=color, outline="", tags="draw")

        self.canvas.create_line(0, LOWER_FLIGHT_LINE, WIDTH, LOWER_FLIGHT_LINE, fill="#66d9ff", dash=(8, 8), width=2, tags="draw")

        for enemy in self.enemies:
            self.draw_enemy(enemy)

        for particle in self.particles:
            radius = 2.5
            self.canvas.create_oval(
                particle.x - radius,
                particle.y - radius,
                particle.x + radius,
                particle.y + radius,
                fill=particle.color,
                outline="",
                tags="draw",
            )

        for powerup in self.powerups:
            self.draw_powerup(powerup)

        for bullet in self.bullets:
            self.canvas.create_rectangle(bullet.x - 1.5, bullet.y, bullet.x + 1.5, bullet.y + 20, fill="#ffe66d", outline="", tags="draw")
            self.canvas.create_oval(
                bullet.x - bullet.radius,
                bullet.y - bullet.radius,
                bullet.x + bullet.radius,
                bullet.y + bullet.radius,
                fill="#ffe66d",
                outline="",
                tags="draw",
            )

        self.draw_ship()

    def draw_ship(self):
        pulse = 10 + math.sin(time.perf_counter() * 18) * 4
        points = [
            self.ship.x,
            self.ship.y - 24,
            self.ship.x + 16,
            self.ship.y + 18,
            self.ship.x,
            self.ship.y + 10,
            self.ship.x - 16,
            self.ship.y + 18,
        ]
        self.canvas.create_polygon(points, fill="#b8f7ff", outline="#d9fbff", width=2, tags="draw")
        cockpit = [
            self.ship.x,
            self.ship.y - 12,
            self.ship.x + 5,
            self.ship.y + 6,
            self.ship.x,
            self.ship.y + 2,
            self.ship.x - 5,
            self.ship.y + 6,
        ]
        self.canvas.create_polygon(cockpit, fill="#ffb703", outline="", tags="draw")

        if self.gun_level >= 2:
            for offset in (-12, 12):
                self.canvas.create_rectangle(
                    self.ship.x + offset - 3,
                    self.ship.y - 6,
                    self.ship.x + offset + 3,
                    self.ship.y + 12,
                    fill="#7ddaff",
                    outline="",
                    tags="draw",
                )

        if self.gun_level >= 4:
            for offset in (-18, 18):
                self.canvas.create_rectangle(
                    self.ship.x + offset - 2,
                    self.ship.y - 2,
                    self.ship.x + offset + 2,
                    self.ship.y + 12,
                    fill="#ffe66d",
                    outline="",
                    tags="draw",
                )

        flame = [
            self.ship.x - 7,
            self.ship.y + 15,
            self.ship.x,
            self.ship.y + 20 + pulse,
            self.ship.x + 7,
            self.ship.y + 15,
        ]
        self.canvas.create_polygon(flame, fill="#fb8500", outline="", tags="draw")

    def draw_powerup(self, powerup):
        fill = POWERUP_COLORS[powerup.kind]
        label = {"rapid": "R", "speed": "S", "guns": "G"}[powerup.kind]
        size = powerup.size

        self.canvas.create_oval(
            powerup.x - size,
            powerup.y - size,
            powerup.x + size,
            powerup.y + size,
            fill="",
            outline=fill,
            width=2,
            tags="draw",
        )
        self.canvas.create_polygon(
            powerup.x,
            powerup.y - size,
            powerup.x + size,
            powerup.y,
            powerup.x,
            powerup.y + size,
            powerup.x - size,
            powerup.y,
            fill=fill,
            outline="",
            tags="draw",
        )
        self.canvas.create_text(
            powerup.x,
            powerup.y + 1,
            text=label,
            fill="#08162b",
            font=("Arial", 10, "bold"),
            tags="draw",
        )

    def draw_enemy(self, enemy):
        wing_swing = math.sin(enemy.wing_phase) * enemy.height * 0.22
        left_wing_radius = max(4, enemy.height * 0.18 + wing_swing)
        right_wing_radius = max(4, enemy.height * 0.18 - wing_swing)
        wing_fill, body_fill, face_fill = PALETTES[enemy.animal]

        self.canvas.create_oval(
            enemy.x - enemy.width * 0.97,
            enemy.y - left_wing_radius - 2,
            enemy.x - enemy.width * 0.07,
            enemy.y + left_wing_radius - 2,
            fill=wing_fill,
            outline="",
            tags="draw",
        )
        self.canvas.create_oval(
            enemy.x + enemy.width * 0.07,
            enemy.y - right_wing_radius - 2,
            enemy.x + enemy.width * 0.97,
            enemy.y + right_wing_radius - 2,
            fill=wing_fill,
            outline="",
            tags="draw",
        )
        self.canvas.create_oval(
            enemy.x - enemy.width * 0.3,
            enemy.y - enemy.height * 0.46,
            enemy.x + enemy.width * 0.3,
            enemy.y + enemy.height * 0.46,
            fill=body_fill,
            outline="",
            tags="draw",
        )
        self.canvas.create_oval(
            enemy.x - enemy.width * 0.22,
            enemy.y - enemy.height * 0.26,
            enemy.x + enemy.width * 0.22,
            enemy.y + enemy.height * 0.1,
            fill=face_fill,
            outline="",
            tags="draw",
        )
        eye_r = enemy.width * 0.03
        for offset in (-enemy.width * 0.12, enemy.width * 0.12):
            self.canvas.create_oval(
                enemy.x + offset - eye_r,
                enemy.y - enemy.height * 0.04 - eye_r,
                enemy.x + offset + eye_r,
                enemy.y - enemy.height * 0.04 + eye_r,
                fill="#14213d",
                outline="",
                tags="draw",
            )
        self.canvas.create_line(
            enemy.x - enemy.width * 0.12,
            enemy.y + enemy.height * 0.44,
            enemy.x - enemy.width * 0.18,
            enemy.y + enemy.height * 0.7,
            fill=wing_fill,
            width=2,
            tags="draw",
        )
        self.canvas.create_line(
            enemy.x + enemy.width * 0.08,
            enemy.y + enemy.height * 0.44,
            enemy.x + enemy.width * 0.18,
            enemy.y + enemy.height * 0.7,
            fill=wing_fill,
            width=2,
            tags="draw",
        )

    def tick(self):
        now = time.perf_counter()
        dt = min(now - self.last_time, 0.033)
        self.last_time = now
        self.update(dt)
        self.draw()
        self.root.after(16, self.tick)

    def run(self):
        self.tick()
        self.root.mainloop()


if __name__ == "__main__":
    SpaceBlasterApp().run()
