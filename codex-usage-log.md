# Codex Weekly Usage & Quota Pacing Log

## Weekly Quota Pacing Rule
- **When it activates:** During the **final 12 hours** before the Codex weekly window resets (`0 < hours_until_weekly_reset <= 12`).
- **Condition to run a pacing cycle:** Weekly remaining quota `> 5%` **and** 5-hour window remaining quota `>= 10%` (so work is paced gradually without hitting the 5-hour burst limit).
- **Artistic independence:** Neither the Dreaming Artist nor the Master Constructor is ever told about quota, limits, or pacing — they work strictly at their own creative pace.
- **Traceability:** After every Constructor run (`daily`, `pacer`, or `manual`), this ledger records the latest post-run remaining weekly window so you can trace usage and ensure no allowance goes to waste.

## Constructor Run Ledger

| Timestamp (+08:00) | Trigger | Commit | Weekly Remaining | Weekly Used | Weekly Resets (+08:00) | 5h Remaining | Work Summary |
| :--- | :--- | :--- | :---: | :---: | :--- | :---: | :--- |
| 2026-12-14 13:57 | `manual` | `97624fa` | **79.0%** | 21.0% | `2026-12-20 18:26:58` | 57.0% | Craft 6: Enchanted Alpine Gorge reservoir & 520 alpine fir foothills |
| 2026-12-15 14:26 | `daily` | `entry-4` | **73.0%** | 27.0% | `2026-12-20 18:26:58` | 92.0% | Phase P0 Komorebi: dappled oak shadows, focus-following high-res sun shadows, Ghibli light contrast |
| 2026-12-15 16:09 | `daily` | `entry-5` | **72.0%** | 28.0% | `2026-12-20 18:26:58` | 87.0% | Phase P1+P2 sky IBL, material craft, backlit foliage & Before/After Artist Chronicle billboard |
| 2026-12-17 10:05 | `manual` | `pass1-movie` | **98.0%** | 2.0% | `2026-12-24 09:10:00` | 85.0% | Pass 1: 6-Act Cinema Director Framework, splines, HUD & WebM recorder |
| 2026-12-17 11:35 | `manual` | `pass2-living` | **95.0%** | 5.0% | `2026-12-24 09:10:00` | 68.0% | Pass 2: Qingming-level living village (stalls, garlands, 24 villagers, lantern skiff, fauna) |
| 2026-12-17 11:40 | `manual` | `pass3-cinema` | **94.0%** | 6.0% | `2026-12-24 09:10:00` | 62.0% | Pass 3: Procedural 6-act WebAudio film score, 56 sky lanterns, volumetric god-rays & Act VI Patronus |
| 2026-12-17 12:00 | `manual` | `pass4-tuning` | **92.0%** | 8.0% | `2026-12-24 09:10:00` | 49.0% | Pass 4: Hide billboards in Film Mode, fix all 6 act framings, true Dawn/Golden Hour sky, feathered god-rays, snow, cottage/balloon glow & gorge mist |
| 2026-12-17 15:21 | `manual` | `pass5-6-cinema` | **90.0%** | 10.0% | `2026-12-24 09:10:00` | 95.0% | Pass 5+6: Surgical Act I/III/IV polish, clickable Village Cinema Marquee Billboard & Artist Chronicle entry-6 |
| 2026-12-18 22:48 | `daily` | `entry-7` | **76.0%** | 24.0% | `2026-12-24 09:10:00` | 17.0% | Passes 1-5: Laputa roots, living meadow, turning waterwheel, cottage storytelling, bridge ribbons, cranes & treehouse canopy charm |
| 2026-12-18 23:12 | `manual` | `entry-8` | **69.0%** | 31.0% | `2026-12-24 09:10:00` | 61.0% | Chapter 1: Cerulean Ghibli sky, 3D cumulus clouds, night-reflective stream, stratified cliffs, open arrival & OG share cards |
| 2026-12-18 23:30 | `manual` | `entry-9` | **64.0%** | 36.0% | `2026-12-24 09:10:00` | 30.0% | Chapter 2: Aolong 64.26m Jade-Gold Cloud Dragon & 12.58m Dragon-Gate floating spire-islet |
| 2026-12-18 23:40 | `manual` | `entry-10` | **62.0%** | 38.0% | `2026-12-24 09:10:00` | 20.0% | Chapter 3: Wish Lantern release, Sky-style Chime Call & 6-mood Atmosphere & Weather Dial |
| 2026-12-18 23:52 | `manual` | `entry-11` | **61.0%** | 39.0% | `2026-12-24 09:10:00` | 10.0% | Chapter 4: 1-Click Postcard Camera (16:9 & 4:5 PNG) & Kuhn's Starlight Hollow root alcove + keeper-notes.json |
| 2026-12-19 04:15 | `manual` | `entry-12` | **56.0%** | 44.0% | `2026-12-24 09:10:00` | 71.0% | Chapter 5: Eastern Meadow Lantern & Sky-Bell Grove (pavilion, clickable bronze bell, meditation cushions, sakura/ginkgo, footbridge) |
| 2026-12-19 04:29 | `manual` | `entry-13` | **52.0%** | 48.0% | `2026-12-24 09:10:00` | 44.0% | Chapter 6: Grand Visual Polish (moonlit Aolong, oak uplight, kiosk backs, slate stepping stones, smooth sakura/ginkgo, camera framing) |
| 2026-12-19 04:45 | `manual` | `entry-14` | **50.0%** | 50.0% | `2026-12-24 09:10:00` | 34.0% | Finale: Crescent moon with halo, shooting stars (night + Rainy Dusk), Water/Chimes/Music soundscape toggles, honey-gold ginkgo & launch README |
| 2026-12-19 22:08 | `manual` | `7139648` | **99.0%** | 1.0% | `2026-12-26 21:13:36` | 94.0% | Stage 1: Remove dragon (keep serene Sky-Gate + mist), declutter plaza awnings/garlands, add 360 phone virtual analog joystick |
| 2026-12-19 22:22 | `manual` | `1d42f6e` | **98.0%** | 2.0% | `2026-12-26 21:13:36` | 84.0% | Stage 2: Bough-Nest 4-story stacked apartments, 7 furnished treehouses, 13 balcony residents, cat, water troughs, pulley baskets, balloon ferries & ground micro-stories |
| 2026-12-19 22:40 | `manual` | `31cb8b8` | **96.0%** | 4.0% | `2026-12-26 21:13:36` | 74.0% | Stage 3: Cozy Oak Underworld (tiny mossy root-hole at (6.45,0,-6.32), isolated 149-mesh handcrafted hearth/library room, residents, cat, hearth audio & Film Mode hook) |
| 2026-12-19 22:52 | `manual` | `292ec08` | **94.0%** | 6.0% | `2026-12-26 21:13:36` | 65.0% | Stage 4: True Four Seasons engine (32 shader variants, snow-blanketed roofs/ground/bridge, sakura/fireflies/autumn leaves/snowfall, Mood pill selector & Film Season API) |
| 2026-12-19 23:12 | `manual` | `ac8bbae` | **93.0%** | 7.0% | `2026-12-26 21:13:36` | 52.0% | Stage 5A: 8-Act 144s Four-Seasons Causal-Chain Film (Spring->Summer->Autumn->Winter->Oak Underworld->Lantern Night), 4-season score & upgraded Record Clip |
| 2026-12-19 23:25 | `manual` | `034f8c7` | **91.0%** | 9.0% | `2026-12-26 21:13:36` | 42.0% | Pass 6A: Clear Act III leaf occlusion, slim pulley ropes, replace remaining striped awning, dramatic Act V/VI framing + flagstone Go terrace, sculpted villagers & cottage craft, HUD auto-hide |
| 2026-12-19 23:37 | `manual` | `671b309` | **89.0%** | 11.0% | `2026-12-26 21:13:36` | 32.0% | Pass 6B: Clear Act VI trunk occlusion + warm autumn palette, half-timbered cottage beams/windows/signs in Act II, Act V mossy basalt cliff underside, vivid Bough-Nest balcony life & Underworld dust motes/embers |
| 2026-12-19 23:46 | `manual` | `4c14749` | **88.0%** | 12.0% | `2026-12-26 21:13:36` | 26.0% | Pass 6C: Half-timbered Bakery east wall + shutters/window/tea sign in Act II, 5 bridge travelers, 2 Bough-Nest stair walkers, inhabited apartment windows, 6 stream lotus lanterns, refined Act I sweep & Act VII hearth-rim light |
| 2026-12-20 10:43 | `manual` | `1e3740a` | **94.0%** | 6.0% | `2026-12-27 07:01:55` | 59.0% | Auto-Refinement Pass 1: 🎬 Director’s Visual Critique — Pass 01 |
| 2026-12-20 11:03 | `manual` | `b081583` | **91.0%** | 9.0% | `2026-12-27 07:01:55` | 45.0% | Auto-Refinement Pass 2: Director’s Critique — Pass 02 |
| 2026-12-20 11:12 | `manual` | `5848ddf` | **89.0%** | 11.0% | `2026-12-27 07:01:55` | 31.0% | Auto-Refinement Pass 3: Director’s Critique — Pass 03 |
| 2026-12-20 11:22 | `manual` | `63a16e1` | **87.0%** | 13.0% | `2026-12-27 07:01:55` | 17.0% | Auto-Refinement Pass 4: Director’s Critique — Pass 04 |
| 2026-12-20 11:32 | `manual` | `e20a290` | **85.0%** | 15.0% | `2026-12-27 07:01:55` | 1.0% | Auto-Refinement Pass 5: Director’s Critique — Pass 05 |
| 2026-12-20 12:14 | `manual` | `14f2687` | **82.0%** | 18.0% | `2026-12-27 07:01:55` | 85.0% | Auto-Refinement Pass 1: Director’s Critique |
| 2026-12-20 12:27 | `manual` | `59c46be` | **80.0%** | 20.0% | `2026-12-27 07:01:55` | 69.0% | Auto-Refinement Pass 2: Dreaming Director’s Critique |
| 2026-12-20 12:36 | `manual` | `9183f9a` | **78.0%** | 22.0% | `2026-12-27 07:01:55` | 61.0% | Auto-Refinement Pass 3: Director’s Critique — Pass 03 |
| 2026-12-20 12:46 | `manual` | `44c7682` | **76.0%** | 24.0% | `2026-12-27 07:01:55` | 45.0% | Auto-Refinement Pass 4: Director’s Critique — Pass 04 |
| 2026-12-20 13:07 | `manual` | `3120983` | **73.0%** | 27.0% | `2026-12-27 07:01:55` | 25.0% | Auto-Refinement Pass 2: Director’s Critique |
| 2026-12-20 13:15 | `manual` | `3293b1e` | **71.0%** | 29.0% | `2026-12-27 07:01:55` | 12.0% | Auto-Refinement Pass 3: Director’s Critique — Pass 03 |
| 2026-12-20 17:16 | `manual` | `e60489c` | **66.0%** | 34.0% | `2026-12-27 07:01:55` | 81.0% | Auto-Refinement Pass 1: Dreaming Director’s Critique — Pass 01 |
| 2026-12-20 17:25 | `manual` | `c604a9f` | **63.0%** | 37.0% | `2026-12-27 07:01:55` | 65.0% | Auto-Refinement Pass 2: Director’s Critique — Pass 02 |
| 2026-12-20 17:35 | `manual` | `356a7f9` | **61.0%** | 39.0% | `2026-12-27 07:01:55` | 47.0% | Auto-Refinement Pass 3: Director’s Critique |
| 2026-12-20 17:44 | `manual` | `27a5945` | **58.0%** | 42.0% | `2026-12-27 07:01:55` | 32.0% | Auto-Refinement Pass 4: Director’s Critique — Pass 04 |
| 2026-12-20 17:54 | `manual` | `400eda6` | **56.0%** | 44.0% | `2026-12-27 07:01:55` | 15.0% | Auto-Refinement Pass 5: Director’s Critique — Pass 05 |
| 2026-12-20 21:50 | `manual` | `8770f12` | **94.0%** | 6.0% | `2026-12-27 21:28:26` | 64.0% | Auto-Refinement Pass 1: Director’s Critique — Pass 01 |
| 2026-12-20 22:02 | `manual` | `cc4c6dd` | **91.0%** | 9.0% | `2026-12-27 21:28:26` | 40.0% | Auto-Refinement Pass 2: Director’s Critique |
| 2026-12-20 22:15 | `manual` | `8be84dd` | **87.0%** | 13.0% | `2026-12-27 21:28:26` | 19.0% | Auto-Refinement Pass 3: Director’s Critique |
| 2026-12-20 23:43 | `manual` | `d448fd9` | **50.0%** | 50.0% | `2026-12-27 07:01:55` | 82.0% | Auto-Refinement Pass 1: Director’s Critique — Pass 01 |
| 2026-12-20 23:51 | `manual` | `2980a2b` | **48.0%** | 52.0% | `2026-12-27 07:01:55` | 67.0% | Auto-Refinement Pass 2: Director’s Critique |
| 2026-12-20 23:59 | `manual` | `ff4c227` | **46.0%** | 54.0% | `2026-12-27 07:01:55` | 53.0% | Auto-Refinement Pass 3: Director’s Critique |
| 2026-12-21 00:14 | `manual` | `f83d67d` | **44.0%** | 56.0% | `2026-12-27 07:01:55` | 42.0% | Auto-Refinement Pass 4: Director’s Critique |
| 2026-12-21 01:36 | `manual` | `cafd146` | **41.0%** | 59.0% | `2026-12-27 07:01:55` | 19.0% | Auto-Refinement Pass 1: Director’s Critique |
| 2026-12-21 04:42 | `manual` | `cc76d87` | **35.0%** | 65.0% | `2026-12-27 07:01:55` | 84.0% | Auto-Refinement Pass 3: 🎬 Director’s Critique — Pass 03 |
| 2026-12-21 04:49 | `manual` | `a27d577` | **33.0%** | 67.0% | `2026-12-27 07:01:55` | 70.0% | Auto-Refinement Pass 4: Director’s Critique |
| 2026-12-21 09:14 | `manual` | `d271952` | **32.0%** | 68.0% | `2026-12-27 07:01:55` | 65.0% | Restore 8be84dd 30s camera/pacing + smooth continuous Spring->Autumn->Winter transitions + original 22.5s Guardian Angel entrance extended +3s |
| 2026-12-21 09:46 | `manual` | `6f08d00` | **30.0%** | 70.0% | `2026-12-27 07:01:55` | 88.0% | Strict 30.0s Short Cut + Act VIII-grade Guardian Angel + pre-rendered village-film-30s.mp4 (14MB H.264/AAC) + online MP4 cinema theater |
| 2026-12-24 22:07 | `manual` | `6680ad3` | **22.0%** | 78.0% | `2026-12-27 07:01:55` | 78.0% | Auto-Refinement Pass 2: Director’s Critique |
| 2026-12-24 22:17 | `manual` | `2420957` | **19.0%** | 81.0% | `2026-12-27 07:01:55` | 61.0% | Auto-Refinement Pass 3: Director’s Critique |
| 2026-12-24 22:25 | `manual` | `ba904c0` | **17.0%** | 83.0% | `2026-12-27 07:01:55` | 47.0% | Auto-Refinement Pass 4: Director’s Critique — Pass 04 |
| 2026-12-24 22:40 | `manual` | `100e93b` | **12.0%** | 88.0% | `2026-12-27 07:01:55` | 16.0% | Auto-Refinement Pass 1: Director’s Critique |
| 2026-12-24 22:49 | `manual` | `53db170` | **10.0%** | 90.0% | `2026-12-27 07:01:55` | 1.0% | Auto-Refinement Pass 2: Dreaming Film Director’s Critique — Pass 02 |
| 2026-12-25 03:06 | `manual` | `79675ac` | **7.0%** | 93.0% | `2026-12-27 07:01:55` | 84.0% | Auto-Refinement Pass 3: Director’s Critique — Pass 03 |
| 2026-12-25 03:13 | `manual` | `7b26949` | **5.0%** | 95.0% | `2026-12-27 07:01:55` | 71.0% | Auto-Refinement Pass 4: Director’s Critique |
| 2026-12-26 16:47 | `manual` | `5fdcd63` | **87.0%** | 13.0% | `2027-01-02 06:58:57` | 44.0% | Less is More Pass 1: remove alchemy/diamond/chess/food-stand/kite-bird, crystal-clear fog 340-680, add Cliff Windmill, Oak Rope Swing, 6 Paper Airplanes, Sky-Beacon Tower, Firepit & lively Oak Underworld + setDoorOpen() |
| 2026-12-26 17:01 | `manual` | `7d28fc6` | **85.0%** | 15.0% | `2027-01-02 06:58:57` | 30.0% | Pass 2: Directed crisp 50s 4-Act film (Spring/Summer/Autumn/Winter + opening Oak Hobbit-Door + lively Underworld hearth + 56-lantern finale) and crystal-clear 30s Grand View cut; verified 2/2 Playwright + 0 console errors |
| 2026-12-26 22:26 | `pacer` | `2158e71` | **81.0%** | 19.0% | `2027-01-02 06:58:57` | 71.0% | [acct1] Overnight Polish Pass 1: Director’s Critique — Pass 01 |
| 2026-12-26 22:37 | `pacer` | `b2dd59e` | **78.0%** | 22.0% | `2027-01-02 06:58:57` | 53.0% | [acct1] Overnight Polish Pass 2: Director’s Critique — Pass 02 |
| 2026-12-26 22:48 | `pacer` | `6134307` | **75.0%** | 25.0% | `2027-01-02 06:58:57` | 35.0% | [acct1] Overnight Polish Pass 3: Director’s Critique — Pass 03 |
| 2026-12-26 22:57 | `pacer` | `951d686` | **73.0%** | 27.0% | `2027-01-02 06:58:57` | 89.0% | [acct1] Overnight Polish Pass 4: Director’s Critique — Pass 04 |
| 2026-12-26 23:09 | `pacer` | `4026fcf` | **70.0%** | 30.0% | `2027-01-02 06:58:57` | 71.0% | [acct1] Overnight Polish Pass 5: Director’s Critique — Pass 05 |
| 2026-12-26 23:16 | `pacer` | `ef97e1a` | **68.0%** | 32.0% | `2027-01-02 06:58:57` | 59.0% | [acct1] Overnight Polish Pass 6: Director’s Critique — Pass 06 |
| 2026-12-26 23:24 | `pacer` | `ce0b882` | **66.0%** | 34.0% | `2027-01-02 06:58:57` | 47.0% | [acct1] Overnight Polish Pass 7: Director’s Critique |
| 2026-12-26 23:32 | `pacer` | `5a3bf94` | **64.0%** | 36.0% | `2027-01-02 06:58:57` | 34.0% | [acct1] Overnight Polish Pass 8: Director’s Critique · Pass 08 |
| 2026-12-26 23:38 | `pacer` | `f33c43d` | **63.0%** | 37.0% | `2027-01-02 06:58:57` | 26.0% | [acct1] Overnight Polish Pass 9: Director’s Critique |
| 2026-12-26 23:45 | `pacer` | `d5781e9` | **61.0%** | 39.0% | `2027-01-02 06:58:57` | 16.0% | [acct1] Overnight Polish Pass 10: Director’s Critique |
| 2026-12-26 23:54 | `pacer` | `3e2dc02` | **60.0%** | 40.0% | `2027-01-02 06:58:57` | 5.0% | [acct1] Overnight Polish Pass 11: Director’s Critique — Pass 11 |
