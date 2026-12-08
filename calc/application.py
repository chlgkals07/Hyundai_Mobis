"""본선 지원서용 수치 (B5N 을 서보 2개로 구동한다고 가정).

가정 (실물·지급 액추에이터 확정 후 갱신):
- 서보 2개: 서보 H = hard 텐던 루프(앞·뒤 손가락), 서보 S = soft 실 A(균형막대 → 좌·우 플랩, Fin Ray 4개)
- 각 서보 혼(풀리) 반지름 r_p 에 실 두 가닥이 걸림 (hard: 루프 양 끝, soft: 균형막대가 두 가닥을 당김 → 2T)
- 서보 ↔ 손바닥 사이 빨대 피복 꺾임 90°, 실–플라스틱 μ 0.3 (capstan e^{μθ}, calc/envelope.py 와 같은 식)

입력: calc/out/B5N.json (장력·당김 거리), calc/out/envelope.json (개구)
출력: calc/out/application.json (docs/application/ 지원서 답변이 인용)
"""
import json
import sympy as sp

d = json.load(open("calc/out/B5N.json", encoding="utf-8"))["derived"]
env = json.load(open("calc/out/envelope.json", encoding="utf-8"))

deg = sp.pi / 180
g = sp.Rational(981, 100)  # m/s^2, kgf 환산
r_p = sp.Rational(8)  # mm, 서보 혼 실 고정 반지름 (가정)
strands = 2
mu, bend = sp.Rational(3, 10), 90 * deg
fric = sp.exp(mu * bend)


def servo(T, pull):
    """실 장력 T(N)·당김 pull(mm) → 필요 토크(N·m, kgf·cm)와 혼 회전각(deg)."""
    tau = strands * T * fric * r_p / 1000  # N·m
    ang = pull / r_p / deg
    return {
        "string_T_N": round(float(T), 1),
        "pull_mm": round(float(pull), 1),
        "torque_Nm": round(float(tau), 2),
        "torque_kgfcm": round(float(tau / g * 100), 1),
        "horn_rotation_deg": round(float(ang), 1),
    }


out = {
    "assume": {"horn_r_mm": float(r_p), "strands": strands, "mu": float(mu), "bend_deg": 90,
               "friction_ratio": round(float(fric), 2)},
    "servo_hard": servo(sp.nsimplify(d["hard_string_T_N"]), sp.nsimplify(d["hard_pull_mm"])),
    "servo_soft": servo(sp.nsimplify(d["soft_string_T_at_limit_N"]), sp.nsimplify(d["soft_pull_mm"])),
    "opening_hard_y_mm": round(d["hard_opening_mm"], 0),
    "opening_soft_x_mm": round(2 * env["soft_open_table"][0]["half_width_x"], 0),
    "pinch_target_N": 8.0,
    "vertical_compliance_mm": round(d["vertical_compliance_mm"], 1),
}
# 평행 집게만으로 들 수 있는 최대 질량: 두 면 마찰 2·μ·F ≥ SF·m·g (μ 0.4, 안전계수 3 — docs/FINAL-CHANGES.md §1 과 같은 기준)
F, mu_g, SF, m = sp.symbols("F mu_g SF m", positive=True)
m_max = sp.solve(sp.Eq(2 * mu_g * F, SF * m * g), m)[0]
out["max_payload_g"] = round(float(m_max.subs({F: 8, mu_g: sp.Rational(2, 5), SF: 3}) * 1000), 0)
out["max_payload_assume"] = {"mu": 0.4, "safety_factor": 3, "faces": 2}
# 확인: 혼 회전각이 일반 서보 가동 범위(180°) 안
for k in ("servo_hard", "servo_soft"):
    assert out[k]["horn_rotation_deg"] < 180, k
json.dump(out, open("calc/out/application.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(json.dumps(out, ensure_ascii=False, indent=1))
