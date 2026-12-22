// A cell's colours, worked out once a cell by cells.vert: every pixel of a cell shares them.
uniform int uCols, uRows;
uniform vec3 cDeep, cMid, cPale, cHead;
uniform int uContrast;
uniform int uFlavours;       // colours at once: each column one of this many hues round the wheel (1: as given)
uniform int uFlavourWave;    // 1: the hues follow the columns in order, a rainbow across the stream; 0: by hash

// A column's turn of the hue wheel. By the channel's hash the columns are as the stream's, the same
// on every machine; as a wave they go round the wheel once across the 64 columns.
float flavourTurns(int col) {
    if (uFlavours <= 1) return 0.0;
    int k = uFlavourWave == 1 ? (((col % uCols) + uCols) % uCols) * uFlavours / uCols
                              : int(H(uint(col), 0u, 0u, 90u) % uint(uFlavours));
    return float(k) / float(uFlavours);
}

// a colour as a column shows it
vec3 inFlavour(vec3 c, float turns) { return turns > 0.0 ? max(hueRotate(c, hueTurn(turns)), 0.0) : c; }

// The colour of a cell's glyph where it covers a pixel whole, from the cell's brightness and
// whiteness (state.frag); a pixel's own is this times how much of it the glyph covers.
vec3 glyphColour(float B, float W, float turns) {
    vec3 ramp = cMid;
    float whiteCut = 0.6;
    if (uContrast == 1) {                    // deep -> mid -> pale with brightness
        float wd = 1.0 - smoothstep(0.08, 0.42, B);
        float wp = smoothstep(0.62, 1.0, B);
        ramp = wd * cDeep + max(0.0, 1.0 - wd - wp) * cMid + wp * cPale;
        whiteCut = 0.55;
    }
    return inFlavour(B * (1.0 - whiteCut * W) * ramp + W * cHead, turns);
}
