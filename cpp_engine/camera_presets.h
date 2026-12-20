#pragma once
// =============================================================================
// AI Animation Studio — Local C++20 Camera Primitives & Optics (`camera_presets.h`)
// Zero external dependencies (C++20 stdlib only).
//
// Coordinates: Right-handed world space in meters (+X right, +Y up, -Z forward,
// floor at y = 0.0; yaw_deg around +Y where 0 deg faces +Z toward camera,
// positive turns toward +X, negative turns toward -X).
// Roll: Positive `roll_deg` tilts camera CCW looking down the lens (horizon tilts CW).
// Optics: 36 mm full-frame diagonal sensor (43.2666 mm) lens_mm <-> diagonal FOV.
// Supports all 13 universal `shot-director` camera primitives + `custom_keyframes`.
// =============================================================================

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <numbers>
#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>

namespace studio_cam {

constexpr double kFullFrameDiagMm = 43.2666;
constexpr double kDegToRad = std::numbers::pi / 180.0;
constexpr double kRadToDeg = 180.0 / std::numbers::pi;
constexpr double kMinFovDeg = 5.0;
constexpr double kMaxFovDeg = 150.0;
constexpr double kDefaultNearPlane = 0.05;  // 5 cm near-plane clip for software rasterizer
constexpr double kDefaultFarPlane = 200.0;

// -----------------------------------------------------------------------------
// 1. Minimal 3D Vector Math
// -----------------------------------------------------------------------------
struct Vec3 {
    double x = 0.0;
    double y = 0.0;
    double z = 0.0;

    constexpr Vec3() = default;
    constexpr Vec3(double x_, double y_, double z_) : x(x_), y(y_), z(z_) {}

    constexpr Vec3 operator+(const Vec3& o) const { return {x + o.x, y + o.y, z + o.z}; }
    constexpr Vec3 operator-(const Vec3& o) const { return {x - o.x, y - o.y, z - o.z}; }
    constexpr Vec3 operator-() const { return {-x, -y, -z}; }
    constexpr Vec3 operator*(double s) const { return {x * s, y * s, z * s}; }
    constexpr Vec3 operator/(double s) const { return {x / s, y / s, z / s}; }
};

constexpr Vec3 operator*(double s, const Vec3& v) { return {v.x * s, v.y * s, v.z * s}; }

constexpr double dot(const Vec3& a, const Vec3& b) {
    return a.x * b.x + a.y * b.y + a.z * b.z;
}

constexpr Vec3 cross(const Vec3& a, const Vec3& b) {
    return {
        a.y * b.z - a.z * b.y,
        a.z * b.x - a.x * b.z,
        a.x * b.y - a.y * b.x,
    };
}

inline double length_sq(const Vec3& v) { return dot(v, v); }
inline double length(const Vec3& v) { return std::sqrt(length_sq(v)); }

inline Vec3 normalized(const Vec3& v, const Vec3& fallback = Vec3{0.0, 0.0, -1.0}) {
    const double len = length(v);
    if (len <= 1e-12) return fallback;
    return v / len;
}

constexpr Vec3 lerp(const Vec3& a, const Vec3& b, double t) {
    return a + (b - a) * t;
}

constexpr double lerp(double a, double b, double t) {
    return a + (b - a) * t;
}

// Right-handed rotation around +Y: (0,0,1) rotated +90 deg -> (+1,0,0).
inline Vec3 rotate_y(const Vec3& v, double angle_rad) {
    const double c = std::cos(angle_rad);
    const double s = std::sin(angle_rad);
    return {
        v.x * c + v.z * s,
        v.y,
        -v.x * s + v.z * c,
    };
}

// Wraps an angle delta in radians into [-pi, pi).
inline double wrap_angle_pi(double rad) {
    constexpr double two_pi = 2.0 * std::numbers::pi;
    rad = std::fmod(rad + std::numbers::pi, two_pi);
    if (rad < 0.0) rad += two_pi;
    return rad - std::numbers::pi;
}

// Cubic Hermite evaluation on normalized segment parameter u in [0, 1],
// where m1, m2 are derivatives with respect to u (slope * dt).
inline double cubic_hermite(double p1, double p2, double m1, double m2, double u) {
    const double u2 = u * u;
    const double u3 = u2 * u;
    const double h00 = 2.0 * u3 - 3.0 * u2 + 1.0;
    const double h10 = u3 - 2.0 * u2 + u;
    const double h01 = -2.0 * u3 + 3.0 * u2;
    const double h11 = u3 - u2;
    return h00 * p1 + h10 * m1 + h01 * p2 + h11 * m2;
}

inline Vec3 cubic_hermite(const Vec3& p1, const Vec3& p2, const Vec3& m1, const Vec3& m2, double u) {
    return {
        cubic_hermite(p1.x, p2.x, m1.x, m2.x, u),
        cubic_hermite(p1.y, p2.y, m1.y, m2.y, u),
        cubic_hermite(p1.z, p2.z, m1.z, m2.z, u),
    };
}

// Fritsch-Carlson monotone slope (prevents overshoot/boomerang on non-uniform keyframes).
inline double monotone_slope(double prev_secant, double next_secant, double dt_prev, double dt_next) {
    if (prev_secant * next_secant <= 0.0) {
        return 0.0;
    }
    const double w1 = 2.0 * dt_next + dt_prev;
    const double w2 = dt_next + 2.0 * dt_prev;
    return (w1 + w2) / (w1 / prev_secant + w2 / next_secant);
}

// -----------------------------------------------------------------------------
// 2. 36 mm Full-Frame Optics (lens_mm <-> Diagonal FOV <-> Vertical/Horiz FOV)
// -----------------------------------------------------------------------------
inline double lens_mm_to_diag_fov_deg(double lens_mm) {
    if (lens_mm <= 1e-6) {
        throw std::invalid_argument("lens_mm must be positive");
    }
    return 2.0 * std::atan(kFullFrameDiagMm / (2.0 * lens_mm)) * kRadToDeg;
}

inline int lens_mm_to_diag_fov_rounded(double lens_mm) {
    return static_cast<int>(std::lround(lens_mm_to_diag_fov_deg(lens_mm)));
}

inline double diag_fov_deg_to_lens_mm(double diag_fov_deg) {
    const double clamped = std::clamp(diag_fov_deg, kMinFovDeg, kMaxFovDeg);
    const double half_rad = 0.5 * clamped * kDegToRad;
    return kFullFrameDiagMm / (2.0 * std::tan(half_rad));
}

struct FovTangents {
    double tan_half_v = 0.0;
    double tan_half_h = 0.0;
};

// Converts diagonal FOV (degrees) and viewport aspect (width / height) into
// tan(vfov / 2) and tan(hfov / 2) for perspective projection.
inline FovTangents diag_fov_to_tan_half_vh(double diag_fov_deg, double aspect) {
    const double clamped_fov = std::clamp(diag_fov_deg, kMinFovDeg, kMaxFovDeg);
    const double safe_aspect = std::max(aspect, 1e-4);
    const double tan_half_diag = std::tan(0.5 * clamped_fov * kDegToRad);
    const double tan_half_v = tan_half_diag / std::sqrt(safe_aspect * safe_aspect + 1.0);
    return {tan_half_v, tan_half_v * safe_aspect};
}

// -----------------------------------------------------------------------------
// 3. Universal Cinematography Primitives (13 Primitives, Zero Genre Hardcoding)
// -----------------------------------------------------------------------------
enum class CameraPrimitive {
    Static,
    Dolly,
    Truck,
    Pedestal,
    Pan,
    Tilt,
    Orbit,
    Crane,
    Tracking,
    WhipPan,
    CrashZoom,
    HandheldDrift,
    CustomKeyframes,
};

inline CameraPrimitive parse_camera_primitive(std::string_view name) {
    if (name == "static") return CameraPrimitive::Static;
    if (name == "dolly") return CameraPrimitive::Dolly;
    if (name == "truck") return CameraPrimitive::Truck;
    if (name == "pedestal") return CameraPrimitive::Pedestal;
    if (name == "pan") return CameraPrimitive::Pan;
    if (name == "tilt") return CameraPrimitive::Tilt;
    if (name == "orbit") return CameraPrimitive::Orbit;
    if (name == "crane") return CameraPrimitive::Crane;
    if (name == "tracking") return CameraPrimitive::Tracking;
    if (name == "whip_pan") return CameraPrimitive::WhipPan;
    if (name == "crash_zoom") return CameraPrimitive::CrashZoom;
    if (name == "handheld_drift") return CameraPrimitive::HandheldDrift;
    if (name == "custom_keyframes") return CameraPrimitive::CustomKeyframes;
    throw std::invalid_argument("Unsupported camera primitive: " + std::string(name));
}

inline std::string_view camera_primitive_name(CameraPrimitive prim) {
    switch (prim) {
        case CameraPrimitive::Static: return "static";
        case CameraPrimitive::Dolly: return "dolly";
        case CameraPrimitive::Truck: return "truck";
        case CameraPrimitive::Pedestal: return "pedestal";
        case CameraPrimitive::Pan: return "pan";
        case CameraPrimitive::Tilt: return "tilt";
        case CameraPrimitive::Orbit: return "orbit";
        case CameraPrimitive::Crane: return "crane";
        case CameraPrimitive::Tracking: return "tracking";
        case CameraPrimitive::WhipPan: return "whip_pan";
        case CameraPrimitive::CrashZoom: return "crash_zoom";
        case CameraPrimitive::HandheldDrift: return "handheld_drift";
        case CameraPrimitive::CustomKeyframes: return "custom_keyframes";
    }
    return "static";
}

// -----------------------------------------------------------------------------
// 4. Camera Spec, Keyframe, and Evaluated Pose Contracts
// -----------------------------------------------------------------------------
struct CameraKeyframe {
    int frame = 0;
    Vec3 pos{};
    Vec3 target{};
    double fov_deg = 47.0;
    double roll_deg = 0.0;
};

struct CameraSpec {
    CameraPrimitive primitive = CameraPrimitive::Static;
    double lens_mm = 50.0;
    double fov_deg = 47.0;
    double end_fov_deg = 47.0;
    double orbit_deg = 0.0;
    Vec3 start_pos{0.0, 1.55, 3.8};
    Vec3 end_pos{0.0, 1.55, 3.8};
    Vec3 start_target{0.0, 1.35, 0.0};
    Vec3 end_target{0.0, 1.35, 0.0};
    double roll_deg = 0.0;
    double handheld_amp = 0.0;
    std::vector<CameraKeyframe> keyframes;
};

struct CameraPose {
    Vec3 pos{};
    Vec3 target{};
    double fov_deg = 47.0;
    double roll_deg = 0.0;
    Vec3 forward{0.0, 0.0, -1.0};
    Vec3 right{1.0, 0.0, 0.0};
    Vec3 up{0.0, 1.0, 0.0};
};

// -----------------------------------------------------------------------------
// 5. Easing Curves & Orthonormal Basis Construction (Gimbal-Lock Safe)
// -----------------------------------------------------------------------------
inline double clamp01(double u) { return std::clamp(u, 0.0, 1.0); }

inline double smoothstep(double u) {
    const double t = clamp01(u);
    return t * t * (3.0 - 2.0 * t);
}

inline double smootherstep(double u) {
    const double t = clamp01(u);
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0);
}

// Tracking chase curve: gentle 10% ease-in/out with steady constant cruise speed.
inline double tracking_ease(double u) {
    const double t = clamp01(u);
    constexpr double r = 0.10;
    constexpr double v = 1.0 / (1.0 - r);
    if (t < r) {
        return 0.5 * v * (t * t) / r;
    }
    if (t > 1.0 - r) {
        const double d = 1.0 - t;
        return 1.0 - 0.5 * v * (d * d) / r;
    }
    return 0.5 * v * r + v * (t - r);
}

// Whip-pan curve: brief anticipation hold, ultra-fast whip across mid-shot, crisp settle.
inline double whip_ease(double u) {
    const double t = clamp01(u);
    constexpr double k = 14.0;
    const double s0 = 1.0 / (1.0 + std::exp(0.5 * k));
    const double s1 = 1.0 / (1.0 + std::exp(-0.5 * k));
    const double raw = 1.0 / (1.0 + std::exp(-k * (t - 0.5)));
    return clamp01((raw - s0) / (s1 - s0));
}

// Crash-zoom curve: snappy punch-in that accelerates rapidly and settles firmly.
inline double crash_zoom_ease(double u) {
    const double t = clamp01(u);
    if (t <= 0.0) return 0.0;
    if (t >= 1.0) return 1.0;
    return 1.0 - std::pow(1.0 - t, 4.0);
}

inline void build_camera_basis(CameraPose& pose) {
    pose.forward = normalized(pose.target - pose.pos, Vec3{0.0, 0.0, -1.0});
    Vec3 world_up{0.0, 1.0, 0.0};
    // Guard against gimbal lock on straight-down aerial / straight-up nadir shots.
    if (std::abs(dot(pose.forward, world_up)) > 0.995) {
        world_up = Vec3{0.0, 0.0, -1.0};
    }
    Vec3 base_right = normalized(cross(pose.forward, world_up), Vec3{1.0, 0.0, 0.0});
    Vec3 base_up = normalized(cross(base_right, pose.forward), Vec3{0.0, 1.0, 0.0});

    if (std::abs(pose.roll_deg) > 1e-9) {
        const double rad = pose.roll_deg * kDegToRad;
        const double c = std::cos(rad);
        const double s = std::sin(rad);
        pose.right = normalized(base_right * c + base_up * s, base_right);
        pose.up = normalized(cross(pose.right, pose.forward), base_up);
    } else {
        pose.right = base_right;
        pose.up = base_up;
    }
}

// Deterministic live-action documentary breathing. Exact zero offset on Frame 0
// with a smooth 0.25 s ramp-in so Frame-0 spatial composition stays bit-exact.
inline void apply_handheld_breathing(CameraPose& pose, double amp, int frame, double fps) {
    if (amp <= 1e-9 || frame <= 0) return;
    const double safe_fps = std::max(fps, 1.0);
    const double t = static_cast<double>(frame) / safe_fps;
    const double ramp = smoothstep(std::min(1.0, t / 0.25));
    const double a = amp * ramp;
    constexpr double two_pi = 2.0 * std::numbers::pi;
    const double dx = a * (0.60 * std::sin(two_pi * 0.37 * t) + 0.40 * std::sin(two_pi * 0.83 * t));
    const double dy = a * (0.65 * std::sin(two_pi * 0.29 * t) + 0.35 * std::sin(two_pi * 0.71 * t));
    const double droll = a * 12.0 * std::sin(two_pi * 0.23 * t);

    const Vec3 offset = pose.right * dx + pose.up * dy;
    pose.pos = pose.pos + offset;
    pose.target = pose.target + offset * 0.65;
    pose.roll_deg += droll;
    build_camera_basis(pose);
}

// -----------------------------------------------------------------------------
// 6. Custom-Keyframes Evaluator (Non-Uniform Monotone PCHIP Cubic Hermite)
// -----------------------------------------------------------------------------
// Guarantees C1-smooth motion across arbitrarily spaced frame numbers with ZERO
// overshoot or boomerang loops on position, target, FOV, or roll.
inline std::vector<CameraKeyframe> normalize_keyframes(const std::vector<CameraKeyframe>& raw_kfs) {
    if (raw_kfs.empty()) {
        throw std::invalid_argument("custom_keyframes primitive requires at least 1 keyframe");
    }
    std::vector<CameraKeyframe> sorted = raw_kfs;
    std::stable_sort(sorted.begin(), sorted.end(), [](const CameraKeyframe& a, const CameraKeyframe& b) {
        return a.frame < b.frame;
    });
    // Deduplicate identical frame numbers (keeping the latest entry per frame).
    std::vector<CameraKeyframe> dedup;
    dedup.reserve(sorted.size());
    for (const auto& kf : sorted) {
        if (!dedup.empty() && dedup.back().frame == kf.frame) {
            dedup.back() = kf;
        } else {
            dedup.push_back(kf);
        }
    }
    return dedup;
}

inline double eval_pchip_scalar(
    const std::vector<double>& times,
    const std::vector<double>& vals,
    std::size_t seg,
    double u
) {
    const std::size_t n = vals.size();
    const double dt = times[seg + 1] - times[seg];
    const double sec = (vals[seg + 1] - vals[seg]) / dt;

    double s1 = sec;
    if (seg > 0) {
        const double dt_prev = times[seg] - times[seg - 1];
        const double sec_prev = (vals[seg] - vals[seg - 1]) / dt_prev;
        s1 = monotone_slope(sec_prev, sec, dt_prev, dt);
    }

    double s2 = sec;
    if (seg + 2 < n) {
        const double dt_next = times[seg + 2] - times[seg + 1];
        const double sec_next = (vals[seg + 2] - vals[seg + 1]) / dt_next;
        s2 = monotone_slope(sec, sec_next, dt, dt_next);
    }

    return cubic_hermite(vals[seg], vals[seg + 1], s1 * dt, s2 * dt, u);
}

inline CameraPose eval_custom_keyframes(const std::vector<CameraKeyframe>& raw_kfs, int frame) {
    const std::vector<CameraKeyframe> kfs = normalize_keyframes(raw_kfs);

    CameraPose pose;
    if (kfs.size() == 1 || frame <= kfs.front().frame) {
        pose.pos = kfs.front().pos;
        pose.target = kfs.front().target;
        pose.fov_deg = std::clamp(kfs.front().fov_deg, kMinFovDeg, kMaxFovDeg);
        pose.roll_deg = kfs.front().roll_deg;
        build_camera_basis(pose);
        return pose;
    }
    if (frame >= kfs.back().frame) {
        pose.pos = kfs.back().pos;
        pose.target = kfs.back().target;
        pose.fov_deg = std::clamp(kfs.back().fov_deg, kMinFovDeg, kMaxFovDeg);
        pose.roll_deg = kfs.back().roll_deg;
        build_camera_basis(pose);
        return pose;
    }

    std::size_t seg = 0;
    for (std::size_t i = 0; i + 1 < kfs.size(); ++i) {
        if (frame >= kfs[i].frame && frame <= kfs[i + 1].frame) {
            seg = i;
            break;
        }
    }
    const CameraKeyframe& k1 = kfs[seg];
    const CameraKeyframe& k2 = kfs[seg + 1];
    const double span = static_cast<double>(std::max(1, k2.frame - k1.frame));
    const double u = static_cast<double>(frame - k1.frame) / span;

    if (kfs.size() == 2) {
        const double s = smootherstep(u);
        pose.pos = lerp(k1.pos, k2.pos, s);
        pose.target = lerp(k1.target, k2.target, s);
        pose.fov_deg = std::clamp(lerp(k1.fov_deg, k2.fov_deg, s), kMinFovDeg, kMaxFovDeg);
        pose.roll_deg = lerp(k1.roll_deg, k2.roll_deg, s);
    } else {
        const std::size_t n = kfs.size();
        std::vector<double> ts(n), px(n), py(n), pz(n), tx(n), ty(n), tz(n), fv(n), rl(n);
        for (std::size_t i = 0; i < n; ++i) {
            ts[i] = static_cast<double>(kfs[i].frame);
            px[i] = kfs[i].pos.x;    py[i] = kfs[i].pos.y;    pz[i] = kfs[i].pos.z;
            tx[i] = kfs[i].target.x; ty[i] = kfs[i].target.y; tz[i] = kfs[i].target.z;
            fv[i] = kfs[i].fov_deg;
            rl[i] = kfs[i].roll_deg;
        }
        pose.pos = {
            eval_pchip_scalar(ts, px, seg, u),
            eval_pchip_scalar(ts, py, seg, u),
            eval_pchip_scalar(ts, pz, seg, u),
        };
        pose.target = {
            eval_pchip_scalar(ts, tx, seg, u),
            eval_pchip_scalar(ts, ty, seg, u),
            eval_pchip_scalar(ts, tz, seg, u),
        };
        pose.fov_deg = std::clamp(eval_pchip_scalar(ts, fv, seg, u), kMinFovDeg, kMaxFovDeg);
        pose.roll_deg = eval_pchip_scalar(ts, rl, seg, u);
    }
    build_camera_basis(pose);
    return pose;
}

// -----------------------------------------------------------------------------
// 7. Master Frame Evaluator (Evaluates Any of the 13 Primitives at Frame f)
// -----------------------------------------------------------------------------
inline CameraPose evaluate_camera(const CameraSpec& spec, int frame, int total_frames, double fps = 24.0) {
    const int clamped_frame = std::clamp(frame, 0, std::max(0, total_frames - 1));
    const double u = (total_frames > 1)
        ? static_cast<double>(clamped_frame) / static_cast<double>(total_frames - 1)
        : 0.0;

    if (spec.primitive == CameraPrimitive::CustomKeyframes) {
        CameraPose pose = eval_custom_keyframes(spec.keyframes, clamped_frame);
        if (spec.handheld_amp > 0.0) {
            apply_handheld_breathing(pose, spec.handheld_amp, clamped_frame, fps);
        }
        return pose;
    }

    const double base_fov = (spec.fov_deg > 0.0) ? spec.fov_deg : lens_mm_to_diag_fov_deg(spec.lens_mm);
    const double target_end_fov = (spec.end_fov_deg > 0.0) ? spec.end_fov_deg : base_fov;

    CameraPose pose;
    pose.roll_deg = spec.roll_deg;

    switch (spec.primitive) {
        case CameraPrimitive::Static: {
            const double s = smootherstep(u);
            pose.pos = spec.start_pos;
            pose.target = spec.start_target;
            pose.fov_deg = std::clamp(lerp(base_fov, target_end_fov, s), kMinFovDeg, kMaxFovDeg);
            break;
        }
        case CameraPrimitive::Dolly:
        case CameraPrimitive::Truck:
        case CameraPrimitive::Pedestal:
        case CameraPrimitive::Pan:
        case CameraPrimitive::Tilt:
        case CameraPrimitive::HandheldDrift: {
            const double s = smootherstep(u);
            pose.pos = lerp(spec.start_pos, spec.end_pos, s);
            pose.target = lerp(spec.start_target, spec.end_target, s);
            pose.fov_deg = std::clamp(lerp(base_fov, target_end_fov, s), kMinFovDeg, kMaxFovDeg);
            break;
        }
        case CameraPrimitive::Crane: {
            const double s_xz = smootherstep(u);
            const double s_y = smoothstep(u);
            pose.pos = {
                lerp(spec.start_pos.x, spec.end_pos.x, s_xz),
                lerp(spec.start_pos.y, spec.end_pos.y, s_y),
                lerp(spec.start_pos.z, spec.end_pos.z, s_xz),
            };
            pose.target = lerp(spec.start_target, spec.end_target, s_xz);
            pose.fov_deg = std::clamp(lerp(base_fov, target_end_fov, s_xz), kMinFovDeg, kMaxFovDeg);
            break;
        }
        case CameraPrimitive::Tracking: {
            const double s = tracking_ease(u);
            pose.pos = lerp(spec.start_pos, spec.end_pos, s);
            pose.target = lerp(spec.start_target, spec.end_target, s);
            pose.fov_deg = std::clamp(lerp(base_fov, target_end_fov, s), kMinFovDeg, kMaxFovDeg);
            break;
        }
        case CameraPrimitive::WhipPan: {
            const double s = whip_ease(u);
            pose.pos = lerp(spec.start_pos, spec.end_pos, s);
            pose.target = lerp(spec.start_target, spec.end_target, s);
            pose.fov_deg = std::clamp(lerp(base_fov, target_end_fov, s), kMinFovDeg, kMaxFovDeg);
            break;
        }
        case CameraPrimitive::CrashZoom: {
            const double s_pos = smoothstep(u);
            const double s_fov = crash_zoom_ease(u);
            pose.pos = lerp(spec.start_pos, spec.end_pos, s_pos);
            pose.target = lerp(spec.start_target, spec.end_target, s_pos);
            pose.fov_deg = std::clamp(lerp(base_fov, target_end_fov, s_fov), kMinFovDeg, kMaxFovDeg);
            break;
        }
        case CameraPrimitive::Orbit: {
            const double s = smootherstep(u);
            pose.target = lerp(spec.start_target, spec.end_target, s);
            const Vec3 r0 = spec.start_pos - spec.start_target;
            const Vec3 r1 = spec.end_pos - spec.end_target;
            const double rad0 = std::hypot(r0.x, r0.z);
            const double rad1 = std::hypot(r1.x, r1.z);

            double delta_rad = spec.orbit_deg * kDegToRad;
            // If orbit_deg was omitted (0) but start_pos and end_pos define distinct orbit points,
            // derive the shortest signed arc around the target so the camera never cuts through it.
            if (std::abs(delta_rad) <= 1e-6 && rad0 > 1e-3 && rad1 > 1e-3) {
                delta_rad = wrap_angle_pi(std::atan2(r1.x, r1.z) - std::atan2(r0.x, r0.z));
            }
            if (std::abs(delta_rad) > 1e-6) {
                const double rad_cur = lerp(rad0, rad1, s);
                const double angle0 = std::atan2(r0.x, r0.z);
                const double angle_cur = angle0 + delta_rad * s;
                const double dy_cur = lerp(r0.y, r1.y, s);
                pose.pos = {
                    pose.target.x + rad_cur * std::sin(angle_cur),
                    pose.target.y + dy_cur,
                    pose.target.z + rad_cur * std::cos(angle_cur),
                };
            } else {
                pose.pos = lerp(spec.start_pos, spec.end_pos, s);
            }
            pose.fov_deg = std::clamp(lerp(base_fov, target_end_fov, s), kMinFovDeg, kMaxFovDeg);
            break;
        }
        case CameraPrimitive::CustomKeyframes:
            break;
    }

    build_camera_basis(pose);

    double eff_amp = spec.handheld_amp;
    if (spec.primitive == CameraPrimitive::HandheldDrift && eff_amp <= 0.0) {
        eff_amp = 0.015;
    }
    if (eff_amp > 0.0) {
        apply_handheld_breathing(pose, eff_amp, clamped_frame, fps);
    }
    return pose;
}

// -----------------------------------------------------------------------------
// 8. Precomputed Camera Projection & Near-Plane Safe Screen-Space Mapping
// -----------------------------------------------------------------------------
struct CameraProjection {
    CameraPose pose{};
    int width = 1344;
    int height = 768;
    double tan_half_h = 0.0;
    double tan_half_v = 0.0;
    double near_plane = kDefaultNearPlane;
    double far_plane = kDefaultFarPlane;
};

inline CameraProjection make_projection(
    const CameraPose& pose,
    int width,
    int height,
    double near_plane = kDefaultNearPlane,
    double far_plane = kDefaultFarPlane
) {
    CameraProjection proj;
    proj.pose = pose;
    proj.width = std::max(1, width);
    proj.height = std::max(1, height);
    const double aspect = static_cast<double>(proj.width) / static_cast<double>(proj.height);
    const FovTangents t = diag_fov_to_tan_half_vh(pose.fov_deg, aspect);
    proj.tan_half_h = t.tan_half_h;
    proj.tan_half_v = t.tan_half_v;
    proj.near_plane = std::max(1e-4, near_plane);
    proj.far_plane = std::max(proj.near_plane + 1.0, far_plane);
    return proj;
}

struct ProjectedPoint {
    double px = 0.0;      // Pixel X [0, width)
    double py = 0.0;      // Pixel Y [0, height), 0 = top
    double depth = 0.0;   // Positive distance along camera forward axis (meters)
    bool in_front = false;
};

inline Vec3 world_to_camera(const Vec3& world_pt, const CameraPose& pose) {
    const Vec3 rel = world_pt - pose.pos;
    return {
        dot(rel, pose.right),
        dot(rel, pose.up),
        dot(rel, pose.forward),
    };
}

inline ProjectedPoint project_camera_to_pixel(const Vec3& cam, const CameraProjection& proj) {
    ProjectedPoint out;
    out.depth = cam.z;
    if (cam.z < proj.near_plane) {
        out.in_front = false;
        return out;
    }
    const double ndc_x = cam.x / (cam.z * proj.tan_half_h);
    const double ndc_y = cam.y / (cam.z * proj.tan_half_v);
    out.px = (0.5 + 0.5 * ndc_x) * static_cast<double>(proj.width);
    out.py = (0.5 - 0.5 * ndc_y) * static_cast<double>(proj.height);
    out.in_front = true;
    return out;
}

inline ProjectedPoint project_world_to_pixel(
    const Vec3& world_pt,
    const CameraPose& pose,
    int width,
    int height
) {
    const CameraProjection proj = make_projection(pose, width, height);
    return project_camera_to_pixel(world_to_camera(world_pt, pose), proj);
}

}  // namespace studio_cam
