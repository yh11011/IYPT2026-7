# Dzhanibekov Effect 3D Simulator

An interactive, browser-based visualization of torque-free asymmetric rigid-body rotation, the intermediate axis theorem, and the Dzhanibekov effect.

Live site: <https://dzhanibekov.nex11.me/>

The interface is written in Traditional Chinese and includes:

- T-handle, tennis-racket, and asymmetric-block models
- Adjustable principal moments of inertia and initial angular velocity
- Stable- and intermediate-axis experiment presets
- Body-frame angular-velocity graph and conserved-quantity displays
- Optional free-fall/toss visualization

## Run locally

No build step is required. Start any static HTTP server from the project directory:

```bash
python3 -m http.server 4173
```

Then open <http://localhost:4173>.

## Technical notes

The simulation integrates Euler's torque-free rigid-body equations with a fourth-order Runge–Kutta method. The visualization uses Three.js and Tailwind CSS loaded from public CDNs, so an internet connection is required for those dependencies.

## Origin

The initial standalone Canvas application was generated in a publicly shared Google Gemini conversation and exported for use as part of a research report. Gemini-specific runtime bridge scripts were excluded from this standalone version.

## Deployment

GitHub Pages deployment is configured in `.github/workflows/pages.yml`. The `deploy/` directory also contains the systemd unit templates used by the independent Cloudflare Tunnel deployment.
