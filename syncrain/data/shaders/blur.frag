// Passes 4-5: separable Gaussian blur of the quarter-resolution glyph layer, 17 texels in 9 reads
// (taps.vert). A pair too light to move the result (the narrow blur of a small screen) is not read.
uniform sampler2D uSrc;
uniform vec2 uStep;          // one texel along the blur direction, in uv units
in vec2 vUV;
flat in float vMiddle;
flat in vec4 vWeight, vAway;
out vec4 oBlur;

void main() {
    vec3 acc = vMiddle * texture(uSrc, vUV).rgb;
    for (int k = 0; k < 4; k++) {
        if (vWeight[k] < 0.0001) break;
        acc += vWeight[k] * (texture(uSrc, vUV + uStep * vAway[k]).rgb + texture(uSrc, vUV - uStep * vAway[k]).rgb);
    }
    oBlur = vec4(acc, 1.0);
}
