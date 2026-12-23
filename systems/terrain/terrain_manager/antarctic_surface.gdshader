shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_disabled;

// Lightweight world-space material detail shared by the distant world base and
// streamed terrain chunks. It adds snow grain and wind-swept streaks without
// extra textures, geometry, draw calls, or screen-space shimmer.
varying vec3 world_position;
// Only the distant world base sets a radius: it must not cover the detailed ground.
uniform vec2 hole_center = vec2(0.0);
uniform float hole_radius = 0.0;

float hash21(vec2 p) {
    p = fract(p * vec2(123.34, 456.21));
    p += dot(p, p + 45.32);
    return fract(p.x * p.y);
}

float value_noise(vec2 p) {
    vec2 i = floor(p);
    vec2 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float a = hash21(i);
    float b = hash21(i + vec2(1.0, 0.0));
    float c = hash21(i + vec2(0.0, 1.0));
    float d = hash21(i + vec2(1.0, 1.0));
    return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

void vertex() {
    world_position = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
    vec2 p = world_position.xz;
    if (hole_radius > 0.0 && distance(p, hole_center) < hole_radius) {
        discard;
    }
    float broad = value_noise(p * 0.055);
    float grain = value_noise(p * 0.48);
    // Long, low-contrast streaks follow prevailing Antarctic wind direction.
    float wind_streak = value_noise(vec2(p.x * 0.014 + p.y * 0.003, p.y * 0.19));
    float detail = (broad - 0.5) * 0.060 + (grain - 0.5) * 0.035 + (wind_streak - 0.5) * 0.045;
    float ice_mask = smoothstep(0.10, 0.30, COLOR.b - COLOR.r);
    float restrained_sheen = ice_mask * (0.025 + 0.025 * broad);
    vec3 base = COLOR.rgb * (1.0 + detail);
    base += vec3(0.012, 0.022, 0.032) * restrained_sheen;
    ALBEDO = max(base, vec3(0.0));
    ROUGHNESS = mix(0.975, 0.88, ice_mask * 0.72);
    METALLIC = 0.0;
    SPECULAR = mix(0.16, 0.24, ice_mask);
}
