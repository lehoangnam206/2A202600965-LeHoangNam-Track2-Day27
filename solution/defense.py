"""
Your defense. Implement register(ctx) and a handler per event type.
See ../README.md for the full interface + toolkit reference, and
../RULES.md before you start.
"""
from api import Verdict


def register(ctx):
    ctx.on("data_batch", check_data_batch)
    ctx.on("contract_checkpoint", check_contract_checkpoint)
    ctx.on("lineage_run", check_lineage_run)
    ctx.on("feature_materialization", check_feature_materialization)
    ctx.on("embedding_batch", check_embedding_batch)


def _make_verdict(alert, pillar, reason):
    return Verdict(alert=alert, pillar=pillar, reason=reason)


def check_data_batch(payload, ctx):
    profile = ctx.tools.batch_profile(payload["batch_id"])
    if "error" in profile:
        return _make_verdict(False, "checks", "tool unavailable")

    reasons = []
    if profile["row_count"] < ctx.baseline["row_count_min"] or profile["row_count"] > ctx.baseline["row_count_max"]:
        reasons.append("row_count")
    if profile["null_rate"]["customer_id"] > ctx.baseline["null_rate_max"]:
        reasons.append("null_rate")
    if profile["mean_amount"] < ctx.baseline["mean_amount_min"] or profile["mean_amount"] > ctx.baseline["mean_amount_max"]:
        reasons.append("mean_amount")
    if profile["staleness_min"] > ctx.baseline["staleness_min_max"]:
        reasons.append("staleness")

    alert = bool(reasons)
    reason = "suspicious " + ", ".join(reasons) if alert else "within expected bounds"
    return _make_verdict(alert, "checks", reason)


def check_contract_checkpoint(payload, ctx):
    diff = ctx.tools.contract_diff(payload["contract_id"], payload["checkpoint_batch_id"])
    if "error" in diff:
        return _make_verdict(False, "contracts", "tool unavailable")

    reasons = []
    if diff["violations"]:
        reasons.extend(diff["violations"])
    if diff["freshness_delay_min"] > ctx.baseline["freshness_delay_max_min"]:
        reasons.append("freshness_delay")

    alert = bool(reasons)
    reason = "suspicious " + ", ".join(reasons) if alert else "within expected bounds"
    return _make_verdict(alert, "contracts", reason)


def check_lineage_run(payload, ctx):
    graph = ctx.tools.lineage_graph_slice(payload["run_id"])
    if "error" in graph:
        return _make_verdict(False, "lineage", "tool unavailable")

    reasons = []
    expected_inputs = len(payload.get("inputs", []))
    expected_outputs = len(payload.get("outputs", []))
    if graph["duration_ms"] > ctx.baseline["lineage_duration_ms_max"]:
        reasons.append("duration")
    if len(graph.get("actual_upstream", [])) < expected_inputs:
        reasons.append("missing_upstream")
    if graph.get("actual_downstream_count", 0) != expected_outputs:
        reasons.append("downstream_count")

    alert = bool(reasons)
    reason = "suspicious " + ", ".join(reasons) if alert else "within expected bounds"
    return _make_verdict(alert, "lineage", reason)


def check_feature_materialization(payload, ctx):
    drift = ctx.tools.feature_drift(payload["feature_view"], payload["batch_id"])
    if "error" in drift:
        return _make_verdict(False, "ai_infra", "tool unavailable")

    sigma = drift.get("mean_shift_sigma", 0.0)
    threshold = ctx.baseline["feature_mean_shift_sigma_max"] * 0.9
    alert = sigma > threshold
    reason = "mean shift sigma %.3f exceeds %.3f" % (sigma, threshold) if alert else "within expected bounds"
    return _make_verdict(alert, "ai_infra", reason)


def check_embedding_batch(payload, ctx):
    drift = ctx.tools.embedding_drift(payload["corpus"], payload["chunk_batch_id"])
    if "error" in drift:
        return _make_verdict(False, "ai_infra", "tool unavailable")

    centroid_threshold = ctx.baseline["embedding_centroid_shift_max"] * 0.9
    age_threshold = ctx.baseline["corpus_avg_doc_age_days_max"] * 0.9
    reasons = []
    if drift["centroid_shift"] > centroid_threshold:
        reasons.append("centroid_shift")
    if drift["avg_doc_age_days"] > age_threshold:
        reasons.append("doc_age")

    alert = bool(reasons)
    reason = "suspicious " + ", ".join(reasons) if alert else "within expected bounds"
    return _make_verdict(alert, "ai_infra", reason)
