// =============================================================================
// AI Animation Studio — Local C++20 OpenMP 3D Box Previs Rasterizer (`rasterizer.cpp`)
// Zero external dependencies (C++20 stdlib + OpenMP + `camera_presets.h` + `ffmpeg` pipe).
//
// Compile: g++ -std=c++20 -O3 -fopenmp cpp_engine/rasterizer.cpp -o cpp_engine/rasterizer
// Usage:   ./cpp_engine/rasterizer <scene_shot.json> <output_dir>
//
// Outputs (per `02-cpp-previs-lead.md` & `previs-spec.md`):
//   1. layout_{shot_id}.mp4        — Color-coded 3D stand-in boxes + environment (ControlNet layout)
//   2. env_depth_{shot_id}.mp4     — Character-free log-depth grayscale map (ControlNet depth)
//   3. env_wire_{shot_id}.mp4      — Character-free Z-tested wireframe edges (ControlNet canny)
//   4. contact_sheet_{shot_id}.png — 3x2 grid of 6 evenly spaced labeled frames (Subagent 04 QC)
//   5. placement_map_{shot_id}.png — 2D color-dot screen map when emit_placement_map == true
//   6. layout_frame0_{shot_id}.png — Frame-0 3D layout snapshot for Node A FLUX.2 grounding
// =============================================================================

#include "camera_presets.h"

#include <algorithm>
#include <array>
#include <cctype>
#include <cmath>
#include <csignal>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>
#include <string_view>
#include <variant>
#include <vector>

#if defined(__unix__) || defined(__APPLE__)
#include <sys/wait.h>
#endif

#ifdef _OPENMP
#include <omp.h>
#endif

namespace fs = std::filesystem;
using namespace studio_cam;

namespace {

// =============================================================================
// 1. Zero-Dependency Strict JSON Parser
// =============================================================================
struct JsonValue {
    using Object = std::map<std::string, JsonValue>;
    using Array = std::vector<JsonValue>;
    using Storage = std::variant<std::nullptr_t, bool, double, std::string, Array, Object>;

    Storage data = nullptr;

    bool is_null() const { return std::holds_alternative<std::nullptr_t>(data); }
    bool is_bool() const { return std::holds_alternative<bool>(data); }
    bool is_number() const { return std::holds_alternative<double>(data); }
    bool is_string() const { return std::holds_alternative<std::string>(data); }
    bool is_array() const { return std::holds_alternative<Array>(data); }
    bool is_object() const { return std::holds_alternative<Object>(data); }

    bool as_bool(bool def = false) const { return is_bool() ? std::get<bool>(data) : def; }
    double as_double(double def = 0.0) const { return is_number() ? std::get<double>(data) : def; }
    int as_int(int def = 0) const { return is_number() ? static_cast<int>(std::llround(std::get<double>(data))) : def; }
    const std::string& as_string() const {
        if (!is_string()) throw std::runtime_error("JSON value is not a string");
        return std::get<std::string>(data);
    }
    const Array& as_array() const {
        if (!is_array()) throw std::runtime_error("JSON value is not an array");
        return std::get<Array>(data);
    }
    const Object& as_object() const {
        if (!is_object()) throw std::runtime_error("JSON value is not an object");
        return std::get<Object>(data);
    }
    bool has(const std::string& key) const {
        return is_object() && std::get<Object>(data).count(key) > 0;
    }
    const JsonValue& at(const std::string& key) const {
        const auto& obj = as_object();
        auto it = obj.find(key);
        if (it == obj.end()) throw std::runtime_error("Missing required JSON key: " + key);
        return it->second;
    }
};

class JsonParser {
public:
    explicit JsonParser(std::string_view src) : s_(src) {}

    JsonValue parse() {
        skip_ws();
        JsonValue v = parse_value();
        skip_ws();
        if (pos_ != s_.size()) {
            throw std::runtime_error("Trailing characters in JSON at byte " + std::to_string(pos_));
        }
        return v;
    }

private:
    std::string_view s_;
    std::size_t pos_ = 0;

    void skip_ws() {
        while (pos_ < s_.size() && std::isspace(static_cast<unsigned char>(s_[pos_]))) {
            ++pos_;
        }
    }

    char peek() const {
        if (pos_ >= s_.size()) throw std::runtime_error("Unexpected end of JSON input");
        return s_[pos_];
    }

    char get() {
        char c = peek();
        ++pos_;
        return c;
    }

    JsonValue parse_value() {
        skip_ws();
        char c = peek();
        if (c == '{') return parse_object();
        if (c == '[') return parse_array();
        if (c == '"') return JsonValue{parse_string()};
        if (c == 't' || c == 'f') return parse_bool();
        if (c == 'n') return parse_null();
        if (c == '-' || std::isdigit(static_cast<unsigned char>(c))) return parse_number();
        throw std::runtime_error(std::string("Unexpected JSON token '") + c + "' at byte " + std::to_string(pos_));
    }

    JsonValue parse_object() {
        get();  // '{'
        JsonValue::Object obj;
        skip_ws();
        if (peek() == '}') {
            get();
            return JsonValue{std::move(obj)};
        }
        while (true) {
            skip_ws();
            if (peek() != '"') throw std::runtime_error("Expected string key in JSON object");
            std::string key = parse_string();
            skip_ws();
            if (get() != ':') throw std::runtime_error("Expected ':' after JSON key: " + key);
            obj[std::move(key)] = parse_value();
            skip_ws();
            char next = get();
            if (next == '}') break;
            if (next != ',') throw std::runtime_error("Expected ',' or '}' in JSON object");
        }
        return JsonValue{std::move(obj)};
    }

    JsonValue parse_array() {
        get();  // '['
        JsonValue::Array arr;
        skip_ws();
        if (peek() == ']') {
            get();
            return JsonValue{std::move(arr)};
        }
        while (true) {
            arr.push_back(parse_value());
            skip_ws();
            char next = get();
            if (next == ']') break;
            if (next != ',') throw std::runtime_error("Expected ',' or ']' in JSON array");
        }
        return JsonValue{std::move(arr)};
    }

    std::string parse_string() {
        if (get() != '"') throw std::runtime_error("Expected '\"'");
        std::string out;
        while (pos_ < s_.size()) {
            char c = get();
            if (c == '"') return out;
            if (c == '\\') {
                char e = get();
                switch (e) {
                    case '"': out.push_back('"'); break;
                    case '\\': out.push_back('\\'); break;
                    case '/': out.push_back('/'); break;
                    case 'b': out.push_back('\b'); break;
                    case 'f': out.push_back('\f'); break;
                    case 'n': out.push_back('\n'); break;
                    case 'r': out.push_back('\r'); break;
                    case 't': out.push_back('\t'); break;
                    case 'u': {
                        if (pos_ + 4 > s_.size()) throw std::runtime_error("Truncated \\u escape in JSON");
                        unsigned int code = 0;
                        for (int i = 0; i < 4; ++i) {
                            char h = get();
                            code <<= 4;
                            if (h >= '0' && h <= '9') code |= static_cast<unsigned int>(h - '0');
                            else if (h >= 'a' && h <= 'f') code |= static_cast<unsigned int>(h - 'a' + 10);
                            else if (h >= 'A' && h <= 'F') code |= static_cast<unsigned int>(h - 'A' + 10);
                            else throw std::runtime_error("Invalid hex in \\u escape");
                        }
                        if (code < 0x80) {
                            out.push_back(static_cast<char>(code));
                        } else if (code < 0x800) {
                            out.push_back(static_cast<char>(0xC0 | (code >> 6)));
                            out.push_back(static_cast<char>(0x80 | (code & 0x3F)));
                        } else {
                            out.push_back(static_cast<char>(0xE0 | (code >> 12)));
                            out.push_back(static_cast<char>(0x80 | ((code >> 6) & 0x3F)));
                            out.push_back(static_cast<char>(0x80 | (code & 0x3F)));
                        }
                        break;
                    }
                    default:
                        throw std::runtime_error(std::string("Invalid JSON escape \\") + e);
                }
            } else {
                out.push_back(c);
            }
        }
        throw std::runtime_error("Unterminated JSON string");
    }

    JsonValue parse_bool() {
        if (s_.substr(pos_, 4) == "true") { pos_ += 4; return JsonValue{true}; }
        if (s_.substr(pos_, 5) == "false") { pos_ += 5; return JsonValue{false}; }
        throw std::runtime_error("Invalid boolean literal in JSON");
    }

    JsonValue parse_null() {
        if (s_.substr(pos_, 4) == "null") { pos_ += 4; return JsonValue{nullptr}; }
        throw std::runtime_error("Invalid null literal in JSON");
    }

    JsonValue parse_number() {
        const std::size_t start = pos_;
        if (pos_ < s_.size() && s_[pos_] == '-') ++pos_;
        const std::size_t digits_start = pos_;
        while (pos_ < s_.size() && std::isdigit(static_cast<unsigned char>(s_[pos_]))) ++pos_;
        if (pos_ == digits_start) {
            throw std::runtime_error("Invalid numeric literal in JSON at byte " + std::to_string(start));
        }
        if (pos_ < s_.size() && s_[pos_] == '.') {
            ++pos_;
            const std::size_t frac_start = pos_;
            while (pos_ < s_.size() && std::isdigit(static_cast<unsigned char>(s_[pos_]))) ++pos_;
            if (pos_ == frac_start) {
                throw std::runtime_error("Trailing decimal point in JSON number at byte " + std::to_string(start));
            }
        }
        if (pos_ < s_.size() && (s_[pos_] == 'e' || s_[pos_] == 'E')) {
            ++pos_;
            if (pos_ < s_.size() && (s_[pos_] == '+' || s_[pos_] == '-')) ++pos_;
            const std::size_t exp_start = pos_;
            while (pos_ < s_.size() && std::isdigit(static_cast<unsigned char>(s_[pos_]))) ++pos_;
            if (pos_ == exp_start) {
                throw std::runtime_error("Incomplete exponent in JSON number at byte " + std::to_string(start));
            }
        }
        const std::string tok(s_.substr(start, pos_ - start));
        return JsonValue{std::stod(tok)};
    }
};

// =============================================================================
// 2. Color, Scene Structures & Safe JSON Deserialization
// =============================================================================
struct RGB {
    uint8_t r = 0;
    uint8_t g = 0;
    uint8_t b = 0;
};

RGB parse_hex_color(std::string_view hex, RGB fallback = {148, 163, 184}) {
    if (!hex.empty() && hex.front() == '#') hex.remove_prefix(1);
    if (hex.size() != 6) return fallback;
    auto hex_nibble = [](char c) -> int {
        if (c >= '0' && c <= '9') return c - '0';
        if (c >= 'a' && c <= 'f') return c - 'a' + 10;
        if (c >= 'A' && c <= 'F') return c - 'A' + 10;
        return -1;
    };
    int v[6];
    for (int i = 0; i < 6; ++i) {
        v[i] = hex_nibble(hex[static_cast<std::size_t>(i)]);
        if (v[i] < 0) return fallback;
    }
    return {
        static_cast<uint8_t>((v[0] << 4) | v[1]),
        static_cast<uint8_t>((v[2] << 4) | v[3]),
        static_cast<uint8_t>((v[4] << 4) | v[5]),
    };
}

RGB color_from_name(std::string_view name, RGB fallback) {
    if (name == "ORANGE") return {0xFF, 0x8C, 0x00};
    if (name == "BLUE")   return {0x1E, 0x90, 0xFF};
    if (name == "BLACK")  return {0x1A, 0x1A, 0x1A};
    if (name == "WHITE")  return {0xF2, 0xF2, 0xF2};
    if (name == "RED")    return {0xDC, 0x26, 0x26};
    if (name == "PURPLE") return {0x93, 0x33, 0xEA};
    if (name == "GREEN")  return {0x16, 0xA3, 0x4A};
    if (name == "PINK")   return {0xEC, 0x48, 0x99};
    return fallback;
}

RGB scale_rgb(RGB c, double factor) {
    auto clamp_u8 = [](double x) -> uint8_t {
        return static_cast<uint8_t>(std::clamp(std::lround(x), 0L, 255L));
    };
    return {clamp_u8(c.r * factor), clamp_u8(c.g * factor), clamp_u8(c.b * factor)};
}

// Strips any directory prefix so output filenames can never escape `<output_dir>`.
std::string safe_basename(const std::string& raw, const std::string& fallback) {
    const std::string base = fs::path(raw).filename().string();
    if (base.empty() || base == "." || base == "..") return fallback;
    return base;
}

Vec3 parse_vec3(const JsonValue& v) {
    const auto& arr = v.as_array();
    if (arr.size() != 3) throw std::runtime_error("Expected 3-element array for Vec3");
    return {arr[0].as_double(), arr[1].as_double(), arr[2].as_double()};
}

struct EnvBox {
    std::string id;
    Vec3 center;
    Vec3 size;
    RGB color{51, 65, 85};
    bool foreground_silhouette = false;
};

struct StandinKeyframe {
    int frame = 0;
    Vec3 pos;
    Vec3 size{0.48, 1.70, 0.30};
    double yaw_deg = 0.0;
};

struct Standin {
    std::string id;
    std::string label;
    std::string role = "character";  // "character" | "crowd" | "trigger_extra" | "prop"
    std::string color_name;
    RGB color{255, 140, 0};
    std::vector<StandinKeyframe> keyframes;

    bool is_actor() const { return role != "prop"; }
};

struct OutputNames {
    std::string layout_mp4;
    std::string env_depth_mp4;
    std::string env_wire_mp4;
    std::string contact_sheet_png;
    std::string placement_map_png;  // empty if null
    std::string layout_frame0_png;  // Frame-0 3D layout snapshot for Node A grounding
};

struct SceneConfig {
    std::string shot_id = "S01";
    int act = 1;
    int frames = 124;
    int fps = 24;
    int width = 1344;
    int height = 768;
    std::string previs_mode = "cpp_layout";
    bool emit_placement_map = false;
    OutputNames outputs;
    CameraSpec camera;
    std::vector<EnvBox> env_boxes;
    std::vector<Standin> standins;
};

SceneConfig load_scene_config(const fs::path& json_path) {
    std::ifstream in(json_path);
    if (!in) throw std::runtime_error("Cannot open scene JSON: " + json_path.string());
    std::ostringstream ss;
    ss << in.rdbuf();
    const std::string text = ss.str();

    JsonValue root = JsonParser(text).parse();
    SceneConfig sc;
    sc.shot_id = root.has("shot_id") ? root.at("shot_id").as_string() : "S01";
    sc.act = root.has("act") ? root.at("act").as_int(1) : 1;
    sc.frames = std::max(1, root.at("frames").as_int(124));
    sc.fps = std::max(1, root.has("fps") ? root.at("fps").as_int(24) : 24);
    sc.width = std::max(64, root.at("width").as_int(1344));
    sc.height = std::max(64, root.at("height").as_int(768));
    // Ensure even dimensions for libx264 yuv420p
    sc.width &= ~1;
    sc.height &= ~1;
    sc.previs_mode = root.has("previs_mode") ? root.at("previs_mode").as_string() : "cpp_layout";
    sc.emit_placement_map = root.has("emit_placement_map") ? root.at("emit_placement_map").as_bool(false) : false;

    const auto& outs = root.at("outputs");
    sc.outputs.layout_mp4 = safe_basename(
        outs.has("layout_mp4") && outs.at("layout_mp4").is_string() ? outs.at("layout_mp4").as_string() : "",
        "layout_" + sc.shot_id + ".mp4"
    );
    sc.outputs.env_depth_mp4 = safe_basename(
        outs.has("env_depth_mp4") && outs.at("env_depth_mp4").is_string() ? outs.at("env_depth_mp4").as_string() : "",
        "env_depth_" + sc.shot_id + ".mp4"
    );
    sc.outputs.env_wire_mp4 = safe_basename(
        outs.has("env_wire_mp4") && outs.at("env_wire_mp4").is_string() ? outs.at("env_wire_mp4").as_string() : "",
        "env_wire_" + sc.shot_id + ".mp4"
    );
    sc.outputs.contact_sheet_png = safe_basename(
        outs.has("contact_sheet_png") && outs.at("contact_sheet_png").is_string() ? outs.at("contact_sheet_png").as_string() : "",
        "contact_sheet_" + sc.shot_id + ".png"
    );
    if (outs.has("placement_map_png") && outs.at("placement_map_png").is_string()) {
        sc.outputs.placement_map_png = safe_basename(outs.at("placement_map_png").as_string(), "placement_map_" + sc.shot_id + ".png");
    } else if (sc.emit_placement_map) {
        sc.outputs.placement_map_png = "placement_map_" + sc.shot_id + ".png";
    }
    if (outs.has("layout_frame0_png")) {
        if (outs.at("layout_frame0_png").is_string()) {
            sc.outputs.layout_frame0_png = safe_basename(outs.at("layout_frame0_png").as_string(), "layout_frame0_" + sc.shot_id + ".png");
        }
    } else {
        sc.outputs.layout_frame0_png = "layout_frame0_" + sc.shot_id + ".png";
    }

    const auto& cam = root.at("camera");
    sc.camera.primitive = parse_camera_primitive(cam.at("primitive").as_string());
    sc.camera.lens_mm = cam.has("lens_mm") ? cam.at("lens_mm").as_double(50.0) : 50.0;
    sc.camera.fov_deg = cam.has("fov_deg") ? cam.at("fov_deg").as_double(lens_mm_to_diag_fov_deg(sc.camera.lens_mm))
                                           : lens_mm_to_diag_fov_deg(sc.camera.lens_mm);
    sc.camera.end_fov_deg = cam.has("end_fov_deg") ? cam.at("end_fov_deg").as_double(sc.camera.fov_deg) : sc.camera.fov_deg;
    sc.camera.orbit_deg = cam.has("orbit_deg") ? cam.at("orbit_deg").as_double(0.0) : 0.0;
    if (cam.has("start_pos")) sc.camera.start_pos = parse_vec3(cam.at("start_pos"));
    if (cam.has("end_pos")) sc.camera.end_pos = parse_vec3(cam.at("end_pos"));
    else sc.camera.end_pos = sc.camera.start_pos;
    if (cam.has("start_target")) sc.camera.start_target = parse_vec3(cam.at("start_target"));
    if (cam.has("end_target")) sc.camera.end_target = parse_vec3(cam.at("end_target"));
    else sc.camera.end_target = sc.camera.start_target;
    sc.camera.roll_deg = cam.has("roll_deg") ? cam.at("roll_deg").as_double(0.0) : 0.0;
    sc.camera.handheld_amp = cam.has("handheld_amp") ? cam.at("handheld_amp").as_double(0.0) : 0.0;

    if (cam.has("keyframes") && cam.at("keyframes").is_array()) {
        for (const auto& kjv : cam.at("keyframes").as_array()) {
            CameraKeyframe kf;
            kf.frame = kjv.at("frame").as_int(0);
            kf.pos = parse_vec3(kjv.at("pos"));
            kf.target = parse_vec3(kjv.at("target"));
            kf.fov_deg = kjv.has("fov_deg") ? kjv.at("fov_deg").as_double(sc.camera.fov_deg) : sc.camera.fov_deg;
            kf.roll_deg = kjv.has("roll_deg") ? kjv.at("roll_deg").as_double(0.0) : 0.0;
            sc.camera.keyframes.push_back(kf);
        }
    }

    if (root.has("environment_boxes") && root.at("environment_boxes").is_array()) {
        for (const auto& bv : root.at("environment_boxes").as_array()) {
            EnvBox eb;
            eb.id = bv.has("id") ? bv.at("id").as_string() : "env_box";
            eb.center = parse_vec3(bv.at("center"));
            eb.size = parse_vec3(bv.at("size"));
            eb.foreground_silhouette = bv.has("foreground_silhouette") ? bv.at("foreground_silhouette").as_bool(false) : false;
            RGB def_col = eb.foreground_silhouette ? RGB{15, 23, 42} : RGB{51, 65, 85};
            eb.color = bv.has("color_hex") && bv.at("color_hex").is_string()
                ? parse_hex_color(bv.at("color_hex").as_string(), def_col) : def_col;
            sc.env_boxes.push_back(std::move(eb));
        }
    }

    if (root.has("standins") && root.at("standins").is_array()) {
        for (const auto& sv : root.at("standins").as_array()) {
            Standin st;
            st.id = sv.has("id") ? sv.at("id").as_string() : "STANDIN";
            st.label = sv.has("label") && sv.at("label").is_string() ? sv.at("label").as_string() : st.id;
            st.role = sv.has("role") && sv.at("role").is_string() ? sv.at("role").as_string() : "character";
            st.color_name = sv.has("color_name") && sv.at("color_name").is_string() ? sv.at("color_name").as_string() : "";
            RGB by_name = color_from_name(st.color_name, RGB{255, 140, 0});
            st.color = sv.has("color_hex") && sv.at("color_hex").is_string()
                ? parse_hex_color(sv.at("color_hex").as_string(), by_name) : by_name;
            std::vector<StandinKeyframe> raw_kfs;
            if (sv.has("keyframes") && sv.at("keyframes").is_array()) {
                for (const auto& kfv : sv.at("keyframes").as_array()) {
                    StandinKeyframe kf;
                    kf.frame = kfv.at("frame").as_int(0);
                    kf.pos = parse_vec3(kfv.at("pos"));
                    kf.size = parse_vec3(kfv.at("size"));
                    kf.yaw_deg = kfv.has("yaw_deg") ? kfv.at("yaw_deg").as_double(0.0) : 0.0;
                    raw_kfs.push_back(kf);
                }
            }
            std::stable_sort(raw_kfs.begin(), raw_kfs.end(), [](const StandinKeyframe& a, const StandinKeyframe& b) {
                return a.frame < b.frame;
            });
            // Deduplicate identical frame numbers (keeping latest entry per frame)
            for (const auto& kf : raw_kfs) {
                if (!st.keyframes.empty() && st.keyframes.back().frame == kf.frame) {
                    st.keyframes.back() = kf;
                } else {
                    st.keyframes.push_back(kf);
                }
            }
            sc.standins.push_back(std::move(st));
        }
    }
    return sc;
}

// Monotone PCHIP interpolation for 3+ stand-in keyframes (continuous velocity, zero overshoot);
// smoothstep for 2 keyframes.
StandinKeyframe eval_standin(const Standin& st, int frame) {
    const auto& kfs = st.keyframes;
    if (kfs.empty()) return {};
    if (kfs.size() == 1 || frame <= kfs.front().frame) return kfs.front();
    if (frame >= kfs.back().frame) return kfs.back();

    std::size_t seg = 0;
    for (std::size_t i = 0; i + 1 < kfs.size(); ++i) {
        if (frame >= kfs[i].frame && frame <= kfs[i + 1].frame) {
            seg = i;
            break;
        }
    }
    const auto& k1 = kfs[seg];
    const auto& k2 = kfs[seg + 1];
    const double span = static_cast<double>(std::max(1, k2.frame - k1.frame));
    const double u = static_cast<double>(frame - k1.frame) / span;

    StandinKeyframe out;
    out.frame = frame;
    if (kfs.size() == 2) {
        const double s = smoothstep(u);
        out.pos = lerp(k1.pos, k2.pos, s);
        out.size = lerp(k1.size, k2.size, s);
        const double delta_rad = wrap_angle_pi((k2.yaw_deg - k1.yaw_deg) * kDegToRad);
        out.yaw_deg = k1.yaw_deg + (delta_rad * kRadToDeg) * s;
        return out;
    }

    const std::size_t n = kfs.size();
    std::vector<double> ts(n), px(n), py(n), pz(n), sx(n), sy(n), sz(n), yaw(n);
    for (std::size_t i = 0; i < n; ++i) {
        ts[i] = static_cast<double>(kfs[i].frame);
        px[i] = kfs[i].pos.x;  py[i] = kfs[i].pos.y;  pz[i] = kfs[i].pos.z;
        sx[i] = kfs[i].size.x; sy[i] = kfs[i].size.y; sz[i] = kfs[i].size.z;
        if (i == 0) {
            yaw[i] = kfs[i].yaw_deg;
        } else {
            const double step_deg = wrap_angle_pi((kfs[i].yaw_deg - kfs[i - 1].yaw_deg) * kDegToRad) * kRadToDeg;
            yaw[i] = yaw[i - 1] + step_deg;
        }
    }
    out.pos = {
        eval_pchip_scalar(ts, px, seg, u),
        eval_pchip_scalar(ts, py, seg, u),
        eval_pchip_scalar(ts, pz, seg, u),
    };
    out.size = {
        std::max(0.05, eval_pchip_scalar(ts, sx, seg, u)),
        std::max(0.05, eval_pchip_scalar(ts, sy, seg, u)),
        std::max(0.05, eval_pchip_scalar(ts, sz, seg, u)),
    };
    out.yaw_deg = eval_pchip_scalar(ts, yaw, seg, u);
    return out;
}

// =============================================================================
// 3. Zero-Dependency PNG Encoder (Valid Uncompressed DEFLATE + CRC32 + Adler32)
// =============================================================================
struct ImageRGB {
    int width = 0;
    int height = 0;
    std::vector<uint8_t> data;  // width * height * 3

    ImageRGB() = default;
    ImageRGB(int w, int h, RGB fill = {0, 0, 0})
        : width(w), height(h), data(static_cast<std::size_t>(w) * static_cast<std::size_t>(h) * 3) {
        clear(fill);
    }

    void clear(RGB c) {
        const std::size_t n = static_cast<std::size_t>(width) * static_cast<std::size_t>(height);
        for (std::size_t i = 0; i < n; ++i) {
            data[i * 3 + 0] = c.r;
            data[i * 3 + 1] = c.g;
            data[i * 3 + 2] = c.b;
        }
    }

    void set_pixel(int x, int y, RGB c) {
        if (x < 0 || y < 0 || x >= width || y >= height) return;
        const std::size_t idx = (static_cast<std::size_t>(y) * static_cast<std::size_t>(width) + static_cast<std::size_t>(x)) * 3;
        data[idx + 0] = c.r;
        data[idx + 1] = c.g;
        data[idx + 2] = c.b;
    }

    RGB get_pixel(int x, int y) const {
        x = std::clamp(x, 0, width - 1);
        y = std::clamp(y, 0, height - 1);
        const std::size_t idx = (static_cast<std::size_t>(y) * static_cast<std::size_t>(width) + static_cast<std::size_t>(x)) * 3;
        return {data[idx + 0], data[idx + 1], data[idx + 2]};
    }
};

uint32_t crc32_compute(const uint8_t* bytes, std::size_t len) {
    static const std::array<uint32_t, 256> table = [] {
        std::array<uint32_t, 256> t{};
        for (uint32_t n = 0; n < 256; ++n) {
            uint32_t c = n;
            for (int k = 0; k < 8; ++k) {
                c = (c & 1U) ? (0xEDB88320U ^ (c >> 1U)) : (c >> 1U);
            }
            t[n] = c;
        }
        return t;
    }();
    uint32_t c = 0xFFFFFFFFU;
    for (std::size_t i = 0; i < len; ++i) {
        c = table[(c ^ bytes[i]) & 0xFFU] ^ (c >> 8U);
    }
    return c ^ 0xFFFFFFFFU;
}

void write_be32(std::vector<uint8_t>& out, uint32_t v) {
    out.push_back(static_cast<uint8_t>((v >> 24) & 0xFF));
    out.push_back(static_cast<uint8_t>((v >> 16) & 0xFF));
    out.push_back(static_cast<uint8_t>((v >> 8) & 0xFF));
    out.push_back(static_cast<uint8_t>(v & 0xFF));
}

void write_png_chunk(std::vector<uint8_t>& out, const char type[4], const std::vector<uint8_t>& payload) {
    write_be32(out, static_cast<uint32_t>(payload.size()));
    const std::size_t crc_start = out.size();
    out.insert(out.end(), type, type + 4);
    out.insert(out.end(), payload.begin(), payload.end());
    const uint32_t crc = crc32_compute(out.data() + crc_start, 4 + payload.size());
    write_be32(out, crc);
}

void save_png(const fs::path& path, const ImageRGB& img) {
    const std::size_t row_bytes = 1 + static_cast<std::size_t>(img.width) * 3;
    std::vector<uint8_t> raw;
    raw.reserve(row_bytes * static_cast<std::size_t>(img.height));
    for (int y = 0; y < img.height; ++y) {
        raw.push_back(0);  // Filter type: None
        const std::size_t src_off = static_cast<std::size_t>(y) * static_cast<std::size_t>(img.width) * 3;
        raw.insert(raw.end(), img.data.begin() + static_cast<std::ptrdiff_t>(src_off),
                   img.data.begin() + static_cast<std::ptrdiff_t>(src_off + static_cast<std::size_t>(img.width) * 3));
    }

    // Wrap raw scanlines in valid zlib stored DEFLATE stream (RFC 1950 + RFC 1951)
    std::vector<uint8_t> zlib_data;
    zlib_data.reserve(raw.size() + (raw.size() / 65535 + 2) * 5 + 6);
    zlib_data.push_back(0x78);  // CMF: DEFLATE, 32K window
    zlib_data.push_back(0x01);  // FLG: FCHECK valid, no dict

    uint32_t s1 = 1, s2 = 0;
    constexpr uint32_t kModAdler = 65521;
    std::size_t offset = 0;
    while (offset < raw.size()) {
        const std::size_t chunk = std::min<std::size_t>(65535, raw.size() - offset);
        const bool is_final = (offset + chunk == raw.size());
        zlib_data.push_back(is_final ? 0x01 : 0x00);
        const uint16_t len16 = static_cast<uint16_t>(chunk);
        const uint16_t nlen16 = static_cast<uint16_t>(~len16);
        zlib_data.push_back(static_cast<uint8_t>(len16 & 0xFF));
        zlib_data.push_back(static_cast<uint8_t>((len16 >> 8) & 0xFF));
        zlib_data.push_back(static_cast<uint8_t>(nlen16 & 0xFF));
        zlib_data.push_back(static_cast<uint8_t>((nlen16 >> 8) & 0xFF));
        for (std::size_t i = 0; i < chunk; ++i) {
            const uint8_t b = raw[offset + i];
            zlib_data.push_back(b);
            s1 = (s1 + b) % kModAdler;
            s2 = (s2 + s1) % kModAdler;
        }
        offset += chunk;
    }
    write_be32(zlib_data, (s2 << 16) | s1);

    std::vector<uint8_t> png;
    static constexpr uint8_t kSig[8] = {137, 80, 78, 71, 13, 10, 26, 10};
    png.insert(png.end(), kSig, kSig + 8);

    std::vector<uint8_t> ihdr;
    write_be32(ihdr, static_cast<uint32_t>(img.width));
    write_be32(ihdr, static_cast<uint32_t>(img.height));
    ihdr.push_back(8);  // Bit depth 8
    ihdr.push_back(2);  // Color type 2 (Truecolor RGB)
    ihdr.push_back(0);  // Compression
    ihdr.push_back(0);  // Filter
    ihdr.push_back(0);  // Interlace
    write_png_chunk(png, "IHDR", ihdr);
    write_png_chunk(png, "IDAT", zlib_data);
    write_png_chunk(png, "IEND", {});

    std::ofstream out(path, std::ios::binary);
    if (!out) throw std::runtime_error("Failed to write PNG: " + path.string());
    out.write(reinterpret_cast<const char*>(png.data()), static_cast<std::streamsize>(png.size()));
    if (!out) throw std::runtime_error("I/O error writing PNG: " + path.string());
}

// =============================================================================
// 4. Minimal 5x7 Bitmap Font & 2D Drawing Primitives (Contact Sheet & Placement Map)
// =============================================================================
std::array<uint8_t, 7> glyph_5x7(char raw_c) {
    char c = static_cast<char>(std::toupper(static_cast<unsigned char>(raw_c)));
    switch (c) {
        case '0': return {0x0E,0x11,0x13,0x15,0x19,0x11,0x0E};
        case '1': return {0x04,0x0C,0x04,0x04,0x04,0x04,0x0E};
        case '2': return {0x0E,0x11,0x01,0x02,0x04,0x08,0x1F};
        case '3': return {0x1F,0x02,0x04,0x02,0x01,0x11,0x0E};
        case '4': return {0x02,0x06,0x0A,0x12,0x1F,0x02,0x02};
        case '5': return {0x1F,0x10,0x1E,0x01,0x01,0x11,0x0E};
        case '6': return {0x06,0x08,0x10,0x1E,0x11,0x11,0x0E};
        case '7': return {0x1F,0x01,0x02,0x04,0x08,0x08,0x08};
        case '8': return {0x0E,0x11,0x11,0x0E,0x11,0x11,0x0E};
        case '9': return {0x0E,0x11,0x11,0x0F,0x01,0x02,0x0C};
        case 'A': return {0x0E,0x11,0x11,0x1F,0x11,0x11,0x11};
        case 'B': return {0x1E,0x11,0x11,0x1E,0x11,0x11,0x1E};
        case 'C': return {0x0E,0x11,0x10,0x10,0x10,0x11,0x0E};
        case 'D': return {0x1C,0x12,0x11,0x11,0x11,0x12,0x1C};
        case 'E': return {0x1F,0x10,0x10,0x1E,0x10,0x10,0x1F};
        case 'F': return {0x1F,0x10,0x10,0x1E,0x10,0x10,0x10};
        case 'G': return {0x0E,0x11,0x10,0x17,0x11,0x11,0x0F};
        case 'H': return {0x11,0x11,0x11,0x1F,0x11,0x11,0x11};
        case 'I': return {0x0E,0x04,0x04,0x04,0x04,0x04,0x0E};
        case 'J': return {0x07,0x02,0x02,0x02,0x02,0x12,0x0C};
        case 'K': return {0x11,0x12,0x14,0x18,0x14,0x12,0x11};
        case 'L': return {0x10,0x10,0x10,0x10,0x10,0x10,0x1F};
        case 'M': return {0x11,0x1B,0x15,0x15,0x11,0x11,0x11};
        case 'N': return {0x11,0x19,0x15,0x13,0x11,0x11,0x11};
        case 'O': return {0x0E,0x11,0x11,0x11,0x11,0x11,0x0E};
        case 'P': return {0x1E,0x11,0x11,0x1E,0x10,0x10,0x10};
        case 'Q': return {0x0E,0x11,0x11,0x11,0x15,0x12,0x0D};
        case 'R': return {0x1E,0x11,0x11,0x1E,0x14,0x12,0x11};
        case 'S': return {0x0F,0x10,0x10,0x0E,0x01,0x01,0x1E};
        case 'T': return {0x1F,0x04,0x04,0x04,0x04,0x04,0x04};
        case 'U': return {0x11,0x11,0x11,0x11,0x11,0x11,0x0E};
        case 'V': return {0x11,0x11,0x11,0x11,0x11,0x0A,0x04};
        case 'W': return {0x11,0x11,0x11,0x15,0x15,0x1B,0x11};
        case 'X': return {0x11,0x11,0x0A,0x04,0x0A,0x11,0x11};
        case 'Y': return {0x11,0x11,0x0A,0x04,0x04,0x04,0x04};
        case 'Z': return {0x1F,0x01,0x02,0x04,0x08,0x10,0x1F};
        case '-': return {0x00,0x00,0x00,0x1F,0x00,0x00,0x00};
        case '_': return {0x00,0x00,0x00,0x00,0x00,0x00,0x1F};
        case '.': return {0x00,0x00,0x00,0x00,0x00,0x0C,0x0C};
        case ':': return {0x00,0x0C,0x0C,0x00,0x0C,0x0C,0x00};
        case '/': return {0x01,0x02,0x02,0x04,0x08,0x08,0x10};
        case '|': return {0x04,0x04,0x04,0x04,0x04,0x04,0x04};
        case '(': return {0x02,0x04,0x08,0x08,0x08,0x04,0x02};
        case ')': return {0x08,0x04,0x02,0x02,0x02,0x04,0x08};
        case '%': return {0x18,0x19,0x02,0x04,0x08,0x13,0x03};
        case '=': return {0x00,0x00,0x1F,0x00,0x1F,0x00,0x00};
        default:  return {0x00,0x00,0x00,0x00,0x00,0x00,0x00};
    }
}

void draw_rect_filled(ImageRGB& img, int x0, int y0, int w, int h, RGB c) {
    const int x1 = std::min(img.width, x0 + w);
    const int y1 = std::min(img.height, y0 + h);
    x0 = std::max(0, x0);
    y0 = std::max(0, y0);
    for (int y = y0; y < y1; ++y) {
        for (int x = x0; x < x1; ++x) {
            img.set_pixel(x, y, c);
        }
    }
}

void draw_circle_filled(ImageRGB& img, int cx, int cy, int radius, RGB fill, RGB border, int border_px = 3) {
    const int r_out2 = radius * radius;
    const int r_in = std::max(0, radius - border_px);
    const int r_in2 = r_in * r_in;
    for (int dy = -radius; dy <= radius; ++dy) {
        for (int dx = -radius; dx <= radius; ++dx) {
            const int d2 = dx * dx + dy * dy;
            if (d2 <= r_out2) {
                img.set_pixel(cx + dx, cy + dy, (d2 <= r_in2) ? fill : border);
            }
        }
    }
}

void draw_text(ImageRGB& img, int x, int y, std::string_view text, RGB fg, int scale = 2) {
    int cursor_x = x;
    for (char ch : text) {
        const auto rows = glyph_5x7(ch);
        for (int ry = 0; ry < 7; ++ry) {
            for (int rx = 0; rx < 5; ++rx) {
                if ((rows[static_cast<std::size_t>(ry)] >> (4 - rx)) & 1) {
                    draw_rect_filled(img, cursor_x + rx * scale, y + ry * scale, scale, scale, fg);
                }
            }
        }
        cursor_x += 6 * scale;
    }
}

// =============================================================================
// 5. 3D Box Geometry, Near-Plane & 2D Clipping, Software Z-Buffer Rasterizer
// =============================================================================
struct RenderBuffers {
    ImageRGB layout;
    ImageRGB env_depth;
    ImageRGB env_wire;
    std::vector<float> z_layout;
    std::vector<float> z_env;

    RenderBuffers(int w, int h)
        : layout(w, h),
          env_depth(w, h),
          env_wire(w, h),
          z_layout(static_cast<std::size_t>(w) * static_cast<std::size_t>(h), std::numeric_limits<float>::infinity()),
          z_env(static_cast<std::size_t>(w) * static_cast<std::size_t>(h), std::numeric_limits<float>::infinity()) {}

    void reset() {
        layout.clear({20, 27, 40});       // Deep neutral slate backdrop for ControlNet layout
        env_depth.clear({0, 0, 0});       // Far = black (0)
        env_wire.clear({0, 0, 0});        // Black background for Canny/wireframe
        std::fill(z_layout.begin(), z_layout.end(), std::numeric_limits<float>::infinity());
        std::fill(z_env.begin(), z_env.end(), std::numeric_limits<float>::infinity());
    }
};

// 8 corners of a box centered at `center`, dimensions `size`, rotated by `yaw_deg` around +Y.
// Indices:
//   0: (-x,-y,-z), 1: (+x,-y,-z), 2: (+x,+y,-z), 3: (-x,+y,-z)   [back face -Z]
//   4: (-x,-y,+z), 5: (+x,-y,+z), 6: (+x,+y,+z), 7: (-x,+y,+z)   [front face +Z]
std::array<Vec3, 8> make_box_corners(const Vec3& center, const Vec3& size, double yaw_deg) {
    const double hx = 0.5 * size.x;
    const double hy = 0.5 * size.y;
    const double hz = 0.5 * size.z;
    const double rad = yaw_deg * kDegToRad;
    const std::array<Vec3, 8> local = {{
        {-hx, -hy, -hz}, {+hx, -hy, -hz}, {+hx, +hy, -hz}, {-hx, +hy, -hz},
        {-hx, -hy, +hz}, {+hx, -hy, +hz}, {+hx, +hy, +hz}, {-hx, +hy, +hz},
    }};
    std::array<Vec3, 8> world{};
    for (std::size_t i = 0; i < 8; ++i) {
        world[i] = center + ((std::abs(rad) > 1e-9) ? rotate_y(local[i], rad) : local[i]);
    }
    return world;
}

struct BoxTriDef {
    int a, b, c;
    Vec3 local_normal;
    bool is_front_face;
};

constexpr std::array<BoxTriDef, 12> kBoxTris = {{
    {4, 5, 6, {0, 0, 1}, true},   {4, 6, 7, {0, 0, 1}, true},
    {1, 0, 3, {0, 0, -1}, false}, {1, 3, 2, {0, 0, -1}, false},
    {0, 4, 7, {-1, 0, 0}, false}, {0, 7, 3, {-1, 0, 0}, false},
    {5, 1, 2, {1, 0, 0}, false},  {5, 2, 6, {1, 0, 0}, false},
    {7, 6, 2, {0, 1, 0}, false},  {7, 2, 3, {0, 1, 0}, false},
    {0, 1, 5, {0, -1, 0}, false}, {0, 5, 4, {0, -1, 0}, false},
}};

constexpr std::array<std::pair<int, int>, 12> kBoxEdges = {{
    {0, 1}, {1, 2}, {2, 3}, {3, 0},
    {4, 5}, {5, 6}, {6, 7}, {7, 4},
    {0, 4}, {1, 5}, {2, 6}, {3, 7},
}};

// Clip a camera-space triangle against z >= z_near (Sutherland-Hodgman).
int clip_tri_near(
    const Vec3& v0, const Vec3& v1, const Vec3& v2,
    double z_near,
    std::array<std::array<Vec3, 3>, 2>& out_tris
) {
    std::array<Vec3, 3> in = {v0, v1, v2};
    std::array<Vec3, 4> poly{};
    int count = 0;

    for (int i = 0; i < 3; ++i) {
        const Vec3& curr = in[static_cast<std::size_t>(i)];
        const Vec3& next = in[static_cast<std::size_t>((i + 1) % 3)];
        const bool curr_in = (curr.z >= z_near);
        const bool next_in = (next.z >= z_near);
        if (curr_in) {
            poly[static_cast<std::size_t>(count++)] = curr;
        }
        if (curr_in != next_in) {
            const double t = (z_near - curr.z) / (next.z - curr.z);
            poly[static_cast<std::size_t>(count++)] = lerp(curr, next, t);
        }
    }
    if (count < 3) return 0;
    out_tris[0] = {poly[0], poly[1], poly[2]};
    if (count == 4) {
        out_tris[1] = {poly[0], poly[2], poly[3]};
        return 2;
    }
    return 1;
}

// Rasterizes a camera-space triangle with perspective-correct 1/z depth into `img` + `zbuf`.
void rasterize_cam_triangle(
    const Vec3& c0, const Vec3& c1, const Vec3& c2,
    const CameraProjection& proj,
    RGB color,
    ImageRGB* img,
    std::vector<float>& zbuf
) {
    std::array<std::array<Vec3, 3>, 2> clipped{};
    const int n_tris = clip_tri_near(c0, c1, c2, proj.near_plane, clipped);
    const int W = proj.width;
    const int H = proj.height;

    for (int ti = 0; ti < n_tris; ++ti) {
        const ProjectedPoint p0 = project_camera_to_pixel(clipped[static_cast<std::size_t>(ti)][0], proj);
        const ProjectedPoint p1 = project_camera_to_pixel(clipped[static_cast<std::size_t>(ti)][1], proj);
        const ProjectedPoint p2 = project_camera_to_pixel(clipped[static_cast<std::size_t>(ti)][2], proj);
        if (!p0.in_front || !p1.in_front || !p2.in_front) continue;

        const double area = (p1.px - p0.px) * (p2.py - p0.py) - (p1.py - p0.py) * (p2.px - p0.px);
        if (std::abs(area) < 1e-6) continue;
        const double inv_area = 1.0 / area;

        const int min_x = std::max(0, static_cast<int>(std::floor(std::min({p0.px, p1.px, p2.px}))));
        const int max_x = std::min(W - 1, static_cast<int>(std::ceil(std::max({p0.px, p1.px, p2.px}))));
        const int min_y = std::max(0, static_cast<int>(std::floor(std::min({p0.py, p1.py, p2.py}))));
        const int max_y = std::min(H - 1, static_cast<int>(std::ceil(std::max({p0.py, p1.py, p2.py}))));
        if (min_x > max_x || min_y > max_y) continue;

        const double inv_z0 = 1.0 / p0.depth;
        const double inv_z1 = 1.0 / p1.depth;
        const double inv_z2 = 1.0 / p2.depth;

        for (int y = min_y; y <= max_y; ++y) {
            const double py = static_cast<double>(y) + 0.5;
            const std::size_t row_off = static_cast<std::size_t>(y) * static_cast<std::size_t>(W);
            for (int x = min_x; x <= max_x; ++x) {
                const double px = static_cast<double>(x) + 0.5;
                const double w0 = ((p1.px - px) * (p2.py - py) - (p1.py - py) * (p2.px - px)) * inv_area;
                const double w1 = ((p2.px - px) * (p0.py - py) - (p2.py - py) * (p0.px - px)) * inv_area;
                const double w2 = 1.0 - w0 - w1;
                if (w0 < -1e-6 || w1 < -1e-6 || w2 < -1e-6) continue;

                const double inv_z = w0 * inv_z0 + w1 * inv_z1 + w2 * inv_z2;
                if (inv_z <= 0.0) continue;
                const float z = static_cast<float>(1.0 / inv_z);
                const std::size_t idx = row_off + static_cast<std::size_t>(x);
                if (z < zbuf[idx]) {
                    zbuf[idx] = z;
                    if (img != nullptr) {
                        img->data[idx * 3 + 0] = color.r;
                        img->data[idx * 3 + 1] = color.g;
                        img->data[idx * 3 + 2] = color.b;
                    }
                }
            }
        }
    }
}

// Liang-Barsky 2D line clip to [0, W-1] x [0, H-1], returning clipped [t0, t1] in [0, 1].
bool clip_line_2d(double x0, double y0, double x1, double y1, double max_x, double max_y, double& t0, double& t1) {
    const double dx = x1 - x0;
    const double dy = y1 - y0;
    t0 = 0.0;
    t1 = 1.0;
    auto clip_edge = [&](double p, double q) -> bool {
        if (std::abs(p) < 1e-12) return q >= 0.0;
        const double r = q / p;
        if (p < 0.0) {
            if (r > t1) return false;
            if (r > t0) t0 = r;
        } else {
            if (r < t0) return false;
            if (r < t1) t1 = r;
        }
        return true;
    };
    return clip_edge(-dx, x0) && clip_edge(dx, max_x - x0) &&
           clip_edge(-dy, y0) && clip_edge(dy, max_y - y0);
}

// Draws a 3D line segment clipped to both near-plane and 2D viewport, Z-tested against `zbuf`.
void draw_3d_line(
    Vec3 c0, Vec3 c1,
    const CameraProjection& proj,
    RGB color,
    ImageRGB& img,
    const std::vector<float>& zbuf,
    int thickness = 1,
    float z_bias = 0.04f
) {
    const double zn = proj.near_plane;
    if (c0.z < zn && c1.z < zn) return;
    if (c0.z < zn) {
        const double t = (zn - c0.z) / (c1.z - c0.z);
        c0 = lerp(c0, c1, t);
    } else if (c1.z < zn) {
        const double t = (zn - c1.z) / (c0.z - c1.z);
        c1 = lerp(c1, c0, t);
    }

    const ProjectedPoint p0 = project_camera_to_pixel(c0, proj);
    const ProjectedPoint p1 = project_camera_to_pixel(c1, proj);
    if (!p0.in_front || !p1.in_front) return;

    double ct0 = 0.0, ct1 = 1.0;
    if (!clip_line_2d(p0.px, p0.py, p1.px, p1.py, static_cast<double>(proj.width - 1), static_cast<double>(proj.height - 1), ct0, ct1)) {
        return;
    }

    const double sx0 = lerp(p0.px, p1.px, ct0);
    const double sy0 = lerp(p0.py, p1.py, ct0);
    const double sx1 = lerp(p0.px, p1.px, ct1);
    const double sy1 = lerp(p0.py, p1.py, ct1);
    const double inv_z0_full = 1.0 / p0.depth;
    const double inv_z1_full = 1.0 / p1.depth;
    const double inv_z0 = lerp(inv_z0_full, inv_z1_full, ct0);
    const double inv_z1 = lerp(inv_z0_full, inv_z1_full, ct1);

    const double dx = sx1 - sx0;
    const double dy = sy1 - sy0;
    const int steps = std::max(1, static_cast<int>(std::ceil(std::max(std::abs(dx), std::abs(dy)))));
    const int rad = thickness / 2;

    for (int s = 0; s <= steps; ++s) {
        const double t = static_cast<double>(s) / static_cast<double>(steps);
        const int x = static_cast<int>(std::lround(sx0 + dx * t));
        const int y = static_cast<int>(std::lround(sy0 + dy * t));
        if (x < 0 || y < 0 || x >= proj.width || y >= proj.height) continue;
        const float z = static_cast<float>(1.0 / (inv_z0 + (inv_z1 - inv_z0) * t));
        const std::size_t idx = static_cast<std::size_t>(y) * static_cast<std::size_t>(proj.width) + static_cast<std::size_t>(x);
        if (z <= zbuf[idx] + z_bias) {
            for (int oy = -rad; oy <= rad; ++oy) {
                for (int ox = -rad; ox <= rad; ++ox) {
                    img.set_pixel(x + ox, y + oy, color);
                }
            }
        }
    }
}

void draw_ground_plane(const CameraProjection& proj, RenderBuffers& buf) {
    // Analytic ray-plane intersection for y = 0.0 (fast, zero tessellation artifacts)
    const Vec3& eye = proj.pose.pos;
    const Vec3& fwd = proj.pose.forward;
    const Vec3& rgt = proj.pose.right;
    const Vec3& up = proj.pose.up;
    const int W = proj.width;
    const int H = proj.height;
    const double inv_w = 1.0 / static_cast<double>(W);
    const double inv_h = 1.0 / static_cast<double>(H);

    for (int y = 0; y < H; ++y) {
        const double ndc_y = 1.0 - 2.0 * (static_cast<double>(y) + 0.5) * inv_h;
        const Vec3 row_dir = fwd + up * (ndc_y * proj.tan_half_v);
        const std::size_t row_off = static_cast<std::size_t>(y) * static_cast<std::size_t>(W);
        for (int x = 0; x < W; ++x) {
            const double ndc_x = 2.0 * (static_cast<double>(x) + 0.5) * inv_w - 1.0;
            const Vec3 ray_dir = row_dir + rgt * (ndc_x * proj.tan_half_h);
            if (std::abs(ray_dir.y) < 1e-6) continue;
            const double t = -eye.y / ray_dir.y;
            if (t < proj.near_plane || t > 40.0) continue;
            const double wx = eye.x + t * ray_dir.x;
            const double wz = eye.z + t * ray_dir.z;

            const double gx = std::abs(wx - std::round(wx));
            const double gz = std::abs(wz - std::round(wz));
            const double line_w = std::clamp(0.015 + 0.002 * t, 0.015, 0.06);
            const bool on_grid = (gx < line_w || gz < line_w);
            const double fade = std::clamp(1.0 - t / 32.0, 0.15, 1.0);
            const RGB base_col = on_grid
                ? scale_rgb({71, 85, 105}, fade)
                : scale_rgb({30, 41, 59}, fade);

            const std::size_t idx = row_off + static_cast<std::size_t>(x);
            const float zf = static_cast<float>(t);
            buf.z_layout[idx] = zf;
            buf.z_env[idx] = zf;
            buf.layout.data[idx * 3 + 0] = base_col.r;
            buf.layout.data[idx * 3 + 1] = base_col.g;
            buf.layout.data[idx * 3 + 2] = base_col.b;
            if (on_grid && t < 18.0) {
                const uint8_t wv = static_cast<uint8_t>(std::clamp(std::lround(75.0 * fade), 0L, 255L));
                buf.env_wire.data[idx * 3 + 0] = wv;
                buf.env_wire.data[idx * 3 + 1] = wv;
                buf.env_wire.data[idx * 3 + 2] = wv;
            }
        }
    }
}

void render_box_into_buffers(
    const Vec3& center,
    const Vec3& size,
    double yaw_deg,
    RGB base_color,
    bool is_foreground_silhouette,
    bool include_in_env_pass,
    bool draw_front_stripe,
    const CameraProjection& proj,
    RenderBuffers& buf
) {
    const auto world_corners = make_box_corners(center, size, yaw_deg);
    std::array<Vec3, 8> cam_corners{};
    for (std::size_t i = 0; i < 8; ++i) {
        cam_corners[i] = world_to_camera(world_corners[i], proj.pose);
    }

    const Vec3 key_light = normalized(Vec3{-0.55, 0.75, 0.45});
    const double yaw_rad = yaw_deg * kDegToRad;
    bool front_face_visible = false;

    for (const auto& tri : kBoxTris) {
        const Vec3 w_norm = (std::abs(yaw_rad) > 1e-9) ? rotate_y(tri.local_normal, yaw_rad) : tri.local_normal;
        const Vec3 c_norm = {
            dot(w_norm, proj.pose.right),
            dot(w_norm, proj.pose.up),
            dot(w_norm, proj.pose.forward),
        };
        const Vec3& v0 = cam_corners[static_cast<std::size_t>(tri.a)];
        const Vec3& v1 = cam_corners[static_cast<std::size_t>(tri.b)];
        const Vec3& v2 = cam_corners[static_cast<std::size_t>(tri.c)];
        if (dot(c_norm, v0) >= 0.0) continue;

        if (tri.is_front_face) front_face_visible = true;

        double shade = 1.0;
        if (is_foreground_silhouette) {
            shade = 0.65 + 0.15 * std::max(0.0, dot(w_norm, key_light));
        } else {
            shade = 0.62 + 0.38 * std::max(0.0, dot(w_norm, key_light));
            if (draw_front_stripe && tri.is_front_face) {
                shade = std::min(1.12, shade + 0.10);
            }
        }
        const RGB face_col = scale_rgb(base_color, shade);
        rasterize_cam_triangle(v0, v1, v2, proj, face_col, &buf.layout, buf.z_layout);

        if (include_in_env_pass) {
            // Writing black to `buf.env_wire` occludes any floor grid lines behind solid walls/props
            rasterize_cam_triangle(v0, v1, v2, proj, {0, 0, 0}, &buf.env_wire, buf.z_env);
        }
    }

    const RGB layout_edge_col = is_foreground_silhouette ? RGB{5, 8, 16} : scale_rgb(base_color, 0.30);
    for (const auto& [ea, eb] : kBoxEdges) {
        draw_3d_line(
            cam_corners[static_cast<std::size_t>(ea)],
            cam_corners[static_cast<std::size_t>(eb)],
            proj, layout_edge_col, buf.layout, buf.z_layout, 1, 0.04f
        );
    }
    if (draw_front_stripe && front_face_visible) {
        // Subtle facing bar strictly on visible +Z front face (never bleeds through back-facing actors)
        const Vec3 f_eye_l = lerp(cam_corners[4], cam_corners[7], 0.80);
        const Vec3 f_eye_r = lerp(cam_corners[5], cam_corners[6], 0.80);
        const Vec3 brow_l = lerp(f_eye_l, f_eye_r, 0.25);
        const Vec3 brow_r = lerp(f_eye_l, f_eye_r, 0.75);
        draw_3d_line(brow_l, brow_r, proj, {255, 255, 255}, buf.layout, buf.z_layout, 2, 0.05f);
    }
}

void draw_env_wire_box(
    const Vec3& center,
    const Vec3& size,
    double yaw_deg,
    bool is_foreground_silhouette,
    const CameraProjection& proj,
    RenderBuffers& buf
) {
    const auto world_corners = make_box_corners(center, size, yaw_deg);
    std::array<Vec3, 8> cam_corners{};
    for (std::size_t i = 0; i < 8; ++i) {
        cam_corners[i] = world_to_camera(world_corners[i], proj.pose);
    }
    const RGB edge_col = is_foreground_silhouette ? RGB{255, 255, 255} : RGB{220, 228, 240};
    const int thick = is_foreground_silhouette ? 2 : 1;
    for (const auto& [ea, eb] : kBoxEdges) {
        draw_3d_line(
            cam_corners[static_cast<std::size_t>(ea)],
            cam_corners[static_cast<std::size_t>(eb)],
            proj, edge_col, buf.env_wire, buf.z_env, thick, 0.05f
        );
    }
}

// Converts `z_env` meter depth buffer into perceptual log-depth grayscale (near=255 white, far=0 black),
// preserving rich separation across foreground silhouettes, midground walls, and background depth.
void finalize_env_depth_image(RenderBuffers& buf, double z_near_map, double z_far_map) {
    const double safe_near = std::max(0.20, z_near_map);
    const double safe_far = std::max(safe_near + 2.0, z_far_map);
    const double log_near = std::log(safe_near);
    const double inv_log_span = 1.0 / std::max(1e-6, std::log(safe_far) - log_near);
    const std::size_t n = buf.z_env.size();
    for (std::size_t i = 0; i < n; ++i) {
        const float z = buf.z_env[i];
        uint8_t val = 0;
        if (std::isfinite(z) && z > 0.0f) {
            const double zd = std::clamp(static_cast<double>(z), safe_near, safe_far);
            const double norm = 1.0 - (std::log(zd) - log_near) * inv_log_span;
            val = static_cast<uint8_t>(std::lround(std::clamp(norm, 0.0, 1.0) * 255.0));
        }
        buf.env_depth.data[i * 3 + 0] = val;
        buf.env_depth.data[i * 3 + 1] = val;
        buf.env_depth.data[i * 3 + 2] = val;
    }
}

void render_frame(const SceneConfig& sc, int frame, double z_near_map, double z_far_map, RenderBuffers& buf) {
    buf.reset();
    const CameraPose pose = evaluate_camera(sc.camera, frame, sc.frames, static_cast<double>(sc.fps));
    const CameraProjection proj = make_projection(pose, sc.width, sc.height);

    // 1. Ground plane (y = 0)
    draw_ground_plane(proj, buf);

    // 2. Solid geometry pass (environment + stand-ins; walls occlude floor grid in env_wire)
    for (const auto& eb : sc.env_boxes) {
        render_box_into_buffers(eb.center, eb.size, 0.0, eb.color, eb.foreground_silhouette, true, false, proj, buf);
    }
    for (const auto& st : sc.standins) {
        const StandinKeyframe kf = eval_standin(st, frame);
        const bool in_env = !st.is_actor();  // Hide actors in env_depth / env_wire; keep large props
        render_box_into_buffers(kf.pos, kf.size, kf.yaw_deg, st.color, false, in_env, st.is_actor(), proj, buf);
    }

    // 3. Z-tested wireframe pass (character-free)
    for (const auto& eb : sc.env_boxes) {
        draw_env_wire_box(eb.center, eb.size, 0.0, eb.foreground_silhouette, proj, buf);
    }
    for (const auto& st : sc.standins) {
        if (!st.is_actor()) {
            const StandinKeyframe kf = eval_standin(st, frame);
            draw_env_wire_box(kf.pos, kf.size, kf.yaw_deg, false, proj, buf);
        }
    }

    // 4. Perceptual log-depth grayscale conversion
    finalize_env_depth_image(buf, z_near_map, z_far_map);
}

// =============================================================================
// 6. Contact Sheet (3x2 Grid) & 2D Color-Dot Placement Map Generators
// =============================================================================
ImageRGB downsample_box(const ImageRGB& src, int dst_w, int dst_h) {
    ImageRGB dst(dst_w, dst_h);
    const double sx = static_cast<double>(src.width) / static_cast<double>(dst_w);
    const double sy = static_cast<double>(src.height) / static_cast<double>(dst_h);
    for (int y = 0; y < dst_h; ++y) {
        const int y0 = std::clamp(static_cast<int>(std::floor(y * sy)), 0, src.height - 1);
        const int y1 = std::clamp(static_cast<int>(std::ceil((y + 1) * sy)), y0 + 1, src.height);
        for (int x = 0; x < dst_w; ++x) {
            const int x0 = std::clamp(static_cast<int>(std::floor(x * sx)), 0, src.width - 1);
            const int x1 = std::clamp(static_cast<int>(std::ceil((x + 1) * sx)), x0 + 1, src.width);
            int r = 0, g = 0, b = 0, cnt = 0;
            for (int yy = y0; yy < y1; ++yy) {
                for (int xx = x0; xx < x1; ++xx) {
                    const RGB p = src.get_pixel(xx, yy);
                    r += p.r; g += p.g; b += p.b; ++cnt;
                }
            }
            dst.set_pixel(x, y, {
                static_cast<uint8_t>(r / cnt),
                static_cast<uint8_t>(g / cnt),
                static_cast<uint8_t>(b / cnt),
            });
        }
    }
    return dst;
}

ImageRGB build_contact_sheet(
    const SceneConfig& sc,
    const std::array<int, 6>& sample_frames,
    const std::array<ImageRGB, 6>& tiles_full
) {
    constexpr int kCols = 3;
    constexpr int kRows = 2;
    constexpr int kPad = 8;
    constexpr int kHeaderH = 34;
    const int tile_w = 432;
    const int tile_h = std::max(120, static_cast<int>(std::lround(tile_w * static_cast<double>(sc.height) / static_cast<double>(sc.width))));
    const int sheet_w = kCols * tile_w + (kCols + 1) * kPad;
    const int sheet_h = kHeaderH + kRows * tile_h + (kRows + 1) * kPad;

    ImageRGB sheet(sheet_w, sheet_h, {10, 15, 26});

    std::ostringstream hdr;
    hdr << sc.shot_id << " | ACT " << sc.act << " | " << sc.frames << "F " << sc.width << "X" << sc.height
        << " | " << camera_primitive_name(sc.camera.primitive)
        << " | " << static_cast<int>(std::lround(sc.camera.lens_mm)) << "MM "
        << static_cast<int>(std::lround(sc.camera.fov_deg)) << "DEG";
    draw_text(sheet, kPad, 10, hdr.str(), {226, 232, 240}, 2);

    for (int i = 0; i < 6; ++i) {
        const int col = i % kCols;
        const int row = i / kCols;
        const int ox = kPad + col * (tile_w + kPad);
        const int oy = kHeaderH + kPad + row * (tile_h + kPad);
        const ImageRGB thumb = downsample_box(tiles_full[static_cast<std::size_t>(i)], tile_w, tile_h);
        for (int y = 0; y < tile_h; ++y) {
            for (int x = 0; x < tile_w; ++x) {
                sheet.set_pixel(ox + x, oy + y, thumb.get_pixel(x, y));
            }
        }
        const int f = sample_frames[static_cast<std::size_t>(i)];
        const double sec = static_cast<double>(f) / static_cast<double>(sc.fps);
        std::ostringstream tag;
        tag << "F" << std::setw(3) << std::setfill('0') << f << " (" << std::fixed << std::setprecision(2) << sec << "S)";
        const std::string tag_str = tag.str();
        const int badge_w = std::min(tile_w - 12, static_cast<int>(tag_str.size()) * 12 + 12);
        draw_rect_filled(sheet, ox + 6, oy + 6, badge_w, 22, {10, 15, 26});
        draw_text(sheet, ox + 12, oy + 10, tag_str, {248, 250, 252}, 2);
    }
    return sheet;
}

ImageRGB build_placement_map(const SceneConfig& sc) {
    ImageRGB map(sc.width, sc.height, {17, 24, 39});

    // Subtle rule-of-thirds & center guides
    const RGB grid_col = {38, 49, 68};
    for (int k = 1; k <= 2; ++k) {
        const int gx = (sc.width * k) / 3;
        const int gy = (sc.height * k) / 3;
        draw_rect_filled(map, gx, 0, 2, sc.height, grid_col);
        draw_rect_filled(map, 0, gy, sc.width, 2, grid_col);
    }

    const CameraPose pose0 = evaluate_camera(sc.camera, 0, sc.frames, static_cast<double>(sc.fps));
    const CameraProjection proj0 = make_projection(pose0, sc.width, sc.height);

    struct ActorDot {
        std::string label;
        RGB color;
        double px;
        double py;
        double depth;
        int x_pct;
    };
    std::vector<ActorDot> dots;
    for (const auto& st : sc.standins) {
        if (!st.is_actor()) continue;
        const StandinKeyframe kf0 = eval_standin(st, 0);
        const Vec3 mark_pt{kf0.pos.x, kf0.pos.y + 0.15 * kf0.size.y, kf0.pos.z};
        const ProjectedPoint pp = project_camera_to_pixel(world_to_camera(mark_pt, pose0), proj0);
        if (!pp.in_front) continue;
        const int x_pct = std::clamp(static_cast<int>(std::lround(100.0 * pp.px / sc.width)), 0, 100);
        dots.push_back({st.label, st.color, pp.px, pp.py, pp.depth, x_pct});
    }

    // Draw back-to-front so closer actors appear on top
    std::sort(dots.begin(), dots.end(), [](const ActorDot& a, const ActorDot& b) {
        return a.depth > b.depth;
    });
    const int dot_rad = std::max(18, sc.height / 24);
    const int min_cx = dot_rad + 4;
    const int max_cx = std::max(min_cx, sc.width - dot_rad - 4);
    const int min_cy = dot_rad + 4;
    const int max_cy = std::max(min_cy, sc.height - dot_rad - 56);
    for (const auto& d : dots) {
        const int cx = std::clamp(static_cast<int>(std::lround(d.px)), min_cx, max_cx);
        const int cy = std::clamp(static_cast<int>(std::lround(d.py)), min_cy, max_cy);
        draw_circle_filled(map, cx, cy, dot_rad, d.color, {248, 250, 252}, 3);
        const int text_w = static_cast<int>(d.label.size()) * 12;
        const int max_tx = std::max(8, sc.width - text_w - 8);
        const int tx = std::clamp(cx - text_w / 2, 8, max_tx);
        const int ty = std::max(8, cy - dot_rad - 24);
        draw_rect_filled(map, tx - 4, ty - 4, text_w + 8, 20, {10, 15, 26});
        draw_text(map, tx, ty, d.label, {248, 250, 252}, 2);
    }

    // Bottom legend bar sorted left-to-right
    std::sort(dots.begin(), dots.end(), [](const ActorDot& a, const ActorDot& b) {
        return a.px < b.px;
    });
    const int bar_h = 44;
    draw_rect_filled(map, 0, sc.height - bar_h, sc.width, bar_h, {10, 15, 26});
    std::ostringstream leg;
    leg << sc.shot_id << " L-TO-R: ";
    for (std::size_t i = 0; i < dots.size(); ++i) {
        if (i > 0) leg << " | ";
        leg << dots[i].label << "=" << dots[i].x_pct << "%";
    }
    draw_text(map, 14, sc.height - bar_h + 15, leg.str(), {226, 232, 240}, 2);
    return map;
}

// =============================================================================
// 7. Shell-Safe `ffmpeg` RGB24 Video Pipe (AGENTS.md Authorized Raw FFmpeg Pipe)
// =============================================================================
std::string shell_quote(const std::string& s) {
    std::string out = "'";
    for (char c : s) {
        if (c == '\'') out += "'\\''";
        else out.push_back(c);
    }
    out.push_back('\'');
    return out;
}

int decode_pclose_status(int rc) {
#if defined(__unix__) || defined(__APPLE__)
    if (rc < 0) return rc;
    if (WIFEXITED(rc)) return WEXITSTATUS(rc);
    if (WIFSIGNALED(rc)) return 128 + WTERMSIG(rc);
#endif
    return rc;
}

class FfmpegVideoPipe {
public:
    FfmpegVideoPipe(const fs::path& out_mp4, int width, int height, int fps)
        : out_path_(out_mp4) {
        std::ostringstream cmd;
        cmd << "ffmpeg -y -hide_banner -loglevel error"
            << " -f rawvideo -pix_fmt rgb24"
            << " -s " << width << "x" << height
            << " -r " << fps
            << " -i -"
            << " -c:v libx264 -pix_fmt yuv420p -crf 18 -preset veryfast -movflags +faststart "
            << shell_quote(out_mp4.string());
        pipe_ = popen(cmd.str().c_str(), "w");
        if (!pipe_) {
            throw std::runtime_error("Failed to open ffmpeg pipe for: " + out_mp4.string());
        }
    }

    ~FfmpegVideoPipe() {
        if (pipe_) {
            pclose(pipe_);
            pipe_ = nullptr;
        }
    }

    FfmpegVideoPipe(const FfmpegVideoPipe&) = delete;
    FfmpegVideoPipe& operator=(const FfmpegVideoPipe&) = delete;

    void write_frame(const ImageRGB& img) {
        const std::size_t n = img.data.size();
        const std::size_t written = std::fwrite(img.data.data(), 1, n, pipe_);
        if (written != n) {
            throw std::runtime_error("Short write to ffmpeg pipe (is `ffmpeg` installed?) for: " + out_path_.string());
        }
    }

    void close() {
        if (pipe_) {
            const int raw_rc = pclose(pipe_);
            pipe_ = nullptr;
            const int exit_code = decode_pclose_status(raw_rc);
            if (exit_code != 0) {
                throw std::runtime_error("ffmpeg exited with code " + std::to_string(exit_code) + " for: " + out_path_.string());
            }
        }
    }

private:
    fs::path out_path_;
    FILE* pipe_ = nullptr;
};

// Computes a shot-constant perceptual depth range [z_near_map, z_far_map] across
// environment boxes AND large non-actor props so depth never flickers across moves.
std::pair<double, double> compute_shot_depth_range(const SceneConfig& sc) {
    double min_d = std::numeric_limits<double>::infinity();
    double max_d = 0.0;
    const std::array<int, 3> probe_frames = {0, sc.frames / 2, sc.frames - 1};
    for (int f : probe_frames) {
        const CameraPose pose = evaluate_camera(sc.camera, f, sc.frames, static_cast<double>(sc.fps));
        const CameraProjection proj = make_projection(pose, sc.width, sc.height);
        auto include_box = [&](const Vec3& center, const Vec3& size) {
            const ProjectedPoint cp = project_camera_to_pixel(world_to_camera(center, pose), proj);
            if (cp.in_front && cp.depth >= 0.35 && cp.depth <= 35.0) {
                const double half_r = 0.5 * length(size);
                min_d = std::min(min_d, std::max(0.35, cp.depth - 0.5 * half_r));
                max_d = std::max(max_d, cp.depth + half_r);
            }
        };
        for (const auto& eb : sc.env_boxes) {
            include_box(eb.center, eb.size);
        }
        for (const auto& st : sc.standins) {
            if (!st.is_actor()) {
                const StandinKeyframe kf = eval_standin(st, f);
                include_box(kf.pos, kf.size);
            }
        }
        const double tgt_d = world_to_camera(pose.target, pose).z;
        if (tgt_d >= 0.35 && tgt_d <= 35.0) {
            min_d = std::min(min_d, tgt_d * 0.5);
            max_d = std::max(max_d, tgt_d * 2.5);
        }
    }
    const double z_near = std::isfinite(min_d) ? std::clamp(min_d * 0.70, 0.40, 2.0) : 0.5;
    const double z_far = (max_d > z_near + 3.0) ? std::clamp(max_d * 1.25, z_near + 6.0, 30.0) : 22.0;
    return {z_near, z_far};
}

}  // namespace

// =============================================================================
// 8. Entrypoint (`./rasterizer <scene_shot.json> <output_dir>`)
// =============================================================================
int main(int argc, char** argv) {
#if defined(SIGPIPE)
    std::signal(SIGPIPE, SIG_IGN);
#endif
    try {
        if (argc != 3) {
            std::cerr << "Usage: " << argv[0] << " <scene_shot.json> <output_dir>\n";
            return 2;
        }
        const fs::path scene_path(argv[1]);
        const fs::path out_dir(argv[2]);
        fs::create_directories(out_dir);

        const SceneConfig sc = load_scene_config(scene_path);
        const auto [z_near_map, z_far_map] = compute_shot_depth_range(sc);

        std::array<int, 6> sample_frames{};
        for (int i = 0; i < 6; ++i) {
            sample_frames[static_cast<std::size_t>(i)] = (sc.frames > 1)
                ? static_cast<int>(std::lround(static_cast<double>(i) * static_cast<double>(sc.frames - 1) / 5.0))
                : 0;
        }
        std::array<ImageRGB, 6> contact_tiles{};

        FfmpegVideoPipe pipe_layout(out_dir / sc.outputs.layout_mp4, sc.width, sc.height, sc.fps);
        FfmpegVideoPipe pipe_depth(out_dir / sc.outputs.env_depth_mp4, sc.width, sc.height, sc.fps);
        FfmpegVideoPipe pipe_wire(out_dir / sc.outputs.env_wire_mp4, sc.width, sc.height, sc.fps);

        // Render in bounded parallel chunks (keeps RAM low while saturating all OpenMP threads)
        constexpr int kBatchSize = 16;
        std::vector<RenderBuffers> batch;
        batch.reserve(kBatchSize);
        for (int i = 0; i < kBatchSize; ++i) {
            batch.emplace_back(sc.width, sc.height);
        }

        for (int base = 0; base < sc.frames; base += kBatchSize) {
            const int count = std::min(kBatchSize, sc.frames - base);
            #pragma omp parallel for schedule(dynamic, 1)
            for (int bi = 0; bi < count; ++bi) {
                render_frame(sc, base + bi, z_near_map, z_far_map, batch[static_cast<std::size_t>(bi)]);
            }
            for (int bi = 0; bi < count; ++bi) {
                const int f = base + bi;
                const auto& rb = batch[static_cast<std::size_t>(bi)];
                pipe_layout.write_frame(rb.layout);
                pipe_depth.write_frame(rb.env_depth);
                pipe_wire.write_frame(rb.env_wire);
                for (int si = 0; si < 6; ++si) {
                    if (f == sample_frames[static_cast<std::size_t>(si)]) {
                        contact_tiles[static_cast<std::size_t>(si)] = rb.layout;
                    }
                }
            }
        }

        pipe_layout.close();
        pipe_depth.close();
        pipe_wire.close();

        // Save 6-panel contact sheet PNG
        const ImageRGB sheet = build_contact_sheet(sc, sample_frames, contact_tiles);
        save_png(out_dir / sc.outputs.contact_sheet_png, sheet);

        // Save Frame-0 3D layout snapshot PNG (sample_frames[0] == 0)
        if (!sc.outputs.layout_frame0_png.empty()) {
            save_png(out_dir / sc.outputs.layout_frame0_png, contact_tiles[0]);
        }

        // Save 2D color-dot placement map PNG when enabled
        if (sc.emit_placement_map && !sc.outputs.placement_map_png.empty()) {
            const ImageRGB pmap = build_placement_map(sc);
            save_png(out_dir / sc.outputs.placement_map_png, pmap);
        }

        std::cout << "[OK] Rendered " << sc.shot_id << " (" << sc.frames << "f @ "
                  << sc.width << "x" << sc.height << ", " << sc.fps << "fps) -> "
                  << out_dir.string() << "\n";
        return 0;
    } catch (const std::exception& ex) {
        std::cerr << "[ERROR] rasterizer: " << ex.what() << "\n";
        return 1;
    }
}
