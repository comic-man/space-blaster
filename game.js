const canvas = document.getElementById("game");
const ctx = canvas.getContext("2d");

const scoreEl = document.getElementById("score");
const livesEl = document.getElementById("lives");
const overlayEl = document.getElementById("overlay");
const overlayTitleEl = document.getElementById("overlay-title");
const overlayTextEl = document.getElementById("overlay-text");
const startButton = document.getElementById("start-button");
const highScoreList = document.getElementById("high-scores");
const scoreStorageKey = "space-blaster-high-scores";
const maxHighScores = 8;
let highScores = readHighScores();

const state = {
  running: false,
  score: 0,
  lives: 3,
  keys: new Set(),
  stars: [],
  bullets: [],
  enemies: [],
  particles: [],
  ship: null,
  spawnTimer: 0,
  fireTimer: 0,
  lastFrame: 0,
};

const WORLD = {
  width: canvas.width,
  height: canvas.height,
  lowerFlightLine: canvas.height * 0.58,
};

function randomRange(min, max) {
  return Math.random() * (max - min) + min;
}

function clamp(value, min, max) {
  return Math.max(min, Math.min(max, value));
}

function initializeStars() {
  state.stars = Array.from({ length: 90 }, () => ({
    x: Math.random() * WORLD.width,
    y: Math.random() * WORLD.height,
    size: randomRange(1, 3),
    speed: randomRange(12, 34),
    alpha: randomRange(0.25, 0.8),
  }));
}

function resetGame() {
  state.score = 0;
  state.lives = 3;
  state.bullets = [];
  state.enemies = [];
  state.particles = [];
  state.spawnTimer = 0;
  state.fireTimer = 0;
  state.ship = {
    x: WORLD.width / 2,
    y: WORLD.height - 68,
    radius: 18,
    speed: 330,
  };
  updateHud();
}

function startGame() {
  resetGame();
  state.running = true;
  overlayEl.hidden = true;
}

function endGame() {
  state.running = false;
  saveHighScore(state.score);
  overlayTitleEl.textContent = "Game Over";
  overlayTextEl.textContent = `Your score: ${state.score}. Press start to fly again.`;
  startButton.textContent = "Play Again?";
  overlayEl.hidden = false;
  startButton.focus();
}

function readHighScores() {
  try {
    const scores = JSON.parse(localStorage.getItem(scoreStorageKey));
    return Array.isArray(scores)
      ? scores.filter((score) => Number.isSafeInteger(score) && score > 0)
          .sort((a, b) => b - a).slice(0, maxHighScores)
      : [];
  } catch {
    return [];
  }
}

function saveHighScore(score) {
  if (score <= 0) return;

  highScores = [...highScores, score].sort((a, b) => b - a).slice(0, maxHighScores);
  try {
    localStorage.setItem(scoreStorageKey, JSON.stringify(highScores));
  } catch {
    // Keep scores available for this session when storage is blocked.
  }
  renderHighScores();
}

function renderHighScores() {
  highScoreList.replaceChildren(...highScores.map((score) => {
    const item = document.createElement("li");
    item.textContent = score.toLocaleString();
    return item;
  }));
  document.getElementById("high-scores-empty").hidden = highScores.length > 0;
}

function updateHud() {
  scoreEl.textContent = String(state.score);
  livesEl.textContent = String(state.lives);
}

function spawnEnemy() {
  const scale = randomRange(0.9, 1.35);
  const typeRoll = Math.floor(Math.random() * 3);
  const animal =
    typeRoll === 0 ? "mothcat" : typeRoll === 1 ? "batbunny" : "owlfox";

  state.enemies.push({
    x: randomRange(58, WORLD.width - 58),
    y: -48,
    width: 44 * scale,
    height: 34 * scale,
    speed: randomRange(92, 168),
    drift: randomRange(-48, 48),
    driftPhase: Math.random() * Math.PI * 2,
    wingPhase: Math.random() * Math.PI * 2,
    animal,
    hue: randomRange(0, 360),
  });
}

function createBurst(x, y, color) {
  for (let i = 0; i < 14; i += 1) {
    state.particles.push({
      x,
      y,
      dx: randomRange(-120, 120),
      dy: randomRange(-120, 120),
      life: randomRange(0.25, 0.55),
      maxLife: randomRange(0.25, 0.55),
      color,
    });
  }
}

function shoot() {
  if (state.fireTimer > 0 || !state.ship) {
    return;
  }

  state.bullets.push({
    x: state.ship.x,
    y: state.ship.y - 24,
    radius: 4,
    speed: 460,
  });
  state.fireTimer = 0.18;
}

function handleInput(dt) {
  if (!state.ship) {
    return;
  }

  let dx = 0;
  let dy = 0;

  if (state.keys.has("a")) {
    dx -= 1;
  }
  if (state.keys.has("d")) {
    dx += 1;
  }
  if (state.keys.has("w")) {
    dy -= 1;
  }
  if (state.keys.has("s")) {
    dy += 1;
  }

  const magnitude = Math.hypot(dx, dy) || 1;
  state.ship.x += (dx / magnitude) * state.ship.speed * dt;
  state.ship.y += (dy / magnitude) * state.ship.speed * dt;

  state.ship.x = clamp(state.ship.x, 28, WORLD.width - 28);
  state.ship.y = clamp(state.ship.y, WORLD.lowerFlightLine, WORLD.height - 28);
}

function updateStars(dt) {
  for (const star of state.stars) {
    star.y += star.speed * dt;
    if (star.y > WORLD.height + star.size) {
      star.y = -star.size;
      star.x = Math.random() * WORLD.width;
    }
  }
}

function updateBullets(dt) {
  state.bullets = state.bullets.filter((bullet) => {
    bullet.y -= bullet.speed * dt;
    return bullet.y > -20;
  });
}

function updateEnemies(dt) {
  state.enemies = state.enemies.filter((enemy) => {
    enemy.y += enemy.speed * dt;
    enemy.driftPhase += dt * 1.8;
    enemy.wingPhase += dt * randomRange(6, 9);
    enemy.x += Math.sin(enemy.driftPhase) * enemy.drift * dt;

    if (enemy.y - enemy.height > WORLD.height) {
      state.lives -= 1;
      updateHud();
      createBurst(enemy.x, WORLD.height - 8, "255,107,107");
      if (state.lives <= 0) {
        endGame();
      }
      return false;
    }

    return true;
  });
}

function updateParticles(dt) {
  state.particles = state.particles.filter((particle) => {
    particle.x += particle.dx * dt;
    particle.y += particle.dy * dt;
    particle.life -= dt;
    return particle.life > 0;
  });
}

function collideBulletsAndEnemies() {
  const survivors = [];

  for (const enemy of state.enemies) {
    let destroyed = false;

    for (const bullet of state.bullets) {
      const hit =
        Math.abs(bullet.x - enemy.x) < enemy.width * 0.46 &&
        Math.abs(bullet.y - enemy.y) < enemy.height * 0.52;

      if (hit) {
        bullet.y = -999;
        destroyed = true;
        state.score += 10;
        updateHud();
        createBurst(enemy.x, enemy.y, "255,183,3");
        break;
      }
    }

    if (!destroyed) {
      survivors.push(enemy);
    }
  }

  state.enemies = survivors;
  state.bullets = state.bullets.filter((bullet) => bullet.y > -100);
}

function collideShipAndEnemies() {
  if (!state.ship) {
    return;
  }

  state.enemies = state.enemies.filter((enemy) => {
    const hit =
      Math.abs(enemy.x - state.ship.x) < enemy.width * 0.38 + state.ship.radius &&
      Math.abs(enemy.y - state.ship.y) < enemy.height * 0.38 + state.ship.radius;

    if (!hit) {
      return true;
    }

    state.lives -= 1;
    updateHud();
    createBurst(enemy.x, enemy.y, "117,230,255");
    createBurst(state.ship.x, state.ship.y, "255,255,255");

    if (state.lives <= 0) {
      endGame();
    }

    return false;
  });
}

function update(dt) {
  updateStars(dt);

  if (!state.running) {
    return;
  }

  handleInput(dt);
  updateBullets(dt);
  updateEnemies(dt);
  updateParticles(dt);
  collideBulletsAndEnemies();
  collideShipAndEnemies();

  state.spawnTimer -= dt;
  state.fireTimer -= dt;

  if (state.spawnTimer <= 0) {
    spawnEnemy();
    state.spawnTimer = randomRange(0.45, 0.9);
  }
}

function drawBackground() {
  const gradient = ctx.createLinearGradient(0, 0, 0, WORLD.height);
  gradient.addColorStop(0, "#08162b");
  gradient.addColorStop(1, "#020710");
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, WORLD.width, WORLD.height);

  for (const star of state.stars) {
    ctx.fillStyle = `rgba(255,255,255,${star.alpha})`;
    ctx.beginPath();
    ctx.arc(star.x, star.y, star.size, 0, Math.PI * 2);
    ctx.fill();
  }

  ctx.fillStyle = "rgba(85, 185, 255, 0.08)";
  ctx.fillRect(0, WORLD.lowerFlightLine, WORLD.width, WORLD.height - WORLD.lowerFlightLine);
}

function drawShip() {
  if (!state.ship) {
    return;
  }

  ctx.save();
  ctx.translate(state.ship.x, state.ship.y);

  ctx.fillStyle = "#b8f7ff";
  ctx.beginPath();
  ctx.moveTo(0, -24);
  ctx.lineTo(16, 18);
  ctx.lineTo(0, 10);
  ctx.lineTo(-16, 18);
  ctx.closePath();
  ctx.fill();

  ctx.fillStyle = "#ffb703";
  ctx.beginPath();
  ctx.moveTo(0, -12);
  ctx.lineTo(5, 6);
  ctx.lineTo(0, 2);
  ctx.lineTo(-5, 6);
  ctx.closePath();
  ctx.fill();

  const thrusterPulse = 10 + Math.sin(performance.now() / 60) * 4;
  ctx.fillStyle = "rgba(251,133,0,0.9)";
  ctx.beginPath();
  ctx.moveTo(-7, 15);
  ctx.lineTo(0, thrusterPulse + 20);
  ctx.lineTo(7, 15);
  ctx.closePath();
  ctx.fill();

  ctx.restore();
}

function drawBullets() {
  for (const bullet of state.bullets) {
    ctx.fillStyle = "#ffe66d";
    ctx.beginPath();
    ctx.arc(bullet.x, bullet.y, bullet.radius, 0, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = "rgba(255, 230, 109, 0.35)";
    ctx.fillRect(bullet.x - 1.5, bullet.y, 3, 20);
  }
}

function drawEnemy(enemy) {
  const wingSwing = Math.sin(enemy.wingPhase) * enemy.height * 0.22;
  const leftWingRadiusY = Math.max(4, enemy.height * 0.18 + wingSwing);
  const rightWingRadiusY = Math.max(4, enemy.height * 0.18 - wingSwing);
  const palette =
    enemy.animal === "mothcat"
      ? ["#ff8fab", "#ffd6a5", "#fdfcdc"]
      : enemy.animal === "batbunny"
        ? ["#c77dff", "#80ed99", "#e9ecef"]
        : ["#90e0ef", "#ffafcc", "#fde4cf"];

  ctx.save();
  ctx.translate(enemy.x, enemy.y);

  ctx.fillStyle = palette[0];
  ctx.beginPath();
  ctx.ellipse(-enemy.width * 0.52, -2, enemy.width * 0.45, leftWingRadiusY, -0.3, 0, Math.PI * 2);
  ctx.ellipse(enemy.width * 0.52, -2, enemy.width * 0.45, rightWingRadiusY, 0.3, 0, Math.PI * 2);
  ctx.fill();

  ctx.fillStyle = palette[1];
  ctx.beginPath();
  ctx.ellipse(0, 0, enemy.width * 0.3, enemy.height * 0.46, 0, 0, Math.PI * 2);
  ctx.fill();

  ctx.fillStyle = palette[2];
  ctx.beginPath();
  ctx.arc(-enemy.width * 0.13, -enemy.height * 0.08, enemy.width * 0.08, 0, Math.PI * 2);
  ctx.arc(enemy.width * 0.13, -enemy.height * 0.08, enemy.width * 0.08, 0, Math.PI * 2);
  ctx.fill();

  ctx.strokeStyle = "#14213d";
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(-enemy.width * 0.12, -enemy.height * 0.14);
  ctx.lineTo(-enemy.width * 0.04, -enemy.height * 0.04);
  ctx.moveTo(enemy.width * 0.12, -enemy.height * 0.14);
  ctx.lineTo(enemy.width * 0.04, -enemy.height * 0.04);
  ctx.stroke();

  ctx.fillStyle = "#14213d";
  ctx.beginPath();
  ctx.arc(-enemy.width * 0.12, -enemy.height * 0.04, enemy.width * 0.03, 0, Math.PI * 2);
  ctx.arc(enemy.width * 0.12, -enemy.height * 0.04, enemy.width * 0.03, 0, Math.PI * 2);
  ctx.fill();

  ctx.strokeStyle = palette[0];
  ctx.beginPath();
  ctx.moveTo(-enemy.width * 0.08, enemy.height * 0.44);
  ctx.lineTo(-enemy.width * 0.18, enemy.height * 0.7);
  ctx.moveTo(enemy.width * 0.08, enemy.height * 0.44);
  ctx.lineTo(enemy.width * 0.18, enemy.height * 0.7);
  ctx.stroke();

  ctx.restore();
}

function drawParticles() {
  for (const particle of state.particles) {
    const alpha = particle.life / particle.maxLife;
    ctx.fillStyle = `rgba(${particle.color}, ${alpha})`;
    ctx.beginPath();
    ctx.arc(particle.x, particle.y, 2.5, 0, Math.PI * 2);
    ctx.fill();
  }
}

function drawFlightBoundary() {
  ctx.strokeStyle = "rgba(117, 230, 255, 0.24)";
  ctx.setLineDash([10, 10]);
  ctx.beginPath();
  ctx.moveTo(0, WORLD.lowerFlightLine);
  ctx.lineTo(WORLD.width, WORLD.lowerFlightLine);
  ctx.stroke();
  ctx.setLineDash([]);
}

function render() {
  drawBackground();
  drawFlightBoundary();

  for (const enemy of state.enemies) {
    drawEnemy(enemy);
  }

  drawParticles();
  drawBullets();
  drawShip();
}

function frame(timestamp) {
  if (!state.lastFrame) {
    state.lastFrame = timestamp;
  }

  const dt = Math.min((timestamp - state.lastFrame) / 1000, 0.033);
  state.lastFrame = timestamp;

  update(dt);
  render();
  requestAnimationFrame(frame);
}

window.addEventListener("keydown", (event) => {
  if (!state.running) return;
  const key = event.key.toLowerCase();

  if (["w", "a", "s", "d", " "].includes(key) || event.code === "Space") {
    event.preventDefault();
  }

  if (["w", "a", "s", "d"].includes(key)) {
    state.keys.add(key);
  }

  if (event.code === "Space" && state.running) {
    shoot();
  }
});

window.addEventListener("keyup", (event) => {
  const key = event.key.toLowerCase();
  if (["w", "a", "s", "d"].includes(key)) {
    state.keys.delete(key);
  }
});

window.addEventListener("blur", () => state.keys.clear());

startButton.addEventListener("click", () => {
  overlayTitleEl.textContent = "Launch Run";
  overlayTextEl.textContent =
    "Hold the lower flight lane, dodge incoming sky-beasts, and blast them before they reach you.";
  startButton.textContent = "Start Game";
  startGame();
});

initializeStars();
resetGame();
renderHighScores();
render();
requestAnimationFrame(frame);



