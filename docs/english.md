# France Cabinet 1936–1944

[Download v2.0.0](https://github.com/ManYmf/hoi4-france-cabinet/releases/download/v2.0.0/HOI4-France-Cabinet-1936-2.0.0.zip) · [简体中文](../README.md) · [MIT license](../LICENSE)

Delegate domestic management through the HOI4 Decisions menu. This unofficial mod runs entirely on game ticks. No external app, keyboard or mouse control is needed. You command your forces and handle native event choices.

## Start a game

1. Close HOI4 and its launcher. Extract the player ZIP into the `mod` directory of the HOI4 user data folder. On Windows this is normally under `Documents\Paradox Interactive\Hearts of Iron IV\mod`. In a GitHub source archive, the installable files are inside `release`.
2. Check that `fra_cabinet_1936.mod` and the `fra_cabinet_1936` folder sit side by side in `mod`. The folder should contain `descriptor.mod`. Retain the original names when upgrading. Back up old files and saves first.
3. Under **Playsets → Add mods**, search for **France Cabinet**, add it to your chosen playset and enable it. Check which playset the launcher will actually start. For the first test, use a playset with just this mod.
4. Start a fresh 1936 single-player game with historical AI on and Ironman off. The mod targets the vanilla trees on HOI4 1.20.2 and declares support for `1.20.*`. The Chinese routes target `china_nationalist_focus` and `china_communist_focus`. Alternative Chinese trees supplied by **No Compromise, No Surrender** are outside this release.
5. Open **Decisions → Historical cabinet · 1936–1944**. Choose a preset and let one or two days pass. Check progress in the decision category. France has its own **France Cabinet** category and retains its 26-focus democratic plan and manual war entry.

**Playing Communist China** · For the United Front, choose cooperation against Japan in the Xi’an Incident event. If you consult the USSR first and it refuses, respond to the follow-up as well. Letting the event expire can lead to civil war even with historical AI enabled.

## Presets and permissions

| Preset | What it enables |
| --- | --- |
| **Full cabinet · automatic war entry** | All modules. Historical focuses and direct actions can start or join wars when their conditions are met. |
| **Domestic cabinet · manual war entry** | Domestic modules with major diplomacy, escalation focuses and direct entry disabled. |
| **Focus, research and construction only** | Three domestic modules. You also handle government spending, production and intelligence. |

Open **Settings and research details** to control modules, war permissions, the 150 PP reserve and intelligence. Hover over **Current plan and war entry** or **Inspect research slots** for details. Disabling war entry cannot undo existing wars, native events, declarations by other countries or prior commitments.

**Foreign aid outreach** is a separate switch for both Chinese programs. The first two presets enable it. The cabinet can improve relations with the USSR, UK or US to pursue eligible aid focuses, one country at a time. It uses the normal diplomatic action with a 10 PP opening charge plus native daily upkeep. It observes opinion over four days before starting, aims for 95 and stops after at most 45 days. It needs 40 PP to start, or 190 with the reserve. It does not grant aid, sign a pact or enter a war. Pause this module before managing relations manually. Its outreach ends in 1945.

## Campaigns

Each of the six new programs extends through the end of 1944. Priorities respond to wars and the available branches. The cabinet looks for another eligible focus during a cooldown. Dates are windows for consideration, with no guarantee of a specific outcome.

| Country | Program and possible war entry |
| --- | --- |
| United States | New Deal and congressional lobbying, then mobilization and industry. From December 1941, check defensive wars involving the Philippines and Britain. Existing ties and the European and Pacific situation matter. |
| Soviet Union | Centre path, five-year plans, eastern development and wartime recovery. From 30 Nov 1939 to 12 Mar 1940, the Finnish option requires the Leningrad focus, a matching goal and an eligible target. The cabinet never initiates war with Germany. |
| Nationalist China | Early research slot, army reform, the united front, relocation and foreign aid. Each native reform needs 75 army XP. From 7 July 1937, support an allied Communist China under attack by Japan. |
| Communist China | Base development, united resistance, military commission, Hundred Regiments from June 1940 and rectification from 1942. From 7 July 1937, support an allied Nationalist China under attack by Japan. |
| Japan | Historical cabinet changes, the North China event chain from spring 1937 and the southern route. Up to three additional civilian factory orders from January 1938 to May 1940 help sustain RIKEN’s 35-factory requirement. From 7–8 Dec 1941 through 1942, declarations require the corresponding focus, war goals, subject relationships and permission. Handle faction and cabinet events yourself. |
| United Kingdom | Early industry, home defense, air production, escorts and the Commonwealth. From 3 Sep 1939 through that year, support Poland when appropriate. From 8 Dec 1941 through 1942, check Malaya. |

France's **Start historical cabinet** manages focuses, research, government spending, construction, new lines and intelligence. **Economy and production only** leaves focuses, research and intelligence to you. France's focus schedule is shorter than the new programs.

## How the cabinet accounts for resources

- **Focus and research clocks** are independent of the vanilla screens. Empty-slot notifications may remain. Each eligible focus day costs 1 PP. Manual focus progress takes priority. Pause this module before a continuous focus. Skipped focuses pay no completion rewards. Native speed adjustments, refunds and overflow cannot all be reproduced.
- **Research** uses up to eight unoccupied slots in the new programs. The base time is technology cost times 110, adjusted for general research speed. Bonuses, specializations and industrial organizations may differ from vanilla. Manual projects and cabinet projects do not exchange progress.
- **Politics** covers economic laws, advisers and selected country-specific decisions. The reserve limits purchases. Focus days and ongoing lobbying still draw PP. Some policies use fixed budgets. Under wartime manpower pressure the cabinet can raise recruitment up to Extensive Conscription. It considers only the first war bond issue.
- **Construction and production** submit normal orders and leave existing lines intact. Counters track orders, which may be queued or understaffed. Both Chinese programs can invest in infrastructure and seek more slots on full cores when both politics and construction are active.
- **Naval orders** have a separate switch. A convoy run requests 10 ships with 1–3 idle yards, at least 150 days apart, up to 16 runs. The US, UK, Japan and USSR can also use their starting destroyer designs for batches of 3 with 5 free yards, at least 60 days apart. Their caps are 32, 22, 18 and 8 batches respectively. If idle capacity stays level or rises both immediately and at the next check, destroyer requests wait up to 120 days for new screen ship output. An increase allows one follow-up after another 7 days and the original 60-day interval. Total output cannot identify a particular order. If the new assignment is also unconfirmed, or the review times out, the cabinet pauses destroyer orders. Convoys continue. Inspect your queue and model names before toggling this module off and back on.
- **Intelligence** requires La Résistance. The default goal is five upgrades and up to two ordinary operatives when eligible slots exist. Initial work uses five civilian factories and requires five more in reserve. Larger upgrades can use up to 15. Pause cabinet intelligence before manual construction or upgrades. The cabinet cannot inspect native work in progress. Finish it before resuming.
- **You** handle trade, army recruitment, templates, new equipment designs, changes to existing lines, operations and assignments, pop-ups, uncovered diplomatic calls and combat. Consider automatic importing in Trade.

Pause stops new purchases, orders and timers and releases agency factories. Previously submitted orders continue. The cabinet suspends on lost eligibility, including capitulation, civil war, exile, dependency or an incompatible political path. Save separately before disabling the mod. Existing projects may continue after 1944. There is no dedicated postwar route.

If something fails, check `game.log` for `HCB` or `FCB` and `error.log` for `hcb_` or `fcb_`. [Report issues](https://github.com/ManYmf/hoi4-france-cabinet/issues) with the game version, DLC, country, mode, in-game date and reproduction steps. Omit private paths and account details.

## What the campaign tests covered

All six 1936 historical-AI worlds reached January 1945 without player battle orders. Only the US cabinet stayed active through the end of 1944 in the original runs. Once another country capitulated or its player seat was handed over ahead of defeat, further observations counted only toward the world clock.

Five additional runs limited some enemy attacks and naval invasions against the test country to exercise late-game management. All five cabinets reached the end of 1944 in these conditions. The Communist China test also simulated choosing cooperation at Xi’an. The player ZIP contains none of these test changes.

The original Japan run crashed twice during peace conferences and resumed from monthly saves. The cause is unresolved. Keep separate saves before major settlements. See [campaign records and limitations](testing.md) for the original results, controlled runs and offline schedules.

## Development

Use Python 3.10+ and the standard library. Run `python -X utf8 -m unittest discover -v` from the repository root. Database checks are skipped when `HOI4_GAME` is unset. To rebuild, set it to a local HOI4 1.20 directory containing `launcher-settings.json`, then run `python -X utf8 build.py` and the tests again. Run `python -X utf8 package_mod.py` to create the player ZIP in `dist`. See [development notes](development.md) and [test evidence](testing.md).
