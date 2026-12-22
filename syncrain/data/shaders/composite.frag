// Pass 6 (full resolution): background, veil, glyphs, bloom, logo. Drawn cell by cell (cells.vert);
// the snow is added over it (pass 7, snow.frag).
//#include common
//#include place
uniform sampler2D uBloom, uBg, uAtlas;
uniform int uAtlasRows;
uniform int uBgMode;                 // 0: procedural gradient, 1: image
uniform vec3 bgTop, bgBot;
uniform float bgVignette;
uniform float uBgGamma, uBgGain;     // background tone: the image's curve (not under the mask), or the gradient's level
uniform vec3 cLogoGlow;
uniform vec4 uLogoTint;              // one colour over the logo's own (a = 1), and its glow; a = 0: its own
uniform float uBloomK, uLogoGlowK;
uniform float uLogoHueCph;           // logo rainbow cycles per hour (0: original colours)
uniform float uRainHueCph;           // whole-rain colour cycles per hour (0: the colours stay)
flat in vec3 vCentre, vGlyph, vGlow;
flat in vec4 vSlot;
flat in ivec3 vCell;
flat in vec2 vHue;
out vec4 oColor;

vec3 hsv2rgb(vec3 c) {
    vec3 p = abs(fract(c.xxx + vec3(0.0, 2.0 / 3.0, 1.0 / 3.0)) * 6.0 - 3.0);
    return c.z * mix(vec3(1.0), smoothstep(1.0, 2.0, p), c.y);
}

vec3 softClip(vec3 x) {
    const float k = 0.78;
    if (max(x.r, max(x.g, x.b)) <= k) return x;
    // tanh of a large number overflows to NaN on some drivers; at 10 it is 1 to eight places
    return mix(x, k + (1.0 - k) * tanh(clamp((x - k) / (1.0 - k), vec3(-10.0), vec3(10.0))), step(k, x));
}

void main() {
    vec2 px = screenPixel(), grid = gridAt(px);
    float rainK = 1.0;

    vec3 col;
    if (uBgMode == 1) {
        vec2 iuv = pictureAt(px);
        vec3 img = texture(uBg, iuv).rgb;
        float m = maskAt(iuv);
        vec3 bright = uLogoHueCph > 0.0 ? max(hueRotate(img, hueTurn(cyclesPerHour(uLogoHueCph))), 0.0) : img;
        col = mix(pow(img, vec3(uBgGamma)) * uBgGain, bright, m);
        rainK = 1.0 - m;
    } else {
        vec2 d = (px - 0.5 * uRes) / uRes.y;
        col = mix(bgTop, bgBot, px.y / uRes.y) + vCentre * exp(-dot(d, d) / 0.22);
        col *= uBgGain * (1.0 - bgVignette * smoothstep(0.35, 1.2, length(d * vec2(0.85, 1.3))));
        col += (U(lowbias32(uint(px.x) * 73856093u ^ uint(px.y) * 19349663u)) - 0.5) / 255.0;   // anti-banding
    }

    float logoA = 0.0, logoHalo = 0.0;
    vec3 logoRGB = vec3(0.0), haloCol = uLogoTint.a > 0.5 ? uLogoTint.rgb : cLogoGlow;
    if (vCell.z == 1) {
        vec2 r = logoFrame(px), luv = r / logoSide() + 0.5;
        if (inLogo(luv)) {
            vec4 L = textureLod(uLogo, luv, vLogoLod);
            logoA = L.a;
            rainK *= 1.0 - logoMaskAt(luv);
            if (uLogoGlowK > 0.0) logoHalo = textureLod(uLogo, luv, 7.0).a;
            logoRGB = uLogoTint.a > 0.5 ? uLogoTint.rgb : L.rgb;
            if (uLogoHueCph > 0.0) {
                // rainbow wheel fixed to the arms, flowing round over time; keeps the logo's own shading
                float base = cyclesPerHour(uLogoHueCph);
                float hue = fract(base + atan(r.y, dot(r, r) > 0.0 ? r.x : 1.0) / 6.2831853);   // atan(0, 0) is undefined
                float lum = dot(logoRGB, vec3(0.299, 0.587, 0.114));
                if (lum < 0.04) lum = 0.9;               // a black logo (syncrain's) shows the rainbow too
                logoRGB = hsv2rgb(vec3(hue, 0.7, 1.0)) * min(1.0, lum * 1.12);
                haloCol = hsv2rgb(vec3(base, 0.55, 1.0));
            }
        }
    }

    vec4 fl = fieldAt(grid);
    col *= veil(fl.r, rainK);

    vec3 glow = texture(uBloom, vec2(px.x, uRes.y - px.y) / uRes).rgb * 2.0 * 0.95 + vGlow * fl.b * 0.09;
    vec3 rain = glow * uBloomK;
    if (vSlot.x >= 0.0) {
        vec2 f = grid - vec2(vCell.xy);
        rain += vGlyph * textureLod(uAtlas, (vSlot.xy + (f + 0.25) / 1.5) / vec2(16.0, float(uAtlasRows)), vSlot.z).r;
    }
    if (uRainHueCph > 0.0) rain = max(hueRotate(rain, vHue), 0.0);
    col += rainK * rain;

    col += haloCol * logoHalo * uLogoGlowK;
    col = mix(col, logoRGB, logoA);
    oColor = vec4(softClip(max(col, 0.0)), 1.0);
}
