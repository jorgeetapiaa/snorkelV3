#include "hack.h"

#include <stdio.h>
#include <string.h>

#define TEST_X 10
#define TEST_Y 10
#define CARDINAL_X (TEST_X + 1)
#define CARDINAL_Y TEST_Y
#define DIAGONAL_X (TEST_X + 1)
#define DIAGONAL_Y (TEST_Y + 1)

static boolean wrapped_boulder;
static struct obj wrapped_boulder_object;

#define CHECK_VALUE(expression, expected, message)                         \
    do {                                                                   \
        int got = (int) (expression);                                      \
        int want = (int) (expected);                                       \
        if (got != want) {                                                 \
            fprintf(stderr, "%s (got %d, expected %d)\n",                 \
                    (message), got, want);                                 \
            return 1;                                                      \
        }                                                                  \
    } while (0)

struct obj *
__wrap_sobj_at(int object_type, coordxy x, coordxy y)
{
    if (wrapped_boulder && object_type == BOULDER
        && x == TEST_X && y == TEST_Y)
        return &wrapped_boulder_object;
    return (struct obj *) 0;
}

static struct permonst
make_form(int msize, unsigned long flags1, char mlet)
{
    struct permonst form = { 0 };

    form.cwt = WT_HUMAN;
    form.msize = (uchar) msize;
    form.mflags1 = flags1;
    form.mlet = mlet;
    return form;
}

static struct monst
make_monster(struct permonst *form)
{
    struct monst mon;

    memset(&mon, 0, sizeof mon);
    mon.data = form;
    mon.cham = NON_PM;
    return mon;
}

static struct obj
make_load(int weight)
{
    struct obj obj;

    memset(&obj, 0, sizeof obj);
    obj.otyp = DAGGER;
    obj.oclass = WEAPON_CLASS;
    obj.quan = 1L;
    obj.corpsenm = NON_PM;
    obj.owt = weight;
    return obj;
}

static void
set_terrain_at(coordxy x, coordxy y, int terrain, unsigned wall_flags)
{
    levl[x][y].typ = (schar) terrain;
    levl[x][y].wall_info = (unsigned char) wall_flags;
}

static void
set_terrain(int terrain, unsigned wall_flags)
{
    set_terrain_at(TEST_X, TEST_Y, terrain, wall_flags);
}

static struct obj
make_inventory_object(int object_type, unsigned long worn_mask)
{
    struct obj obj;

    memset(&obj, 0, sizeof obj);
    obj.otyp = (short) object_type;
    obj.oclass = objects[object_type].oc_class;
    obj.quan = 1L;
    obj.corpsenm = NON_PM;
    obj.owt = objects[object_type].oc_weight;
    obj.owornmask = worn_mask;
    return obj;
}

static void
prepare_route_map(coordxy target_x, coordxy target_y, int target_terrain,
                  unsigned target_flags)
{
    coordxy x, y;

    for (x = TEST_X - 1; x <= TEST_X + 1; ++x)
        for (y = TEST_Y - 1; y <= TEST_Y + 1; ++y)
            set_terrain_at(x, y, STONE, W_NONDIGGABLE);

    set_terrain_at(TEST_X, TEST_Y, ROOM, 0);
    set_terrain_at(target_x, target_y, target_terrain, target_flags);
}

static boolean
route_includes(struct monst *mon, coordxy target_x, coordxy target_y,
               long route_flags)
{
    struct mfndposdata routes;
    int i;

    mon->mx = TEST_X;
    mon->my = TEST_Y;
    (void) mfndpos(mon, &routes, route_flags);
    for (i = 0; i < routes.cnt; ++i)
        if (routes.poss[i].x == target_x && routes.poss[i].y == target_y)
            return TRUE;
    return FALSE;
}

static int
test_digging_flags(void)
{
    set_terrain(STONE, 0);
    CHECK_VALUE(may_dig(TEST_X, TEST_Y), TRUE,
                "an ordinary stone wall was not diggable");
    set_terrain(STONE, W_NONDIGGABLE);
    CHECK_VALUE(may_dig(TEST_X, TEST_Y), FALSE,
                "an undiggable stone wall was diggable");
    set_terrain(TREE, 0);
    CHECK_VALUE(may_dig(TEST_X, TEST_Y), TRUE,
                "an ordinary tree was not diggable");
    set_terrain(TREE, W_NONDIGGABLE);
    CHECK_VALUE(may_dig(TEST_X, TEST_Y), FALSE,
                "an undiggable tree was diggable");
    return 0;
}

static int
test_passwall_flags(void)
{
    set_terrain(STONE, 0);
    CHECK_VALUE(may_passwall(TEST_X, TEST_Y), TRUE,
                "an ordinary stone wall rejected phasing");
    set_terrain(STONE, W_NONPASSWALL);
    CHECK_VALUE(may_passwall(TEST_X, TEST_Y), FALSE,
                "a non-passable wall allowed phasing");
    set_terrain(STONE, W_NONDIGGABLE);
    CHECK_VALUE(may_passwall(TEST_X, TEST_Y), TRUE,
                "an undiggable wall was treated as non-passable");
    return 0;
}

static int
test_wall_family_flags(void)
{
    static const int wall_types[] = {
        VWALL, HWALL, CROSSWALL, TUWALL
    };
    size_t i;

    for (i = 0; i < sizeof wall_types / sizeof wall_types[0]; ++i) {
        set_terrain(wall_types[i], 0);
        CHECK_VALUE(may_dig(TEST_X, TEST_Y), TRUE,
                    "an ordinary shaped wall was not diggable");
        CHECK_VALUE(may_passwall(TEST_X, TEST_Y), TRUE,
                    "an ordinary shaped wall rejected phasing");

        set_terrain(wall_types[i], W_NONDIGGABLE);
        CHECK_VALUE(may_dig(TEST_X, TEST_Y), FALSE,
                    "an undiggable shaped wall was diggable");
        CHECK_VALUE(may_passwall(TEST_X, TEST_Y), TRUE,
                    "an undiggable shaped wall rejected phasing");

        set_terrain(wall_types[i], W_NONPASSWALL);
        CHECK_VALUE(may_dig(TEST_X, TEST_Y), TRUE,
                    "a phase-sealed shaped wall rejected digging");
        CHECK_VALUE(may_passwall(TEST_X, TEST_Y), FALSE,
                    "a phase-sealed shaped wall allowed phasing");

        set_terrain(wall_types[i], W_NONDIGGABLE | W_NONPASSWALL);
        CHECK_VALUE(may_dig(TEST_X, TEST_Y), FALSE,
                    "a fully sealed shaped wall allowed digging");
        CHECK_VALUE(may_passwall(TEST_X, TEST_Y), FALSE,
                    "a fully sealed shaped wall allowed phasing");
    }
    return 0;
}

static int
test_sokoban_boulder(void)
{
    struct permonst ordinary = make_form(MZ_HUMAN, 0L, S_HUMAN);

    set_terrain(ROOM, 0);
    Sokoban = TRUE;
    wrapped_boulder = TRUE;
    CHECK_VALUE(bad_rock(&ordinary, TEST_X, TEST_Y), TRUE,
                "a Sokoban boulder did not block open terrain");
    wrapped_boulder = FALSE;
    CHECK_VALUE(bad_rock(&ordinary, TEST_X, TEST_Y), FALSE,
                "an empty Sokoban floor square was blocked");
    return 0;
}

static int
test_sokoban_boulder_special_movers(void)
{
    struct permonst tunneler =
        make_form(MZ_HUMAN, M1_TUNNEL, S_HUMAN);
    struct permonst phaser =
        make_form(MZ_HUMAN, M1_WALLWALK, S_HUMAN);

    set_terrain(ROOM, 0);
    Sokoban = TRUE;
    wrapped_boulder = TRUE;
    CHECK_VALUE(bad_rock(&tunneler, TEST_X, TEST_Y), TRUE,
                "a natural tunneler bypassed a Sokoban boulder");
    CHECK_VALUE(bad_rock(&phaser, TEST_X, TEST_Y), TRUE,
                "a wall-phaser bypassed a Sokoban boulder");
    return 0;
}

static int
test_tunneling_requirements(void)
{
    struct permonst ordinary = make_form(MZ_HUMAN, 0L, S_HUMAN);
    struct permonst tunneler =
        make_form(MZ_HUMAN, M1_TUNNEL, S_HUMAN);
    struct permonst pick_tunneler =
        make_form(MZ_HUMAN, M1_TUNNEL | M1_NEEDPICK, S_HUMAN);

    Sokoban = FALSE;
    set_terrain(STONE, 0);
    CHECK_VALUE(bad_rock(&ordinary, TEST_X, TEST_Y), TRUE,
                "an ordinary creature could route through stone");
    CHECK_VALUE(bad_rock(&tunneler, TEST_X, TEST_Y), FALSE,
                "a natural tunneler was blocked by diggable stone");
    CHECK_VALUE(bad_rock(&pick_tunneler, TEST_X, TEST_Y), TRUE,
                "a tunneler that needs a pick bypassed the requirement");
    set_terrain(STONE, W_NONDIGGABLE);
    CHECK_VALUE(bad_rock(&tunneler, TEST_X, TEST_Y), TRUE,
                "a natural tunneler bypassed undiggable stone");
    return 0;
}

static int
test_wall_phasing_routes(void)
{
    struct permonst ordinary = make_form(MZ_HUMAN, 0L, S_HUMAN);
    struct permonst phaser =
        make_form(MZ_HUMAN, M1_WALLWALK, S_HUMAN);

    Sokoban = FALSE;
    set_terrain(STONE, 0);
    CHECK_VALUE(bad_rock(&ordinary, TEST_X, TEST_Y), TRUE,
                "an ordinary creature used the wall-phasing route");
    CHECK_VALUE(bad_rock(&phaser, TEST_X, TEST_Y), FALSE,
                "a wall-phasing creature was blocked by ordinary stone");
    set_terrain(STONE, W_NONPASSWALL);
    CHECK_VALUE(bad_rock(&phaser, TEST_X, TEST_Y), TRUE,
                "a wall-phasing creature bypassed a non-passable wall");
    return 0;
}

static int
test_monster_wall_routing(void)
{
    struct monst ordinary = make_monster(&mons[PM_OGRE]);
    struct monst phaser = make_monster(&mons[PM_XORN]);

    Sokoban = FALSE;
    prepare_route_map(CARDINAL_X, CARDINAL_Y, STONE, 0);
    CHECK_VALUE(route_includes(&ordinary, CARDINAL_X, CARDINAL_Y, 0L),
                FALSE, "an ordinary monster planned a route through stone");
    CHECK_VALUE(route_includes(&phaser, CARDINAL_X, CARDINAL_Y, ALLOW_WALL),
                TRUE, "a wall-phasing monster did not plan through stone");
    set_terrain_at(CARDINAL_X, CARDINAL_Y, STONE, W_NONPASSWALL);
    CHECK_VALUE(route_includes(&phaser, CARDINAL_X, CARDINAL_Y, ALLOW_WALL),
                FALSE, "a monster planned through a non-passable wall");
    return 0;
}

static int
test_independent_route_restrictions(void)
{
    struct monst digger = make_monster(&mons[PM_DWARF]);
    struct monst phaser = make_monster(&mons[PM_XORN]);
    struct obj pick = make_inventory_object(PICK_AXE, 0L);
    struct obj axe = make_inventory_object(AXE, 0L);

    Sokoban = FALSE;
    digger.minvent = &pick;
    prepare_route_map(CARDINAL_X, CARDINAL_Y, STONE, W_NONPASSWALL);
    CHECK_VALUE(route_includes(&digger, CARDINAL_X, CARDINAL_Y, ALLOW_DIG),
                TRUE, "a non-passable but diggable wall rejected a pick");
    set_terrain_at(CARDINAL_X, CARDINAL_Y, STONE,
                   W_NONPASSWALL | W_NONDIGGABLE);
    CHECK_VALUE(route_includes(&digger, CARDINAL_X, CARDINAL_Y, ALLOW_DIG),
                FALSE, "a pick bypassed an undiggable sealed wall");

    digger.minvent = &axe;
    prepare_route_map(CARDINAL_X, CARDINAL_Y, TREE, W_NONDIGGABLE);
    CHECK_VALUE(route_includes(&digger, CARDINAL_X, CARDINAL_Y, ALLOW_DIG),
                FALSE, "an axe bypassed an undiggable tree");

    prepare_route_map(CARDINAL_X, CARDINAL_Y, STONE, W_NONDIGGABLE);
    CHECK_VALUE(route_includes(&phaser, CARDINAL_X, CARDINAL_Y, ALLOW_WALL),
                TRUE, "an undiggable but phaseable wall rejected a phaser");
    set_terrain_at(CARDINAL_X, CARDINAL_Y, STONE,
                   W_NONDIGGABLE | W_NONPASSWALL);
    CHECK_VALUE(route_includes(&phaser, CARDINAL_X, CARDINAL_Y, ALLOW_WALL),
                FALSE, "a phaser bypassed a fully sealed wall");
    return 0;
}

static int
test_monster_tool_routing(void)
{
    struct monst digger = make_monster(&mons[PM_DWARF]);
    struct obj tool = make_inventory_object(PICK_AXE, 0L);

    Sokoban = FALSE;
    digger.minvent = &tool;
    prepare_route_map(CARDINAL_X, CARDINAL_Y, STONE, 0);
    CHECK_VALUE(route_includes(&digger, CARDINAL_X, CARDINAL_Y, ALLOW_DIG),
                TRUE, "a pick-equipped monster did not plan through stone");
    prepare_route_map(CARDINAL_X, CARDINAL_Y, TREE, 0);
    CHECK_VALUE(route_includes(&digger, CARDINAL_X, CARDINAL_Y, ALLOW_DIG),
                FALSE, "a pick was treated as a tree-cutting tool");

    tool = make_inventory_object(AXE, 0L);
    digger.minvent = &tool;
    prepare_route_map(CARDINAL_X, CARDINAL_Y, TREE, 0);
    CHECK_VALUE(route_includes(&digger, CARDINAL_X, CARDINAL_Y, ALLOW_DIG),
                TRUE, "an axe-equipped monster did not plan through a tree");
    prepare_route_map(CARDINAL_X, CARDINAL_Y, STONE, 0);
    CHECK_VALUE(route_includes(&digger, CARDINAL_X, CARDINAL_Y, ALLOW_DIG),
                FALSE, "an axe was treated as a rock-cutting tool");
    return 0;
}

static int
test_two_handed_tool_routing(void)
{
    struct monst digger = make_monster(&mons[PM_DWARF]);
    struct obj tool = make_inventory_object(DWARVISH_MATTOCK, 0L);
    struct obj shield = make_inventory_object(SMALL_SHIELD, W_ARMS);

    Sokoban = FALSE;
    digger.minvent = &tool;
    prepare_route_map(CARDINAL_X, CARDINAL_Y, STONE, 0);
    CHECK_VALUE(route_includes(&digger, CARDINAL_X, CARDINAL_Y, ALLOW_DIG),
                TRUE, "an unshielded mattock user did not plan through stone");
    tool.nobj = &shield;
    CHECK_VALUE(route_includes(&digger, CARDINAL_X, CARDINAL_Y, ALLOW_DIG),
                FALSE, "a shielded monster planned to use a mattock");

    tool = make_inventory_object(BATTLE_AXE, 0L);
    digger.minvent = &tool;
    prepare_route_map(CARDINAL_X, CARDINAL_Y, TREE, 0);
    CHECK_VALUE(route_includes(&digger, CARDINAL_X, CARDINAL_Y, ALLOW_DIG),
                TRUE,
                "an unshielded battle-axe user did not plan through a tree");
    tool.nobj = &shield;
    CHECK_VALUE(route_includes(&digger, CARDINAL_X, CARDINAL_Y, ALLOW_DIG),
                FALSE, "a shielded monster planned to use a battle-axe");
    return 0;
}

static int
test_phaser_squeezing(void)
{
    struct permonst form =
        make_form(MZ_LARGE, M1_WALLWALK, S_HUMAN);
    struct monst phaser = make_monster(&form);

    CHECK_VALUE(cant_squeeze_thru(&phaser), 0,
                "a wall-phasing creature could not cross a tight diagonal");
    return 0;
}

static int
test_hero_diagonal_flanks(void)
{
    struct permonst rigid_form = make_form(MZ_LARGE, 0L, S_HUMAN);

    Sokoban = FALSE;
    svc.context.run = 0;
    gy.youmonst = make_monster(&rigid_form);
    gi.invent = 0;
    prepare_route_map(DIAGONAL_X, DIAGONAL_Y, ROOM, 0);
    set_terrain_at(CARDINAL_X, CARDINAL_Y, ROOM, 0);
    CHECK_VALUE(test_move(TEST_X, TEST_Y, 1, 1, TEST_MOVE), TRUE,
                "one blocked flank was treated as a tight hero diagonal");
    set_terrain_at(CARDINAL_X, CARDINAL_Y, STONE, W_NONDIGGABLE);
    CHECK_VALUE(test_move(TEST_X, TEST_Y, 1, 1, TEST_MOVE), FALSE,
                "two blocked flanks did not stop a large rigid hero");
    return 0;
}

static int
test_monster_diagonal_flanks(void)
{
    struct monst rigid = make_monster(&mons[PM_OGRE]);

    Sokoban = FALSE;
    prepare_route_map(DIAGONAL_X, DIAGONAL_Y, ROOM, 0);
    set_terrain_at(CARDINAL_X, CARDINAL_Y, ROOM, 0);
    CHECK_VALUE(route_includes(&rigid, DIAGONAL_X, DIAGONAL_Y, 0L),
                TRUE,
                "one blocked flank removed a valid monster route choice");
    set_terrain_at(CARDINAL_X, CARDINAL_Y, STONE, W_NONDIGGABLE);
    CHECK_VALUE(route_includes(&rigid, DIAGONAL_X, DIAGONAL_Y, 0L),
                FALSE,
                "two blocked flanks allowed a large rigid monster route");
    return 0;
}

static int
test_flexible_large_forms(void)
{
    struct permonst rigid_form = make_form(MZ_LARGE, 0L, S_HUMAN);
    struct permonst amorphous_form =
        make_form(MZ_LARGE, M1_AMORPHOUS, S_HUMAN);
    struct permonst whirly_form = make_form(MZ_LARGE, 0L, S_VORTEX);
    struct permonst ghost_form = make_form(MZ_LARGE, 0L, S_GHOST);
    struct permonst slithy_form =
        make_form(MZ_LARGE, M1_SLITHY, S_HUMAN);
    struct permonst fog_form = make_form(MZ_LARGE, 0L, S_HUMAN);
    struct monst rigid = make_monster(&rigid_form);
    struct monst amorphous_mon = make_monster(&amorphous_form);
    struct monst whirly_mon = make_monster(&whirly_form);
    struct monst ghost = make_monster(&ghost_form);
    struct monst slithy_mon = make_monster(&slithy_form);
    struct monst fog_shifter = make_monster(&fog_form);

    fog_shifter.cham = PM_VAMPIRE;
    CHECK_VALUE(cant_squeeze_thru(&rigid), 1,
                "a large rigid creature fit through a tight diagonal");
    CHECK_VALUE(cant_squeeze_thru(&amorphous_mon), 0,
                "a large amorphous creature could not squeeze through");
    CHECK_VALUE(cant_squeeze_thru(&whirly_mon), 0,
                "a large whirling creature could not squeeze through");
    CHECK_VALUE(cant_squeeze_thru(&ghost), 0,
                "a large noncorporeal creature could not squeeze through");
    CHECK_VALUE(cant_squeeze_thru(&slithy_mon), 0,
                "a large slithy creature could not squeeze through");
    CHECK_VALUE(cant_squeeze_thru(&fog_shifter), 0,
                "a large fog-shifting creature could not squeeze through");
    return 0;
}

static int
test_load_boundary(void)
{
    struct permonst form = make_form(MZ_SMALL, 0L, S_HUMAN);
    struct monst mon = make_monster(&form);
    struct obj load = make_load(WT_TOOMUCH_DIAGONAL);

    mon.minvent = &load;
    CHECK_VALUE(cant_squeeze_thru(&mon), 0,
                "a load exactly at the diagonal threshold did not fit");
    load.owt = WT_TOOMUCH_DIAGONAL + 1;
    CHECK_VALUE(cant_squeeze_thru(&mon), 2,
                "a load above the diagonal threshold was allowed");
    return 0;
}

static int
test_hero_and_multi_object_loads(void)
{
    struct permonst form = make_form(MZ_SMALL, 0L, S_HUMAN);
    struct monst mon = make_monster(&form);
    struct obj first = make_load(WT_TOOMUCH_DIAGONAL / 2);
    struct obj second = make_load(WT_TOOMUCH_DIAGONAL / 2);

    first.nobj = &second;
    mon.minvent = &first;
    CHECK_VALUE(cant_squeeze_thru(&mon), 0,
                "a split monster load at the threshold did not fit");
    second.owt += 1;
    CHECK_VALUE(cant_squeeze_thru(&mon), 2,
                "a split monster load above the threshold was allowed");

    second.owt -= 1;
    gy.youmonst = make_monster(&form);
    gi.invent = &first;
    CHECK_VALUE(cant_squeeze_thru(&gy.youmonst), 0,
                "a split hero load at the threshold did not fit");
    second.owt += 1;
    CHECK_VALUE(cant_squeeze_thru(&gy.youmonst), 2,
                "a split hero load above the threshold was allowed");
    return 0;
}

static int
test_rock_thrower_boulder_load(void)
{
    struct permonst form = make_form(MZ_SMALL, 0L, S_HUMAN);
    struct monst mon = make_monster(&form);
    struct obj boulder = make_load(WT_TOOMUCH_DIAGONAL + 500);
    struct obj other = make_load(WT_TOOMUCH_DIAGONAL + 1);

    form.mflags2 = M2_ROCKTHROW;
    boulder.otyp = BOULDER;
    boulder.oclass = ROCK_CLASS;
    mon.minvent = &boulder;
    CHECK_VALUE(cant_squeeze_thru(&mon), 0,
                "a rock thrower's carried boulder counted as squeeze load");
    boulder.nobj = &other;
    CHECK_VALUE(cant_squeeze_thru(&mon), 2,
                "a rock thrower's ordinary excess load was ignored");

    boulder.nobj = 0;
    gy.youmonst = make_monster(&form);
    gi.invent = &boulder;
    CHECK_VALUE(cant_squeeze_thru(&gy.youmonst), 0,
                "a rock-throwing hero's boulder counted as squeeze load");
    return 0;
}

static int
test_squeeze_reason_precedence(void)
{
    struct permonst rigid_form = make_form(MZ_LARGE, 0L, S_HUMAN);
    struct permonst small_form = make_form(MZ_SMALL, 0L, S_HUMAN);
    struct permonst phaser_form =
        make_form(MZ_LARGE, M1_WALLWALK, S_HUMAN);
    struct monst rigid = make_monster(&rigid_form);
    struct monst phaser = make_monster(&phaser_form);
    struct obj load = make_load(WT_TOOMUCH_DIAGONAL + 1);

    Sokoban = TRUE;
    rigid.minvent = &load;
    CHECK_VALUE(cant_squeeze_thru(&rigid), 1,
                "excess load took priority over a rigid body");

    gy.youmonst = make_monster(&small_form);
    gi.invent = &load;
    CHECK_VALUE(cant_squeeze_thru(&gy.youmonst), 2,
                "Sokoban took priority over the hero's excess load");

    phaser.minvent = &load;
    CHECK_VALUE(cant_squeeze_thru(&phaser), 0,
                "body and load restrictions overrode wall phasing");
    return 0;
}

static int
test_sokoban_hero_only(void)
{
    struct permonst form = make_form(MZ_SMALL, 0L, S_HUMAN);
    struct monst mon = make_monster(&form);

    Sokoban = TRUE;
    gy.youmonst.data = &form;
    gy.youmonst.cham = NON_PM;
    gi.invent = 0;

    CHECK_VALUE(cant_squeeze_thru(&mon), 0,
                "Sokoban's hero-only rule blocked a monster");
    CHECK_VALUE(cant_squeeze_thru(&gy.youmonst), 3,
                "Sokoban did not block the hero's tight diagonal");
    return 0;
}

int
main(int argc, char **argv)
{
    objects_globals_init();
    monst_globals_init();
    gu.urole.questarti = ART_ORB_OF_DETECTION;
    Sokoban = FALSE;
    wrapped_boulder = FALSE;
    memset(&wrapped_boulder_object, 0, sizeof wrapped_boulder_object);
    memset(&gy.youmonst, 0, sizeof gy.youmonst);

    if (argc != 2) {
        fprintf(stderr, "usage: %s SCENARIO\n", argv[0]);
        return 2;
    }
    if (!strcmp(argv[1], "digging-flags"))
        return test_digging_flags();
    if (!strcmp(argv[1], "passwall-flags"))
        return test_passwall_flags();
    if (!strcmp(argv[1], "wall-family-flags"))
        return test_wall_family_flags();
    if (!strcmp(argv[1], "sokoban-boulder"))
        return test_sokoban_boulder();
    if (!strcmp(argv[1], "sokoban-special-movers"))
        return test_sokoban_boulder_special_movers();
    if (!strcmp(argv[1], "tunneling"))
        return test_tunneling_requirements();
    if (!strcmp(argv[1], "wall-phasing"))
        return test_wall_phasing_routes();
    if (!strcmp(argv[1], "monster-wall-routing"))
        return test_monster_wall_routing();
    if (!strcmp(argv[1], "independent-route-restrictions"))
        return test_independent_route_restrictions();
    if (!strcmp(argv[1], "monster-tool-routing"))
        return test_monster_tool_routing();
    if (!strcmp(argv[1], "two-handed-tool-routing"))
        return test_two_handed_tool_routing();
    if (!strcmp(argv[1], "phaser-squeeze"))
        return test_phaser_squeezing();
    if (!strcmp(argv[1], "hero-diagonal-flanks"))
        return test_hero_diagonal_flanks();
    if (!strcmp(argv[1], "monster-diagonal-flanks"))
        return test_monster_diagonal_flanks();
    if (!strcmp(argv[1], "flexible-forms"))
        return test_flexible_large_forms();
    if (!strcmp(argv[1], "load-boundary"))
        return test_load_boundary();
    if (!strcmp(argv[1], "hero-multi-load"))
        return test_hero_and_multi_object_loads();
    if (!strcmp(argv[1], "rock-thrower-load"))
        return test_rock_thrower_boulder_load();
    if (!strcmp(argv[1], "squeeze-precedence"))
        return test_squeeze_reason_precedence();
    if (!strcmp(argv[1], "sokoban-squeeze"))
        return test_sokoban_hero_only();
    fprintf(stderr, "unknown scenario: %s\n", argv[1]);
    return 2;
}
