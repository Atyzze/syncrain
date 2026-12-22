// The grid as two triangles a cell (passes 3 and 6). What is the same all over a cell is worked out
// here, once a corner instead of once a pixel: the cell's symbol and colours, and the clock's angles.
// Everything handed on is flat: a value run between corners rounds its last bit by where the window
// is and which way up it is drawn, and the hosts then differ by a pixel here and there.
//#include common
//#include rain
//#include motion
uniform vec2 uRes;           // full-resolution size
uniform vec2 uTarget;        // this pass's size
uniform float uCell;         // cell size in pixels
uniform float uColOffset;    // first visible column (narrow screens show the middle of the 64-column stream)
uniform sampler2D uState, uAtlas;
uniform vec3 bgCenter, cGlow;
uniform float uCentreGlow;   // the gradient's glow around its centre colour: the glow setting
uniform float uRainHueCph;   // whole-rain colour cycles per hour (0: the colours stay)
flat out vec3 vCentre;       // the background gradient's glow at its centre
flat out vec3 vGlyph;        // the glyph's colour, black where the cell is dark
flat out vec3 vGlow;         // the glow's colour in this column
flat out vec4 vSlot;         // the glyph's slot in the atlas (column, row; -1: a dark cell), its mip level
flat out ivec3 vCell;        // column, row, and 1 where the logo may be
flat out vec2 vHue;          // the whole rain's turn of the hue wheel
flat out vec4 vTurn;
flat out float vLogoLod;

void main() {
    int n = gl_VertexID / 6, k = gl_VertexID % 6;
    ivec2 cell = ivec2(n % uCols, n / uCols);
    vec2 corner = vec2(k == 1 || k == 2 || k == 4 ? 1.0 : 0.0, k == 2 || k == 4 || k == 5 ? 1.0 : 0.0);
    // from the edge's own number, so the cells on both sides of it put it at the same place
    vec2 px = (vec2(cell) + corner - vec2(uColOffset, 0.0)) * uCell;

    vec4 st = texelFetch(uState, cell, 0);
    bool lit = st.r >= 0.003;
    int glyph = int(st.b * 255.0 + 0.5) + 256 * int(st.a * 255.0 + 0.5);
    float turns = flavourTurns(cell.x);
    vGlyph = lit ? glyphColour(st.r, st.g, turns) : vec3(0.0);
    vGlow = inFlavour(cGlow, turns);
    // 16 slots a row, each covering 1.5 x 1.5 cells, so 24 cells fill the atlas's width
    vec2 shrink = uRes / uTarget;
    float lod = max(0.0, log2(float(textureSize(uAtlas, 0).x) / 24.0 / uCell * max(shrink.x, shrink.y)));
    vSlot = vec4(lit ? vec2(float(glyph % 16), float(glyph / 16)) : vec2(-1.0), lod, 0.0);

    vHue = hueTurn(cyclesPerHour(uRainHueCph));
    vTurn = logoTurn();
    vLogoLod = logoLod(uRes.y);
    vec2 middle = (vec2(cell) + 0.5 - vec2(uColOffset, 0.0)) * uCell;
    vCell = ivec3(cell, nearLogo(middle, 0.7072 * uCell, uRes) ? 1 : 0);

    vCentre = uCentreGlow * (uRainHueCph > 0.0 ? max(hueRotate(bgCenter, vHue), 0.0) : bgCenter);

    // a hundredth of a pixel up and left: a pixel whose centre lies on an edge is then the cell's
    // below and right of it, on every GPU, whichever way it breaks the tie
    vec2 p = (px - 0.01 * shrink) / uRes;
    gl_Position = vec4(p.x * 2.0 - 1.0, 1.0 - p.y * 2.0, 0.0, 1.0);
}
