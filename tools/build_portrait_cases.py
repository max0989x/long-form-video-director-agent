#!/usr/bin/env python3
"""Build two production-grade 60-second portrait story packages."""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FRAMES = 60
TRANSITIONS = [
    "blackout_reveal", "match_cut_on_shape", "hard_cut_on_motion",
    "eyeline_cut", "foreground_wipe", "sound_bridge_cut",
]


def asset(file: str, role: str, canonical: str, lookdev: str, kind: str = "scene") -> dict:
    return {
        "type": kind, "file": file, "role": role,
        "canonical_prompt": canonical, "lookdev_prompt": lookdev,
    }


def shot(prefix: str, index: int, stage: str, location: str, role: str, refs: list[str],
         action: str, camera: str, previous: str, guards: dict, changes: dict,
         passes: list[str], fails: list[str]) -> dict:
    sid = f"{prefix}{index:02d}"
    requires = {"beat": previous, **guards}
    sets = {"beat": sid, **changes}
    return {
        "shot_id": sid, "stage": stage, "frames": FRAMES, "location": location,
        "shot_role": role, "refs": refs, "action": action, "camera": camera,
        "requires": requires, "sets": sets,
        "transition": {
            "in": TRANSITIONS[(index - 1) % len(TRANSITIONS)],
            "out": TRANSITIONS[index % len(TRANSITIONS)],
            **({"audio_in": f"{prefix}_A{index-1:02d}"} if index > 1 else {}),
            "audio_out": f"{prefix}_A{index:02d}",
        },
        "pass": passes,
        "fail": fails,
    }


def live_action_case() -> tuple[dict, dict, dict]:
    project_id = "H3D_FLOOR_13_PORTRAIT_V1"
    story = {
        "version": 1, "project_id": project_id, "title": "不存在的十三层",
        "fps": 24, "duration_seconds": 60, "orientation": "portrait",
        "delivery_resolution": "480x864 native; 720x1280 conform",
        "format": "photorealistic vertical supernatural rescue micro-thriller",
        "logline": "暴雨停电夜，药品配送员林遥被一个幽灵般的男孩引出故障电梯，穿过不存在的楼层，及时救回公寓里真正缺氧的孩子。",
        "style_prompt": "photorealistic restrained vertical live-action supernatural rescue thriller, consistent East Asian cast and wardrobe, realistic child anatomy and safe medical handling, wet concrete tower at night, cool cyan emergency light with controlled red medicine-case accent, strong 9:16 foreground depth and vertical architecture, natural 35mm texture, physically plausible hands and objects, no visible text, no subtitles, no logos, no watermark",
        "narrative_contract": {
            "hook_by_seconds": 7, "inciting_by_seconds": 15,
            "reversal_window_seconds": [27, 36], "climax_window_seconds": [40, 52],
            "payoff_window_seconds": [54, 60], "shot_count_range": [24, 28],
            "required_locations": ["rain_tower_exterior", "elevator_cab", "impossible_corridor", "apartment_1204", "dawn_lobby"],
            "required_transition_families": ["hard_cut", "match_cut", "foreground_wipe", "blackout", "sound_bridge", "eyeline_cut"],
        },
        "characters": {
            "LIN_YAO": "28-year-old East Asian emergency pharmacy courier, compact athletic build, short black bob tucked behind left ear, olive waterproof jacket over charcoal uniform, black cargo trousers, reflective ankle boots, red insulated medicine case",
            "MING": "eight-year-old East Asian boy, straight black bowl-cut hair, pale blue cotton pajamas printed only with tiny white cloud shapes, red toy airplane, same face in spectral guide and real child",
        },
        "initial_state": {
            "beat": "START", "lin_location": "rain_tower_exterior", "lin_right_hand": "red_medicine_case",
            "medicine_case": "closed_and_sealed", "silver_inhaler": "inside_case", "elevator": "waiting_in_lobby",
            "power": "storm_outage_flicker", "spectral_guide": "absent", "boy_location": "apartment_1204_floor",
            "boy_condition": "acute_breathing_distress", "door_1204": "unlatched_but_closed",
            "toy_plane": "beside_real_boy", "emergency_call": "not_connected",
        },
        "audio_motifs": {
            "RAIN": "hard rain, distant transformer hum", "ELEVATOR": "cable groan and thirteen soft relay clicks",
            "BOY": "one toy-airplane wheel and faint breath", "RESCUE": "case latch, inhaler click, breath returning",
        },
    }
    assets = {
        "LIN_PORTRAIT": asset("p19_lin_anchor.png", "immutable Lin Yao identity, body, wardrobe and red case", "the same Lin Yao with short black bob, olive waterproof jacket, charcoal courier uniform, black cargo trousers, reflective ankle boots and one rectangular red insulated medicine case", "One Lin Yao full-body three-quarter portrait in a neutral concrete lobby, red medicine case in right hand, both hands visible, locked 70mm vertical camera, one restrained breath and blink, no walking", "character"),
        "MING_PORTRAIT": asset("p19_ming_anchor.png", "immutable Ming identity, pajamas, age and red toy airplane", "the same eight-year-old boy Ming with straight black bowl-cut hair, pale blue cloud-pattern cotton pajamas and one small red toy airplane", "One eight-year-old Ming standing safely in a neutral apartment doorway, blue cloud pajamas, holding one red toy airplane, locked 85mm vertical portrait, one blink, no redesign", "character"),
        "LIN_MING_DUO": asset("p19_lin_ming_duo_anchor.png", "immutable Lin and Ming scale and interaction anchor", "the same Lin kneeling beside the same Ming, correct adult-child scale, Lin keeps the red medicine case beside her and Ming wears pale blue pajamas", "Lin kneels at Ming's left side on an apartment floor, correct adult-child scale, red case beside Lin, Ming conscious and seated, locked vertical two-shot, medically safe distance", "character"),
        "TOWER_LOBBY": asset("p19_tower_lobby_anchor.png", "rain tower exterior and lobby geography", "the same aging residential tower entrance in hard rain, narrow glass doors, concrete lobby, elevator centered at the far wall, cool emergency strip lights and no readable signage", "Empty aging tower exterior flowing into a narrow concrete lobby, elevator centered deep in the vertical frame, hard rain outside, slow 28mm push, fixed geography"),
        "ELEVATOR_CAB": asset("p19_elevator_anchor.png", "elevator cabin geography, mirror and emergency light", "the same narrow stainless elevator cabin, tall rear mirror, two ceiling emergency strips, scuffed gray floor and one handrail, no readable floor numbers", "Empty narrow stainless elevator in vertical composition, tall rear mirror and emergency lights, one subtle light flicker, locked 24mm camera, no text"),
        "SPECTRAL_CORRIDOR": asset("p19_corridor_anchor.png", "impossible corridor geography and supernatural lighting", "the same impossibly long residential corridor, damp green walls, repeating ceiling lamps, apartment door at the vanishing point, shallow water on floor and cyan emergency glow", "Empty impossibly long damp corridor in 9:16, apartment door at high vanishing point, repeating lamps extinguish upward one by one, locked 32mm camera"),
        "APARTMENT_DAWN": asset("p19_apartment_anchor.png", "apartment 1204 and dawn lobby payoff geography", "the same modest apartment with entry door frame-left, low sofa, floor lamp off, inhaler table near the collapsed child; dawn lobby echoes the tower entrance geography", "Empty modest apartment during outage, entry door frame-left and sofa center, inhaler table near floor, cool window rain light, locked vertical wide, no readable labels"),
    }
    specs = [
        ("HOOK", "rain_tower_exterior", "storm_arrival", ["LIN_PORTRAIT", "TOWER_LOBBY"], "Lin runs through hard rain toward the aging tower, protecting one red medicine case under her jacket; lightning reveals the elevator deep beyond the glass lobby.", "28mm low vertical tracking, rain streaks lead upward to the tower", {}, {"lin_location": "tower_lobby"}),
        ("HOOK", "rain_tower_exterior", "mission_lock", ["LIN_PORTRAIT", "TOWER_LOBBY"], "Inside the dark lobby Lin checks the intact case seal, hears one weak cough through her phone, then looks toward the waiting elevator.", "65mm chest-level portrait, red case foreground and elevator high background", {"lin_location": "tower_lobby", "medicine_case": "closed_and_sealed"}, {"emergency_call": "weak_audio_received"}),
        ("HOOK", "rain_tower_exterior", "elevator_invitation", ["LIN_PORTRAIT", "TOWER_LOBBY"], "The elevator doors open by themselves; cold light draws a tall rectangle across the wet lobby floor and Lin steps to the threshold without releasing the case.", "35mm centered symmetry, slow push through the vertical door frame", {"elevator": "waiting_in_lobby"}, {"elevator": "doors_open", "lin_location": "elevator_threshold"}),
        ("INCITING", "elevator_cab", "ascent_begins", ["LIN_PORTRAIT", "ELEVATOR_CAB"], "Lin enters, turns toward the doors and braces the red case against her right thigh as the doors close and the cabin begins rising.", "32mm vertical full-body inside cabin, preserve mirror and door axis", {"lin_location": "elevator_threshold", "elevator": "doors_open"}, {"lin_location": "inside_elevator", "elevator": "ascending"}),
        ("INCITING", "elevator_cab", "power_failure", ["LIN_PORTRAIT", "ELEVATOR_CAB"], "The cabin jolts once and stops; white lights die, two cyan emergency strips ignite, and Lin steadies the case before it touches the floor.", "40mm profile, one controlled jolt then locked frame", {"elevator": "ascending", "power": "storm_outage_flicker"}, {"elevator": "stalled_between_floors", "power": "emergency_cyan_only"}),
        ("INCITING", "elevator_cab", "thirteen_clicks", ["LIN_PORTRAIT", "ELEVATOR_CAB"], "Thirteen distinct relay clicks climb from below the floor to above the ceiling; Lin follows the sound upward with her eyes while the mirror reflection remains half a beat late.", "70mm close portrait with tall mirror strip, no visible display", {"elevator": "stalled_between_floors"}, {"spectral_guide": "reflection_delay"}),
        ("INCITING", "elevator_cab", "guide_appears", ["MING_PORTRAIT", "ELEVATOR_CAB"], "In the mirror only, Ming appears behind Lin holding one red toy airplane; when Lin turns the real cabin is empty, but the mirror boy points toward the doors.", "55mm mirror composition, rack focus reflection to empty cabin", {"spectral_guide": "reflection_delay", "toy_plane": "beside_real_boy"}, {"spectral_guide": "visible_in_mirror_with_plane"}),
        ("INCITING", "elevator_cab", "impossible_opening", ["LIN_PORTRAIT", "ELEVATOR_CAB"], "The doors peel open onto an impossibly long wet corridor; Lin keeps one foot inside, lifts the red case, and sees a small blue-pajama silhouette waiting far away.", "24mm from cabin, elevator frame forms a tall portal", {"elevator": "stalled_between_floors", "spectral_guide": "visible_in_mirror_with_plane"}, {"elevator": "open_to_impossible_corridor", "lin_location": "corridor_threshold"}),
        ("DEVELOPMENT", "impossible_corridor", "choice_to_follow", ["LIN_MING_DUO", "SPECTRAL_CORRIDOR"], "Ming's spectral silhouette rolls the red toy airplane toward Lin, then retreats; the plane stops at her boot and points nose-first down the corridor.", "50mm floor-level eyeline, long vertical vanishing point", {"lin_location": "corridor_threshold", "spectral_guide": "visible_in_mirror_with_plane"}, {"spectral_guide": "in_corridor", "toy_plane": "spectral_plane_at_lin_boot"}),
        ("DEVELOPMENT", "impossible_corridor", "corridor_chase", ["LIN_PORTRAIT", "SPECTRAL_CORRIDOR"], "Lin follows at a fast controlled walk, red case fixed in her right hand; ceiling lamps extinguish behind her while the boy remains three doorways ahead.", "35mm backward tracking, vertical lamps compress overhead", {"lin_location": "corridor_threshold", "spectral_guide": "in_corridor"}, {"lin_location": "mid_corridor"}),
        ("DEVELOPMENT", "impossible_corridor", "plane_signal", ["MING_PORTRAIT", "SPECTRAL_CORRIDOR"], "The spectral boy kneels, spins one wheel of the red airplane, and sends it under a closed apartment door; he presses one palm to the wood as a faint wheeze answers inside.", "65mm child-height medium, door fills upper vertical frame", {"toy_plane": "spectral_plane_at_lin_boot"}, {"toy_plane": "under_door_1204", "spectral_guide": "at_door_1204"}),
        ("REVERSAL", "impossible_corridor", "real_breath_detected", ["LIN_PORTRAIT", "SPECTRAL_CORRIDOR"], "Lin reaches the door, kneels, and hears a real child's strained breath through the lower gap; she sets the red case upright without opening it.", "85mm tight profile, ear and door gap aligned vertically", {"lin_location": "mid_corridor", "medicine_case": "closed_and_sealed"}, {"lin_location": "door_1204", "emergency_call": "real_breath_confirmed"}),
        ("REVERSAL", "impossible_corridor", "door_yields", ["LIN_MING_DUO", "SPECTRAL_CORRIDOR"], "The spectral boy places his hand over Lin's on the handle; a lightning pulse crosses the corridor and the previously unlatched door swings inward while his hand becomes transparent.", "50mm hand-to-face tilt, one motivated lightning exposure change", {"door_1204": "unlatched_but_closed", "spectral_guide": "at_door_1204"}, {"door_1204": "open", "spectral_guide": "fading_at_threshold"}),
        ("REVERSAL", "apartment_1204", "double_reveal", ["LIN_MING_DUO", "APARTMENT_DAWN"], "Inside, the real Ming lies beside the sofa in the same blue pajamas; the spectral guide stands over him for one second, then dissolves into rainlike light.", "32mm doorway reveal, Lin foreground and both Ming states aligned", {"door_1204": "open", "boy_condition": "acute_breathing_distress"}, {"lin_location": "inside_apartment", "spectral_guide": "dissolved", "boy_location": "apartment_floor_visible"}),
        ("REVERSAL", "apartment_1204", "case_open", ["LIN_PORTRAIT", "APARTMENT_DAWN"], "Lin places the red case flat, breaks only its tamper seal, opens both latches in order, and finds one silver rescue inhaler secured in foam.", "70mm overhead insert, hands and latch order fully visible", {"medicine_case": "closed_and_sealed", "silver_inhaler": "inside_case"}, {"medicine_case": "open", "silver_inhaler": "visible_in_foam"}),
        ("CLIMAX", "apartment_1204", "inhaler_prepared", ["LIN_MING_DUO", "APARTMENT_DAWN"], "Lin removes the single inhaler with her left hand, supports Ming upright with her right forearm, checks his airway, and brings the spacer gently into position.", "55mm safe medical two-shot, no glamorized panic", {"medicine_case": "open", "silver_inhaler": "visible_in_foam"}, {"silver_inhaler": "in_lin_left_hand", "boy_condition": "supported_for_inhaler"}),
        ("CLIMAX", "apartment_1204", "medicine_delivered", ["LIN_MING_DUO", "APARTMENT_DAWN"], "Lin administers one measured inhaler dose through the spacer and waits; Ming's chest rises slowly while her right hand remains steady behind his shoulders.", "85mm profile close-up, one complete medically plausible action", {"silver_inhaler": "in_lin_left_hand", "boy_condition": "supported_for_inhaler"}, {"silver_inhaler": "one_dose_delivered", "boy_condition": "breath_beginning_to_return"}),
        ("CLIMAX", "apartment_1204", "breath_returns", ["LIN_MING_DUO", "APARTMENT_DAWN"], "Ming completes one deeper breath, opens his eyes, and grips Lin's jacket sleeve; Lin relaxes only after seeing his breathing stabilize.", "70mm intimate vertical two-shot, restrained emotional release", {"boy_condition": "breath_beginning_to_return"}, {"boy_condition": "awake_and_stable"}),
        ("CLIMAX", "apartment_1204", "signal_restored", ["LIN_PORTRAIT", "APARTMENT_DAWN"], "The apartment emergency lamp turns warm and Lin's phone reconnects; she speaks the location into the call while keeping Ming supported and the open case within reach.", "50mm medium, warm lamp grows above cool window rain", {"boy_condition": "awake_and_stable", "emergency_call": "real_breath_confirmed"}, {"emergency_call": "rescue_team_dispatched", "power": "apartment_emergency_warm"}),
        ("PAYOFF", "apartment_1204", "plane_identity", ["MING_PORTRAIT", "APARTMENT_DAWN"], "Ming points weakly toward the red toy airplane beside him; its wet wheels match the spectral plane, and one tiny corridor puddle remains beneath it.", "90mm prop-and-face insert, rack focus plane to Ming", {"toy_plane": "under_door_1204", "boy_condition": "awake_and_stable"}, {"toy_plane": "beside_awake_ming_with_wet_wheels"}),
        ("PAYOFF", "apartment_1204", "normal_floor_return", ["LIN_PORTRAIT", "APARTMENT_DAWN"], "Through the open apartment door the impossible corridor shortens into an ordinary landing; the elevator stands open at the correct floor as distant rescue footsteps approach.", "35mm over Lin's shoulder, corridor perspective visibly normalizes", {"spectral_guide": "dissolved", "emergency_call": "rescue_team_dispatched"}, {"elevator": "open_on_normal_floor", "power": "normal_landing_emergency_light"}),
        ("PAYOFF", "rain_tower_exterior", "rescue_handoff", ["LIN_PORTRAIT", "TOWER_LOBBY"], "Red rescue light washes the rainy tower entrance as responders move upward out of frame; Lin closes the medicine case and walks toward the lobby doors alone.", "40mm lobby-wide vertical, responders only as cropped silhouettes", {"medicine_case": "open", "boy_condition": "awake_and_stable"}, {"medicine_case": "closed_after_use", "lin_location": "dawn_lobby"}),
        ("PAYOFF", "dawn_lobby", "quiet_exit", ["LIN_PORTRAIT", "TOWER_LOBBY"], "At first blue dawn Lin pauses beside the now-normal elevator, hears one toy wheel turn inside her closed red case, and looks down without opening it.", "65mm portrait with elevator rising behind, slow five-percent pull", {"lin_location": "dawn_lobby", "medicine_case": "closed_after_use"}, {"toy_plane": "sound_inside_closed_case"}),
        ("PAYOFF", "dawn_lobby", "supernatural_tag", ["LIN_PORTRAIT", "TOWER_LOBBY"], "Outside under clearing rain, Lin finds a tiny red airplane charm newly attached to the case zipper; it flashes once as the tower's top light goes dark, then cut to black.", "85mm charm insert rising to Lin and tower, one pulse only", {"toy_plane": "sound_inside_closed_case", "lin_right_hand": "red_medicine_case"}, {"toy_plane": "red_charm_on_case", "lin_location": "outside_at_dawn"}),
    ]
    shots, previous = [], "START"
    for i, spec in enumerate(specs, 1):
        stage, loc, role, refs, action_text, camera, guards, changes = spec[:8]
        shots.append(shot("P", i, stage, loc, role, refs, action_text, camera, previous, guards, changes,
                          ["single clear action", "identity and prop state match", "vertical composition remains readable"],
                          ["extra people", "teleporting case or plane", "unsafe anatomy or object contact"]))
        previous = f"P{i:02d}"
    manifest = {"version": 1, "project_id": project_id, "title": story["title"], "fps": 24, "total_frames": 1440, "total_duration_seconds": 60.0, "shots": shots}
    return story, {"version": 1, "assets": assets}, manifest


def watercolor_case() -> tuple[dict, dict, dict]:
    project_id = "H3D_UPWARD_RAIN_PORTRAIT_V1"
    story = {
        "version": 1, "project_id": project_id, "title": "雨向上走的那天",
        "fps": 24, "duration_seconds": 60, "orientation": "portrait",
        "delivery_resolution": "480x864 native; 720x1280 conform",
        "format": "vertical watercolor paper-craft fantasy animation",
        "logline": "城市暴雨突然逆流向天，女孩诺诺与苏醒的折纸狐狸沿阳台向上追赶一颗发光种子，在雨停前让荒废屋顶重新开花。",
        "style_prompt": "premium original vertical watercolor and layered paper-craft animated short, visible fibrous paper texture, hand-painted indigo rain and warm vermilion accents, consistent girl Nono and small white origami fox, expressive silhouettes, physically legible stylized motion, strong 9:16 upward geography, elegant East Asian picture-book color script, no photorealism, no visible text, no subtitles, no logos, no watermark",
        "narrative_contract": {
            "hook_by_seconds": 7, "inciting_by_seconds": 15,
            "reversal_window_seconds": [27, 36], "climax_window_seconds": [41, 53],
            "payoff_window_seconds": [54, 60], "shot_count_range": [24, 28],
            "required_locations": ["flooded_alley", "drainpipe_balconies", "laundry_bridge", "clock_roof", "rooftop_garden"],
            "required_transition_families": ["hard_cut", "match_cut", "foreground_wipe", "blackout", "sound_bridge", "eyeline_cut"],
        },
        "characters": {
            "NONO": "ten-year-old East Asian girl rendered in layered watercolor paper, black twin braids, saffron hooded rain cape, indigo shorts, red rubber boots, round canvas seed pouch",
            "FOX": "small white origami fox with vermilion ear tips, one indigo brushstroke tail, folded-paper joints and two ink-dot eyes",
        },
        "initial_state": {
            "beat": "START", "nono_location": "flooded_alley", "nono_right_hand": "empty",
            "seed": "glowing_in_gutter", "seed_pouch": "closed_and_empty", "fox": "flat_folded_scrap",
            "rain": "falling_downward", "drainpipe": "overflowing", "laundry_bridge": "intact_but_wet",
            "clock_bell": "silent", "garden": "dry_and_dormant", "sky": "storm_indigo",
        },
        "audio_motifs": {"RAIN": "watercolor rain taps", "FOX": "paper fold flicks", "SEED": "three glassy notes", "GARDEN": "soft leaf chorus"},
    }
    assets = {
        "NONO_PORTRAIT": asset("p20_nono_anchor.png", "immutable Nono design, wardrobe and proportions", "the same ten-year-old Nono with black twin braids, saffron hooded rain cape, indigo shorts, red boots and round canvas seed pouch", "One Nono full-body three-quarter paper-craft portrait, saffron cape and red boots, both hands visible, neutral handmade-paper backdrop, locked 70mm vertical camera", "character"),
        "FOX_PORTRAIT": asset("p20_fox_anchor.png", "immutable origami fox shape, scale and palette", "the same small white origami fox, knee-high to Nono, vermilion ear tips, one indigo brushstroke tail and two ink-dot eyes", "One small white origami fox centered on handmade paper, vermilion ears and indigo tail, folds once and holds shape, locked vertical product portrait", "character"),
        "NONO_FOX_DUO": asset("p20_nono_fox_duo_anchor.png", "immutable Nono and fox scale and interaction", "the same Nono crouched beside the same knee-high origami fox, saffron cape, red boots, white folded fox with vermilion ears", "Nono crouches beside the origami fox on wet paper pavement, correct scale, both face upward, locked vertical two-shot", "character"),
        "FLOODED_ALLEY": asset("p20_alley_anchor.png", "flooded alley vertical geography", "the same narrow watercolor alley with blue paper puddles, red drainpipe climbing frame-right, stacked windows above and no readable signs", "Empty narrow flooded paper-craft alley in 9:16, red drainpipe climbs to high balconies, indigo rain falls, slow 28mm upward tilt"),
        "BALCONY_BRIDGE": asset("p20_balcony_anchor.png", "stacked balconies and laundry bridge geography", "the same stacked balconies joined by one sagging laundry line bridge, red drainpipe frame-right, paper awnings and deep vertical drop below", "Empty stacked paper balconies and wet laundry bridge, vertical drop visible, cloth strips move gently, fixed architecture"),
        "CLOCK_ROOF": asset("p20_clock_roof_anchor.png", "clock roof and wind vane geography", "the same steep blue-paper clock roof with round brass bell, long wind vane and gutter leading upward toward the garden tower", "Empty steep watercolor clock roof in vertical composition, brass bell and wind vane high in frame, slow controlled tilt, no characters"),
        "ROOFTOP_GARDEN": asset("p20_garden_anchor.png", "dormant rooftop garden and skyline payoff", "the same circular rooftop garden of folded dry planters, central empty soil bowl, bamboo water wheel and layered city skyline below", "Empty dormant paper-craft rooftop garden under indigo storm, dry folded plants and central soil bowl, locked 28mm vertical wide"),
    }
    specs = [
        ("HOOK", "flooded_alley", "rain_world", ["NONO_PORTRAIT", "FLOODED_ALLEY"], "Nono splashes into the flooded alley under ordinary downward rain; a warm seed glow pulses beneath blue paper water near her red boot.", "28mm low vertical track from puddle to stacked balconies", {}, {"nono_location": "alley_seed_puddle"}),
        ("HOOK", "flooded_alley", "seed_found", ["NONO_PORTRAIT", "FLOODED_ALLEY"], "She kneels, cups one glowing seed in her right palm, and shields it with her saffron cape while the surrounding puddle becomes still.", "70mm hand-to-face tilt, seed stays single and centered", {"seed": "glowing_in_gutter"}, {"seed": "in_nono_right_palm", "nono_right_hand": "glowing_seed"}),
        ("HOOK", "flooded_alley", "rain_reverses", ["NONO_PORTRAIT", "FLOODED_ALLEY"], "Every raindrop around Nono pauses, then rises upward in long indigo threads; her braids and cape lift gently as she looks toward the roofs.", "35mm vertical crane following reversed drops upward", {"rain": "falling_downward", "seed": "in_nono_right_palm"}, {"rain": "flowing_upward", "sky": "storm_opening_above"}),
        ("INCITING", "flooded_alley", "fox_unfolds", ["FOX_PORTRAIT", "FLOODED_ALLEY"], "A soaked white paper scrap beside the drain unfolds through four clear creases into the tiny origami fox; it shakes off square droplets and bows to the seed.", "65mm floor-level locked shot, four readable folds", {"fox": "flat_folded_scrap", "rain": "flowing_upward"}, {"fox": "awake_origami_fox"}),
        ("INCITING", "flooded_alley", "upward_route", ["NONO_FOX_DUO", "FLOODED_ALLEY"], "The fox taps the red drainpipe, then springs onto it; a ribbon of upward water becomes temporary steps and Nono secures the seed inside her round pouch.", "40mm two-shot, eyeline and water steps lead upward", {"fox": "awake_origami_fox", "seed": "in_nono_right_palm"}, {"seed": "inside_seed_pouch", "seed_pouch": "closed_with_seed", "nono_right_hand": "empty"}),
        ("INCITING", "drainpipe_balconies", "first_climb", ["NONO_FOX_DUO", "BALCONY_BRIDGE"], "Nono climbs the drainpipe footholds while the fox bounds one balcony ahead; upward rain supports her boots but never carries her body.", "28mm side-on vertical tracking, preserve left-to-right climb axis", {"seed_pouch": "closed_with_seed"}, {"nono_location": "lower_balconies", "fox": "guiding_one_level_above"}),
        ("INCITING", "drainpipe_balconies", "awning_obstacle", ["NONO_PORTRAIT", "BALCONY_BRIDGE"], "A heavy folded awning snaps open across the route; Nono ducks, catches its rope with her empty right hand, and swings beneath it to the next ledge.", "35mm controlled pendulum shot, no full camera orbit", {"nono_location": "lower_balconies", "nono_right_hand": "empty"}, {"nono_location": "middle_balconies"}),
        ("DEVELOPMENT", "drainpipe_balconies", "fox_caught", ["FOX_PORTRAIT", "BALCONY_BRIDGE"], "The fox jumps through rising rain but its indigo tail catches on a wooden clothespin; it hangs safely by one fold and kicks once.", "85mm close vertical, deep alley drop soft behind", {"fox": "guiding_one_level_above"}, {"fox": "caught_by_tail_clothespin"}),
        ("DEVELOPMENT", "drainpipe_balconies", "rescue_fox", ["NONO_FOX_DUO", "BALCONY_BRIDGE"], "Nono braces both red boots, reaches with her right hand, releases the single clothespin, and catches the fox against her cape without crushing its folds.", "55mm medium, complete hand contact visible", {"fox": "caught_by_tail_clothespin", "nono_location": "middle_balconies"}, {"fox": "safe_in_nono_right_arm"}),
        ("DEVELOPMENT", "laundry_bridge", "bridge_entry", ["NONO_FOX_DUO", "BALCONY_BRIDGE"], "They step onto the wet laundry-line bridge, Nono leading and the fox following one pace behind; cloth panels rise like curtains in the reversed rain.", "32mm frontal backward track through foreground cloth wipes", {"fox": "safe_in_nono_right_arm"}, {"fox": "following_on_bridge", "nono_location": "laundry_bridge_start"}),
        ("DEVELOPMENT", "laundry_bridge", "bridge_break", ["NONO_PORTRAIT", "BALCONY_BRIDGE"], "The rear knot tears once; the bridge tilts steeply and Nono drops to one knee, gripping the front rope while the seed pouch swings but stays closed.", "40mm side profile, one physical tilt with fixed horizon reference", {"laundry_bridge": "intact_but_wet", "seed_pouch": "closed_with_seed"}, {"laundry_bridge": "rear_knot_torn", "nono_location": "tilted_bridge_center"}),
        ("REVERSAL", "laundry_bridge", "fox_becomes_glider", ["FOX_PORTRAIT", "BALCONY_BRIDGE"], "The fox unfolds its four legs and tail into one broad white paper glider, hooks its front fold under Nono's pouch strap, and pulls upward.", "50mm transformation silhouette, exactly one readable fold sequence", {"fox": "following_on_bridge", "laundry_bridge": "rear_knot_torn"}, {"fox": "origami_glider", "seed_pouch": "supported_by_fox_glider"}),
        ("REVERSAL", "laundry_bridge", "leap_to_roof", ["NONO_FOX_DUO", "BALCONY_BRIDGE"], "Using the glider's lift, Nono pushes from the tilted bridge and lands with both boots on the clock-roof gutter; the broken bridge falls back, not into the street.", "28mm upward arc ending on stable roof edge", {"nono_location": "tilted_bridge_center", "fox": "origami_glider"}, {"nono_location": "clock_roof_gutter", "laundry_bridge": "hanging_from_front_rope"}),
        ("REVERSAL", "clock_roof", "seed_escapes", ["NONO_PORTRAIT", "CLOCK_ROOF"], "A sharp wind flips open the pouch flap; the single glowing seed lifts out and rides the upward rain toward the brass bell while Nono reaches too late.", "65mm pouch insert to rapid vertical tilt", {"seed_pouch": "supported_by_fox_glider", "seed": "inside_seed_pouch"}, {"seed": "airborne_above_clock_roof", "seed_pouch": "open_and_empty"}),
        ("REVERSAL", "clock_roof", "bell_orbit", ["FOX_PORTRAIT", "CLOCK_ROOF"], "The fox refolds in midair, races along the wind vane, and redirects the seed with one soft nose tap before it enters the bell opening.", "55mm telephoto vertical chase, one nose contact", {"seed": "airborne_above_clock_roof", "fox": "origami_glider"}, {"fox": "fox_form_on_wind_vane", "seed": "redirected_toward_nono"}),
        ("CLIMAX", "clock_roof", "edge_catch", ["NONO_FOX_DUO", "CLOCK_ROOF"], "Nono slides down two roof tiles, catches the returning seed in both hands at the gutter edge, and stops with one boot against the brass drain bracket.", "40mm steep top-down vertical, clear stopping contact", {"seed": "redirected_toward_nono", "nono_location": "clock_roof_gutter"}, {"seed": "secured_in_both_hands", "nono_location": "clock_roof_edge_safe"}),
        ("CLIMAX", "clock_roof", "bell_step", ["NONO_FOX_DUO", "CLOCK_ROOF"], "The fox pulls the bell rope once; the brass bell swings and its rising sound becomes a circular water step leading toward the garden tower.", "32mm low wide, bell high in frame and water ring above", {"clock_bell": "silent", "fox": "fox_form_on_wind_vane"}, {"clock_bell": "rung_once", "fox": "on_bell_rope"}),
        ("CLIMAX", "clock_roof", "final_ascent", ["NONO_PORTRAIT", "CLOCK_ROOF"], "Holding the seed to her chest, Nono climbs three rising water rings; each ring dissolves only after her red boot leaves it.", "28mm vertical crane, three distinct steps and no floating", {"seed": "secured_in_both_hands", "clock_bell": "rung_once"}, {"nono_location": "garden_tower_lip"}),
        ("CLIMAX", "rooftop_garden", "dormant_reveal", ["NONO_PORTRAIT", "ROOFTOP_GARDEN"], "Nono rolls over the tower lip into the circular rooftop garden and sees every folded plant dry and collapsed around one empty central soil bowl.", "24mm high vertical reveal, center bowl and skyline below", {"nono_location": "garden_tower_lip", "garden": "dry_and_dormant"}, {"nono_location": "rooftop_garden_center"}),
        ("CLIMAX", "rooftop_garden", "planting", ["NONO_FOX_DUO", "ROOFTOP_GARDEN"], "She presses the single glowing seed into the center bowl with both thumbs while the fox curls around it as a white paper windbreak.", "70mm overhead hands-and-fox insert, one seed only", {"seed": "secured_in_both_hands", "garden": "dry_and_dormant"}, {"seed": "planted_in_center_bowl", "fox": "curled_as_windbreak"}),
        ("PAYOFF", "rooftop_garden", "rain_returns", ["NONO_FOX_DUO", "ROOFTOP_GARDEN"], "Upward rain pauses above the garden, turns into suspended blue beads, then falls gently into the center bowl without touching Nono or deforming the fox.", "35mm locked vertical wide, direction change clearly staged", {"seed": "planted_in_center_bowl", "rain": "flowing_upward"}, {"rain": "falling_gently_on_garden", "seed": "germinating"}),
        ("PAYOFF", "rooftop_garden", "garden_blooms", ["NONO_FOX_DUO", "ROOFTOP_GARDEN"], "One paper stem rises from the bowl and unfolds into a luminous tree; waves of smaller folded flowers open outward across every planter.", "28mm center-out crane, single continuous bloom wave", {"seed": "germinating", "garden": "dry_and_dormant"}, {"garden": "fully_bloomed", "seed": "luminous_tree"}),
        ("PAYOFF", "rooftop_garden", "city_waterfall", ["NONO_PORTRAIT", "ROOFTOP_GARDEN"], "The bamboo water wheel turns, sending clean blue ribbons down the drainpipes; below, the stacked city windows warm one vertical row at a time.", "24mm high wide down the vertical city canyon", {"garden": "fully_bloomed", "rain": "falling_gently_on_garden"}, {"sky": "indigo_clearing", "drainpipe": "clean_water_downward"}),
        ("PAYOFF", "rooftop_garden", "friendship_finale", ["NONO_FOX_DUO", "ROOFTOP_GARDEN"], "Nono sits beneath the luminous paper tree; the fox refolds into fox form on her shoulder, and one last upward droplet becomes a star before the handmade page closes to black.", "50mm rear three-quarter two-shot, slow pull revealing the vertical city", {"garden": "fully_bloomed", "fox": "curled_as_windbreak"}, {"fox": "resting_on_nono_shoulder", "rain": "stopped", "sky": "clear_with_one_new_star"}),
    ]
    shots, previous = [], "START"
    for i, spec in enumerate(specs, 1):
        stage, loc, role, refs, action_text, camera, guards, changes = spec[:8]
        shots.append(shot("W", i, stage, loc, role, refs, action_text, camera, previous, guards, changes,
                          ["single readable paper-craft action", "seed and fox state remain unique", "vertical geography remains coherent"],
                          ["photorealism", "extra seed or fox", "unmotivated flight or broken paper anatomy"]))
        previous = f"W{i:02d}"
    manifest = {"version": 1, "project_id": project_id, "title": story["title"], "fps": 24, "total_frames": 1440, "total_duration_seconds": 60.0, "shots": shots}
    return story, {"version": 1, "assets": assets}, manifest


def write_case(slug: str, payload: tuple[dict, dict, dict]) -> None:
    story, registry, manifest = payload
    project_dir = ROOT / f"project_{slug}"
    project_dir.mkdir(parents=True, exist_ok=True)
    for name, data in (("story_bible.json", story), ("asset_registry.json", registry), ("shot_manifest.json", manifest)):
        (project_dir / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    write_case("portrait_floor13", live_action_case())
    write_case("portrait_upward_rain", watercolor_case())
    print(json.dumps({"cases": ["portrait_floor13", "portrait_upward_rain"], "shots_each": 24, "frames_each": 1440}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
