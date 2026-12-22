// Pass 7: a square around every snowflake on the screen, so only the pixels at a flake pay for the
// snow: few have one, and looking for it in every layer costs more than the rest of a pixel.
//#include common
//#include motion
uniform vec2 uRes;
uniform vec4 uSnowA[4];              // cell (power of two), speed (whole units/s), density, brightness
uniform vec4 uSnowB[4];              // radius min, radius max, sway, star
uniform vec4 uFlakes[4];             // each layer's cells across and down this screen, and the squares up to its end
flat out vec4 vFlake;                // centre (pixels), radius (units), turn
flat out ivec2 vLayer;               // the layer, and 1 where the logo may be
flat out float vReach;               // how far its light goes (units)
flat out vec4 vTurn;
flat out float vLogoLod;

// Units are 1/1080 of the screen height so flakes look the same at any resolution. The fall offset is
// kept in wrapping 32-bit integers so it stays exact forever; with power-of-two cells the cell index
// stays consistent across the wrap.
void main() {
    int n = gl_VertexID / 6, k = gl_VertexID % 6, i = 0;
    while (i < 3 && n >= int(uFlakes[i].z)) i++;
    if (i > 0) n -= int(uFlakes[i - 1].z);
    int across = max(1, int(uFlakes[i].x));
    vec2 corner = vec2(k == 1 || k == 2 || k == 4 ? 1.0 : -1.0, k == 2 || k == 4 || k == 5 ? 1.0 : -1.0);
    vec4 A = uSnowA[i], Bv = uSnowB[i];
    uint S = max(1u, uint(A.x)), li = uint(i);
    float side = float(S), u = uRes.y / 1080.0;

    // the cell at the screen's top left corner, then n cells on: ii across, jj down
    float left = 16384.0 - Bv.z * sin(6.2831853 * (cyclesPerHour(float(23 + 17 * i)) + 0.37 * float(i)));  // gusts
    float vf = A.y * uFrac;
    uint D = uint(A.y) * uSec + uint(floor(vf));
    uint ii = uint(floor(left / side)) + uint(n % across);
    // round after the last row that fits 32 bits, as the fall offset itself goes round
    uint jj = ((0u - D - 1u) / S + uint(n / across)) & (0xffffffffu / S);

    vFlake = vec4(0.0);
    vLayer = ivec2(i, 0);
    vReach = 0.0;
    vTurn = logoTurn();
    vLogoLod = logoLod(uRes.y);
    gl_Position = vec4(2.0, 2.0, 2.0, 1.0);              // no flake in this cell: off the screen
    if (U(H(ii, jj, li, 60u)) >= A.z) return;

    float rad = mix(Bv.x, Bv.y, U(H(ii, jj, li, 61u)));
    float margin = rad * 2.0 + 3.0;
    float wob = min(margin * 0.6, side * 0.1);
    float room = max(0.0, side - 2.0 * (margin + wob));
    vec2 c = vec2(margin + wob, margin) + vec2(U(H(ii, jj, li, 62u)) * room, U(H(ii, jj, li, 63u)) * (side - 2.0 * margin));
    c.x += wob * sin(6.2831853 * (cyclesPerHour(float(20u + H(ii, jj, li, 64u) % 60u)) + U(H(ii, jj, li, 65u))));
    // the cell's own corner on the screen: whole units down, exact in integers, then the fraction
    vec2 at = c + vec2(float(ii) * side - left, float(int(jj * S + D)) + fract(vf));
    float turn = Bv.w > 0.5 && rad > 3.0                 // an ice crystal turns slowly
               ? 6.2831853 * (cyclesPerHour(float(4u + H(ii, jj, li, 66u) % 14u)) + U(H(ii, jj, li, 67u))) : 0.0;
    vFlake = vec4(at * u, rad, turn);
    vLayer.y = nearLogo(at * u, margin * u, uRes) ? 1 : 0;
    vReach = margin;
    vec2 p = (at + corner * margin) * u / uRes;
    gl_Position = vec4(p.x * 2.0 - 1.0, 1.0 - p.y * 2.0, 0.0, 1.0);
}
