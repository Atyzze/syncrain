// Anti burn-in motion, all derived from the shared clock so every screen stays in sync: worked out
// once a corner (cells.vert, flakes.vert), not once a pixel.
uniform float uSpinCph;      // logo revolutions per hour (0: still)
uniform float uDrift;        // slow orbit of the logo, or pan of an image, in screen heights
uniform int uHasLogo;
uniform float uLogoSize;
uniform sampler2D uLogo;

// slow Lissajous orbit (7 and 5 cycles per hour), in screen heights
vec2 driftOffset() {
    return uDrift * vec2(sin(6.2831853 * cyclesPerHour(7.0)), sin(6.2831853 * (cyclesPerHour(5.0) + 0.21)));
}
vec4 logoTurn() { return vec4(driftOffset(), hueTurn(cyclesPerHour(uSpinCph))); }
float logoLod(float height) {
    return max(0.0, log2(float(textureSize(uLogo, 0).x) / (uLogoSize * height * 1.5)));
}
// the circle the logo's square turns in: does anything within `reach` pixels of `p` touch it?
bool nearLogo(vec2 p, float reach, vec2 res) {
    return uHasLogo == 1 && distance(p, 0.5 * res + driftOffset() * res.y) <= uLogoSize * res.y * 1.0607 + reach;
}
