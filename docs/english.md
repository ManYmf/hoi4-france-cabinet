# France Cabinet 1936

[Download v1.1.0](https://github.com/ManYmf/hoi4-france-cabinet/releases/download/v1.1.0/HOI4-France-Cabinet-1936-1.1.0.zip) · [简体中文](../README.md) · [MIT license](../LICENSE)

Play democratic France in 1936 and delegate domestic management through the Decisions menu. The cabinet runs on daily game ticks. You retain control of your units, recruitment, division templates, combat, events and decisions about entering a war. No external application or keyboard and mouse control is required.

## Start a game

1. Close HOI4 and the launcher. Extract the player ZIP into the `mod` directory in your HOI4 user data folder. On Windows this is usually under `Documents\Paradox Interactive\Hearts of Iron IV\mod`. If you downloaded a source archive, copy the two items inside `release`.
2. Verify that `mod/fra_cabinet_1936.mod` sits beside the folder containing `mod/fra_cabinet_1936/descriptor.mod`. Neither item should be inside an extra ZIP or repository folder.
3. Open the launcher. Under **Playsets → Add mods**, find **France Cabinet 1936**, add it to the playset you will launch and enable it. For a first test use a playset with just this mod.
4. Start a new 1936 single-player game as democratic France with historical AI enabled and Ironman disabled. This release targets the vanilla French focus tree. It was tested on 1.20.2 and declares support for `1.20.*`.
5. Open **Decisions → France Cabinet**. Choose **Start historical cabinet** for full management, or **Economy and production only** to keep focuses, research and intelligence manual. Unpause and check the day counter after midnight.

Trade remains under vanilla control. You can enable auto-import and start with a budget of two civilian factories. Naval production, equipment upgrades, edits to existing lines and diplomatic prompts still need your attention.

## Intelligence agency

The agency requires **La Résistance**. A new full start turns it on automatically. Existing cabinets from v1.0.0 and economy-only games keep it off until you choose **Settings and research details → Enable agency**. If you are updating a save, keep a backup.

The default plan creates the agency and stops at five upgrade levels, including existing progress. It prioritizes the army, air force, economy, navy and passive defense. Each of those initial steps uses five civilian factories for a base 30 days, keeping at least five more available for other projects. **Continue beyond 5 upgrades** enables further eligible projects at 5–15 factories each.

Recruitment waits for a recruitable vacancy. It generates regular French operatives up to two in service. Pick **Choose operatives myself** to use the vanilla candidate list instead. You still handle assignments, networks, operations and decryption targets.

Check progress in Decisions. The native agency panel may still appear idle. Pause the module before starting a manual project and finish it before resuming. The cabinet can detect completed changes but cannot read the progress of a vanilla project in flight. Pausing releases factories and retains the cabinet timer.

## What to expect

The cabinet follows the Popular Front route. Open **Settings and research details** to pause individual modules, choose early army reform, leave British alignment to yourself or reserve 150 political power for manual purchases. Joining a faction does not answer a call to war.

- **Focus** uses a 26-item plan. Each entry takes 70 days and costs 1 PP per day. A regular manual focus with recorded progress takes priority. Pause the module for continuous focuses.
- **Research** draws from 71 candidates, subject to the year, prerequisites and the number of free slots. Hover over the research control to see current projects.
- **Politics** handles advisors, economic mobilization and selected French decisions. The PP reserve applies to these purchases. The daily focus cost is separate.
- **Construction** queues military factories in eligible controlled core states, favouring good infrastructure. The game builds them normally.
- **Production** requests new lines in response to available capacity, leaving existing lines alone. Requests can remain partially staffed.

Focus and research have their own progress counters. Empty-slot alerts can persist. The research estimate uses technology cost multiplied by 110 and the general speed modifier. It does not reproduce every bonus, research coupon, industrial organization or overflow rule. Manual and cabinet progress are separate. Pick economy-only mode if you want vanilla timing for both.

**Pause cabinet** stops new purchases, timers and orders. Previously committed orders continue. The cabinet stops when the country loses eligibility. Save separately before disabling the mod. Completed changes persist in the save.

If the mod appears in the library but is absent in-game, check which playset the launcher actually started. For problems, [open an issue](https://github.com/ManYmf/hoi4-france-cabinet/issues) with the game version, DLC, chosen mode, in-game date and steps to reproduce. Omit private file paths and account details.

## Development

With Python 3.10+ and the standard library, run `python -X utf8 -m unittest test_runtime test_agency test_package` from the repository root. To rebuild against a local HOI4 1.20 installation, set `HOI4_GAME` to the directory containing `launcher-settings.json`, then run `python -X utf8 build.py` and `python -X utf8 -m unittest discover -v`. Run `python -X utf8 package_mod.py` to create the player ZIP in `dist`.

This is an unofficial fan project. The MIT license applies to the original project work. It does not grant rights to the game, trademarks or third-party assets.
