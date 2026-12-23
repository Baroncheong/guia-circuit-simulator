// JavaScript copy of guia/sim.py. tests/test_parity.py checks both give the same lap time.
const G = 9.81, V_MAX = 120;

function simulate(track, car, rho = 1.2) {
  const { kappa, slope, ds } = track, n = kappa.length, q = rho / 2, m = car.mass;
  const grip = v => {
    const load = m * G + q * car.cla * v * v;
    return [Math.max(car.mu * (1 - car.load_sens * (load / 4 - 3000) / 1000), 0.3) * load, load];
  };
  // 1. corner limit
  const corner = kappa.map(k => {
    let lo = 3, hi = V_MAX;
    for (let i = 0; i < 26; i++) {
      const v = (lo + hi) / 2;
      if (m * v * v * Math.abs(k) <= grip(v)[0]) lo = v; else hi = v;
    }
    return lo;
  });
  const start = corner.indexOf(Math.min(...corner)), v = [...corner];
  const forces = i => {
    const u = v[i], [f, load] = grip(u);
    const spare = Math.sqrt(Math.max(1 - (m * u * u * kappa[i] / f) ** 2, 0));
    return [u, f * spare, q * car.cda * u * u + car.c_roll * load];
  };
  // 2. forward: accelerate
  for (let k = 0; k < n; k++) {
    const i = (start + k) % n, j = (i + 1) % n, [u, f, drag] = forces(i);
    const a = (Math.min(car.power / u, car.traction * f) - drag) / m - G * slope[i];
    v[j] = Math.min(corner[j], Math.sqrt(Math.max(u * u + 2 * a * ds[i], 9)));
  }
  // 3. backward: brake
  for (let k = 0; k < n; k++) {
    const i = (start - k + n) % n, j = (i - 1 + n) % n, [u, f, drag] = forces(i);
    const a = (car.braking * f + drag) / m + G * slope[j];
    v[j] = Math.min(v[j], Math.sqrt(u * u + 2 * Math.max(a, 0) * ds[j]));
  }
  const t = [0];
  for (let i = 0; i < n; i++) t.push(t[i] + 2 * ds[i] / (v[i] + v[(i + 1) % n]));
  return { v, t, time: t[n] };
}

if (typeof module !== "undefined") module.exports = { simulate };
