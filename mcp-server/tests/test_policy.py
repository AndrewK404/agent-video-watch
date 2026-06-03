from ytwatch.pipeline.policy import (
    estimate_frames,
    plan_for,
    tighten_to_budget,
)


def test_lecture_plan_has_high_resolution():
    plan = plan_for("lecture")
    assert plan.width >= 1280
    assert plan.phash_threshold <= 6
    assert plan.use_scene_detect


def test_vlog_plan_is_cheap():
    plan = plan_for("vlog")
    assert plan.width <= 854
    assert plan.phash_threshold >= 12
    assert plan.whisper_model == "small"


def test_estimate_scales_with_duration():
    plan = plan_for("vlog")
    short = estimate_frames(plan, 60)
    long = estimate_frames(plan, 60 * 60)
    assert long > short * 50


def test_tighten_respects_budget_for_long_lecture():
    plan = plan_for("lecture")
    duration = 4 * 60 * 60
    tuned = tighten_to_budget(plan, duration, max_frames=400)
    est = estimate_frames(tuned, duration)
    assert est <= 400 or tuned.fps <= 0.05  # may bottom out
