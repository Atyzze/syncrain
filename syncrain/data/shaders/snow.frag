// Pass 7 (full resolution, added to the frame): one snowflake in its square (flakes.vert). A layer
// behind the rain is dimmed by the veil and hidden by the logo; the front one is over everything.
//#include common
//#include place
uniform vec4 uSnowA[4];              // cell, speed, density, brightness
uniform vec4 uSnowB[4];              // radius min, radius max, sway, star
uniform vec4 uSnowC[4];              // colour, front (1: drawn over everything)
flat in vec4 vFlake;
flat in ivec2 vLayer;
flat in float vReach;
out vec4 oColor;

float segDist(vec2 p, vec2 a, vec2 b) {
    vec2 pa = p - a, ba = b - a;
    return length(pa - ba * clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0));
}

// Six-fold ice crystal: main arms with two pairs of side branches. p is relative to the centre.
float crystal(vec2 p, float rad, float spin, float aa) {
    float r = length(p);
    // 60-degree sectors; atan(0, 0) is undefined, and at the very centre the core covers it anyway
    float a = mod(atan(p.y, r > 0.0 ? p.x : 1.0) + spin, 1.0471976);
    a = min(a, 1.0471976 - a);                           // angle to the nearest arm (mirror fold)
    vec2 q = r * vec2(cos(a), sin(a));                   // arm along +x
    vec2 dir = vec2(0.5, 0.8660254);                     // branches leave the arm at 60 degrees
    float d = segDist(q, vec2(0.0), vec2(rad, 0.0));
    d = min(d, segDist(q, vec2(rad * 0.42, 0.0), vec2(rad * 0.42, 0.0) + dir * rad * 0.32));
    d = min(d, segDist(q, vec2(rad * 0.70, 0.0), vec2(rad * 0.70, 0.0) + dir * rad * 0.20));
    float w = max(rad * 0.05, aa * 0.6);
    float shape = 1.0 - smoothstep(w - aa * 0.5, w + aa * 0.5, d);
    float core = 1.0 - smoothstep(rad * 0.13 - aa * 0.5, rad * 0.13 + aa * 0.5, r);
    return max(shape, core);
}

void main() {
    oColor = vec4(0.0);
    vec2 px = screenPixel();
    float u = uRes.y / 1080.0, aa = 1.0 / u, rad = vFlake.z;     // aa: one screen pixel, in units
    vec2 d = (px - vFlake.xy) / u;
    float dist = length(d);
    // read before any pixel leaves: the picture mask has mip levels, chosen from the pixels beside
    float m = uHasMask == 1 ? maskAt(pictureAt(px)) : 0.0;
    if (dist > vReach) return;
    vec4 Bv = uSnowB[vLayer.x], C = uSnowC[vLayer.x];
    float inten;
    if (Bv.w > 0.5 && rad > 3.0) {           // ice crystal; front flakes slightly out of focus
        inten = crystal(d, rad, vFlake.w, aa * (C.w > 0.5 ? 2.2 : 1.0))
              + 0.22 * exp(-dist * dist / (0.72 * rad * rad));
    } else {
        // smoothstep's edges in order (the other way round is undefined), and turned over
        inten = 1.0 - smoothstep(rad * 0.2, rad + aa * 0.5, dist) + 0.25 * exp(-dist * dist / (4.0 * rad * rad));
    }
    if (C.w < 0.5) {
        float rainK = 1.0 - m;
        if (vLayer.y == 1) {
            vec2 luv = logoFrame(px) / logoSide() + 0.5;
            if (inLogo(luv)) {
                inten *= 1.0 - textureLod(uLogo, luv, vLogoLod).a;
                rainK *= 1.0 - logoMaskAt(luv);
            }
        }
        inten *= veil(fieldAt(gridAt(px)).r, rainK);
    }
    oColor = vec4(C.rgb * uSnowA[vLayer.x].w * inten, 0.0);
}
