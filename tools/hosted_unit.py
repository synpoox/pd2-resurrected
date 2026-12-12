"""Run hosted Python discovery and fail if a required test unexpectedly skips."""
import sys
import unittest
from pathlib import Path

# Only cases with optional local extracts or 2.5D source inputs may skip in hosted Windows CI.
OPTIONAL_CASES = {
    "test_act5_monpreset": {"test_reimport_reproduces_monpreset"},
    "test_monprop_skill_ids": {"test_par_names_match_pd2"},
    "test_native_map_items": {"test_type2_matches_the_paired_pd2_map_per_tier"},
    "test_pd2_25d_light": {
        "test_a_stock_key_light_keeps_its_scale", "test_lamp_entity_matches_the_stock_point_light",
        "test_lamps_become_point_lights_once", "test_no_stock_key_light_takes_the_row_for_every_map_level",
        "test_pd2_level_137_ambient", "test_stock_rule_keeps_the_stock_light_for_the_same_ambient",
    },
    "test_pd2_25d_stage": {
        "test_two_clean_builds_match", "test_the_wash_donor_draws_its_full_alpha", "test_mxl_merge_keeps_the_others",
    },
    "test_pd2_25d_upscale": {"test_two_cold_4x_builds_match_and_the_warm_cache_agrees"},
    "test_skill_icons": {"test_hireable_lines_match_the_hireableiconcel_cells"},
    "test_teleport_blockers": {"test_only_the_monastery_map_places_blockers"},
    "test_vendor_sell_refusals": {"test_pd2s_type_ids_are_those_codes"},
}


def required_tests_passed(result):
    if not result.wasSuccessful() or result.testsRun <= len(result.skipped):
        return False
    for test, reason in result.skipped:
        test_id = test.id()
        module = test_id.partition(".")[0]
        case = test_id.rpartition(".")[2]
        expected_reason = reason.startswith("trusted-tier: ") or (
            module == "test_teleport_blockers" and reason == "no PD2 s14-alliance map extract (PD2R_S14)"
        )
        if case not in OPTIONAL_CASES.get(module, ()) or not expected_reason:
            print(f"::error::Unexpected hosted skip: {test_id}: {reason}", file=sys.stderr)
            return False
    return True


if __name__ == "__main__":
    tests = unittest.defaultTestLoader.discover(str(Path(__file__).resolve().parent / "tests"))
    result = unittest.TextTestRunner(verbosity=2).run(tests)
    sys.exit(0 if required_tests_passed(result) else 1)
