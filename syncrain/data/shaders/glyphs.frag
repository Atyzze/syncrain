// Pass 3 (quarter resolution): glyph layer used only as the bloom source.
uniform vec2 uRes;           // full-resolution size
uniform vec2 uTarget;        // this pass's size
uniform float uCell, uColOffset;
uniform sampler2D uAtlas;
uniform int uAtlasRows;
flat in vec3 vGlyph;
flat in vec4 vSlot;
flat in ivec3 vCell;
out vec4 oGlyph;

void main() {
    oGlyph = vec4(0.0, 0.0, 0.0, 1.0);
    if (vSlot.x < 0.0) return;
    vec2 px = vec2(gl_FragCoord.x, uTarget.y - gl_FragCoord.y) * (uRes / uTarget);
    vec2 f = px / uCell + vec2(uColOffset, 0.0) - vec2(vCell.xy);
    float g = textureLod(uAtlas, (vSlot.xy + (f + 0.25) / 1.5) / vec2(16.0, float(uAtlasRows)), vSlot.z).r;
    oGlyph.rgb = 0.5 * g * vGlyph;           // stored at half scale for headroom
}
