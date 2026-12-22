// Where a pixel is: on the screen, in the logo, in the background's picture; and how dark the veil
// behind the rain makes it. The composite and the snow both ask.
uniform vec2 uRes;
uniform vec2 uOrigin;        // viewport origin in window pixels (several monitors in one X11 window)
uniform int uCols, uRows;
uniform float uCell, uColOffset;
uniform sampler2D uField, uLogo, uMask;
uniform int uHasMask;
uniform float uVeil, uLogoSize, uDrift;
uniform vec2 uBgScale, uBgOffset;    // cover-fit of the image
flat in vec4 vTurn;          // the drift in screen heights, the cosine and sine of the logo's turn (motion.glsl)
flat in float vLogoLod;      // the logo's mip level at its size on this screen

// this fragment's pixel, origin top-left
vec2 screenPixel() { return vec2(gl_FragCoord.x - uOrigin.x, uRes.y - (gl_FragCoord.y - uOrigin.y)); }

// the grid's coordinates of a pixel: whole numbers are cell edges
vec2 gridAt(vec2 px) { return px / uCell + vec2(uColOffset, 0.0); }

// the pixel in the logo's own turning frame, in pixels from its centre
vec2 logoFrame(vec2 px) {
    vec2 d = px - (0.5 * uRes + vTurn.xy * uRes.y);
    return vec2(vTurn.z * d.x + vTurn.w * d.y, -vTurn.w * d.x + vTurn.z * d.y);
}
// the logo texture is padded: the snowflake fills its central 2/3
float logoSide() { return uLogoSize * uRes.y * 1.5; }
bool inLogo(vec2 luv) { return luv.x >= 0.0 && luv.x <= 1.0 && luv.y >= 0.0 && luv.y <= 1.0; }
// where the logo keeps the rain away: a little wider and softer than the logo itself
float logoMaskAt(vec2 luv) { return smoothstep(0.02, 0.3, textureLod(uLogo, luv, vLogoLod + 1.5).a); }

// zoomed in just enough that the slow pan never shows the image's edge
vec2 pictureAt(vec2 px) {
    float Z = 1.0 + 2.2 * uDrift;
    return uBgOffset + 0.5 * uBgScale
         + ((px / uRes - 0.5) + vTurn.xy * vec2(uRes.y / uRes.x, 1.0)) * uBgScale / Z;
}
float maskAt(vec2 iuv) { return uHasMask == 1 ? texture(uMask, iuv).r : 0.0; }

vec4 fieldAt(vec2 grid) { return texture(uField, grid / vec2(float(uCols), float(uRows))); }
float veil(float field, float rainK) { return 1.0 - rainK * uVeil * clamp(field * 1.3, 0.0, 1.0); }
