# Business rules and the tests that prove them

Phase 2 is done when every v2 rule is proved by a test. The rules below were read from v2's code (commit `27f7952`:
`backend/app/services/stock.py`, `routers/*.py`, `dependencies.py`); each row names the v3 test that proves it.
Tests are in `tests/unit/`. **New** marks a rule v3 adds; **Changed** marks a deliberate difference from v2.

## Roles and accounts

| # | Rule | Test |
|---|---|---|
| A1 | Only recipients and admin-approved NGOs can request food; a pending NGO is told it is waiting for approval | `test_requests.py::test_approved_ngos_can_request`, `::test_pending_ngos_wait_for_approval`, `::test_donors_and_the_admin_cannot_request` |
| A2 | Only donors post food | `test_listings.py::test_only_donors_post_food` |
| A3 | Suspended accounts cannot act. **Changed:** suspension also deactivates the account, so the person cannot sign in | `test_community.py::test_suspending_blocks_and_restoring_unblocks`, `test_listings.py::test_suspended_donors_cannot_post`, `test_requests.py::test_suspended_recipients_cannot_request` |
| A7 | **New:** suspending also gives back food the person asked for and nobody answered yet (the donor is told); a suspended person cannot be accepted; agreed handovers are kept | `test_december_fixes.py::test_suspending_a_recipient_gives_their_waiting_food_back`, `::test_suspending_a_recipient_keeps_an_agreed_handover`, `::test_a_donor_cannot_accept_someone_suspended_but_can_decline` |
| A4 | The admin account cannot be suspended, deleted or have its role changed from the panel | `test_community.py::test_the_admin_account_cannot_be_suspended`, `test_accounts.py::test_the_admin_account_cannot_be_deleted_from_the_panel` |
| A5 | The admin approves NGOs, or rejects them with a reason the NGO sees; the decision is logged | `test_community.py::test_rejecting_an_ngo_needs_a_reason_the_ngo_sees`, `::test_approving_an_ngo_lets_it_request_food_and_shows_it_in_the_directory` |
| A6 | The NGO directory lists approved, active organisations only, without email or phone | `test_community.py::test_approving_an_ngo_lets_it_request_food_and_shows_it_in_the_directory` |

## Listings and stock

| # | Rule | Test |
|---|---|---|
| L1 | A listing is live at once, with all its quantity available | `test_listings.py::test_a_new_listing_is_live_at_once_with_all_its_stock` |
| L2 | Posting needs the safety confirmation, a quantity above 0 (at most 100,000), a known category, unit and pickup/delivery choice, and a name | `test_listings.py::test_posting_rules` |
| L3 | Expiry is in the future and at most 30 days ahead; the preparation time is not in the future | `test_listings.py::test_posting_rules`, `::test_prepared_time_cannot_be_in_the_future` |
| L4 | One to three photos | `test_listings.py::test_one_to_three_photos` |
| L5 | `0 ≤ available ≤ total`, enforced by a database CHECK constraint as the last line of defence | `test_listings.py::test_the_database_refuses_impossible_stock` |
| L6 | Status follows the stock and the clock: all requested at 0, available again when stock returns; closed is never overridden | `test_listings.py::test_hold_and_release_keep_status_in_step`, `::test_a_closed_listing_stays_closed_whatever_the_stock` |
| L7 | The total can be edited but never below what is held; only the donor edits; closed listings are frozen | `test_listings.py::test_the_total_can_change_but_never_below_what_is_held`, `::test_only_the_donor_edits_and_closed_listings_are_frozen`, `::test_editing_checks_the_same_rules` |
| L8 | Food nobody requested can be deleted; anything with requests is closed instead; the admin can delete any listing (logged) | `test_listings.py::test_food_nobody_asked_for_can_be_deleted`, `::test_food_with_requests_must_be_closed_instead`, `::test_the_admin_can_delete_any_listing_and_it_is_logged` |
| L9 | Closing declines unanswered requests (stock returned) and lets accepted handovers go on; the admin's close is logged and the donor told | `test_requests.py::test_closing_declines_unanswered_requests_but_keeps_accepted_ones`, `::test_closing_rules`, `test_domain_plumbing.py::test_declines_carry_the_reason_and_closing_by_the_admin_tells_the_donor` |
| L10 | Listings expire at their expiry time: unanswered requests expire and return their stock; agreed handovers are kept | `test_requests.py::test_expiry_ends_unanswered_requests_and_returns_their_stock` |
| L11 | **New:** the map shows a point snapped to a ~1 km grid, never the exact pickup spot | `test_listings.py::test_the_public_point_is_snapped_and_never_the_exact_spot`, `::test_snapping_keeps_nearby_points_in_the_same_cell` |

## Nearest first

| # | Rule | Test |
|---|---|---|
| N1 | Own district, then neighbouring districts, then the rest; within each, the soonest expiry first | `test_listings.py::test_own_district_then_neighbours_then_the_rest_then_soonest_expiry` |
| N2 | Neighbours come from the real boundaries (58 pairs, symmetric; v2's table was wrong on 8 pairs) | `test_geo.py` |
| N3 | **New:** with a shared location, the closest food comes first, optionally within a radius | `test_listings.py::test_with_a_location_the_closest_food_comes_first` |
| N4 | Expired, closed and fully requested food never shows; filters by category, pickup/delivery, district | `test_listings.py::test_the_feed_hides_expired_closed_and_fully_requested_food`, `::test_feed_filters` |

## Requests and handovers

| # | Rule | Test |
|---|---|---|
| R1 | A request holds its quantity at once | `test_requests.py::test_a_request_holds_its_quantity_at_once` |
| R2 | Nobody asks for more than is left, for expired or closed food, or for their own food | `test_requests.py::test_cannot_ask_for_more_than_is_left`, `::test_expired_and_closed_food_cannot_be_requested`, `::test_nobody_requests_their_own_food` |
| R3 | One open (pending or accepted) request per person per listing. **Changed:** also a partial unique index in the database | `test_requests.py::test_one_open_request_per_person_per_listing` |
| R4 | Two people can never be promised the same portion (row lock + CHECK constraint) | `test_race.py::test_two_people_and_the_last_portion_exactly_one_gets_it`, `::test_many_people_never_oversell` |
| R5 | **New:** a double-click or retry never creates two requests (idempotency key), even from two tabs at once | `test_requests.py::test_a_double_click_or_retry_never_creates_two_requests`, `test_race.py::test_the_same_double_click_from_two_tabs_makes_one_request` |
| R6 | Only the donor answers; declining needs a reason and returns the stock; a request is answered once | `test_requests.py::test_declining_needs_a_reason_and_returns_the_stock`, `::test_only_the_donor_answers`, `::test_a_request_is_answered_once` |
| R7 | Contact details are shared only between the donor and the accepted recipient | `test_requests.py::test_accepting_keeps_the_hold_and_shares_contact_details`, `::test_nobody_else_sees_contact_details` |
| R8 | **New:** contact details are hidden again 30 days after the handover was completed | `test_requests.py::test_contact_details_are_hidden_30_days_after_completion` |
| R9 | The lifecycle follows the transition table only (who may move a request where) | `test_stock_properties.py::test_random_walks_only_take_listed_moves`, `test_requests.py::test_full_handover_collect_then_complete`, `::test_the_donor_can_complete_straight_from_accepted`, `::test_the_recipient_completes_only_after_collecting` |
| R10 | Cancelling (recipient while pending or accepted; donor once accepted) and no-show (donor only) return the stock | `test_requests.py::test_cancelling_an_accepted_request_returns_the_stock`, `::test_the_recipient_can_cancel_while_pending_but_the_donor_declines_instead`, `::test_no_show_is_the_donors_call_and_returns_the_stock` |
| R11 | Final statuses never move, and stock is released at most once | `test_requests.py::test_final_statuses_do_not_move`, `test_stock_properties.py::test_final_statuses_have_no_way_out` |
| R12 | Whatever happens, in any order: `0 ≤ available ≤ total` and `available + held = total` | `test_stock_properties.py::test_any_sequence_keeps_the_stock_right` (Hypothesis), `test_requests.py::test_available_plus_held_equals_total` |
| R13 | Strangers are told a request does not exist (404, not 403) | `test_requests.py::test_strangers_cannot_touch_a_request`, `::test_only_the_donor_answers` |
| R14 | Recipients see their requests, donors the requests on their food, the admin all | `test_requests.py::test_who_sees_which_requests` |
| R15 | Each step notifies the other side, in the reader's language | `test_domain_plumbing.py::test_a_request_notifies_the_donor_then_each_step_the_other_side`, `::test_every_kind_renders_in_every_language` |
| R16 | **New:** an accepted recipient is told of a new pickup address or time (the message never holds the address), and is reminded again for a later time | `test_december_fixes.py::test_an_accepted_recipient_hears_of_new_pickup_details`, `::test_a_later_expiry_brings_a_second_pickup_reminder` |
| R17 | **New:** when the admin deletes a listing or event, those waiting for it are told | `test_december_fixes.py::test_deleting_a_listing_tells_those_who_asked`, `::test_deleting_an_event_tells_those_who_joined` |

## Ratings, reports, events, feedback

| # | Rule | Test |
|---|---|---|
| C1 | After a completed handover each side rates the other once, 1 to 5 stars | `test_community.py::test_both_sides_rate_each_other_once`, `::test_ratings_only_after_completion`, `::test_stars_are_one_to_five`, `::test_outsiders_cannot_rate` |
| C2 | Anyone, signed in or not, can report a listing, person, event or request; not themselves; a repeat while open adds nothing | `test_community.py::test_anyone_can_report_even_signed_out`, `::test_reporting_twice_while_open_adds_nothing`, `::test_report_rules` |
| C3 | The admin marks reports as actioned or dismissed (logged) | `test_community.py::test_the_admin_resolves_reports_and_it_is_logged` |
| C4 | Only approved NGOs publish events; events start in the future and end after they start; places at least 1 | `test_community.py::test_approved_ngos_publish_events`, `::test_pending_ngos_and_other_roles_cannot_publish`, `::test_event_rules` |
| C5 | Joining respects places, once per person; not for the admin, the organiser, cancelled or past events | `test_community.py::test_joining_respects_capacity_and_is_idempotent`, `::test_who_cannot_join`, `::test_signups_are_unique` |
| C6 | Places cannot drop below the number who joined; only the organiser edits; the admin can cancel and delete (logged) | `test_community.py::test_capacity_cannot_drop_below_who_joined`, `::test_only_the_organiser_edits_but_the_admin_can_cancel_and_delete` |
| C7 | **New:** "Happening now" covers running events; one without an end time counts as running for 3 hours | `test_community.py::test_happening_now` |
| C10 | **New:** those who joined are told of a new time or place and reminded again; a finished event keeps its date | `test_december_fixes.py::test_people_who_joined_hear_of_a_new_time_and_are_reminded_again`, `::test_people_who_joined_hear_of_a_new_place`, `::test_a_finished_event_keeps_its_date_but_its_words_can_be_corrected` |
| C8 | Anyone can subscribe to event emails (one row per address) | `test_community.py::test_anyone_can_subscribe_to_event_emails` |
| C9 | No event email goes to an address until it is confirmed: the emailed link (7 days) opens a page and its Confirm button confirms, so opening the link alone does not. One confirmation email per address an hour; the form says the same whether or not the address is listed | `test_event_email_confirm.py` |
| C9 | Members (not the admin) send feedback up to 3,000 characters, optionally 1-5 stars and about one completed handover once; the admin replies or reopens | `test_community.py::test_members_send_feedback_and_the_admin_replies`, `::test_feedback_rules`, `::test_feedback_about_a_handover_once_and_only_when_completed` |

## Admin panel

| # | Rule | Test |
|---|---|---|
| P1 | Admin actions (approve/reject NGOs, close listings, resolve reports, suspend) go through the same services and land in the audit log | `test_domain_plumbing.py::test_admin_actions_use_the_services_and_are_logged` |
| P2 | Requests and the audit log are read-only in the panel | `test_domain_plumbing.py::test_requests_and_the_audit_log_are_read_only_in_the_admin` |
| P3 | Every admin page opens in English, Sinhala and Tamil | `test_domain_plumbing.py::test_every_admin_page_opens_in_every_language` |
| P4 | The admin cannot create or edit accounts, set passwords, change roles or attach emails; users and email addresses are view-only | `test_admin.py::test_admin_cannot_add_or_edit_accounts_or_attach_emails` |

## Public website (Phase 3)

| # | Rule | Test |
|---|---|---|
| W1 | Guests never see a pickup address or phone; only the accepted recipient does | `test_public_pages.py::test_guests_see_no_contact_details_and_are_asked_to_sign_in`, `::test_contact_details_appear_for_the_accepted_recipient_only` |
| W2 | The map shows ~1 km grid points, never the exact place | `test_public_pages.py::test_the_map_shows_grid_points_never_the_exact_place` |
| W3 | Guests are asked to sign in and come back to the same listing | `test_public_pages.py::test_requesting_needs_a_sign_in`, `tests/e2e/test_food_flow.py::test_guest_signs_up_from_a_listing_and_requests_it` |
| W4 | A double submit makes one request | `test_public_pages.py::test_a_double_submit_makes_one_request` |
| W5 | Food past its expiry time shows as expired even before the sweep marks it | `test_public_pages.py::test_food_past_its_expiry_shows_as_expired_before_the_sweep` |
| W6 | Closed listings, pending NGOs, the admin and suspended people have no public page | `test_public_pages.py::test_closed_listings_are_hidden_except_from_their_donor`, `::test_ngo_directory_lists_approved_ngos_only`, `::test_admin_and_suspended_profiles_are_hidden_and_ngos_redirect` |
| W7 | Public forms are rate-limited and have a honeypot | `test_public_pages.py::test_subscribing_to_event_emails`, `::test_contact_form_validates_saves_and_limits` |
| W8 | Filters survive a language switch; empty filters stay out of the address | `tests/e2e/test_food_flow.py::test_filters_update_results_and_survive_a_language_switch` |
| W9 | A recipient's public profile shows others only the first name, role, date joined and rating score; the recipient, the admin and a donor they asked see all of it | `test_privacy_security.py::test_others_see_little_of_a_recipient`, `::test_the_recipient_admin_and_their_donor_see_the_whole_profile` |

## Signed-in areas (Phase 4)

| # | Rule | Test |
|---|---|---|
| S1 | Signed-in pages ask guests to sign in; signing in lands on the dashboard; the admin goes to the admin panel | `test_signed_in.py::test_signed_in_pages_ask_guests_to_sign_in`, `::test_signing_in_lands_on_the_dashboard`, `::test_the_admin_goes_to_the_admin_panel` |
| S2 | Only donors post food; photos are re-encoded to WebP with location data removed, plus a thumbnail | `test_signed_in.py::test_only_donors_post_food`, `::test_posting_food_with_photos_strips_location_data` |
| S3 | Posting needs a real photo, a future expiry and the safety confirmation | `test_signed_in.py::test_posting_food_needs_a_photo_and_a_real_photo`, `::test_posting_food_checks_expiry_and_safety` |
| S4 | Donors edit and close only their own food; the total never drops below what is held; the last photo stays | `test_signed_in.py::test_editing_a_listing_and_its_photos`, `::test_others_cannot_edit_or_close`, `::test_closing_from_the_edit_page` |
| S5 | The donor dashboard shows waiting requests (refreshed every 30 s) and the donor's numbers | `test_signed_in.py::test_donor_dashboard_shows_waiting_requests_and_numbers` |
| S6 | Accept and decline from the pages; a decline needs a reason; redirects never leave the site | `test_signed_in.py::test_accepting_and_declining_from_the_pages` |
| S7 | Handover steps and ratings from the request page; contact details only once accepted; request pages are private | `test_signed_in.py::test_handover_steps_and_rating_from_the_request_page`, `::test_request_pages_are_private`, `::test_ended_requests_show_how_they_ended` |
| S8 | Recipients follow open requests and see handovers to rate | `test_signed_in.py::test_recipient_dashboard_lists_open_requests_and_ratings_to_give` |
| S9 | Pending NGOs see why they wait; approved NGOs create, edit and cancel events and see who is coming; others cannot | `test_signed_in.py::test_pending_ngo_sees_why_and_approved_ngo_runs_events`, `::test_others_cannot_manage_an_event` |
| S10 | The bell shows unread notifications; read one or all; delete; shown in the reader's language | `test_signed_in.py::test_notifications_page_bell_and_reading`, `::test_notifications_show_in_the_readers_language` |
| S11 | Reports from any page, ten an hour, to the admin's queue | `test_signed_in.py::test_reporting_from_a_listing_page`, `::test_reports_are_rate_limited_and_check_the_target` |
| S12 | Feedback with an optional photo (cleaned like listing photos), and the admin's reply shown | `test_signed_in.py::test_feedback_and_the_admins_reply` |
| S13 | Settings: profile, photo (cleaned), language, food alert choices | `test_signed_in.py::test_settings_profile_photo_and_alerts` |
| S14 | The admin panel opens on numbers, work waiting and a 14-day chart | `test_signed_in.py::test_admin_dashboard_shows_numbers_work_and_a_chart` |
| S15 | Every tour step, on every page, points at something on the screen; page tours start only when asked | `test_signed_in.py::test_every_tour_step_points_at_something_on_the_dashboard`, `tests/e2e/test_signed_in.py::test_the_tour_runs_once_and_can_be_shown_again`, `tests/e2e/test_help_and_tours.py` |
| S16 | Two people, two browsers: post with photo and map point, request, accept, contact details appear | `tests/e2e/test_signed_in.py::test_donor_posts_food_and_a_recipient_gets_it` |

## Background jobs and live updates (Phase 5)

| # | Rule | Test |
|---|---|---|
| J1 | Important notifications are emailed in the reader's language; minor ones are not; food-alert emails follow the person's choice | `test_jobs_realtime.py::test_important_notifications_are_emailed_in_the_readers_language`, `::test_minor_notifications_are_not_emailed`, `::test_food_alert_emails_follow_the_persons_choice` |
| J2 | A slow mail server never delays a page: every email, sign-up codes included, goes through the job queue | `test_jobs_realtime.py::test_sign_up_codes_go_through_the_email_queue` |
| J3 | New food alerts people by chosen districts, distance or (by default) their own district, and by food type; never the donor or a pending NGO | `test_jobs_realtime.py::test_new_food_alerts_people_whose_choices_match` |
| J4 | Browser push reaches each subscribed browser; subscriptions the push service reports gone (404/410) are removed | `test_jobs_realtime.py::test_push_goes_to_each_browser_and_dead_ones_are_removed`, `::test_saving_and_removing_a_browser_subscription` |
| J5 | Push keys are created once and never replaced | `test_jobs_realtime.py::test_vapid_keys_are_added_once` |
| J6 | Confirmed event subscribers get one email per new event, with a signed unsubscribe link | `test_jobs_realtime.py::test_subscribers_get_an_email_with_a_working_unsubscribe_link` |
| J7 | Events have up to three photos, cleaned like listing photos | `test_jobs_realtime.py::test_event_photos_up_to_three` |
| J8 | Listings expire every five minutes; donors are reminded once of requests waiting two hours; recipients once to collect food expiring within the hour | `test_jobs_realtime.py::test_expiry_job`, `::test_donors_are_reminded_once_about_waiting_requests`, `::test_recipients_are_reminded_once_to_collect` |
| J9 | Event reminders an hour before and at the start, once each; no "starting" message more than 15 minutes late | `test_jobs_realtime.py::test_event_reminders_an_hour_before_and_at_the_start_once_each`, `::test_no_starting_message_for_an_event_long_started` |
| J10 | Daily clean-up of old keys, never-confirmed accounts and long-read notifications; a nightly stock self-check reports drift | `test_jobs_realtime.py::test_daily_cleanup`, `::test_stock_self_check_reports_drift` |
| J11 | Every scheduled job names a real task | `test_jobs_realtime.py::test_beat_schedule_names_real_tasks` |
| J12 | Live updates: the bell and the donor's waiting requests, and the stock on a listing page, arrive without reloading | `test_jobs_realtime.py::test_listing_pages_receive_live_stock`, `::test_people_receive_their_bell_and_donors_their_dashboard`, `tests/e2e/test_live.py::test_requests_and_stock_arrive_live` |
| J13 | Metrics are hidden without the token; traces are off without a collector | `test_jobs_realtime.py::test_metrics_need_the_token`, `::test_tracing_is_off_without_a_collector` |
| J14 | Browser push goes only to the push services of known browsers | `test_privacy_security.py::test_other_push_addresses_are_refused`, `::test_the_worker_never_posts_to_an_unknown_address` |

## Privacy and security (Phase 6)

| # | Rule | Test |
|---|---|---|
| P1 | Consents (email alerts, browser notifications, location) are kept as a dated history and take effect at once: withdrawing push removes every subscribed browser, withdrawing email alerts switches them off | `test_privacy_security.py::test_consents_are_kept_as_history_and_take_effect`, `::test_consent_page_agree_and_withdraw`, `::test_email_alert_choice_in_settings_is_recorded_as_consent` |
| P2 | Only pressing "Use my location" records location consent, never opening a link; a withdrawn consent hides the button and the location is never used | `test_privacy_security.py::test_opening_a_link_with_a_location_records_no_consent`, `::test_withdrawn_location_is_never_used`, `tests/e2e/test_signed_in.py::test_only_pressing_use_my_location_records_consent` |
| P3 | Downloading your data needs a fresh sign-in; the JSON file is ready within minutes, kept outside the public media folder, valid 48 hours and only for its owner; others appear by name only; at most one new file an hour | `test_privacy_security.py::test_export_needs_a_fresh_sign_in`, `::test_export_contains_my_data_and_only_i_can_download_it`, `::test_export_files_are_not_in_the_public_media_folder`, `::test_expired_exports_are_gone`, `::test_one_export_an_hour` |
| P4 | Deleting an account needs a fresh sign-in and the email typed; open handovers end first (held food goes back on offer); personal data is removed, event contact details, photos and event emails included; ratings stay with comments removed; reports lose the reporter; the person is signed out everywhere; the admin account cannot be deleted this way | `test_privacy_security.py::test_deleting_needs_a_fresh_sign_in_and_the_email_typed`, `::test_deleting_an_account_ends_handovers_and_removes_personal_data`, `::test_deleting_a_donor_closes_their_food_and_wipes_private_details`, `::test_deleting_an_ngo_clears_event_contacts_photos_and_event_emails`, `::test_the_admin_account_cannot_be_deleted_this_way` |
| P5 | Retention, nightly: contact details 30 days after a handover or the end of a listing, photos 90 days after a listing ends, notifications 180 days, data files after 48 hours, contact messages 1 year, admin log 2 years, unconfirmed event-email addresses 7 days | `test_privacy_security.py::test_retention_rules`, `test_event_email_confirm.py::test_unconfirmed_addresses_are_removed_after_seven_days` |
| S1 | Signed-in pages send guests to sign in; strangers get 404 for others' listings, requests and events (no hint that they exist); wrong roles get 403 | `test_privacy_security.py::test_guests_are_sent_to_sign_in`, `::test_access_control_matrix` |
| S2 | Every form post needs a CSRF token | `test_privacy_security.py::test_posts_need_a_csrf_token` |
| S3 | Rate limits: sign-in, sign-up and code requests (allauth), contact form, and 30 food requests an hour per person | `test_privacy_security.py::test_requesting_food_is_rate_limited`, `::test_two_visitors_behind_nginx_have_separate_limits`, `::test_a_visitor_cannot_forge_their_address`, `::test_the_header_is_ignored_without_a_proxy`, `::test_failed_sign_ins_are_limited_per_visitor` |
| S4 | Security headers on every page: strict CSP (websockets to this host only), nosniff, referrer policy, COOP, CORP, permissions policy | `test_privacy_security.py::test_security_headers` |
| S5 | `/.well-known/security.txt` says how to report a problem | `test_privacy_security.py::test_security_txt` |
| S6 | At most 5 files in one form | `test_privacy_security.py::test_too_many_files_in_one_form_are_refused` |
| S7 | CI fails on any High ZAP alert, any unaccepted Medium, or a known-vulnerable dependency; CodeQL runs weekly and on every pull request | `.github/workflows/ci.yml` (ZAP, pip-audit), `.github/workflows/codeql.yml` |
| S8 | Read-only pages answer only GET and HEAD (others get 405); theme and language cookies are secure on HTTPS | `test_privacy_security.py::test_read_only_pages_refuse_other_methods`, `::test_cookies_are_secure_on_https` |

## Quality (Phase 7)

| # | Rule | Test |
|---|---|---|
| Q1 | No axe (WCAG 2.2 AA) violations on any page, in every language and theme, signed in or out, and in the phone menu | `tests/e2e/test_accessibility.py` |
| Q2 | Lighthouse in CI on the production build (median of 3): performance ≥ 85, accessibility, best practices and SEO ≥ 95, layout shift < 0.1 | `lighthouserc.json`, `.github/workflows/ci.yml` |
| Q3 | A page preloads only fonts it needs; English pages never fetch the Sinhala or Tamil font | `test_quality.py::test_pages_preload_only_their_own_fonts` |
| Q4 | The map library loads only when a map is drawn | `test_quality.py::test_maps_load_their_library_only_when_drawn`, `tests/e2e/test_app_and_low_data.py::test_maps_still_draw_normally` |
| Q5 | Low-data mode is a per-device switch: no list photos, photos on a tap, maps and web fonts only when asked | `test_quality.py::test_low_data_*`, `tests/e2e/test_app_and_low_data.py::test_low_data_*` |
| Q6 | The site installs as an app (manifest with normal and maskable icons) | `test_quality.py::test_web_app_manifest`, `tests/e2e/test_app_and_low_data.py::test_the_app_can_be_installed` |
| Q7 | Without signal, the offline page appears in the visitor's language; the device stores no pages, photos or personal data | `tests/e2e/test_app_and_low_data.py::test_without_signal_*`, `test_quality.py::test_offline_page_*`, `::test_service_worker_*` |
| Q8 | Cached food cards change with every stock change | `test_quality.py::test_cached_food_cards_follow_every_stock_change` |
| Q9 | Under load (200 browsing + 50 racing): find food and a listing p95 < 300 ms, no failed requests, nothing oversold | `loadtests/k6/load.js` + `manage.py loadtest --check` (run with `loadtests/run.ps1`) |
| Q10 | Load-test data only on DEBUG stacks, with throwaway addresses | `test_quality.py::test_load_test_data_is_debug_only_and_adds_up` |
