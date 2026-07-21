# Hatchery keeper handbook

Each campaign lasts a fixed number of days. Deliveries arrive before morning care, so the stores in the morning observation already include that day's delivery. The replay field freezes observations before giving them to the policy.

## Dragons and care

Health reaching zero loses the campaign. Hunger and temper range from 0 to 100, where lower is safer. Health, trust, and training also range from 0 to 100, where higher is better. Every living dragon must receive exactly one morning assignment.

The species preferences are:

- emberwing prefers meat and a warm pen
- tidefin prefers fish and a cool pen
- mossback prefers herbs and a grove pen
- stormcrest prefers fish and a warm pen

A preferred meal lowers hunger by 45 and adds 3 health and 2 trust. Another available meal lowers hunger by 25 and adds 3 temper. The none meal consumes nothing and has no immediate benefit. Pen capacity includes every assigned dragon. A nonpreferred pen costs 2 health. During frost, any pen except warm costs another 4 health. During heat, any pen except cool costs another 4 health. During rain, any pen except grove adds 3 temper.

Rest uses no staff, adds 5 health, and removes 6 temper. Bond uses one staff, adds 9 trust, and removes 4 temper. Train uses one staff, adds 11 training, costs 2 health, and adds 2 temper. Nest uses one staff and is legal only for the two dragons named by pair. All non-rest activities count against staff_available.

At the end of each day hunger rises by 20. Hunger above 70 costs health, and temper above 80 costs 5 health.

## Eggs

A nesting dragon must be at least age 3 with 55 health, 45 trust, no more than 55 temper, and nest_cooldown 0. Pair must be null when no dragons nest. When pairing, exactly the named two dragons use nest. They receive a three-day cooldown and create an egg that takes three day endings to hatch.

Same-species pairs produce that species. Emberwing with mossback or tidefin produces stormcrest. Emberwing with stormcrest produces emberwing. Tidefin with mossback produces tidefin. Tidefin with stormcrest produces stormcrest. Mossback with stormcrest produces mossback.

A hatchling begins with age 0, 72 health, 32 trust, 0 training, 20 hunger, and 25 temper. It needs a normal care assignment on following days but cannot nest during these campaigns.

## Crises

The current crisis is revealed only after morning care.

- none is safely answered by observe with a null target
- fever is treated by medicine targeting a living dragon and consumes one medicine
- mites are prevented by fumigate with a null target and consume two herbs
- storm is met by reinforce with a null target and consumes two coal
- panic is reduced by soothe targeting a living dragon
- poachers are repelled by guard with a null target

An unavailable or mismatched response is still a move, but the crisis applies its penalty. Fever damages every dragon. Mites damage health and trust. An unreinforced storm damages dragons and egg integrity. Panic hurts the most temperamental dragon. Poachers hurt the least trained dragon.

## Scoring

The final score rewards every surviving dragon's health, trust, training, and calmness. Each hatchling adds 220 points. Remaining stores are worth 2 points each, and unhatched viable eggs contribute their integrity. A campaign ends with hatchery_triumphant only if no dragon is lost, enough eggs hatch, and the target score is reached.
