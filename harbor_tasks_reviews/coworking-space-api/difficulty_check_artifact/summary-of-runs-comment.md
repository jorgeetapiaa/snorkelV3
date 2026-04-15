## Summary of Runs for "tbench-task"
### Difficulty: hard
| Agent/Model | # of total runs | # of successes | # of failures<br>(agent timeout) | # of failures<br>(other reasons) | Accuracy |
|-------------|-----------------|-----------------|------------------------------------|---------------|----------|
| nop | 1 | 0 | 0 | 1 | 0.0 |
| oracle | 3 | 3 | 0 | 0 | 1.0 |
| terminus-claude-opus-4-6 | 5 | 1 | 0 | 4 | 0.2 |
| terminus-gpt5-2 | 5 | 2 | 0 | 3 | 0.4 |
<details>
<summary>Tests Result</summary>

✅ This task is solvable by the agents.
| Test Name | Successful Runs / Total Runs |
|-------------|------------------------------|
| TestMembers::test_create_member_returns_201 | 10 / 10 |
| TestMembers::test_create_member_returns_member_fields | 10 / 10 |
| TestMembers::test_duplicate_email_returns_409 | 6 / 10 |
| TestMembers::test_list_members_page1_starts_at_first | 10 / 10 |
| TestMembers::test_list_members_page1_does_not_skip | 10 / 10 |
| TestMembers::test_list_members_includes_total | 10 / 10 |
| TestMembers::test_list_members_includes_inactive | 10 / 10 |
| TestMembers::test_list_members_total_counts_all_not_just_active | 10 / 10 |
| TestMembers::test_get_member_by_id | 9 / 10 |
| TestMembers::test_get_nonexistent_member_returns_404 | 9 / 10 |
| TestMembers::test_delete_member_without_bookings | 9 / 10 |
| TestMembers::test_delete_member_with_bookings_returns_409 | 9 / 10 |
| TestMembers::test_delete_nonexistent_member_returns_404 | 9 / 10 |
| TestMemberBookings::test_member_bookings_returns_only_own | 9 / 10 |
| TestMemberBookings::test_member_bookings_nonexistent_returns_404 | 9 / 10 |
| TestMemberBookings::test_member_bookings_belong_to_member | 9 / 10 |
| TestSpaces::test_create_space_returns_201 | 10 / 10 |
| TestSpaces::test_list_all_spaces | 10 / 10 |
| TestSpaces::test_list_available_spaces_only | 10 / 10 |
| TestSpaces::test_list_available_excludes_unavailable_seed | 10 / 10 |
| TestSpaces::test_get_space | 10 / 10 |
| TestSpaces::test_get_nonexistent_space_returns_404 | 10 / 10 |
| TestSpaces::test_seed_space_5_is_unavailable | 10 / 10 |
| TestBookings::test_create_booking_returns_201 | 9 / 10 |
| TestBookings::test_booking_total_cost_is_not_zero | 9 / 10 |
| TestBookings::test_booking_total_cost_correct | 9 / 10 |
| TestBookings::test_double_booking_seed_slot_returns_409 | 9 / 10 |
| TestBookings::test_adjacent_slot_not_conflict | 9 / 10 |
| TestBookings::test_overlapping_booking_returns_409 | 9 / 10 |
| TestBookings::test_get_booking | 10 / 10 |
| TestBookings::test_get_nonexistent_booking_returns_404 | 10 / 10 |
| TestBookings::test_cancel_booking | 9 / 10 |
| TestBookings::test_cancel_already_cancelled_returns_409 | 9 / 10 |
| TestBookings::test_cancel_nonexistent_booking_returns_404 | 10 / 10 |
| TestBookings::test_booking_unavailable_space_returns_409 | 9 / 10 |
| TestBookings::test_booking_available_space_is_not_blocked | 9 / 10 |
| TestBookings::test_booking_invalid_times_returns_400 | 7 / 10 |
| TestReports::test_revenue_by_type_structure | 9 / 10 |
| TestReports::test_revenue_by_type_uses_sum_not_count | 9 / 10 |
| TestReports::test_revenue_by_type_seed_private_office | 9 / 10 |
| TestReports::test_revenue_by_type_ordered_by_revenue_desc | 9 / 10 |
| TestCalculator::test_booking_hours_9_to_12_is_3 | 10 / 10 |
| TestCalculator::test_booking_hours_9_to_17_is_8 | 10 / 10 |
| TestCalculator::test_booking_cost_uses_hourly_rate_not_capacity | 10 / 10 |
| TestCalculator::test_booking_cost_no_surcharge | 10 / 10 |
| TestCalculator::test_booking_cost_correct_for_space_3 | 10 / 10 |
| TestCalculator::test_loyalty_discount_ten_percent_at_5_bookings | 9 / 10 |
| TestCalculator::test_loyalty_discount_correct_rate | 9 / 10 |
| TestCalculator::test_no_discount_below_threshold | 9 / 10 |
| TestSeedData::test_four_seed_members | 10 / 10 |
| TestSeedData::test_five_seed_spaces | 10 / 10 |
| TestSeedData::test_alice_is_member_1 | 9 / 10 |
| TestSeedData::test_seed_booking_1_details | 10 / 10 |
| TestSeedData::test_seed_booking_3_is_cancelled | 10 / 10 |
</details>

### Analysis on Agent Failures
| Check       | Outcome  | Explanation              |
|-------------|----------|--------------------------|
| Task Instruction Sufficiency | ❌ FAIL | Two tests fail consistently across all trials: `test_duplicate_email_returns_409` (fails in 5/7 trials) and `test_booking_invalid_times_returns_400` (fails in 4/7 trials). The instruction.md provides a detailed list of specific bugs to fix, but never mentions: (1) that duplicate email creation should return 409 instead of 500 (SQLite UNIQUE constraint propagation), or (2) that invalid booking times (e.g., end_hour <= start_hour) should return 400. These are behaviors tested by the suite but not specified anywhere in the instructions. Agents consistently get 52-53/54 tests right, failing only on these two behaviors that aren't documented in the task, confirming systematic specification gaps rather than agent limitations. |
<!-- test-summary-end -->