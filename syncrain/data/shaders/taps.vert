// The blur's triangle, and its weights: the same for every pixel, so worked out once a pass.
// Taps 1 to 8 on each side are read two at a time: the sampler, asked between two texels, returns
// their mix, so the place between them is where the two weights balance.
uniform float uSigma;        // in texels
out vec2 vUV;
flat out float vMiddle;      // the centre's weight
flat out vec4 vWeight, vAway;        // each pair's weight, and how far out it is read, in texels

float bell(float i) { return exp(-0.5 * i * i / (uSigma * uSigma)); }

void main() {
    float sum = 1.0;
    for (int k = 0; k < 4; k++) {
        float i = float(2 * k + 1), a = bell(i), b = bell(i + 1.0);
        vWeight[k] = a + b;
        vAway[k] = a + b > 0.0 ? i + b / (a + b) : i;
        sum += 2.0 * (a + b);
    }
    vWeight /= sum;
    vMiddle = 1.0 / sum;
    vec2 p = vec2(float((gl_VertexID << 1) & 2), float(gl_VertexID & 2));
    vUV = p;
    gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0);
}
